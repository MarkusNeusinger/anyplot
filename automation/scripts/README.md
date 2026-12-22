# Workflow Scripts

Reusable Python utilities for GitHub Actions workflows.

## Modules

### `workflow_utils.py`
Branch and issue parsing functions used across multiple workflows.

```python
from automation.scripts.workflow_utils import (
    extract_branch_info,    # Parse auto/{spec-id}/{library} branches
    extract_sub_issue,      # Extract sub-issue from PR body
    extract_parent_issue,   # Extract parent issue with fallback
    get_attempt_count,      # Count ai-attempt-X labels
    is_valid_library,       # Validate library name
)
```

### `label_manager.py`
Label operations and status transitions.

```python
from automation.scripts.label_manager import (
    get_status_transition,  # Calculate label changes for status
    get_quality_label,      # Get quality:* label for score
    get_quality_transition, # Calculate quality label changes
    is_approved,            # Check for ai-approved label
    is_rejected,            # Check for ai-rejected label
    get_current_status,     # Get current status from labels
    LabelChange,            # Dataclass with to_gh_args() method
)
```

### `workflow_cli.py`
CLI interface for use in GitHub Actions shell steps.

### `regen_gate.py`
Regen gate (stdlib, plus PyYAML for `context`): `context` writes the previous
review with stable weakness ids `W1..Wn` (used by `impl-generate.yml` and
`impl-review.yml`), `decide` turns the review's `review_regen.json` into
`merge` or `keep` with a reason code and, with `--record-out`, a gate record
(scores, counts, codes, provenance — no model-written text except a keep
record's `keep_note`, below); `marker` turns
that record into the `<!-- regen-gate-record:v1 … -->` line both PR comments
carry, and `parse_record_markers` reads back only records that pass
`validate_record` (version 1, a known verdict, a code from `REASON_CODES`).
`sanitize-source` hides the predecessor's header score from the reviewer; with
`--pending` it resets the new file's header to `Quality: pending`
(`impl-generate.yml`). Both rewrite only a whole generated header line in the
first 15 lines, never a line that merely mentions a score. `impl-review.yml`
runs a copy taken from its own ref. `parse_characteristics` reads the spec's
characteristic bullets as `C1..Cn` (wrapped lines joined),
`characteristic_kind` reads each bullet's kind, and an improvement that cites
an `Expected, not a defect:` bullet is not counted. `decide` also counts the
new review's defect lines (`review_weaknesses.json` beside `review_regen.json`)
and records `defect_lines` and `follow_up_trigger`, plus `follow_up_of` and
`follow_up_kind` with `--follow-up-of`/`--follow-up-kind`; `retry-note` prints
a retry follow-up's regression note (see `regen_follow_up.py`).

Every keep record also carries `keep_note`: why the gate kept the live
implementation, one plain line from the record, the gate's regressions and the
new review's checklist comments (`keep_note`, a pure function, so a stored pair
artifact gives the same note again), and empty for a code outside
`KEEP_NOTE_CODES`. It is the one string in the record that is no plain token;
`note_problem` checks it, and `decide` drops a note that would fail rather than
lose the record. `regen_writeback.py apply --gate-record` stores it as
`review.last_kept` (`last_kept_entry`), and `context --last-kept`, which
`impl-generate.yml` alone passes and argparse refuses next to `--omit-scores`,
renders it as a fenced `## Last kept attempt` section (`render_last_kept`; a
malformed entry gives none). See
[The keep note](../../docs/workflows/overview.md#the-keep-note).

`weakness_class` reads a stored weakness as a `defect` line
(`<ID>[, <ID>] (<light|dark|both|code>): …`), a `suggestion`
(`Suggestion: …`), or `legacy` (any older line); `context` tags every `W`
with it. `classify_improvements` sorts the review's improvements into
permissions and obsolete weaknesses (both not counted), carriers (an
affirmative `C` ref, or a defect whose rule verifies: a VQ, SC, DQ, or CQ
criterion other than DQ-01 the new render scores higher on than the
re-score's `prev_checklist`, an affirmative `C` id, or `AR-06`..`AR-09`
after an auto-reject), and suggestions (a suggestion, an unverified claim, a
DE, LM, or DQ-01 point). Every improvement names a `kind` (`fix`, `removal`,
`addition`, or `polish`); a would-be carrier of kind `addition` or `polish`,
or without a valid kind (`no_kind`), becomes a suggestion. An `addition` or
`polish` fixes no rule, so it needs no `rule` and claims no score delta, and
it is never counted as `unverified`. `decide` merges
only with a carrier (reason code `no_defect_improvement` otherwise) and reads
the new review's `review_checklist.json` from the directory of
`--regen-json`. A merge also needs every one of the 24 items of that checklist
at or above its `prev_checklist` value (`criterion_floor`, reason code
`criterion_below` otherwise), so a carrier's gain never pays for a loss on
another criterion. A missing or malformed item on either side keeps too; a
change request the review confirms applied lifts the floor for a criterion
that fell, never for a missing score. The record stays `v1`; its `improvements` carry `carriers`,
`suggestion`, `obsolete`, `unverified`, `de_lm`, `addition`, `polish`,
`no_kind`, `carriers_pn` (carriers with a `P` or `new` ref), and the `by_kind`
histogram, with `visible == carriers + suggestion`
(`improvement_class_counts`, which `review_retest.py` reuses per cell).
`check-feedback` checks the weakness lines against the review's checklist
and, for a regeneration, the classification and claims in `review_regen.json`:
the review's step-10 self-check, and with `--warn-only` the workflow's
non-gating format step. With `--prev-review` it also checks `review_prev.json`
(`check_prev_review`, the same function `regen_writeback.py check` runs, plus
its defect IDs against `prev_checklist`). A keep record may carry `writeback`
(one of `WRITEBACK_CODES`, keep records only). `set_header_score` puts a score
into the first `Quality: N/100` header line and `header_score` reads it.

The code path (P8): with `--prev-impl` and `--new-impl`, `decide` also reads
`code_improvements` (`classify_code_improvements`). An entry counts when it
cites a `W` the re-score classed a `CQ-04` defect whose stored line is a
`CQ-04 (code): …` defect line (`is_cq04_code_defect`), CQ-04 scores higher in
the new review, the new source calls a call the line names
(`replacement_tokens`, `call_count`) more often than the predecessor or the
line's target is a removal (`is_removal`), and the new source is shorter with
the data scenario and encodings unchanged. `call_count` reads executable text
only (`executable_text`, by the language of the file suffix: Python, R, Julia,
JavaScript or TypeScript): a comment, a string literal, or a definition of the
same name is no call, and an unknown suffix leaves the code path off. With no
carrier, a counted entry
carries the merge; with one, it rides along. A malformed list never
invalidates `review_regen.json`. The record's `improvements.code` counts the
entries that held, the notice line gains `prev_lines=`/`new_lines=` when the
flags are given, and `check-feedback` checks the entries.

The adapt route (`docs/concepts/adaptable-code.md`, "The adapt route"):
`adapt_assess` decides whether a conversion to the adaptable-code convention
merges on render identity. It reads the two adapt records that impl-review's
"Adaptability check (record-only)" step writes (`--adapt-new`,
`--adapt-prev`), and the render pair that `core.smoke_run pair` staged in
impl-generate (`--adapt-pair`). It never renders, so the gate stays stdlib-only.
The route counts when every one of these holds; the first that fails is the
record's `why`:

- The new implementation is Python, R, Julia or JavaScript
  (`ADAPT_LANGUAGES`); any other language is `not_python`. An R, Julia or
  JavaScript pair whose checks could not run (no prepared venv in
  impl-generate or impl-review) has no smoke run or an `error` static result,
  and the route stays off.
- Both records are valid for this pair, and each status follows from its
  static and smoke statuses (`derived_adapt_status`, the table of
  `adapt_record.py` `derive_status`); otherwise `record_invalid`.
- The predecessor's status is `fail` and the new one's `pass`.
- The pair names this library and rendered the two sources the records
  checked (the same `code_sha256` on each side, else `pair_stale`).
- The pair rendered both themes at equal size, and each differs in at most
  `IDENTITY_BOUND` (0.5 %, the value of `core.render_identity.DEFAULT_BOUND`)
  of its pixels. The gate applies its own bound, whatever bound the pair file
  names.
- The new source keeps `within_line_bound` with `prev_fails_form`:
  max(1.25 × prev, prev + 15) + 30 lines (`ADAPT_FORM_ALLOWANCE`, for the
  form's fixed overhead). The form path gets the same allowance; the
  change-request path does not.
- The canvas gate passed.
- When a review ran, its score is above 0, it lists no regression,
  `prev_checklist` scores every VQ, SC, DQ, and CQ item
  (`no_prev_checklist` otherwise), and none of them
  scores lower, or is missing or malformed, in the new checklist. The
  review's `scenario_changed` and `encodings_added` do not count here, nor
  the `-basic` regressions read from them (`review_regressions(flags=False)`):
  the renders are within the identity bound, and the render record wins.

`decide` turns the keeps `no_visible_improvement`, `no_defect_improvement`,
`below_tolerance` and `criterion_below` into a merge with code `adapt_identity`
when the route counts.
Where the renders differ beyond the bound, the form path carries the same
conversion instead (`adapt_form_problem`): with no carrier, two valid records
that say the predecessor fails and the new source passes still carry, when the
data scenario and the encodings are unchanged and the line bound holds. The
tolerance and the criterion floor then apply as to any merge, and the merge
carries the code `adapt_form`, which a repair round may follow like `merge`.
The change-request path (`change_request_problem`) carries a change only the
code shows: a change request exists, the review says it was applied and lists
no visible improvement, and the render pair shows both themes within the
identity bound (`render_identity_why`: the route's pair, records and bound,
without its claim about the adaptability check). With no carrier it carries
when the data scenario and the encodings are unchanged and the line bound
holds; the tolerance applies, and the criterion floor applies without the lift
an applied change request otherwise gives it. The merge carries the code
`change_request_identity`, a repair code like `merge`. A listed visible
improvement, or renders beyond the bound, still need a carrier.
Before all of these, the score floor (`below_score_floor`): a predecessor
re-scored below `SCORE_FLOOR` (50) loses to any new version that scores at
least 50, with the code `score_floor`, also a repair code. No listed
regression, missing carrier, criterion floor, or route, adapt, or readiness
regression keeps it.
With `--review-skipped` and no score, it merges on the route before the score
checks. A merge whose predecessor passes and whose new source fails becomes keep
with `adapt_regression`, and so does one whose predecessor passes the static
check with an unknown smoke run while the new source fails the static check.
With `--readiness`, the verdict file of `readiness_record.py`, a merge also
becomes keep with `readiness_regression` when that verdict is `regression`;
every other status changes nothing. `readiness-hold --readiness FILE` asks the
same verdict for the path without a gate (a fresh generation, a forced
regeneration): it prints `true` only for a `regression` from a served file
(`clean`, `coupled`) to `blocked`, and impl-review then rejects the review
whatever its score; `--keys-out` gets the added refusal keys.
With `--tile-source`, the verdict of `contract_check.py tile-source`, every
merge of a file on an excluded tile provider becomes keep (`tile_source`), and
a file that leaves one merges despite listed regressions, no carrier, or a
criterion below its re-score when its score is at least the re-score
(`tile_source_swap`). `tile-source-hold --tile-source FILE` prints the
providers for the path without a gate, and nothing for none. Two sources say who draws each side's data:
`--draw-route`, the record of `draw_route.py`, and the review's answer in
`review_route.json`, next to `--regen-json`. A `prev_rescored` of a live file
that draws its data itself loses its library-mastery points, and a chart the
library draws replaces such a file without a carrier and without the criterion
floor (the native route). The other way round a merge becomes keep with
`route_regression`. `route-score` takes the same points off the review's score
and off `review_checklist.json`, before the workflow reads them, writes why
(`--reason-out`), and with `--answer-required` names a review that gives those
points and in which nobody says who drew the data. With `--render-mismatch` it keeps with
`render_mismatch` before anything else is read, and with `--render-unverified`
with `render_unverified`: impl-review's render-hash check stopped the review
(the renders were made from other code, the hash is missing or couldn't be
read, or the implementation at the head couldn't be read), so there is no
score, and the record's `adapt.review` reads `skipped`.
`adapt-route` writes `adapt_route`, `adapt_why`,
`adapt_prev`, and `adapt_new` before the review, and always exits 0. impl-review
passes that result back to `decide` as `--adapt-route-held`. The record gains
`adapt` (`AdaptAssessment.to_record`, checked by `validate_record`), with
`route_pre_review` from that flag. The outputs gain `adapt_counted`,
`adapt_why`, and `adapt_overruled` (the route held before the review and the
review's floor turned it off, which impl-review labels `regen:adapt-overruled`),
and with an adapt flag the notice line gains them too, before `reason=`. Without the adapt flags, the route and the
regression are off, so older argument sets decide as before.

### `regen_follow_up.py`
Follow-up regenerations (stdlib; imports `regen_gate` from its own directory
when it runs as a script). After a gated regeneration one more regeneration of
the pair may follow: a repair round after a merge whose review still names a
defect line (dispatched by `impl-merge.yml`), or a retry after a keep for a
regression (dispatched by `impl-review.yml`); see
[Follow-up regenerations](../../docs/workflows/overview.md#follow-up-regenerations).

- `plan` — whether a follow-up of a kind may be dispatched for a PR: its gate
  record by the workflow must carry `follow_up_trigger` with that kind, and
  `regen_gate.follow_up_trigger` must say the same; the PR must not be a
  follow-up itself or carry a marker; no other PR of the pair may be open; and
  no PR of the pair updated in the last 7 days may carry the body line or a
  marker posted in them. Prints `dispatch=` and `reason=`; any failed read
  means no dispatch.
- `dispatch` — posts the marker comment, then dispatches `impl-generate.yml`
  once (before a repeated call it checks the run list for the pair's run, so
  an accepted call is never sent twice) and comments when the dispatch didn't
  go through. Prints `dispatched=` and `reason=`.
- `marker` — the comment, with the `<!-- regen-follow-up:v1 {...} -->` marker,
  that `dispatch` posts first.
- `parse-body` — the predecessor a PR body's `**Follow-up of:**` line names.

### `regen_writeback.py`
Review write-back on a kept regeneration (stdlib and PyYAML; imports
`regen_gate` from its own directory when it runs as a script, so a workflow's
copy never reads the checkout's). The regen gate's re-score of the live
implementation, written by the review as `review_prev.json` (step 8b of
`ai-quality-review.md`, step 5), becomes that implementation's stored review:

- `check` — `review_prev.json` has the shapes of the review files, each
  category score is the sum of its items, and its checklist equals
  `review_regen.json`'s `prev_checklist` item for item; any problem means no
  write-back.
- `apply` — writes the score, the five review fields, `review.model`, and
  `review.criteria_version` into the metadata with the metadata writer's YAML
  settings (an empty provenance value removes the key), and with `--impl` the
  score into the `Quality: N/100` header, and removes `review.carried`. With
  `--gate-record` (the kept PR's record) it sets `review.last_kept` to the
  record's keep note, or removes an older one when the record has none, and
  `review.drawn_by_file` in the same way from the record's `draw_route`, with
  the library-mastery items of the stored checklist at 0; a missing or invalid
  record fails the write-back. Nothing else changes.
- `verify-diff` — against the merge base: only the pair's metadata (as parsed
  YAML, `quality_score` and those review keys) and its header number change;
  `review.carried` may only be removed, and `review.last_kept` and
  `review.drawn_by_file` may come, change, or go, in the shape `apply` writes.
- `check-pr` — the PR is an open `review-writeback/{spec}/{library}/{kept PR}`
  PR with the `review-writeback` label by `app/github-actions` (otherwise a
  no-op), and its score equals the `prev_rescored` of the first gate record
  `github-actions[bot]` posted on the kept PR after the write-back PR opened
  (keep, same pair, `writeback: opened`, the same number in the header, and
  the record's `model` and `criteria_version` in the metadata's `review`; for a
  record with a `keep_note`, the `review.last_kept` it gives, or none for an
  empty note; a record written before the key existed fixes none; the same
  holds for `draw_route` and `review.drawn_by_file`). It
  waits up to `--wait` seconds for that record, because `impl-review.yml`
  dispatches the merge before it closes the kept PR.
- `check-fresh` — `main` still holds the merge base's blobs of the pair's two
  files, and the branch changes nothing else.

`impl-review.yml` ("Write back the re-score (regen keep)") runs `check` and
`apply` and opens the PR; the `writeback` job of `impl-merge.yml` runs
`check-pr`, `verify-diff`, and `check-fresh` before every merge attempt, then
merges with the admin token.

### `adapt_record.py`
Adapt records (stdlib). `impl-review.yml`'s "Adaptability check (record-only)"
runs `record` once per side of a Python, R, Julia or JavaScript pair (the
record has the same form for each): the PR head (`--side new`) and, on
a regeneration, the predecessor from `origin/main` (`--side prev`). It combines
the checker mirror's `--out` record (verbatim, plus its exit code) with the
smoke run that impl-generate staged under `staging/.../adapt/`. A missing staged
run reads as `missing`, and a run whose `code_sha256` differs from the source's
reads as `stale`. It derives the record's status (`pass`, `fail`, `excluded`,
or `unknown`) and prints one `::notice::adapt_check` line. The regen gate reads
`v`, `side`, `spec`, `lib`, `language`, `checker_version`, `status`,
`static.status`, and `smoke.status`. `code_sha256` is `core.smoke_run`'s rule,
and a test ties the two.

### `review_provenance.py`
Review provenance (stdlib): `criteria-version` prints the rules version — git
blob ids of `prompts/quality-criteria.md`, `ai-quality-review.md`,
`default-style-guide.md` and the library prompt, as
`qc-….aqr-….sg-….lib-…` — plus the `prompts/` tree id; `model` reads the
resolved model id from the claude-code-action execution file (first
`system`/`init` message only) and prints an empty id when the file doesn't name
one, never the alias. `impl-review.yml` writes both into the metadata's
`review` block (an empty value removes the key) and the gate record (`n/a`).

### `impl_header.py`
JavaScript header writer (stdlib). `impl-review.yml`'s "Update metadata and
implementation header" imports `replace_js_header` from the copy that "Checkout
PR code" saves at the workflow's ref. It writes the four-line `// anyplot.ai`
header on line 1, moves `//#` directive lines that sat above the old header
directly below the new one, and drops a stale second header block among the
leading lines, so a file always comes out with exactly one header.

### `render_hash.py`
Ties the staged renders to the code that made them (stdlib, plus
`regen_gate.py` and, for JavaScript, `impl_header.py` from its own directory).
`write --language L` stages two hashes of the implementation as
`render.sha256` (`impl-generate.yml`, `impl-repair.yml`, step "Stage the
render hash", each from a copy at the workflow's ref): the file with its
`Quality:` header line reset to `pending`, and the code without the header
that impl-review's writer replaces, with the score reset the same way. That
step is fatal: a run that can't stage the hash fails before its review.
`check` compares the file with the one at the PR head (`impl-review.yml`,
"Check the render hash") and reports `match`, `mismatch`, `missing`, or
`unreadable`. Only a match lets the review run: every other result writes
`stop=true` with its `cause`, the regen gate's `code`, and `retry=true` when
the hash couldn't be downloaded. The script itself never fails the review; the
step "Stop on the render hash" acts on those outputs. See
[Renders tied to their code](../../docs/workflows/overview.md#renders-tied-to-their-code).

### `draw_route.py`
Reads by which route one implementation file draws its chart (stdlib only).
It lists the series that hold data, the placeholder series, and the marks the
file draws itself, for Python also the classes derived from another class and
the private attributes. It also decides the signal, that the file draws its
data itself: no series holds data while the file draws marks of its own
(`no_data`: pygal, plotly, Chart.js, Highcharts, ECharts, MUI X), or the file
never loads its library or uses nothing of it that draws (`unused`, every
library). It reads the file and never runs it, and it knows nothing of the spec.

`impl-review.yml` ("Drawing route") runs the workflow-ref copy on the file at
the PR head and on `main`'s. `--note` writes the reviewer's text, `--out` the
record that `regen_gate.py decide` and `route-score` read (`--draw-route`). Both
hold counts, line numbers, and fixed words, never text from the file. It prints
a `draw_route` notice and always exits 0. See
[The drawing route](../../docs/workflows/overview.md#the-drawing-route).

### `contract_check.py`
Checks the static contract of one implementation file (stdlib only): the
mandated title tail, the theme read, the themed save target, no legacy brand
colour, no stop of a replaced continuous ramp, no named library colormap,
no hex outside the style guide's palette, and no map tiles from an excluded
provider. It also checks the settings a library prompt states as mandatory,
as a hard rule or as forbidden, where the source shows them (`MANDATES`): the
bokeh page paint and toolbar, equal pygal tick sizes and both pygal guide
colours, altair's `autosize` fit, no plotly `autosize=True`, the lets-plot
canvas wrap for a fixed aspect, no `bbox_inches="tight"` in matplotlib and
seaborn, and the entrance animation off in Chart.js, ECharts, Highcharts and
MUI X. Each rule carries the prompt's own words, and a unit test keeps them
in the prompt.

The last rule, `data-block`, checks the layout of the "Data block" section
in the R, Julia and JavaScript library prompts: the `# Data` and `# Plot`
markers (`//` in JavaScript), the column constants with `# role:` comments
above the block, and the `df` or `const data` that the block binds. It asks
only for what the spec's data shape needs, and it doesn't judge a map spec.
The shape comes from `plots/{spec}/specification.md` under the working
directory, through the adaptability checker's mirror `adaptability_check.py`
next to the script. Without the spec or the mirror, the rule isn't judged:
the notice ends in `shape=unknown`, and the record's `shape` field is `null`.

`check` compares the file at the PR head with its predecessor from `main`,
prints a `contract_check` notice, and writes a job-summary line
(`impl-review.yml`, "Contract check (record-only)", from a copy at the
workflow's ref). It always exits 0. See
[Contract check](../../docs/workflows/overview.md#contract-check-record-only).

`tile-source --source NEW --prev PREV --language L --out VERDICT.json` writes
which excluded providers both files load map tiles from, for `regen_gate.py
decide --tile-source` and `tile-source-hold` (`impl-review.yml`, "Tile source
check"). It exits 1 without a verdict when it can't read the new file. See
[Tile source check](../../docs/workflows/overview.md#tile-source-check).

`selfcheck FILE --spec-id S --language L --library B --regeneration true|false`
is the generator's own run on the file it wrote (Step 2b of the generate
prompt), from the workspace. It prints one line per broken rule with what it
found and the prompt's words, marks `palette` as advisory, and ends in a
verdict line (`contract: pass`, `pass (advisory: <keys>)`, `fix (<keys>)`, or
`not run`). The required `--regeneration` is the session's `IS_REGENERATION`.
On a regeneration `data-block` is advisory too: a regeneration in R, Julia
and JavaScript converts its data code, but the form check of the generator's
Step 3c says how, so the line points there. The layout is enforced by this
script on first generations only, and `check` records it on every file.
It writes no record and no job summary, and exits 0 when nothing must be
fixed, 1 when something must, and 2 when it can't read the file. See
[Contract self-check](../../docs/workflows/overview.md#contract-self-check).

### `readiness_scan.py`
Scans a Python implementation and its predecessor with the agent chat's
validator and records the refusals only the new file has (`regression`,
`none`, `first_generation`, `excluded`, or `unreadable`). `impl-generate.yml`
and `impl-repair.yml` run it in "Readiness scan (record-only)" from a copy at
the workflow's ref, next to a bare copy of the validator
(`agents/anyplot/code`, its two schema modules, and `core/`, with empty
`agents/__init__.py` files), so nothing of the agent runtime is imported. It
reads the files and never runs them, writes `adapt/readiness.json` with the
code hash of both files (`readiness_record.code_sha256`), and exits 0 for
every verdict; it stops only when a validator module comes from outside its
own tree. See
[Readiness scan](../../docs/workflows/overview.md#readiness-scan-record-only).

`check FILE --spec-id S --library B` is the session's own look at its file
before it commits (Step 3c of the generate prompt, Step 5b of the repair
prompt), run from a copy that "Prepare the readiness self-check" makes at
`/tmp/anyplot-readiness` before the session. It takes the same path through
the validator as `scan` and prints every refusal in the validator's words,
with its hint and with the line of the file as the session wrote it, then a
verdict line (`readiness: accepted`, `refused (<keys>)`, `excluded`, `not run`,
or `not checked` for a library without a Python profile). It writes nothing
and exits 0 when there's nothing to fix, 1 on a refusal (a normaliser or
validator that fails on the file included, as the scan records it, and a file
that isn't UTF-8 text), and 2 when the check itself can't run. See
[Readiness self-check](../../docs/workflows/overview.md#readiness-self-check).

### `readiness_record.py`
Reads a readiness record against the code under review (`impl-review.yml`,
"Readiness check"): the record of the step's own scan, or, when that scan
can't run, the staged `adapt/readiness.json` with `--keep-only` (only a
regression is written). `--scan-failed` writes a regression for
`error:scan-failed` when the own scan started and didn't finish. The record
must be the scanner's and name the code hash (the source without its header
docstring) of the implementation at the PR head and of the one on
`origin/main`; the regression is recomputed from its refusal keys. The script
reports `regression`, `none`, `first_generation`, `excluded`, `unreadable`,
`stale`, `invalid`, or `missing`, prints a `readiness_check` line, and writes
the verdict file that `regen_gate.py decide --readiness` reads. Stdlib only,
and it exits 0 for every status. See
[Readiness check and the readiness regression](../../docs/workflows/overview.md#readiness-check-and-the-readiness-regression).

### `spec_characteristics_lint.py`
Lint for the closing `## What a good version looks like` section of
`plots/*/specification.md`. Standard library only; it imports the parser from
`regen_gate.py`, so the lint and the gate read the same bullets. CI
(`ci-tests.yml`, "Run Tests") and spec-create run it with the runner's `python3`.

```bash
# Parser contract, blocking: exit 1 on any ::error
python3 -m automation.scripts.spec_characteristics_lint contract --all
# House style, warnings only: exit 0
python3 -m automation.scripts.spec_characteristics_lint style plots/scatter-basic/specification.md
# House style with the hard rules as errors (the backfill): exit 1 on any ::error
python3 -m automation.scripts.spec_characteristics_lint style --strict plots/scatter-basic/specification.md
```

### `review_retest.py`
Review retest harness (stdlib, plus PyYAML for the manifest and Pillow/numpy
for `freeze`'s pixel statistics), driven by `.github/workflows/review-retest.yml`:
`plan` and `bundle` (prep job), `materialize` and `collect` (one review cell,
run from a copy outside the workspace), `report` (aggregate job), plus the
local `validate` (the manifest; `--check-git` the pinned sources,
`--check-renders` every render's canvas from its PNG header, no download),
`gate-report` (production gate records from PR comments), `first-reviews`
(the live review comments of first-generation PRs: score pile at the approval
line, spread between libraries, silent deductions, what each repair gained)
and `freeze` (builds and, with `--execute`, uploads a frozen set). A cell records the
resolved model id or `null`, with the alias apart as `model_alias`. On a
resume, `plan` reuses a cell only when its record matches the arm (set,
harness version, action pin, rules commit, spec source, the cell's model),
and `report` merges exactly the cells `plan` reused. An
overlaid `regen_gate.py` from the rules under test only receives the
`context`, `sanitize-source` and `decide` flags it has had since `02e1a7974`;
the header reset, the characteristic kinds and marker parsing come from the
harness's own copy. How to run it: `docs/workflows/review-retest.md`.

### `review_retest_metrics.py`
The retest's metrics as pure functions (no IO): per-criterion spread and
flips, totals, verdict straddle, weakness-topic agreement (taxonomy
`topics-v1`), named-defect and false-alarm rates, gate calibration and order
bias, arm comparison with a seeded bootstrap, and the gate monitor. Metrics
group by resolved model; a cell whose session named none is grouped as
`unresolved (<alias>)`. Improvement counts follow the gate record: `visible`
never includes a cited permission, which is counted apart.

### `close_issue_if_complete.py`
Closes a spec issue once every supported library is `impl:<lib>:done` or
`:failed`. Shared by `impl-merge.yml` and the kept-regen branch of
`impl-review.yml`.

### `regen_pick_pairs.py`
The pick of `daily-regen.yml`'s pair mode (`REGEN_PAIRS_PER_DAY`, or the
`pairs` input). First the resumes: open implementation PRs whose review or
repair Claude stopped (`ai-review-paused`, `ai-repair-paused`), oldest first,
counted against N; a paused follow-up regeneration (its body's
`**Follow-up of:**` line) is resumed on top of N. Then the oldest (spec, library) pairs across the catalogue,
aged by the newer of their metadata `updated` and their last real attempt (a
merged or closed implementation PR, `regen:kept` included, or a failed
generation's `impl-fail` comment; infrastructure failures and generations
Claude stopped don't count). It skips pairs touched within
`--attempt-window-days` (default 30), pairs with an open implementation PR,
and every pair of a spec whose issue saw activity within `--min-age-hours`.
A returning keep (gate code `regression` or a technical one, `RETURN_CODES`,
read from the kept PR's gate record) holds its pair for the window without
aging it, so the pair returns at its age from before the keep; the second in a
row ages the pair like a plain keep. PyYAML, `gh`, and `regen_gate.py` for the
gate-record grammar. It fails closed: a failed implementation PR listing exits
1, a spec whose comments can't be read sits out the night, and the kept,
gate-record, and issue listings degrade with a warning. The library list comes
from the caller.

```bash
python3 automation/scripts/regen_pick_pairs.py --count 5 --min-age-hours 20 \
  --attempt-window-days 30 --repo OWNER/NAME --libraries "altair bokeh ..."
# writes resume_json, resume_count, pairs_json, specs, specs_json and count to $GITHUB_OUTPUT
```

### `pr_guard.py`
Fail-closed check that a pull request is one of the pipeline's own: from this
repository (`isCrossRepository` exactly `false`, head owner and name this
repository's), opened by `app/github-actions` against `main`, on an
`implementation/<spec-id>/<library>` branch with a registered library, with a
full head SHA and the number that was asked about. `check` takes one
`gh pr view --json` object and prints the checked values or one
`reason=<code>`; `filter` takes a `gh pr list --json` array and prints the
pipeline's own; `spec-id` checks one value for the catalogue's spec id shape.
Standard library only and Python 3.12 syntax: the workflows stage it from their
own commit, or from `main` on a pull-request event ("Stage the pull request
guard"), and run it with whichever `python3` the runner has. The library list
comes from the caller. See
`docs/workflows/overview.md#pull-requests-the-pipeline-acts-on`.

```bash
python3 pr_guard.py check --repo OWNER/NAME --libraries "altair bokeh ..." --number 123 < pr.json
# exit 0 = allowed (number=, spec_id=, library=, branch=, head_sha=), 1 = refused (reason=<code>), 2 = could not run
python3 pr_guard.py filter --repo OWNER/NAME --libraries "altair bokeh ..." < prs.json > own.json
python3 pr_guard.py spec-id scatter-basic   # prints it and exits 0, or exits 1
```

### `pr_tree_check.py`

Fail-closed check that an implementation pull request's head changes only its pair's implementation and metadata file, as regular files, against the merge base with `main`. `impl-review.yml` ("Checkout PR code") and `impl-repair.yml` ("Checkout PR branch") run it from the workflow's own ref, before the head is checked out into the workspace, and stop the job on anything else. Exits 0, 1 (refused, with a `::error::` line), or 2 (a usage error, or git can't compare the two).

```bash
python3 -I automation/scripts/pr_tree_check.py --base origin/main --head <sha> \
  --spec-id scatter-basic --language python --library matplotlib
```

### `workspace_overlay.py`

Gives a workspace that has a pull request's head checked out every file outside `plots/` from the workflow's own ref, because a head cut from an older `main` brings that `main`'s version of the rest. `impl-review.yml` and `impl-repair.yml` run it from their own copy right after the checkout. It compares every file with the ref, refuses files outside `plots/` that the ref neither has nor ignores, and hides what it changed from git, so a commit on the branch holds the pair's files only. `HEAD` stays the head. Run it once, at the top of a fresh checkout: a second run refuses. Exits 0, 1 (with an `::error::` line), or 2 (a usage error). Standard library only. See [Pull requests the pipeline acts on](../../docs/workflows/overview.md#pull-requests-the-pipeline-acts-on).

```bash
python3 -I "$RUNNER_TEMP/regen-tools/workspace_overlay.py" --ref "$GITHUB_SHA"
```

### `session_end.py`

Prints one line about how a generation session ended: whether the branch was pushed, how many commits it has, whether the implementation is missing, new, unchanged or changed, which renders are there, the number of turns, the last tool, and the session's last words (cut and reduced to plain characters). `impl-generate.yml` runs it after every session, because a session that ends without a push otherwise leaves no reason. It decides nothing, writes nothing, and always exits 0. Standard library only.

```bash
python3 -I "$RUNNER_TEMP/session_end.py" --base origin/main --branch implementation/scatter-basic/plotly \
  --impl plots/scatter-basic/implementations/python/plotly.py --execution-file "$EXECUTION_FILE"
```

### `spec_pr_guard.py`
Fail-closed file allowlist for the spec PR that the merge job in `spec-create.yml`
merges: the diff of the PR head against its merge base with `main` may only add or
modify `plots/{spec-id}/specification.md`, `specification.yaml`, and `.gitkeep`
placeholders, as regular 100644 files. Standard library only; the merge job runs it
with the runner's `python3`.

```bash
python3 automation/scripts/spec_pr_guard.py --spec-id scatter-basic --head <40-char sha>
# exit 0 = clean, 1 = violations (one per line), 2 = could not decide
```

## Usage in Workflows

### Option 1: Direct CLI (Recommended)

```yaml
- name: Extract branch info
  id: branch_info
  run: |
    INFO=$(uv run python -m automation.scripts.workflow_cli extract-branch "$BRANCH")
    echo "spec_id=$(echo $INFO | jq -r '.spec_id')" >> $GITHUB_OUTPUT
    echo "library=$(echo $INFO | jq -r '.library')" >> $GITHUB_OUTPUT

- name: Get attempt count
  id: attempts
  run: |
    LABELS=$(gh pr view $PR_NUM --json labels -q '.labels[].name' | tr '\n' ',')
    COUNT=$(uv run python -m automation.scripts.workflow_cli get-attempt-count "$LABELS")
    echo "count=$COUNT" >> $GITHUB_OUTPUT

- name: Update status labels
  run: |
    LABELS=$(gh pr view $PR_NUM --json labels -q '.labels[].name' | tr '\n' ',')
    ARGS=$(uv run python -m automation.scripts.workflow_cli status-transition "$LABELS" "testing")
    if [ -n "$ARGS" ]; then
      gh pr edit $PR_NUM $ARGS
    fi
```

### Option 2: Inline Python

```yaml
- name: Extract sub-issue
  id: sub_issue
  run: |
    SUB_ISSUE=$(uv run python -c "
    from automation.scripts.workflow_utils import extract_sub_issue
    result = extract_sub_issue('''$PR_BODY''')
    print(result if result else '')
    ")
    echo "number=$SUB_ISSUE" >> $GITHUB_OUTPUT
```

## CLI Commands

| Command | Description | Example |
|---------|-------------|---------|
| `extract-branch` | Parse auto branch | `extract-branch auto/scatter-basic/matplotlib` |
| `extract-sub-issue` | Get sub-issue from PR body | `extract-sub-issue "Sub-Issue: #42"` |
| `extract-parent-issue` | Get parent issue | `extract-parent-issue "Parent: #100"` |
| `get-attempt-count` | Count attempts | `get-attempt-count "ai-attempt-1,testing"` |
| `status-transition` | Get label change args | `status-transition "generating" "testing"` |
| `quality-label` | Get quality label | `quality-label 95` |

## Benefits

1. **Testability** - 69 unit tests cover all functions
2. **Consistency** - Same parsing logic across all workflows
3. **Maintainability** - Fix bugs in one place
4. **Documentation** - Clear docstrings and examples
