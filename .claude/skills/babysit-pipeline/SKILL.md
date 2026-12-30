---
name: babysit-pipeline
description: Run and monitor the bulk-generate / impl-* pipeline for one or more specs to full 15-library coverage — dispatch sequentially, poll with the bundled checked-in scripts (never hand-rolled loops), read completion from impl:{lib}:done labels + GCS spot-checks, apply the correct stall thresholds, and report progress proactively. Also covers gap backfill across the whole catalogue (computing the missing set from repo metadata, the per-spec driver, the one-retry rule) and the check of a new spec after its first full run (all renders side by side, facts recomputed, one targeted regeneration per confirmed defect). Use when asked to babysit, run bulk-generate, regenerate specs, monitor the pipeline, close coverage gaps, check a new spec's implementations, or bring specs to full coverage.
---

# Babysit the generation pipeline

The spec → impl pipeline (bulk-generate → impl-generate → impl-review
→ impl-repair → impl-merge) is fully automated; babysitting means
dispatching, watching, and intervening ONLY at the documented points.
Never manually merge pipeline PRs, never hand-create metadata
(CLAUDE.md mandatory workflow). All commands from the repo root.

## 0 · Before dispatching

- **Confirm the queue with the user first**: which specs, in what
  order, which model, and the stop-point — users have had to
  interject mid-run ("no new spec after X").
- `git fetch origin main` before computing any coverage/inventory —
  stale main has produced wrong counts.
- One spec at a time: bulk-generate serializes dispatch via a
  concurrency group, but overlapping impl pipelines across specs make
  completion unreadable. Process strictly sequentially. (Backfill with
  `run_spec.sh` is the one exception — it reads completion per library
  from repo metadata rather than from "is anything running?", so it
  tolerates two specs in flight. See §5.)

## 1 · Dispatch

```bash
gh workflow run bulk-generate.yml -f specification_id=<spec> -f library=all
# targeted single library instead (leaves good impls alone):
gh workflow run impl-generate.yml -f specification_id=<spec> -f library=<lib> -f model=<model>
```

`model` threads through generate→repair. Leave it out (or pass `auto`)
and impl-generate routes per pair: Opus when the pair has no
implementation on `origin/main` yet, Sonnet for a regeneration. An
explicit `haiku`/`sonnet`/`opus` pins the generation model for every
pair — for a gap backfill that means giving up Opus on first runs.
Reviews always run on Opus whatever `model` says (only a manual
`impl-review.yml` dispatch with `review_model` changes that).
impl-generate auto-closes any existing open PR for the same spec/lib.

`-f source_ref=<branch|tag|sha>` (adopt mode, either workflow) takes each
implementation file from that ref instead of generating it, always as
`regen:forced`. Add `-f source_model=<model>` (e.g. `gemini-4-argon`)
when you know who wrote the code: it becomes the metadata's
`generated_by`. An "Adoption Failed" issue comment is never retried: fix
the file on the ref, then re-dispatch.

## 2 · Monitor — use the bundled scripts, don't hand-roll

Completion signal = the spec issue carries all 15 `impl:{lib}:done`
labels (impl-merge sets each atomically with the repo commit + GCS
promotion; at 15/15 the issue auto-closes).

**Oneshot status:**

```bash
.claude/skills/babysit-pipeline/monitor_spec.sh <spec-id> <issue-number>
```

Prints per-library done/pending/failed plus
`STATUS=COMPLETE|IN_PROGRESS|NEEDS_ATTENTION` (COMPLETE includes a
GCS production spot-check).

**Background poller** (3-min interval; exits — re-invoking the agent
— on completion, stall, or timeout; default cap 130 min):

```bash
.claude/skills/babysit-pipeline/poll_spec.sh <spec-id> <issue-number> [max_minutes]
```

Run it via Bash `run_in_background: true`, NOT a foreground loop and
NOT `sleep` chains. Its log lands OUTSIDE the repo at
`~/.cache/anyplot-babysit/poll_<spec>.log` (override with
`POLL_LOG_DIR`). Ad-hoc driver scripts (multi-spec queues) go in
the session scratchpad or `agentic/runs/` (gitignored) — never
`/tmp`, and prefer extending the bundled scripts over rewriting them.

**Report a one-line status to the user roughly every 10 minutes**
(done-count, active runs, ETA) and flag suspected stalls immediately
with evidence — never let the user ask "still running?".

## 3 · Reading the signals correctly

- **Timing**: 53 to 59 min per fresh spec from dispatch to 15/15
  (Opus, 180 s pacing, two specs on 2026-12-22), about 75 min with
  the check in §6 and one round of regenerations. The first
  `impl:<lib>:done` label comes after 10 to 20 min, then one about
  every 3 min, with gaps of up to 12 min. Start the last spec of a
  night early enough to end before `daily-regen` (02:17 UTC).
- **Repairs are normal, not the rule** (`Repair: <lib> … (attempt 1)`):
  2 to 4 of 15 libraries in a plain spec, 7 of 15 in a text-heavy one
  (2026-12-22), one attempt each. The 4-attempt cascade
  (90/80/70/60/50) is the design. When most libraries are repaired for
  the same criterion, the spec is the likely cause: note it for the
  spec PR (§6).
- **Regenerations never repair.** A pair that already has an
  implementation on main (every `daily-regen` pick) gets one review;
  the regen gate then either merges (`regen:improved` + `ai-approved`)
  or closes the PR (`regen:kept`) and re-adds `impl:<lib>:done`. A
  kept regen is a normal outcome, not a failure — `impl:<lib>:done`
  is the completion signal either way. Grep the review log for
  `::notice::regen_gate` for the reason. Never promote a kept PR's
  staging render by hand; to force a replacement, re-dispatch with
  `-f regen_gate=false`. A regen PR stuck at `ai-review-failed` is
  NOT rescued by the watchdog (it only warns): re-run the review by
  hand once, or close the PR — the live implementation stays either way.
  Judging what a week of `daily-regen` regenerations did to the
  catalogue is the `review-regen-week` skill.
- **Review/merge runs are titled `Review: PR #N` / `Merge: PR #N`** —
  no spec name, so you cannot filter them by spec. Because specs run
  sequentially, ANY in_progress/queued `bulk-generate`/`impl-*` run
  belongs to the current spec; `poll_spec.sh` already encodes this.
  A real stall = no label progress for ~15 min AND pipeline idle.
- **GCS production path**:
  `gs://anyplot-images/plots/{spec}/{language}/{library}/plot-{light,dark}.{png,webp}`
  (+ `_400/_800/_1200` sizes; `.html` for JS libs). Staging under
  `gs://anyplot-images/staging/...` empties on promotion.

## 4 · Intervening (only at these points)

- **`NEEDS_ATTENTION` / failed libs**: a fresh targeted
  `impl-generate` regen of that one lib is almost always the right
  move — it auto-closes the bad PR. Stale `ai-review-failed` PRs on
  old branches keep re-failing review (score=0) even on a strong
  model: regenerate fresh, don't re-review.
- **A PR labelled `ai-render-unverified` is parked on purpose**: its
  review stopped because the staged renders were made from other code
  than the PR holds, their `render.sha256` is missing or holds no hash,
  or the file at the PR head could not be read. The review run is red,
  and neither the watchdog nor a re-review of the same staging moves
  it. (A hash that could not be downloaded is another case: that PR
  gets `ai-review-failed`, and the watchdog starts its review again
  once, unless it already rescued that PR.) The queue doesn't
  move it either: `run_queue.sh` skips a spec while one of its
  implementation PRs is open (`skip <spec>: generate run or PR still
  in flight (needs a look)`), and that includes a parked one, because
  such a stop is an anomaly someone should look at before the pair is
  generated again. After that look, dispatch the pair yourself, outside
  the queue, the way the PR was made; the PR's comment gives the
  command (`docs/workflows/overview.md`, "What a stop does"). That
  run closes the parked PR, and the next queue pass sees the spec
  again.
- **Never run concurrent re-reviews on the same PR** (manual dispatch
  + auto-retry + a rescuer loop once raced labels into
  `quality:89` + `ai-review-failed` with no merge). At most one
  re-review at a time, only when no `Review: PR #N` run is active.
- **Defer, don't halt**: one stuck library must not stop a multi-spec
  queue — log it, cap ~90 min/spec, move on, and sweep leftovers at
  the end with targeted regens.
- **Halt the whole queue** only on a failure CLUSTER: **≥3 distinct
  (spec, library) pairs** failing within minutes of each other = model
  daily quota exhausted; a fallback model via `-f model=` can finish
  leftovers' generation and repair, but their reviews still run on
  Opus, so an exhausted Opus quota still stalls them at review. The
  threshold is pairs, full stop — the raw run count
  says nothing, because one impossible pair spends three runs on its
  own auto-retries, so two bad pairs already produce six failures with
  the pipeline entirely healthy (observed 2026-08-24).
- Closing/merging pipeline PRs or issues yourself is out of bounds
  (CLAUDE.md external-write rule + mandatory workflow).

## 5 · Gap backfill (many specs, partial coverage)

Different job from babysitting one fresh spec: dozens of older specs
each miss a few libraries, usually the ones added after they were
generated (JS libs, muix, makie).

**Compute the missing set from repo metadata, never from labels.**
Most of those specs have closed issues, so `impl:{lib}:done` labels
are absent or stale. `plots/{spec}/metadata/{lang}/{lib}.yaml` on
`origin/main` is the durable signal — it is also what
`run_spec.sh` polls.

```bash
git fetch origin main
git ls-tree --name-only -r origin/main -- plots/ \
  | awk -F/ '$3=="metadata" && NF==5 {f=$5; sub(/\.[^.]+$/,"",f); print $2" "f}' \
  | sort -u          # → "<spec> <lib>" pairs that exist
```

Diff that against the 15-library registry per spec dir, write
`<n-missing> <spec> <lib...>` sorted fewest-missing-first, and work
the file top-down: the cheap specs finish early and the progress
number moves.

**One spec per driver invocation** —
`.claude/skills/babysit-pipeline/run_spec.sh <spec> auto <lib>...`
(`auto` = the §1 routing; every missing library is a first run, so
Opus) dispatches that spec's missing libraries staggered ~150 s
apart, then polls until each metadata file lands, and exits with
`RESULT=COMPLETE|PARTIAL|TIMEOUT`. Run it via Bash
`run_in_background: true`; it skips libraries already on main, so
re-running it after a partial result retries exactly the gaps.

**Several specs in parallel is fine — but only in this mode.** It
works because `run_spec.sh` decides per library from `origin/main`
metadata and reads liveness per spec (its own generate runs, its own
open `implementation/<spec>/*` PRs), so drivers never mistake each
other's runs for progress. `poll_spec.sh` and `monitor_spec.sh` must
still run one spec at a time: their stall logic reads *any* active
`impl-*` run as belonging to the spec they are watching (§3), so a
second spec in flight makes them call a stalled spec healthy. Never
mix the two modes on the same queue. The slot count is the user's
call: **1 is the default** under `MODEL=auto` or `opus` (see the
all-Opus note below), 2 for a pinned `sonnet`/`haiku`, and more only
with their OK. A 5-slot trial on
2026-09-01 was clean on the GitHub side (API quota untouched, impl-*
runner wait ≤4 min; only CodeQL piled up) — the binding limit is the
Claude usage window, which is why the user pulled it back the same
evening. Reducing means: stop launching and let in-flight PRs drain;
never cancel runs that already spent Claude time.

**A gap backfill is all-Opus.** Every missing library is a first
implementation, so under `auto` each generate, review, and repair runs
on Opus and burns the usage window much faster than the Sonnet runs
the numbers above came from. `run_queue.sh` therefore defaults to one
slot and a 180 s `STAGGER` when `MODEL` is `auto` or `opus` (2 slots
and 90 s for a pinned `sonnet`/`haiku`, whose reviews still run on
Opus — pass the `auto` values for a large pinned queue). Raise either
only when the owner explicitly accepts the faster burn; pinning
`MODEL=sonnet` is the owner's call too, since it gives up Opus on
first-run generation and repair.

**For an unattended queue use the scheduler**,
`.claude/skills/babysit-pipeline/run_queue.sh <queue-dir> [slots]`,
started detached so it survives the session, with both streams
captured:

```bash
setsid nohup .claude/skills/babysit-pipeline/run_queue.sh agentic/runs/<run> 1 \
  > agentic/runs/<run>/queue.out 2>&1 &      # the 1 is the slot count
```

It keeps `[slots]` drivers in flight over
`<queue-dir>/full_queue.txt`, skips libraries already on main and
pairs recorded as `CONFIRMED GAP` in `deferred.log`, harvests every
driver's `RESULT=` line into `done.log` / `deferred.log`, and holds
new launches for 15 min while any throttle sign is present: GitHub
core quota below 800, **three or more distinct generate pairs failing
within 25 min** (§4's cluster rule), or a rate-limit signature in a
failed impl-* log. `DEADLINE=<epoch>` stops new launches at a fixed
time. A `rescue_specs.txt` (`<spec> <lib...>` lines) is re-checked
ahead of the queue and launched only once nothing for that spec is in
flight — the way to re-queue a spec that an outage cut short without
auto-closing PRs that are still under review or repair. Stop it with
`pkill -f run_queue.sh`; drivers keep watching (all their dispatches
went out at start), so "finish the current specs, start nothing new"
is exactly that. Keep the ledger next to the queue file in
`agentic/runs/` — a compaction or a crashed session resumes from it
without recounting.

**Report every ~10 minutes** from one cycle script: GitHub quota,
runner queue depth and impl-* queue age, impl-* failures of the last
30 min with the first `##[error]` line of each new one, the scheduler
log tail, per-spec progress from `origin/main` metadata, open impl
PRs with labels. A run of ~1600 pipeline runs on 2026-09-02 needed no
other signal.

**The one-retry rule.** A library that comes back missing gets
exactly one fresh targeted dispatch before it is deferred. This is
not optional politeness — on 2026-08-24 the single retry recovered
highcharts/treemap-basic, ggplot2/wireframe-3d-basic and
ggplot2/network-force-directed, all three of which had been read as
capability gaps. Two failures on the same pair → `deferred.log` with
the reason, move on, sweep at the end.

Check the run list before deferring, though: since #10627 the
workflow spends its own three attempts per campaign, so a pair that
comes back missing may already have failed three times, and the
manual retry adds nothing. There is no per-spec filter on the API, so
filter the output by run title:

```bash
gh run list --workflow=impl-generate.yml --limit 40 \
  --json conclusion,createdAt,displayTitle \
  --jq '.[] | select(.displayTitle | test("<spec>")) | "\(.createdAt) \(.conclusion) \(.displayTitle)"'
```

Three `Generate: <lib> for <spec>` failures minutes apart is a measured
gap; one failure is a flake worth the retry. The same check covers
`RESULT=TIMEOUT` with `recent generate failures: 0`, which only means
the failures fell outside the driver's 25-minute window, not that
nothing failed.

## 6 · Check a new spec before the next one starts

A merge at 84 to 89 points is no proof that a picture is right: each
review sees one library, and nobody has compared the 15. On 2026-12-22,
4 of 15 fresh timetables had merged with a cut title, missing times or a
category that contradicted its event. So the first full run of a new spec
ends with a check, and the next spec waits for it.

1. **Collect** the merged state (about 10 s; exit 1 names a missing or
   stale library):

   ```bash
   DIR=~/anyplot-audit/<round>/checks/<spec>     # outside every checkout
   git fetch origin main
   uv run --extra agents python .claude/skills/audit-catalogue/check_spec.py <spec> --out "$DIR"
   ```

2. **Look** at `sheet-light.png` and `sheet-dark.png` yourself: do the
   libraries show the same kind of chart, and which one falls out of line?
3. **Run the check** with the Workflow tool: `scriptPath` is the absolute
   path of `.claude/skills/audit-catalogue/check_spec.js`, `args` is
   `{"spec": "<spec>", "dir": "<absolute DIR>"}`. Five agents take about
   six minutes. Save the result as `$DIR/result.json`. With
   `complete: false` a reviewer or the skeptic still owes an answer
   (`unchecked`, `unverified`): resume the run with `resumeFromRunId`
   before you read anything into an empty `confirmed`.
4. **Sort the confirmed findings by `rule`:**
   - A high or medium finding with a rubric item or a spec line: one
     targeted `impl-generate` run for that library, with its most serious
     fixes, three at most, in one `change_request` sentence
     (`-f change_request="…"`), because the gate refuses the whole picture
     for one regression. It names the result and no code. Dispatches need
     the owner's word (§0). `.claude/skills/optimize-spec/regenerate.sh`
     dispatches several from request files and waits for the final picture.
   - `rule: none`: the spec never asked for it, so the regen gate would
     keep the old version. Put the missing half sentence into a spec PR
     first, and regenerate after that merge.
   - Low findings stay as they are.
5. **Spec notes** that several libraries read differently go into one spec
   PR per round. It waits for the owner's word like any other PR, and it
   lands only when no regeneration PR of that spec is open.
6. After the regenerations merged, collect again and look at the repaired
   libraries (`"libraries": ["d3"]` in `args` for a second check). Wait for
   the pipeline's own follow-up first: when the merged picture's review
   still names a defect, `impl-merge` starts one more regeneration, which
   can replace the picture minutes later (timetable-weekly/altair: #22993
   merged at 22:03, #22996 at 22:10 on 2026-12-22). A
   regeneration that closed as `regen:kept` changed nothing: read its gate
   notice, then decide between a spec line and the owner's `regen_gate=false`.
7. Run `scripts/site-smoke.mjs` on `/<spec>` and two of its libraries, then
   report to the owner: scores, what was wrong, what changed.

## Gotchas

- **`Marking <lib> as failed: N generation attempts` counts more than
  this run.** The number comes from `<!-- impl-fail:spec:lib -->`
  marker comments on the issue, and nothing deletes them; before the
  campaign-window fix (#10627) it spanned the issue's whole lifetime,
  so a pair that failed twice in some old campaign was capped at ONE
  attempt forever. Read the `Previous failures for <lib>/<spec>: N`
  notice in the log before concluding a library "can't do" a plot
  type — a high N there means the cap fired, not that generation was
  tried three times today.
- **`impl:<lib>:failed` is terminal and it lies about coverage.**
  Nothing re-dispatches it: watchdog case 3 fires once, then only
  logs `already retried by watchdog — needs manual attention`. Audit
  it against metadata before trusting it — of 87 such labels on
  2026-08-24, **42 sat on implementations that had since landed**
  (impl-merge clears the label on merge only since #11197). Take the
  label as a hint to check, never as the coverage answer.
- **A provider outage looks like a capability cliff.** On 2026-09-02
  03:15–03:45 UTC every Claude step ended `is_error:true` with
  `Internal error: directory mismatch ... tsconfig.json`; 27 pairs
  across three specs burned all three attempts in twenty minutes and
  two whole specs came back 0/6. That is a throttle signal, not six
  gaps: the scheduler's cluster rule held launches, and every pair
  regenerated fine once the incident was over. Since #11199 such
  failures no longer spend the pair's budget; before it, expect a
  re-dispatch inside the 12-hour window to run without auto-retry.
- **Rescuing an outage-hit spec has an order.** First let the
  pipeline finish what it can: PRs in `ai-review-failed` and stalled
  repairs are the watchdog's job (`gh workflow run
  watchdog-stuck-jobs.yml -f stale_hours=2` when you cannot wait for
  the cron; since #11198 it also covers `ai-rejected` +
  `ai-attempt-N` with a crashed repair — before that, dispatch
  `impl-repair.yml` yourself with the watchdog's parameters
  `pr_number`, `specification_id`, `library`, `attempt`). Only then
  put the spec on `rescue_specs.txt`: the driver's dispatch
  auto-closes every open PR of the pair, so a regeneration fired while
  a repair is mid-flight throws that work away.
- **Never enable a disabled workflow to dispatch it once.** A workflow
  that was disabled on purpose (a paused schedule such as
  `daily-regen.yml`) fires on every cron tick from the moment `gh
  workflow enable` runs. Dispatch the downstream workflow it would have
  started instead (`bulk-generate.yml`, `impl-review.yml`,
  `impl-repair.yml`), and leave the paused one to the owner.
- **A `Review: PR #N` run failing at "Verify both theme renders exist"
  with staging complete is a lost download, not a missing render.** The
  PR keeps no verdict label, so no watchdog case matches and the driver
  waits an hour before calling the spec stalled. Check
  `gs://anyplot-images/staging/<spec>/<lang>/<lib>/` — 18 objects means
  the generate/repair upload was fine — then `gh workflow run
  impl-review.yml -f pr_number=N` once, only when no `Review: PR #N`
  run is active. The download step retries since the 2026-09-09 fix;
  a repeat on the same PR after that means the staging folder really is
  empty and the pair needs a fresh generate.
- **A `Merge: PR #N` run that fails AFTER "Merge PR to main" leaves a
  silent hole: the squash is on main (metadata pointing at production
  URLs, the driver counts the pair as done) but the images are still in
  staging, the `impl:<lib>:done` label, issue close and Postgres sync
  never ran.** Seen on #11295 (2026-09-05, GCP auth step failed 5 s
  after the squash). Read the failed run's step list — a failure at or
  after `Authenticate to GCP` with `Merge PR to main` green is this
  case — then `gh workflow run impl-merge.yml -f pr_number=N`: the
  workflow treats an already-merged PR as success and runs the
  post-merge steps. Never promote the images by hand. Every status
  cycle should compare the pairs landed on main against
  `gs://anyplot-images/plots/<spec>/<lang>/<lib>/plot-light.png`; a
  merge failure in the run list is the trigger to look.
- **`Merge: PR #N` failing five times with "Head branch is out of
  date" while `mergeable` stays `UNKNOWN` is a stuck PR object, not a
  branch problem.** Seen on #10850 (2026-09-01): `update-branch` had
  pushed a merge commit, the branch ref moved, the pull request never
  registered it. Re-running impl-merge cannot help. With the user's OK
  push an empty commit to the PR branch (`git commit-tree` on the
  remote head, plain push) so GitHub re-syncs and recomputes
  mergeability, then re-dispatch `impl-merge.yml -f pr_number=N`;
  the merge itself stays with the workflow.
- **A `Merge: PR #N` run that stands still in "Checkout repository" has
  merged nothing yet.** Seen on #23994 (2026-12-25), 13 minutes in a step
  that takes seconds. Look at the step list first. When every step from
  "Merge PR to main" on is still pending, cancel that run
  (`gh run cancel <run-id>`), wait until it is really cancelled, then
  `gh workflow run impl-merge.yml --ref main -f pr_number=N` once.
- **"Agent reports success, writes no file"** is a live intermittent
  failure (8 of 85 generate runs on 2026-08-24, ~9%): the Claude step
  ends `"subtype":"success","is_error":false` and the next step fails
  with `Implementation file not found in repository`. With retry
  budget left the workflow self-heals (`bubble-basic/highcharts`:
  failed 17:55, retried and succeeded 18:02, no human involved), so a
  single occurrence is noise — only a repeat on the same pair means
  anything.
- **Do not predict capability gaps — measure them.** The 2026-08-24
  backfill guessed four times which pairs were genuinely impossible
  (chartjs on treemap/sankey, plotnine on 3D, ggplot2 on wireframe,
  "static library vs. interactive spec") and every category-level
  guess was wrong: 17 of 20 parked pairs generated fine, pygal and
  chartjs each succeeded on the very plot types they were written off
  for, and `bar-3d-categorical` succeeded in plotnine while
  `scatter-3d` did not. Only three pairs failed with a full budget —
  plotnine on `scatter-3d`, `contour-3d`, `line-3d-trajectory`, all
  needing a spatial projection plotnine does not have, while the
  "3D" spec that is representable in 2D went through. A gap is real
  when three attempts under a fresh campaign budget say so, never
  because the pairing sounds implausible.
- **A spec id from an issue title may not exist.** `impl:*:failed`
  labels outlive their specs: of 26 spec IDs harvested that way, 14
  had no `plots/<spec>/` on main at all, and a dispatch for one dies
  at `Validate specification exists` seconds in. Intersect any
  label-derived list with `git ls-tree -d origin/main plots/` before
  queueing it.
- **The scripts' library list is a copy** of `core/constants.py`'s
  registry (15 libs). When a library is added/removed, update
  `monitor_spec.sh`'s `ALL_LIBS` and `run_spec.sh`'s `lang_of` in the
  same PR.
- **`gsutil` must be authenticated** for the GCS spot-check; a
  credentials failure reads as "incomplete" — check
  `gsutil ls gs://anyplot-images/ | head -1` before trusting a
  NEEDS_ATTENTION verdict that hinges on GCS.
- **Kill leftover pollers** when the queue ends or the user stops it —
  orphaned background tasks fire confusing notifications into later
  sessions.
