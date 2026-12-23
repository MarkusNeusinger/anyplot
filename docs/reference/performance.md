# Performance reference

Backend API response time measurements for `anyplot-api` (Cloud Run, europe-west4).

The infrastructure table describes the live services. The dated sections after it are a measurement log: each one
describes the configuration of its date, not the current one.

## Infrastructure

| Component | Config | Notes |
|-----------|--------|-------|
| Cloud Run `anyplot-api` (backend) | 1 vCPU, 1Gi RAM, min-instances=1, max-instances=1, concurrency 40 | gen2, startup-cpu-boost=true. Single instance since 2026-09-10: every scale-out was a 9-13 s cold start that a live request paid for (see `api/cloudbuild.yaml`) |
| Cloud Run `anyplot-app` (frontend) | 1 vCPU, 512Mi RAM, min-instances=0, max-instances=1, concurrency 80 | nginx serving SPA; scales to zero since 2026-08-29, crawler traffic keeps the instance alive; capped at one instance since 2026-09-11 (see `app/cloudbuild.yaml`) |
| Cloud SQL | `db-custom-1-3840`, PostgreSQL 18, PD-SSD 10GB | 1 vCPU, 3.75GB RAM; 3-year commitment until 2029-04-01 |
| Cache | In-memory TTLCache, 86400s TTL (24h), max 1000 entries | Per-instance, stampede-protected, stale-while-revalidate |

## Baseline: before `--no-cpu-throttling` (March 24, 2026)

Cloud Run config: `cpu-throttling=true` (request-based billing), 512Mi RAM.

### Uncached requests (first hit after cache expiry, requires DB query)

| Endpoint | Samples | Min | Median | Max | Notes |
|----------|---------|-----|--------|-----|-------|
| `/specs` | 20 | 1.07s | 2.62s | 5.02s | Loads 259 specs + selectinload(impls) |
| `/stats` | 20 | 1.10s | 2.71s | 11.00s | Aggregate stats |
| `/libraries` | 4 | 0.46s | 6.96s | 7.06s | 9 rows, simple SELECT |
| `/specs/{id}` | 4 | 7.08s | 8.66s | 9.59s | Single spec + all impls |

### Cached requests (cache hit, no DB)

| Endpoint | Samples | Min | Median | Max |
|----------|---------|-----|--------|-----|
| `/specs` | 10 | 13ms | 17ms | 19ms |
| `/stats` | 5 | 2ms | 3ms | 3ms |
| `/libraries` | 10 | 3ms | 37ms | 57ms |

### OOM events (512Mi RAM)

14 OOM crashes in 15 days (March 10-23):

```
2026-03-23 04:37  Out-of-memory event detected
2026-03-20 23:12  Out-of-memory event detected
2026-03-18 20:26  Out-of-memory event detected
2026-03-15 22:42  Out-of-memory event detected
2026-03-14 20:00  Out-of-memory event detected (3x within 1 min)
2026-03-14 17:23  Out-of-memory event detected
2026-03-12 21:26  Out-of-memory event detected
2026-03-12 14:37  Out-of-memory event detected (2x within 1 min)
2026-03-10 14:23  Out-of-memory event detected
2026-03-10 13:29  Out-of-memory event detected (2x within 1 min)
```

## After `--no-cpu-throttling` + 1Gi RAM (March 25, 2026)

Cloud Run config: `cpu-throttling=false` (instance-based billing), 1Gi RAM.

Deployed revision `pyplots-backend-00085-4rn` at 2026-03-24 22:25 UTC, before the rebrand gave the service its current name.

### Uncached requests

| Endpoint | Samples | Min | Median | Max | Notes |
|----------|---------|-----|--------|-----|-------|
| `/specs` | 20 | 0.77s | 1.85s | 9.20s | No improvement |
| `/stats` | 20 | 0.77s | 1.84s | 9.93s | No improvement |
| `/libraries` | 8 | 0.31s | 7.59s | 8.57s | No improvement |
| `/specs/{id}` | 6 | 7.08s | 8.76s | 9.59s | No improvement |

### Cached requests

| Endpoint | Samples | Min | Median | Max |
|----------|---------|-----|--------|-----|
| `/specs` | 5 | 12ms | 14ms | 20ms |
| `/stats` | 2 | 2ms | 2ms | 2ms |
| `/libraries` | 10 | 18ms | 107ms | 228ms |

### OOM events (1Gi RAM)

**0 OOM events since upgrade** (March 24-25). Memory increase resolved the OOM crashes.

## Cloud SQL metrics (March 25, 2026)

Measured via Cloud Monitoring API while running `db-f1-micro`:

| Metric | Value | Notes |
|--------|-------|-------|
| CPU Utilization | 9-12% | Low — but shared 0.2 vCPU means real capacity is tiny |
| Memory Utilization | 100.0% | **Misleading** — includes OS page cache (normal Linux behavior) |
| Memory Total Usage | 184-219 MB | Actual PostgreSQL process memory |
| Memory Quota | 614 MB | Total available (~400 MB used as OS page cache) |
| Disk Utilization | 4.0% | 0.4 GB of 10 GB used |

**Note:** The `memory/utilization` metric at 100% is NOT indicative of memory pressure. Linux uses all free RAM as filesystem page cache, which is normal and beneficial. Actual PostgreSQL memory usage is ~200 MB / 614 MB.

### Root cause: shared 0.2 vCPU under concurrent load

Connection establishment is **not** the issue — `num_backends` metric shows 5-8 persistent connections to the `anyplot` database at all times. The connection pool (`pool_size=5`, `max_overflow=10`, `pool_pre_ping=True`) keeps connections alive.

The bottleneck is the **0.2 shared vCPU** handling concurrent queries. When the 600s cache expires, the SPA fires 4 parallel requests (`/specs`, `/stats`, `/libraries`, `/specs/{id}`), each triggering a DB query simultaneously. With 0.2 shared vCPU split across 4 queries, each effectively gets ~0.05 vCPU — explaining the 6-9s response times.

```
# DB connections (anyplot database) — persistent, never drops to 0
gcloud monitoring: num_backends
  22:07 → 5    22:01 → 8    21:44 → 7    21:38 → 7
```

### Connection errors during OOM events

```
2026-03-20 23:12  FATAL: connection to client lost (7x simultaneous)
```

Cloud Run backend OOM crash at the same timestamp caused all active DB connections to drop.

## Cloud SQL tier comparison (March 25, 2026)

This table is history: it compares the tier of that day, `db-f1-micro`, with the two next larger ones. The database has
since moved to `db-custom-1-3840`, the largest of the three, as the infrastructure table says. Moving it to either of
the other two would take away its dedicated vCPU.

| Spec | `db-f1-micro` (in use on March 25, 2026) | `db-g1-small` | `db-custom-1-3840` |
|------|-------------------------|---------------|---------------------|
| CPU | 0.2 shared vCPU (burstable) | 0.5 shared vCPU (burstable) | 1 dedicated vCPU |
| RAM | 614 MB | 1.7 GB | 3.75 GB |
| CPU behavior | Sustained workloads throttled to 0.2 vCPU | Sustained throttled to 0.5 vCPU | Full core, no throttling |
| Price/month | ~$9 | ~$27 | ~$51 |
| PG buffer cache | ~0 MB (RAM full from OS+PG overhead) | ~800 MB | ~2.5 GB |
| Google recommendation | Dev/test only | Lightweight workloads | Min. for production |

## Conclusion (March 25, 2026)

`--no-cpu-throttling` had **no measurable impact** on uncached request latency. The bottleneck was the Cloud SQL `db-f1-micro` instance (0.2 shared vCPU, 614 MB RAM). Memory was not the issue (actual usage ~200 MB). Likely causes: shared CPU throttling under concurrent load and/or connection establishment overhead through Cloud SQL Auth Proxy.

Cached responses were consistently fast (2-230ms). The problem only occurred when the 600s cache expired and the backend queried Cloud SQL.

The next step was the move to `db-g1-small`, which the following section measures.

## After Cloud SQL upgrade to `db-g1-small` (March 26, 2026)

Cloud SQL config: `db-g1-small` (0.5 shared vCPU, 1.7 GB RAM, ~$27/mo).

### Uncached requests

| Endpoint | Samples | Min | Median | Max | vs db-f1-micro |
|----------|---------|-----|--------|-----|----------------|
| `/specs` | 12 | 0.62s | 1.10s | 11.68s | Median -40% (was 1.85s) |
| `/stats` | 13 | 0.74s | 1.70s | 11.02s | Median -8% (was 1.84s) |
| `/libraries` | 4 | 7.89s | 9.44s | 10.77s | No improvement (was 7.59s) |
| `/specs/{id}` | 1 | 7.86s | — | 7.86s | Insufficient data |

### Cached requests

| Endpoint | Samples | Min | Median | Max |
|----------|---------|-----|--------|-----|
| `/specs` | 3 | 18ms | 19ms | 20ms |
| `/stats` | 2 | 3ms | 4ms | 4ms |
| `/libraries` | 6 | 3ms | 25ms | 129ms |
| `/specs/{id}` | 6 | 10ms | 37ms | 92ms |

### OOM events (1Gi RAM)

**0 OOM events** since the 1Gi RAM upgrade (March 24-26).

### Assessment

DB upgrade from `db-f1-micro` to `db-g1-small` provided moderate improvement for `/specs` and `/stats` median latency but no improvement for `/libraries` or concurrent heavy queries. The fundamental issue remains: when the cache expires, 3-4 parallel requests overwhelm the shared 0.5 vCPU.

## Cache stampede prevention + stale-while-revalidate (March 26, 2026)

Software optimization to eliminate periodic slow responses entirely.

### Changes

1. **TTL increased from 600s to 86400s (24h)** — Data only changes on deploy (new Cloud Run revision = fresh instance). 24h is a safety net; explicit invalidation (`clear_cache`) handles out-of-band changes.
2. **Per-key `asyncio.Lock`** — Prevents multiple concurrent requests from querying DB for the same cache key. On cold start, only 1 request queries per key; others wait for the result.
3. **Stale-while-revalidate** — After `cache_refresh_after` seconds (default 1h), the next request triggers a background cache refresh. The user gets the stale cached response immediately.
4. **Stats derivation** — `/stats` derives counts from cached `/specs` and `/libraries` responses when available, avoiding a separate DB query.

### Expected impact

| Scenario | Before | After |
|----------|--------|-------|
| Cache expiry (every 10 min!) | 7-11s for 3-4 concurrent users | Eliminated — 24h TTL + background refresh |
| Cold start (after deploy) | 3-4 parallel DB queries | 2 DB queries (lock), stats derived |
| Normal request | 2-230ms | 2-230ms (unchanged) |

## Cloud Run metric pitfalls

Verified on 2026-09-10 on the anyplot services. Read these before you argue from a Cloud Run metric.

- **`run.googleapis.com/request_latencies` excludes the wait for a starting instance.** A request that waited 6.97 s for a cold start entered the metric as about 95 ms. Only the request log field `httpRequest.latency` includes the wait, so the metric can't show that visitors did not notice a cold start.
- **`run.googleapis.com/container/instance_count` is one sample per minute.** `MEAN`, `MIN`, and `MAX` over 60 s return the same sample. A start whose preceding minute shows 1.00 was a scale-out, not a scale from zero.
- **The start reason `AUTOSCALING` also covers a scale from zero.** There is no separate reason to count. `MANUAL_OR_CUSTOMER_MIN_INSTANCE` is the platform replacing the warm instance, about once a day.
- **`startup_latencies` buckets are about 1.1 s wide around 11 s.** Compare per `revision_name`, not per date.
- **`memory/utilizations` samples once per instance-minute in 10 MiB buckets.** A quoted maximum is a lower bound. Cross-check with `container/memory/usage`, which is in bytes.
- **Cloud Logging keeps 30 days** in the `_Default` bucket. A log-based analysis older than that can't be reproduced.

## How to reproduce these measurements

### Query slow requests (>500ms) for specific endpoints

```bash
gcloud logging read \
  'resource.type="cloud_run_revision"
   AND resource.labels.service_name="anyplot-api"
   AND httpRequest.requestUrl=~"/(specs|stats|libraries)$"
   AND httpRequest.latency>="0.5s"' \
  --limit=30 \
  --freshness=1d \
  --format='table(timestamp,httpRequest.requestUrl,httpRequest.latency)'
```

### Query fast requests (<500ms) for cache hits

```bash
gcloud logging read \
  'resource.type="cloud_run_revision"
   AND resource.labels.service_name="anyplot-api"
   AND httpRequest.requestUrl=~"/(specs|stats|libraries)$"
   AND httpRequest.latency<"0.5s"' \
  --limit=20 \
  --freshness=1d \
  --format='table(timestamp,httpRequest.requestUrl,httpRequest.latency)'
```

### Query OOM events

```bash
gcloud logging read \
  'resource.type="cloud_run_revision"
   AND resource.labels.service_name="anyplot-api"
   AND textPayload=~"Out-of-memory"' \
  --limit=15 \
  --freshness=30d \
  --format='table(timestamp,textPayload)'
```

### Check Cloud Run service configuration

```bash
gcloud run services describe anyplot-api \
  --region europe-west4 \
  --format='yaml(spec.template.metadata.annotations,spec.template.spec.containers[0].resources)'
```

### Check Cloud SQL instance tier

```bash
gcloud sql instances describe anyplot-db \
  --format='yaml(settings.tier,settings.dataDiskSizeGb,databaseVersion,settings.activationPolicy)'
```

### Cloud SQL CPU utilization (last 6 hours)

```bash
curl -s "https://monitoring.googleapis.com/v3/projects/$(gcloud config get-value project)/timeSeries?filter=metric.type%3D%22cloudsql.googleapis.com%2Fdatabase%2Fcpu%2Futilization%22&interval.startTime=$(date -u -d '6 hours ago' +%Y-%m-%dT%H:%M:%SZ)&interval.endTime=$(date -u +%Y-%m-%dT%H:%M:%SZ)" \
  -H "Authorization: Bearer $(gcloud auth print-access-token)" | \
  python3 -c "
import json, sys
data = json.load(sys.stdin)
for ts in data.get('timeSeries', []):
    for p in ts.get('points', [])[:20]:
        t = p['interval']['endTime']
        v = p['value']['doubleValue']
        print(f'{t}: {v*100:.1f}%')
"
```

### Cloud SQL memory utilization

```bash
# Replace "cpu" with "memory" in the metric type:
# cloudsql.googleapis.com/database/memory/utilization
```
