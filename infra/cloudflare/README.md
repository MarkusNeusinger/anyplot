# Cloudflare: the edge in front of both Cloud Run services

This directory is the source for Cloudflare configuration that would otherwise
exist only in the dashboard. It was created with the origin gate
(`api/origin_gate.py`), because until then the Worker went unmentioned in the
repository and nobody without dashboard access could see what it does.

Two services stand behind the edge and both have an origin gate now. The API's
is in Python (`api/origin_gate.py`); the site's is in nginx
(`app/origin-gate.conf.template`). They share one secret, one set of five
verdicts, and one rollout procedure — the API's is done, the app's is
[further down](#the-sites-own-origin-anyplot-app).

The zone's security rules (WAF, Super Bot Fight Mode, and the transform,
custom, rate limiting, cache, configuration, and redirect rules) have no file
here; they are recorded in
[Security rules](#security-rules-pro-since-2026-11-09) at the end of this file.

## What is here

| File | Role |
|---|---|
| `anyplot-api-proxy.js` | the Worker behind the route `anyplot.ai/api/*` |

**The `.js` is the source, not a draft.** Change it here and deploy it; change
it in the dashboard and pull it back here.

> **Deployed state (2026-11-11).** The Worker was last redeployed from the
> current `.js` on 2026-11-11, after #12962 added the two verdict-header
> deletes; the forged-header check passed afterwards (check 6 of "Verify on day
> one" in [Machine readers](../../docs/reference/machine-readers.md)). The rest
> of this note is the state of 2026-09-27, when the Worker was redeployed after
> #11221: the Transform Rule covers `anyplot.ai`, `www.anyplot.ai`,
> and `api.anyplot.ai`. Both gates are armed: `anyplot-app` runs with
> `ORIGIN_GATE=on`, the direct `*.run.app` URLs of both services answer 403,
> and `/health`, `/_health` and `/api/event` report `ok` through the edge.
> The standing rule still holds: the `.js` here mirrors the deployed bytes, so
> the next edit to it needs its own redeploy.

## The Worker

**Purpose.** `anyplot.ai/api/*` forwards to `https://api.anyplot.ai` with the
`/api` prefix stripped, so the apex can serve API paths on its own origin. The
one path it does not forward is `/api/event`: that is the Plausible analytics
endpoint (the same one `app/nginx.conf` proxies for the app service), and it
goes to Plausible untouched.

**`/api/event` is the one path that reaches the SITE's origin**, and that makes
it the second place the same-zone finding below bites. `fetch(request)` on that
path goes to the app service's nginx, which has an origin gate of its own — and
being a Worker subrequest inside the zone, it carries no Transform Rule header.
So the Worker stamps that branch too. Without it, arming the app gate answers
every Plausible pageview on the site with a 403, quietly, because a page does
not tell its visitor that analytics failed.

**Why it stamps the origin secret itself.** This is the finding the directory
exists for:

> A Worker subrequest to a host in the **same zone** bypasses that zone's
> Transform Rules.

The Transform Rule stamps `X-Origin-Secret` on everything Cloudflare forwards
for `api.anyplot.ai` — but not on a `fetch()` issued from inside a Worker.
Without those lines in the Worker, arming the gate takes `anyplot.ai/api/*`
down. The sibling repository kurrentschrift measured this on `/api/health`
during its own rollout: first `off`, then `off-seen` once the Worker had its
secret binding, then `ok` after arming.

**Why it strips the header first.** `headers` is cloned from the incoming
request, so without `headers.delete('X-Origin-Secret')` a caller could supply
that header itself and have it forwarded whenever the binding is unset. Two
consequences, one of them subtle: the documented "unset binding stamps nothing"
would be false, and an unarmed `/health` probe would report a spurious
`off-seen` — corrupting the one measurement the rollout hangs on.

**Why it deletes the verdict headers.** The API counts a request as a verified
machine read on `X-Verified-Bot-Category` (`api/machine_reads.py`,
[`docs/reference/machine-readers.md`](../../docs/reference/machine-readers.md#verified-or-not)),
which the zone's Transform Rule sets from Cloudflare's own verdict and removes
when there is none. The Worker's subrequest skips that rule, and its headers are
cloned from the incoming request, so a value the client wrote itself would be
forwarded as a verdict. Both branches therefore delete the header, and the API
branch also deletes `X-Prerender-Bot-Category`, the copy the site's nginx puts on
its own hop to `/seo-proxy/*`. The apex path (`anyplot.ai/api/*`, `/api/mcp`
included) reads as unverified by construction, whether or not the rule runs
before the Worker. The deletes were added on 2026-11-09 and take effect with the
next redeploy ([Deploying](#deploying)); until then the deployed bytes lag this
file.

**Why the binding is guarded by `if (env.ORIGIN_SECRET)`.** A missing binding
stamps nothing rather than sending an empty header, which makes the Worker
harmless while the gate is not yet armed. It is **not a rollback**: as long as
the Cloud Run service is armed, every apex API request without the header gets
a 403, so removing the binding takes that route down rather than freeing it.
Rolling back always happens on the API side — remove `ORIGIN_SECRET` from the
service **and promote the resulting revision by name** (the two commands are in
[`docs/reference/api.md`](../../docs/reference/api.md#origin-gate); never
`--to-latest`, which can promote a concurrent build's revision instead). The
ordering holds in both directions: the Worker starts stamping before the gate is
armed, and stops only after it is disarmed.

## Settings (dashboard)

| | |
|---|---|
| Script name | `anyplot-api-proxy` |
| Route | `anyplot.ai/api/*` (zone `anyplot.ai`) |
| Binding | `secret_text` **`ORIGIN_SECRET`** — value = Secret Manager `ORIGIN_SECRET`, the same one the Cloud Run service gets |
| `compatibility_date` | `2026-04-29` |
| Module type | ES module (`export default { fetch }`) |

## Deploying

**Dashboard** (the usual way): Workers & Pages → `anyplot-api-proxy` → Edit
code → paste the contents of `anyplot-api-proxy.js` → Deploy. The secret
binding is created once under Settings → Variables as a *Secret*; it survives
later deploys.

**API** (when it has to be scriptable) — a multipart request of metadata plus
module. Neither secret is ever typed. Both are read at execution time and each
reaches its command through a channel other processes cannot read: the origin
secret on `python3`'s **stdin**, the Cloudflare token on a `--config` file
descriptor. Neither is exported, so neither appears in a shell history, a file,
an argument vector, or a `/proc/<pid>/environ`.

It runs in a fail-fast subshell for a reason: a script `PUT` **replaces** the
bindings, so a failed or empty secret read would deploy an empty binding, the
Worker would stop stamping, and the armed apex route would go down — the very
outage this gate exists to avoid. Every step is checked before the next one
runs.

```bash
(
  set -euo pipefail

  # Command substitution strips the trailing newline gcloud may print — the
  # same newline that would otherwise make the value unusable in a header.
  ORIGIN_SECRET=$(gcloud secrets versions access latest \
    --secret=ORIGIN_SECRET --project=anyplot)
  [ -n "$ORIGIN_SECRET" ] || { echo "empty ORIGIN_SECRET — refusing to deploy"; exit 1; }

  # The secret goes in on STDIN, not in the child's environment: a
  # `VAR=value python3 …` prefix puts it in `/proc/<pid>/environ`, which any
  # same-UID process can read for the life of the call (Copilot review). The
  # shell variable itself is never exported.
  printf '%s' "$ORIGIN_SECRET" | python3 -c '
import json, sys
json.dump({
    "main_module": "worker.js",
    "compatibility_date": "2026-04-29",
    "bindings": [
        {"type": "secret_text", "name": "ORIGIN_SECRET", "text": sys.stdin.read()},
    ],
}, sys.stdout)' | curl --fail-with-body -sS -X PUT \
    "https://api.cloudflare.com/client/v4/accounts/{account}/workers/scripts/anyplot-api-proxy" \
    --config <(printf 'header = "Authorization: Bearer %s"\n' "$CF_API_TOKEN") \
    -F 'metadata=<-;type=application/json' \
    -F 'worker.js=@infra/cloudflare/anyplot-api-proxy.js;filename=worker.js;type=application/javascript+module'
)
```

**The explicit `filename=worker.js` is required.** Cloudflare resolves the
`main_module` named in the metadata (`worker.js`) against each part's
*filename*, not its form-field name; curl otherwise defaults the filename to
the local file's basename (`anyplot-api-proxy.js`), which does not match, and
the API answers `400 — Uncaught Error: No such module: worker.js` (observed
live 2026-09-04).

`pipefail` so a failing `python3` cannot be masked by a succeeding `curl`;
`--fail-with-body` so an HTTP error is a non-zero exit and still prints
Cloudflare's JSON reason, which plain `-f` swallows.

**The API token goes in through a file descriptor, not `-H`.** `curl`'s argument
vector is world-readable in `/proc` for as long as the request runs, so
`-H "Authorization: Bearer $CF_API_TOKEN"` would publish the credential that
authorises replacing this Worker to every process on the machine — the same
exposure the `ORIGIN_SECRET` handling above avoids, and the more dangerous of
the two. `--config <(…)` passes it on `/dev/fd/N` instead, and `printf` is a
shell builtin, so the token never reaches any argv at all (Copilot review). It
needs `bash` or `zsh`; under a shell without process substitution, write the
config line to a `600` temporary file and pass that path.

Then measure before trusting it — and read the answer against where the rollout
currently stands, because the same command means two different things:

```bash
curl -s https://anyplot.ai/api/health
#   "off-seen"  gate not yet armed, and the Worker IS stamping — the correct
#               result right after this deploy, and the state to reach before
#               arming. Not a failed deployment.
#   "off"       gate not armed and NOTHING was stamped — the binding is
#               missing. Arming now would take this route down.
#   "ok"        gate armed and this Worker's value matches. Only reachable
#               after the API side is armed.
```

Because a script `PUT` replaces the bindings wholesale, omitting one removes it
— the same trap that made the Cloud Run side use `--update-secrets` rather than
`--set-secrets` (`api/cloudbuild.yaml`). So either send every binding or deploy
from the dashboard.

## Measuring: did the header take this path?

`/health` is exempt from the origin gate and reports its verdict for the request
it was asked with — **never the value**:

| `origin_gate` | meaning |
|---|---|
| `off` | gate not armed, **no** header arrived |
| `off-seen` | gate not armed, the header arrived — the state to be in before arming |
| `ok` | gate armed, header matches |
| `missing` | gate armed, no header — this path would now be dead |
| `mismatch` | gate armed, wrong value (half-applied rotation) |

Every route into the service, in the order the rollout asks them:

```bash
curl -s https://api.anyplot.ai/health          # the public path (Transform Rule)
curl -s https://anyplot.ai/api/health          # THIS Worker
curl -s https://<api-run-url>/health           # must stay "off"/"missing": the closed door
```

The site's nginx is the fourth path and cannot be asked directly — it reaches
`https://api.anyplot.ai` for `@seo_proxy`, `/llms-full.txt` and `/sitemap.xml`,
so it rides on the first line's verdict. Probe it end to end instead:

```bash
curl -s -A 'Mozilla/5.0 (compatible; Googlebot/2.1)' https://anyplot.ai/scatter-basic | head -5
curl -sI https://anyplot.ai/llms-full.txt
```

After any change to the Worker, the Transform Rule or the secret: measure
first, arm second.

---

## The site's own origin (`anyplot-app`)

The same door, on the other service. `anyplot-app` also stands with
`ingress=all`, so `https://anyplot-app-r3tvmejsmq-ez.a.run.app` serves the whole
site with no bot challenge, no WAF and no rate limit — and a crawler user agent
sent there is relayed by `@seo_proxy` to `https://api.anyplot.ai`, where the
edge stamps the API's secret legitimately. The API gate cannot see that: the
request it receives really did come through the front door. Every such relay is
a repository query on a cache miss plus an outbound Plausible event, on someone
else's terms.

`app/origin-gate.conf.template` is the enforcing half. It is a template because
nginx cannot read the environment; the base image already ships the official
entrypoint's `20-envsubst-on-templates.sh`, so the secret arrives as an ordinary
Cloud Run environment variable and nothing new runs at container start.

**Modes.** `ORIGIN_GATE` unset, or anything that is not some casing of `on`, =
off; `ORIGIN_GATE=on` (or `On`, or `ON` — a plain `map` key is matched without
regard to case, and that is the direction to be wrong in) = 403 without a
matching header. `ORIGIN_SECRET` is the value. Unset means off, which is the
rollback and the state the code ships in. `ORIGIN_GATE=on` with no secret fails
CLOSED — the map keys are tagged so an empty secret cannot become "match
anything".

**There is a length ceiling on the secret**, and it is worth knowing before a
rotation rather than during one. nginx cannot hash a `map` key longer than one
bucket; the key here is `presented:` plus the whole secret, and the template
therefore sets `map_hash_bucket_size 512`. A secret past roughly 500 characters
makes nginx refuse to start — with the gate *off* it starts fine, because the
key is short then, so the failure would appear only at the moment of arming.
Cloud Run keeps the previous revision serving in that case, so it is a safe
failure rather than an outage, and the container smoke in `ci-image.yml` runs a
production-length secret on every relevant change.

**Why a header and not a `Host` rule.** Both would work here, which was an open
question until 2026-09-04: `anyplot.ai` and `www.anyplot.ai` are Cloud Run
**domain mappings**, so Cloudflare forwards the original Host and `$host` really
does tell the edge from the raw URL — Google's frontend answers a foreign Host
on a `run.app` address with its own 404 before the container is reached, so the
value cannot be spoofed. A Host rule still cannot be the mechanism:
`bot-serving-check.yml` probes this origin with crawler user agents *because*
Cloudflare 403s GitHub-runner IPs, it cannot spoof the Host either, and any
exception keyed on something public — a header it invents, a user agent — is
public with this repository. The exception has to be the shared secret; and once
the workflow carries the secret, the Host rule buys nothing the header does not.

### Hostnames this container serves

The Transform Rule has to cover every one of them, or arming the gate locks out
the visitors it was meant to protect.

| Hostname | Reaches the container via | Transform Rule |
|---|---|---|
| `anyplot.ai` | Cloud Run domain mapping, proxied by Cloudflare | **required** |
| `www.anyplot.ai` | Cloud Run domain mapping, proxied by Cloudflare. A redirect rule answers `301` to the apex at the edge, so no request arrives here while that rule stands (measured 2026-12-21) | **required**, for the day the redirect goes |
| `anyplot.ai/api/event` | the apex Worker, `fetch(request)` to this origin | none: same-zone subrequest, the **Worker** stamps it |
| `python.anyplot.ai` | nothing today — `server_name` in `app/nginx.conf`, but no DNS record and no domain mapping (checked 2026-09-04) | add it in the same breath as the DNS record |
| `anyplot-app-r3tvmejsmq-ez.a.run.app` | direct | none — this is the door being closed |
| `anyplot-app-239660669828.europe-west4.run.app` | direct, the same service's second URL | none, same door |
| `candidate---anyplot-app-r3tvmejsmq-ez.a.run.app` | direct, the pre-traffic tag URL | none — `app/deploy_smoke.sh` sends the header itself |

The rule is a **Set**, not an Add: a caller that supplies its own
`X-Origin-Secret` must have it replaced, not appended.

### Callers that reach this origin without the edge

Each one is legitimate, each one would be 403'd into silence, and each now
carries the header itself.

| Caller | What it now sends |
|---|---|
| `app/cloudbuild.yaml` pre-traffic smoke | reads `ORIGIN_SECRET` from Secret Manager **inside the step** (not `availableSecrets`, which resolves at build start) and hands it to `app/deploy_smoke.sh`, which sends `X-Origin-Secret` on every probe. The build service account `239660669828-compute@developer.gserviceaccount.com` already holds `roles/secretmanager.secretAccessor` on the secret — it is the same account both triggers run as, and the API build already reads it. |
| `.github/workflows/bot-serving-check.yml` | sends the header from the `ORIGIN_SECRET` repository secret — the same one `sync-postgres.yml` already uses — and reads `/_health` first, so a missing or half-rotated secret fails with a message naming itself instead of reddening all ~42 checks. |
| the apex Worker, `/api/event` | stamps from its own `ORIGIN_SECRET` binding (see above). |
| Cloud Run startup probe | nothing, and needs nothing: it is a `tcpSocket` check on 8080, not an HTTP probe (verified 2026-09-04). |
| IndexNow (`indexnow-submit.yml`, and Bing's verification fetch) | nothing, and needs nothing: both go to `https://anyplot.ai/<key>.txt`, i.e. through the edge. |

The uptime checks of [`infra/monitoring/`](../monitoring/README.md) aren't in the
table: they ask `https://anyplot.ai` and `https://api.anyplot.ai`, so they come
through the edge. There is no Lighthouse CI on this project (checked 2026-09-04).
If one is added later, it joins this table.

### Measuring: `/_health`

`/_health` is the gate's one exempt path — exact match, no prefix — and reports
`X-Origin-Gate` with the same five verdicts as the API's `/health`, for the
request it was asked with, never the value.

```bash
curl -sI https://anyplot.ai/_health           | grep -i x-origin-gate   # edge, apex
curl -sI https://www.anyplot.ai/_health       | grep -i ^location       # edge, www: the 301 to the apex
curl -sI https://anyplot-app-r3tvmejsmq-ez.a.run.app/_health | grep -i x-origin-gate
#   the last one must stay "off" and become "missing": it is the closed door
```

The Worker's path cannot be asked through `/_health` — the Worker forwards only
`/api/event` to this origin — so it is measured on that endpoint instead. A
mapped crawler UA gets nginx's analytics shield (`202`) before Plausible is ever
called, so the probe costs no event:

```bash
curl -si -X POST -A 'Mozilla/5.0 (compatible; Googlebot/2.1)' \
  https://anyplot.ai/api/event -d '{}' | grep -i -e '^HTTP' -e x-origin-gate
#   202 + "off-seen"  the Worker is stamping — the state to reach before arming
#   202 + "off"       the Worker is NOT stamping; arming now kills site analytics
```

### Rollout

Ordered so that nothing is armed before it has been measured. Steps (a) and (b)
are safe on their own and can sit for days.

```bash
# (a) merge and deploy. Nothing is armed: the image defaults ORIGIN_GATE=off,
#     and the service declares no environment variables at all.
curl -sI https://anyplot.ai/_health | grep -i x-origin-gate     # expect: off

# (b) widen the Transform Rule to the app hostnames (dashboard: Rules →
#     Transform Rules → Modify Request Header), and redeploy the Worker so its
#     /api/event branch stamps too (see "Deploying" above). Then measure EVERY
#     path — each one must read off-seen before anything is armed. www needs
#     no line of its own: a redirect rule sends it to the apex at the edge.
curl -sI https://anyplot.ai/_health                          | grep -i x-origin-gate
curl -si -X POST -A 'Googlebot' https://anyplot.ai/api/event -d '{}' | grep -i x-origin-gate
curl -sI https://anyplot-app-r3tvmejsmq-ez.a.run.app/_health | grep -i x-origin-gate  # off

# (c) the two callers. The repository secret already exists (sync-postgres.yml
#     uses it) — confirm it, and confirm the build account can read the secret:
gh secret list --repo MarkusNeusinger/anyplot | grep ORIGIN_SECRET
gcloud secrets get-iam-policy ORIGIN_SECRET --project=anyplot
gh workflow run bot-serving-check.yml --repo MarkusNeusinger/anyplot   # expect: "origin gate: off-seen"

# (d) arm — the block below, not two flags. See "Arming, in full".

# (e) verify, in this order:
curl -sI https://anyplot.ai/_health | grep -i x-origin-gate                       # ok
curl -s -o /dev/null -w '%{http_code}\n' https://anyplot.ai/                      # 200
curl -s -o /dev/null -w '%{http_code}\n' https://anyplot-app-r3tvmejsmq-ez.a.run.app/  # 403
curl -s -A 'Mozilla/5.0 (compatible; Googlebot/2.1)' https://anyplot.ai/scatter-basic | grep canonical
curl -si -X POST -A 'Googlebot' https://anyplot.ai/api/event -d '{}' | head -1    # 202, not 403
gh workflow run bot-serving-check.yml --repo MarkusNeusinger/anyplot              # green

# (f) rollback — also its own block, below.
```

### Arming, in full

`gcloud run services update` alone is **not** the arm, and the reason is the
same one `docs/reference/api.md` § "Origin gate" writes out for the API: this
service pins traffic to a named revision (`app/cloudbuild.yaml` promotes with
`--to-revisions=<name>=100`), so an update creates a revision that serves
nothing, and `/_health` would still answer `off` while everything looked done
(Copilot review). Three more things each cost a comparable rollout somewhere,
so the block mirrors the API's, and runs fail-fast because half of these
commands feed the next one.

```bash
(
set -euo pipefail
SERVICE=anyplot-app
LOC="--project=anyplot --region=europe-west4"

# 0. Do not race the deploy pipeline: a build that already deployed its
#    candidate promotes it at the end, and that revision was cloned from the
#    pre-arm template — the promote would silently undo the arm, and its own
#    smoke accepts `off` by design.
gcloud builds list --project=anyplot --region=europe-west4 --ongoing --format="value(id)" | grep -q . && {
  echo "a Cloud Build is in flight; wait for it to finish (or fail) before arming."
  exit 1
}

# 1. Build the new revision from the image that is SERVING, not from whatever
#    is latest: `services update` clones the latest template, and this pipeline
#    deliberately leaves each build's smoked-but-unpromoted candidate there.
read -r SERVING LATEST <<<"$(gcloud run services describe "$SERVICE" $LOC --format=json \
  | python3 -c "import json,sys; d=json.load(sys.stdin); \
      t=[x for x in d['status']['traffic'] if x.get('percent')==100]; \
      print(t[0]['revisionName'], d['status']['latestReadyRevisionName'])")"
IMAGE=$(gcloud run revisions describe "$SERVING" $LOC --format="value(spec.containers[0].image)")
test -n "$SERVING" && test -n "$IMAGE" || { echo "could not resolve the serving revision or its image"; exit 1; }
test "$SERVING" = "$LATEST" || echo "note: latest ($LATEST) is not serving ($SERVING) — image pinned to the serving one"

# 2. Pin the secret to a NUMBER, never `:latest`. Cloud Run resolves a
#    secret-backed variable when each instance starts, so with `:latest` a new
#    secret version reaches new instances while older ones keep the old value —
#    and since the edge stamps exactly one value, that shows up as intermittent
#    403s inside a single revision.
VERSION=$(gcloud secrets versions list ORIGIN_SECRET --project=anyplot \
  --filter="state=ENABLED" --sort-by=~createTime --limit=1 --format="value(name)")
test -n "$VERSION" || { echo "no ENABLED version of ORIGIN_SECRET"; exit 1; }

# 3. Update, then promote BY NAME. `--to-latest` would hand traffic to whatever
#    the pipeline last built.
SUFFIX="arm-$(date -u +%Y%m%d%H%M)"
gcloud run services update "$SERVICE" $LOC --image="$IMAGE" \
  --update-secrets="ORIGIN_SECRET=ORIGIN_SECRET:$VERSION" \
  --update-env-vars="ORIGIN_GATE=on" --revision-suffix="$SUFFIX"
gcloud run services update-traffic "$SERVICE" $LOC --to-revisions="$SERVICE-$SUFFIX=100"

# 4. Confirm, and confirm which revision answered. A build that promoted over
#    the arm shows up here as `off` on a path that carries the header.
curl -sI https://anyplot.ai/_health | grep -i x-origin-gate
gcloud run services describe "$SERVICE" $LOC --format="value(status.traffic)"
)
```

If the rendered config were invalid, nginx would not start, the revision would
never become ready, and the `update-traffic` would fail with traffic still on
the old revision — a safe failure, and the reason step 4 is not optional.

### Rolling back

Its own block, not the one above with a flag swapped: it has to run in the worst
state the service can be in, which includes the secret having been disabled
during the incident, so it looks nothing up.

```bash
(
set -euo pipefail
SERVICE=anyplot-app
LOC="--project=anyplot --region=europe-west4"

SERVING=$(gcloud run services describe "$SERVICE" $LOC --format=json \
  | python3 -c "import json,sys; d=json.load(sys.stdin); \
      print(next(x['revisionName'] for x in d['status']['traffic'] if x.get('percent')==100))")
IMAGE=$(gcloud run revisions describe "$SERVING" $LOC --format="value(spec.containers[0].image)")
test -n "$IMAGE" || { echo "could not resolve the serving image"; exit 1; }

SUFFIX="disarm-$(date -u +%Y%m%d%H%M)"
gcloud run services update "$SERVICE" $LOC --image="$IMAGE" \
  --remove-env-vars=ORIGIN_GATE --revision-suffix="$SUFFIX"
gcloud run services update-traffic "$SERVICE" $LOC --to-revisions="$SERVICE-$SUFFIX=100"

curl -sI https://anyplot.ai/_health | grep -i x-origin-gate   # expect "off" or "off-seen"
)
```

Removing `ORIGIN_GATE` is enough; the secret may stay attached, which is what
makes re-arming one flag rather than two. Removing the Worker's binding is **not**
a rollback — while the service is armed, that takes `anyplot.ai/api/event` down
rather than freeing it.

`--update-secrets` and `--update-env-vars`, never the `--set-` forms: those
replace the whole set, so the next deploy would strip whatever was attached out
of band — the same trap `api/cloudbuild.yaml` documents for the API side. The
app's own `cloudbuild.yaml` names neither variable, so a deploy carries both
forward untouched.

**Rotation** is roll back, rotate, arm again, and there are now **five** copies
of one value: Secret Manager, the API service, the app service, the Worker
binding and the GitHub repository secret. The gate is off in between, which is
the documented safe state.

---

## Security rules (Pro, since 2026-11-09)

> **Status (2026-12-21):** the Cloudflare Managed Ruleset, the transform rule,
> the rate limit, and two Managed Challenges against the crawler farm are live:
> one for four hosting-network ASNs (2026-11-09) and one for outdated desktop
> Chrome (2026-11-13). No rule blocks a crawler as such; only the API's rate
> limit blocks, for 10 seconds, whoever exceeds it. The OWASP Core Ruleset,
> Precursor, Speed Brain, and JavaScript detections are off. Super Bot Fight
> Mode allows everything and has to stay that way, because the rules that
> exempted the API and the site smoke from it are deleted. The zone goes
> [back to the Free plan on 2027-11-08](#the-booked-move-back-to-free-on-2027-11-08).

On 2026-11-09 the `anyplot.ai` zone moved to the Cloudflare Pro plan, and the
first rules of this section were applied through the Cloudflare API with the
scoped zone token, `CLOUDFLARE_API_TOKEN` in `.env.example`. Hand that token to
`curl` through a `--config` file descriptor, as in [Deploying](#deploying). The
changes of 2026-12-21 were made in the dashboard. The rules live in
Cloudflare, not in this repository, so this section is their written record.
The dashboard is the source of truth for their current state: when the two
disagree, the dashboard is right and this section needs an update.

### The principle

No rule may hard-block traffic that could be a human. Two responses are
allowed instead: a Managed Challenge, an interstitial that a real browser
passes, and hiding the traffic on the analytics side. The second may only name
automation by its own token, as nginx's analytics shield does, and never
matches a browser's user agent: a person it caught would vanish from the
numbers without anyone seeing it
([The analytics shield](../../docs/reference/plausible.md#the-analytics-shield)).
A Managed Challenge may match one, as the rule for
[outdated desktop Chrome](#a-managed-challenge-for-outdated-desktop-chrome)
does: the person it catches sees the challenge and passes it.

### Managed rules (WAF)

Both rules sit in the zone entry-point ruleset for the phase
`http_request_firewall_managed`, and both are set to answer a match with a
Managed Challenge, never a block. The OWASP Core Ruleset is disabled since
2026-12-21; it had no event in the 30 days before.

| | Cloudflare Managed Ruleset | OWASP Core Ruleset |
|---|---|---|
| State | active | disabled since 2026-12-21; the rows below are its settings from before |
| Rule ID | `e07982f22bab4b0e9db17368b3337d8e` | `71ed4b6173954299bf5b8361e510db52` |
| Executes ruleset | `efb7b8c949ac4650a09736fc376e9aee` | `4814384a9e5d4991b9815dcfc25d2f1f` |
| Runs on | every host, minus the free-text routes and nginx's hop (expression below) | the site hosts only: `(http.host in {"anyplot.ai" "www.anyplot.ai" "python.anyplot.ai"})` |
| Overrides | action `managed_challenge` for all of its rules, status Default | categories `paranoia-level-2`, `paranoia-level-3`, and `paranoia-level-4` disabled, which leaves paranoia level 1; anomaly score rule `6179ae15870a4bb7b2d480d4843b323c` at `score_threshold` 40 (Medium in the dashboard) with action `managed_challenge` |
| Since | 2026-11-09 | 2026-11-09 |

The Cloudflare Managed Ruleset runs on this expression, since 2026-12-21:

```text
not ((http.host eq "api.anyplot.ai" and (starts_with(http.request.uri.path, "/agent") or starts_with(http.request.uri.path, "/mcp") or starts_with(http.request.uri.path, "/feedback") or starts_with(http.request.uri.path, "/seo-proxy") or http.request.uri.path in {"/sitemap.xml" "/llms-full.txt"})) or (http.host eq "anyplot.ai" and starts_with(http.request.uri.path, "/api/agent")))
```

The excluded paths are of two kinds, and each is exempt for every client:

- **Free text.** The public agent chat (`/agent` on the API host, and
  `/api/agent`, its path on the apex through the Worker), the MCP server
  (`/mcp`), and the site feedback (`/feedback`). Their requests carry pasted
  data, such as a CSV, code, or a chat message, and to a WAF that looks like
  injection. A challenge there would break these routes for the people and MCP
  clients using them.
- **nginx's hop.** `/seo-proxy`, `/sitemap.xml`, and `/llms-full.txt` on the
  API host. The site's nginx fetches the prerendered pages, the sitemap, and
  the catalogue index from there through the edge, with the crawler's user
  agent but from a Google address. The rules "Anomaly:Header:User-Agent - Fake
  Yandex Bot" and "Anomaly:Header:User-Agent - Fake Baidu Bot" took that hop
  for a forged crawler and challenged it. That was measured for Yandex on all
  three paths and for Baidu on a prerendered page, as the table shows.

What was measured on 2026-12-21, with the crawlers' user agents:

| User agent | Path | Before | After |
|---|---|---|---|
| Yandex | `/seo-proxy/plots`, `/sitemap.xml`, `/llms-full.txt` on the API host | `403`, `cf-mitigated: challenge` | `200` |
| Baidu | `/seo-proxy/plots` on the API host | `403` | `200` |
| Google, Bing, DuckDuckGo, Apple, GPTBot, ClaudeBot, Facebook, Petal, Sogou, Seznam | the hop | `200` | no value recorded |
| Yandex | `anyplot.ai/plots`, `api.anyplot.ai/specs` | `403` | still `403`, as intended: a forged crawler |

After the change, `200` also came back for YandexImages, and for Baidu on the
other two paths. So the genuine Yandex and Baidu crawlers very probably got a
challenge page instead of the prerendered pages from the move to Pro on
2026-11-09 until 2026-12-21. That period is inferred, not measured.

### Transform rule: verified bot category

| | |
|---|---|
| Rule ID | `19e144356aac49f3820233f564cf880f` |
| Ruleset | phase `http_request_late_transform`, beside the existing rule that sets `X-Origin-Secret` |
| Expression | `true` |
| Action | set the request header `X-Verified-Bot-Category` from the field `cf.verified_bot_category` |
| Since | 2026-11-09 |

Cloudflare fills `cf.verified_bot_category` only for a verified bot, so for
everyone else the field is empty, and a Set with an empty value removes the
header. Both machine-read writers read it: the API (`api/machine_reads.py`)
and the site's nginx (`app/nginx.conf`), which write one line per crawler, AI
assistant or MCP request and file it as verified or unverified on this header
([Machine readers](../../docs/reference/machine-readers.md#verified-or-not)).

The rule also fires on nginx's own hop to `api.anyplot.ai`, where the caller is
the app container, not a verified bot, so the header is gone by the time the
API sees a prerendered page. nginx therefore copies the crawler's verdict into
`X-Prerender-Bot-Category` on that hop, and the API accepts the copy on the hop
paths only (`/seo-proxy/*`, `/sitemap.xml`, `/llms-full.txt`).

The two cases this section asked to measure before anything relied on the
header:

- **A request that sends its own `X-Verified-Bot-Category`** must arrive
  without it. The day-one check in
  [Machine readers](../../docs/reference/machine-readers.md#verify-on-day-one)
  measures it through the edge: a forged value on `anyplot.ai/legal` has to
  land as an unverified line.
- **A request through the apex Worker** (`anyplot.ai/api/*`) needs no
  measurement: the Worker deletes `X-Verified-Bot-Category` and
  `X-Prerender-Bot-Category` before it forwards (see
  [The Worker](#the-worker)), so the apex path reads as unverified by
  construction, never as a forged verdict.

### Custom rules

| Rule | ID | Action | Matches | State |
|---|---|---|---|---|
| Hosting-network challenge | `34be33ecb34f4c21935ca75e3f9c0d3a` | Managed Challenge | four hosting-network ASNs on the site hosts, verified bots excluded (see [A Managed Challenge for hosting-network ASNs](#a-managed-challenge-for-hosting-network-asns)) | active since 2026-11-09 |
| Outdated desktop Chrome challenge | `7b86c77995c44d63b6bc681443b62322` | Managed Challenge | a desktop user agent with Chrome 151 or older on the site hosts, verified bots excluded (see [A Managed Challenge for outdated desktop Chrome](#a-managed-challenge-for-outdated-desktop-chrome)) | active since 2026-11-13 |
| Block public agent chat | `56aee2fcb6b547bb914a59bbc4da5e12` | Block | the public agent chat | disabled |

Two more rules were deleted on 2026-12-21. "Smoke bypass" let the site smoke
past Super Bot Fight Mode when a request carried a secret header, and "Skip Bot
Fight Mode for api" exempted every request to `api.anyplot.ai` from it. Both
skipped nothing but Super Bot Fight Mode, which challenges nobody while it
stands on Allow. What depends on that now is under
[Super Bot Fight Mode](#super-bot-fight-mode).

The AI Crawl Control block rule is gone. On 2026-11-09 it was first narrowed
to the two ByteDance crawlers, Bytespider and TikTokSpider, and then deleted
when the owner decided that every crawler is welcome. Blocking returns only on
evidence from the request logs. `app/public/robots.txt` dropped its Bytespider
group in #12868; the crawler policy is in
[`docs/reference/seo.md`](../../docs/reference/seo.md#cloudflare-is-the-enforcement-layer).

### Rate limiting, cache, configuration, and redirect rules

These rules are all active, as read on 2026-12-21.

**Rate limiting rule.** 100 requests per 10 seconds per IP address, then Block
for 10 seconds with the default response. It is one of the two rate limiting
rules that Pro allows. It is also the one active rule that blocks, whoever
sends the requests; the block ends by itself after 10 seconds. The API's
`/health` is exempt:

```text
(http.host eq "api.anyplot.ai" and http.request.uri.path ne "/health")
```

**Cache rule** "Cache api.anyplot.ai public reads". Responses are eligible for
the cache. The time at the edge comes from the origin's `Cache-Control` header,
and a response without one bypasses the cache. The browser's time respects the
origin too:

```text
(http.host eq "api.anyplot.ai")
```

**Configuration rule** "F16: full request body buffering for agent dataset
uploads", since 2026-11-18. It sets Request Body Buffering to Full for the
agent chat's dataset uploads, on both hosts:

```text
(http.host in {"api.anyplot.ai" "anyplot.ai"}) and (http.request.uri.path in {"/agent/session/dataset" "/agent/session/dataset/convert"} or ((starts_with(http.request.uri.path, "/debug/agent/sessions/") or starts_with(http.request.uri.path, "/api/debug/agent/sessions/")) and (ends_with(http.request.uri.path, "/dataset") or ends_with(http.request.uri.path, "/dataset/convert"))))
```

**Redirect rule.** `www.anyplot.ai` redirects to the apex. Its expression isn't
recorded here; from outside, `/plots` and `/_health` on `www` answer `301` to
the same path on `anyplot.ai` (measured on 2026-12-21).

The zone has no page rules, snippets, origin rules, compression rules, custom
error rules, health checks, or error pages of its own. Polish, HTTP/3, and real
user measurements (RUM) are off.

### Super Bot Fight Mode

On Pro, Super Bot Fight Mode has one group for unverified bots, "definitely
automated". The "likely automated" group needs the Business plan or higher.

| Setting | Value on 2026-12-21 |
|---|---|
| Definitely automated | Allow |
| Verified bots | Allow |
| Static resource protection | Off |
| JavaScript detections | Off since 2026-12-19 |
| Optimize for WordPress | Off |

**Keep "definitely automated" on Allow until the move back to Free.** A
challenge would hit `api.anyplot.ai`, MCP clients, nginx's hop to the API, and
the headless site smoke, because the rules that exempted them are deleted
([Custom rules](#custom-rules)). It would gain little: verified bots are exempt
either way, so it would stop only unverified automation, and that includes
self-hosted AI agents and agentic browsers that can't solve a challenge, while
every crawler is welcome here.

### Precursor and Speed Brain

- **Precursor** is off since 2026-12-21; before, it stood on Monitor. In that
  mode, every visitor got two cookies: `cf_clearance` on `.anyplot.ai` and
  `__cf_ob` on `anyplot.ai` (measured on 2026-12-19 with a fresh headless
  browser). The same measurement on 2026-12-21 with Precursor off found no
  cookie, no JavaScript detections, and no real user measurements. The
  [privacy policy](https://anyplot.ai/legal#privacy) promises visitors no
  cookies unless Cloudflare's bot check stops them first, so change that text
  before you switch Precursor on again.
- **Speed Brain** is off since 2026-12-21. Its prefetches can never be served
  on this site, because the HTML is `no-store`.

A visitor who solves a Managed Challenge still gets `cf_clearance`, which is
Cloudflare's proof that the check was passed. The privacy policy names this
cookie as an example and gives no count, because what else a challenge page
sets was not measured.

### AI policies

Nothing is blocked through the AI policies: `ai_bots_protection`,
`ai_training`, `ai_search`, `ai_user`, and every `ai_agents` entry are
disabled. In the dashboard, Search, Training, and Agent all stand on Allow
(read on 2026-12-21). Bot Preference Sync, the managed robots.txt, is off, so
Cloudflare serves the repository's `robots.txt` unchanged. With the crawler
block rule deleted, nothing at the edge blocks a crawler as such.

### A Managed Challenge for hosting-network ASNs

Since 2026-11-09, custom rule `34be33ecb34f4c21935ca75e3f9c0d3a` in the custom
ruleset `0f3e161fc09f4d62b6af6eea7fe838a9` answers this expression with a
Managed Challenge (rule version 2, which added the last two ASNs at 20:44 UTC):

```text
(ip.src.asnum in {132203 394380 136907 45090}) and not cf.client.bot and (http.host in {"anyplot.ai" "www.anyplot.ai" "python.anyplot.ai"})
```

| ASN | Network |
|---|---|
| 132203 | Tencent Cloud |
| 45090 | Tencent |
| 394380 | Leaseweb |
| 136907 | Huawei Cloud |

- **Why.** Since 2026-11-03 a crawler farm has loaded spec pages around the
  clock from a new exit IP on almost every request. It runs the page's
  JavaScript, so its events reach Plausible as a browser's
  ([The Windows 10 Chrome farm](../../docs/reference/plausible.md#the-windows-10-chrome-farm-2026-11-09)).
  The rule started with Tencent Cloud and Leaseweb. Huawei Cloud and
  Tencent's second ASN joined the same day after the farm's Singapore wave,
  which came 38 % from Huawei Cloud and 18 % from Tencent in a sample of 60
  addresses.
- **What it leaves alone.** The farm's residential share: residential
  addresses are shared with people, so a rule on those networks would
  challenge visitors whatever their browser. Since 2026-11-13 the rule in the
  next section reaches that share by its user agent instead.
  `not cf.client.bot` keeps verified bots out too.
- **Why here and not in nginx.** A person on one of these networks, on a VPN
  or a cloud desktop, sees the challenge and can pass it. A user-agent entry in
  nginx drops a person's events without anyone seeing it. The one #12860 added
  for this farm, Windows 10 Chrome 100 to 139, was removed the same day in
  favour of this rule, and the farm had already moved to Chrome 148 to 150.

### A Managed Challenge for outdated desktop Chrome

Since 2026-11-13, custom rule `7b86c77995c44d63b6bc681443b62322` in the same
custom ruleset, placed after the hosting-network challenge, answers this
expression with a Managed Challenge (rule version 2, which moved the cut-off
from Chrome 153 to Chrome 151 at 23:12 UTC, seven minutes after version 1):

```text
(http.host in {"anyplot.ai" "www.anyplot.ai" "python.anyplot.ai"}) and not cf.client.bot and (http.user_agent contains "Windows NT" or http.user_agent contains "Macintosh" or http.user_agent contains "X11; Linux") and (http.user_agent contains "Chrome/10" or http.user_agent contains "Chrome/11" or http.user_agent contains "Chrome/12" or http.user_agent contains "Chrome/13" or http.user_agent contains "Chrome/14" or http.user_agent contains "Chrome/150." or http.user_agent contains "Chrome/151.") and not (http.user_agent contains "HeadlessChrome" or http.user_agent contains "compatible;" or http.user_agent contains "Mobile" or http.user_agent contains "Edg/" or http.user_agent contains "OPR/" or http.user_agent contains "Vivaldi" or http.user_agent contains "YaBrowser")
```

In words: a site host, no verified bot, a desktop system in the user agent, a
Chrome version from 100 to 151, and none of the tokens that mark something
other than plain Chrome.

- **Why.** The hosting-network rule leaves the farm's residential share
  alone. On 2026-11-09 that share was about 25 to 30 dashboard visitors a day.
  From 2026-11-10 to 2026-11-13, Plausible counted 188, 225, 433, and 488
  visitors a day on Chrome 100 to 155, at a 93 % bounce rate and visits of 0
  to 3 seconds, against 82 to 128 other visitors a day. At the edge, pages
  were requested about 2,300 times a day with these user agents. About 1,000
  of those requests were already challenged. Google Cloud (AS396982), which
  isn't in the hosting-network rule, sent 398 of them, and most of the rest
  came from residential providers and small hosting networks.
- **Why by user agent.** No network rule reaches residential addresses
  without challenging the people behind them. The farm's Chrome versions are
  the one thing it doesn't share with most visitors, and a person who does
  share them sees the challenge and passes it
  ([The principle](#the-principle)). The hosting-network rule shows what the
  farm does with a challenge: of 880 issued in the 24 hours to 2026-11-13
  23:05 UTC, 15 were solved.
- **The cut-off.** Chrome has shipped a new major version every two weeks
  since Chrome 153 (2026-08-26), and every four weeks before. Of 208 desktop
  Chrome visitors who came from a search engine in the seven days to
  2026-11-13, 50 % were on Chrome 157, 35 % on 156, 6 % on 155, and 3 % on
  154. Nine were on 151 or older, and five of those had the farm's own
  pattern, one page and no time on it. Of the 1,314 farm-pattern visitors on
  Chrome 154 or older from 2026-11-10 to 2026-11-13, 1,289 were on 151 or
  older and 21 on 154. The owner chose "the most used version minus five" on
  2026-11-13, so Chrome 152 and newer pass. A cut-off at 152 or 153 catches
  the same 98 % of the farm and challenges more people.
- **What it leaves alone.**
  - Phones and tablets (`Mobile`), where an in-app browser often carries an
    older Chrome.
  - Browsers built on Chromium that name themselves: Edge, Opera, Vivaldi, and
    Yandex Browser.
  - A client that says it is headless (`HeadlessChrome`). That is what
    `scripts/site-smoke.mjs` sends, and nginx's analytics shield already drops
    such a client's events by that token.
  - Crawlers with a Chrome token in their user agent (`compatible;`, and no
    desktop system token), and verified bots.
  - `api.anyplot.ai`.
- **The list is fixed.** Neither the Pro nor the Free plan has regular
  expressions in rule expressions, so the versions are `contains` terms:
  `Chrome/10` to `Chrome/14` cover 100 to 149, and 150 and 151 are named. As
  Chrome moves on, fewer people are left on these versions, so the rule gets
  laxer by itself and never stricter. It needs a change only when the farm moves to newer
  versions. Following Chrome's current version automatically would take a
  scheduled job with a token that can edit firewall rules, and no such job
  exists.
- **Checked on 2026-11-13.** Requests for `/scatter-basic` with a browser's
  user agent: Chrome 116, 148, 150, and 151 on Windows and macOS get `403`
  with `cf-mitigated: challenge`. Chrome 152, 153, 154, and 157, Android
  Chrome 150, Edge 150, and headless Chrome 149 get `200`. With the cut-off
  still at 153, Opera on Chromium 148, Googlebot's desktop user agent,
  Firefox, Safari, and Chrome 148 on the API host got `200` too. The site
  smoke passed with the rule in place.

### Verify the rules

- **Events.** Security → Analytics → Events lists every request a rule acted
  on. Filter by service (managed rules, custom rules, rate limiting) or by a
  rule ID from the tables above to see what it challenged and why. After any
  change, look here first: a rise in challenges on the site hosts means a rule
  is catching visitors.
- **A baseline.** The dashboard counted these events in the 30 days before
  2026-12-21: custom rules 482.71k, managed rules 12.53k, rate limiting 3.03k,
  browser integrity check 20, and OWASP 0. The rule list showed a solved rate
  of 0 % of 780 for the hosting-network challenge and 1.68 % of 1.9k for the
  outdated-Chrome challenge, without naming the period.
- **Bot analysis.** The bot analysis in the same Security analytics shows how
  Cloudflare classes the traffic.
- **nginx's hop.** Ask the three exempt paths as Yandex, then a page of the
  site. The last request is a forged crawler, so the managed rules have to
  challenge it:

  ```bash
  YANDEXBOT='Mozilla/5.0 (compatible; YandexBot/3.0; +http://yandex.com/bots)'
  for path in seo-proxy/plots sitemap.xml llms-full.txt; do
    curl -s -o /dev/null -w '%{http_code}\n' -A "$YANDEXBOT" "https://api.anyplot.ai/$path"   # 200
  done
  curl -s -o /dev/null -w '%{http_code}\n' -A "$YANDEXBOT" https://anyplot.ai/plots            # 403
  ```

  `.github/workflows/bot-serving-check.yml` takes the same hop every day with
  a Yandex and a Baidu user agent and opens an issue when it fails.
- **The smoke.** `scripts/site-smoke.mjs`, the post-merge check that the site
  renders, loads the live site in headless Chromium, which Cloudflare classes
  as definitely automated, and asks the API's `/health` with a plain request.
  Every check passes while that group stands on Allow. A `SKIP` line marked
  `challenged by Cloudflare` means that the edge answered this check, a page or
  `/health`, with a challenge and what stands behind it was never reached; the
  exit code is 2 when nothing else failed. Find the challenge under Events: its
  service and rule ID name the setting to correct. CI's "Browser boot" step
  runs the script against the container on localhost, with no Cloudflare in
  between.

### The booked move back to Free on 2027-11-08

The owner booked the downgrade on 2026-12-21
([decision](../../docs/decisions/2026-12-21-back-to-cloudflare-free.md)). The
Subscriptions page says "Plan changes on Nov 8, 2027". Pro stays usable until
then, and Cloudflare gives no refund for the prepaid year. Up to that day,
**Cancel Downgrade** undoes the booking.

What the Free plan does was tested on 2026-12-21 on a zone that is already on
it, `kurrentschrift.ink`, the sibling project's:

| Feature | On Free |
|---|---|
| Cloudflare Managed Ruleset and OWASP Core Ruleset | Lost. Only the Free Managed Ruleset remains, and it can't be edited. It lets nginx's hop through: with it on, a Yandex and a Baidu user agent from a data center got `200` on the sibling's `/seo-proxy/` pages |
| Overview of security events | Lost. Only sampled logs remain |
| Super Bot Fight Mode | Lost. Free has Bot Fight Mode instead, which must stay off (see the next paragraph) |
| Polish | Lost, and off today |
| Custom rules | The hosting-network challenge and the outdated-Chrome challenge save unchanged, `cf.client.bot`, the ASN list, and the Managed Challenge included. Regular expressions are refused |
| Rate limiting rules | One, where Pro allows two. A rule with a host condition is active there, although Cloudflare's documentation lists only the path and the verified bot as fields for Free. Whether a second one saves could not be tried |
| Configuration rule | Request Body Buffering on Full saves |
| `cf.verified_bot_category` | Filled with Cloudflare's own strings. Seen there: Search Engine Crawler (Google's search crawler included), AI Crawler, AI Search, AI Assistant, Page Preview, and Search Engine Optimization |

**Bot Fight Mode must stay off on Free.** No custom rule can skip it, so it
would challenge the API, MCP clients, and nginx's hop to the API. While it is
on, it also forces JavaScript detections on.

On the day of the change, check the following:

1. In the dashboard, confirm that Bot Fight Mode and JavaScript detections are
   off.
2. Confirm that the custom rules, the rate limit, and the transform, cache,
   configuration, and redirect rules still stand as this section records them.
3. Run the commands for nginx's hop under
   [Verify the rules](#verify-the-rules). The three exempt paths must answer
   200, as the prerendered pages do on the sibling zone. The Free Managed
   Ruleset can't be given an exemption, so a challenge here needs another way
   out. The last command, the forged crawler, may answer 200 from then on.
4. Dispatch `bot-serving-check.yml` and wait for a green run.
5. Run the site smoke. No check may come back as `SKIP` or `FAIL`.
6. Load a page in a fresh browser profile and confirm that a visit without a
   challenge sets no cookie, because the
   [privacy policy](https://anyplot.ai/legal#privacy) says so.
7. A day later, confirm that new machine-read lines still carry Cloudflare's
   verdict, with the query in step 4 of
   [Verify on day one](../../docs/reference/machine-readers.md#verify-on-day-one).
8. Rewrite this section for the Free plan, its heading included.
