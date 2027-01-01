# Workflow overview

## How anyplot automation works

anyplot uses GitHub Actions to automate the entire plot lifecycle: from specification creation to implementation generation, quality review, and deployment.

---

## The two main pipelines

### 1. Specification pipeline

```
Issue + [spec-request] label
       |
       v
spec-create.yml
  |-- Creates branch: specification/{spec-id}
  |-- Generates: specification.md + specification.yaml
  |-- Claude opens the PR --> main as claude[bot] (CI runs without a manual approval)
  |-- Posts analysis comment
       |
       v (repository owner adds [approved] label to Issue)
       |
spec-create.yml (merge job)
  |-- Verifies the PR: opened by the Claude app, from specification/{spec-id}
  |   into main, references the issue, changes only the spec files
  |-- Enables auto-merge: GitHub squash-merges once the required checks pass
  |-- Waits up to 15 minutes for the merge to land
  |-- Dispatches sync-postgres.yml
  |-- Adds [spec-ready] label
```

The spec PR is opened by the Claude GitHub App rather than by the workflow's
`GITHUB_TOKEN`. Since GitHub's
[2026-06-11 change](https://github.blog/changelog/2026-06-11-bot-created-pull-requests-can-run-workflows-if-approved/),
workflow runs on a pull request that `GITHUB_TOKEN` opens or updates wait at
`action_required` until someone approves them, so a `GITHUB_TOKEN` spec PR never
got the required checks and could not merge on its own.

The merge job acts only on an `approved` label that the repository owner adds.
It refuses, with a comment on the issue, any PR that fails a check — for
example, one that changes a file outside `plots/{spec-id}/specification.md`,
`specification.yaml`, and the `.gitkeep` placeholders under `implementations/`
and `metadata/`. Don't approve pending workflow runs for such a PR, and don't
merge it by hand. If the merge doesn't land within 15 minutes, the job turns
auto-merge off again and says so on the issue; once the checks are green,
re-run the job or remove and re-add `approved`. GitHub also turns auto-merge off
by itself when another merge lands at the same moment. The job then turns it on
again for the verified head, so to stop a merge while the job is waiting, close
the PR.

#### The "What a good version looks like" section

Every `specification.md` that spec-create writes ends with a
`## What a good version looks like` section: 3-6 one-line bullets that name what
a viewer sees in a good render of that plot type. Each bullet starts with its
kind, and each bullet has one kind:

- `A good version shows:` is an affirmative property. The review deducts points
  when a render misses or violates it, and it's the only kind a regeneration
  can cite as an improvement.
- `Expected, not a defect:` is a permission: something that can look like a
  flaw but is inherent to the type, such as overlapping bubbles in a dense
  bubble chart. The review never penalizes it, and generation never targets it.
  How a good version handles it goes in its own `A good version shows:` bullet.

Every section has at least one bullet of each kind. How the pipeline uses it:

- The AI review (`impl-review.yml`) scores every implementation against this
  section: it never lists something an `Expected, not a defect:` bullet names
  as a weakness, and it deducts when an `A good version shows:` property is
  missing. When a spec has no section, the review infers the same from
  Description, Data, and Notes.
- Generation and repair build toward the `A good version shows:` bullets and
  decline review weaknesses that contradict the section.
- The daily spec polish (`daily-regen.yml`) never adds, edits, or removes the
  section.
- The Postgres sync doesn't store the section, so the website doesn't show it.
- CI checks the section on every PR and every push to `main`. The "Run Tests"
  job runs `automation/scripts/spec_characteristics_lint.py`: `contract` over
  every spec, which blocks, and `style` over the changed specs, which only
  warns. A spec PR whose section fails the contract can't merge: fix the
  section on the branch, then remove and re-add `approved`.

The regen gate numbers the bullets `C1`..`Cn` in document order and never
compares these ids across PRs. Append new bullets at the end, and edit a
section only when no regeneration PR for that spec is open.

On a `-basic` spec, the `A good version shows:` bullet that sets the basic
variant's scope names reference lines, highlights, and callouts, as excluded
or, where the Notes allow them, as allowed. The review and regeneration read
that list as complete, so a layer the bullet leaves out reads as permitted. The
style lint warns (W7) when one of the three is missing.

When you review a spec PR before adding `approved`, check this section too: it
must describe the plot type rather than generic ideals such as "no overlap",
contain no numeric thresholds, and not contradict Description, Data, or Notes.

Settle two more things before you approve, because each one costs up to 15
implementations a correction later:

- A place that two people would draw differently, with both of them following
  the spec. Add the half sentence that decides it, or say that both are right.
- A layout that is likely to lose points although it follows the spec, for
  example long group names under narrow bars.

spec-create rereads its own text for both, but it doesn't see a render, so a
second look pays off for diagrams made of lines and text.

### 2. Report pipeline

See [Report Issues](report-issue.md) for details.

One unified template: **report-plot-issue.yml** - Report any plot problem (spec or implementation)

```
User reports issue (from anyplot.ai or GitHub)
       |
       v (report-pending label auto-added)
       |
report-validate.yml
  |-- Validates spec/impl exists
  |-- AI analyzes the issue
  |-- Posts structured analysis comment
  |-- Updates labels: report-validated + category:*
       |
       v
Ready for maintainer review (fix manually)
```

### 3. Implementation pipeline

```
Issue + [generate:{library}] label  OR  workflow_dispatch
       |
       v
impl-generate.yml
  |-- Creates branch: implementation/{spec-id}/{library}
  |-- First implementation: picks the library's example field (core/example_field.py), such as transport or
  |     health; the example data comes from it, so the libraries of a plot type show different examples
  |-- R: prepares the R checks (venv, grammars, launcher) for the session's Step 3c
  |-- Python: copies the agent chat's validator for the session's readiness self-check
  |-- AI generates code (every language: contract self-check of the source, Step 2b;
  |     Python: adaptability and readiness self-check, Step 3c; R: adaptability self-check, Step 3c;
  |     every language: visual self-check of both renders with the review's questions
  |     and a computed check of the plot's own claims, Step 4; results in the commit
  |     body's "Visual self-check:" and "Contract self-check:" lines)
  |     or, with source_ref, takes the file from that ref and renders it (adopt mode)
  |-- Fails if the pushed branch doesn't carry the workspace's implementation file, or the commit changes a dependency file
  |-- Creates metadata/{language}/{library}.yaml (initial)
  |-- Python: adaptability smoke run, plus the predecessor's render on a regeneration (record-only)
  |-- Python: readiness scan against the predecessor (record-only)
  |-- Tests execution
  |-- Uploads preview to GCS staging, then render.sha256 last; the run fails if it can't stage the hash (adaptability records under an adapt/ prefix, never promoted)
  |-- Creates PR --> main
       |
       v
impl-review.yml
  |-- Refuses a PR head that changes more than its pair's implementation and metadata file (pr_tree_check.py, before the checkout)
  |-- Takes every file outside plots/ from its own ref after the checkout (workspace_overlay.py)
  |-- Checks the staged render.sha256 against the PR head (only a match lets the review run)
  |-- Checks that both theme renders sit on the same canonical canvas (a miss forces VQ-05 to 0)
  |-- Checks the file's static contract: title, theme, save target, colours, colormaps (record-only)
  |-- Python: adaptability check of the PR's file and its predecessor (record-only)
  |-- Python: readiness check, its own scan of the PR head and main (the staged record as a keep-only fallback)
  |-- AI evaluates code + image
  |-- Posts review comment with score
  |-- Updates metadata/{language}/{library}.yaml (quality_score, review feedback)
  |-- Adds [quality:XX] label
       |
       |-- Meet Threshold --> [ai-approved] --> impl-merge.yml
       |                                        |-- Refuses a PR that changes a dependency file
       |                                        |-- Squash merge
       |                                        |-- Promotes GCS: staging --> production, with the code hash on every picture (fails loudly on missing renders)
       |                                        |-- Triggers sync-postgres.yml
       |
       |-- Below Threshold --> [ai-rejected] --> impl-repair.yml (max 4 attempts)
       |                                       |-- Reads AI feedback
       |                                       |-- Fixes implementation (Python: the same self-checks, Step 5b)
       |                                       |-- Fails without a pushed code change or without both renders
       |                                       |-- Python: reruns the adaptability smoke run (record-only)
       |                                       |-- Python: readiness scan against the predecessor (record-only)
       |                                       |-- Stages the repaired renders, then render.sha256 last (fatal)
       |                                       |-- Re-triggers impl-review.yml
       |
       |-- Regeneration (implementation already on main) --> regen gate, one review, no repair
                |-- Replace --> [regen:improved] (+ [regen:adapt] or [regen:adapt-overruled]) + [ai-approved] --> impl-merge.yml
                |-- Keep    --> (+ [regen:adapt-overruled]) [regen:kept] --> PR closed, live code and GCS unchanged
                                   |-- Stored review <-- re-score: [review-writeback] PR --> impl-merge.yml (writeback job)
```

#### Adaptability steps (record-only)

Implementations in every language (Python, R, Julia and JavaScript) follow the Data block convention of [Adaptable catalogue code](../concepts/adaptable-code.md). These steps measure it. None of them fails a run, and the reviewer never sees their output:

| Workflow | Step | What it does |
|---|---|---|
| `impl-generate.yml` | Prepare the R checks | R only. Builds a venv of the `r-checks` dependency group exactly as `uv.lock` pins it, fetches the tree-sitter grammars, and writes the launcher `/tmp/anyplot-r-checks/r-check form\|smoke` from a bare tree of the workflow's ref; the generator's Step 3c runs it. |
| `impl-generate.yml` | Prepare the Julia checks | Julia only. The same with the launcher `/tmp/anyplot-julia-checks/julia-check form\|smoke`, from a venv of the same `r-checks` group; its tree also carries `Project.toml` and `Manifest.toml`, so the smoke run's Julia resolves the packages "Setup Julia + Makie" instantiated. |
| `impl-generate.yml` | Prepare the JavaScript checks | JavaScript only, for all five libraries. The same with the launcher `/tmp/anyplot-js-checks/js-check form\|smoke`, from a venv of the same `r-checks` group; its tree also carries the workflow ref's `automation/js-render/render.mjs` and a `node_modules` link to the packages "Setup Node + browser render harness" installed, so a smoke render is the same render as the implementation's own. |
| `impl-generate.yml` | Adaptability smoke run (record-only) | Runs the new source on perturbed tables (`core/smoke_run.py run`). On a regeneration it also renders the predecessor next to the new source in the same runner (`pair`) and runs the smoke run on it. It records the results under `$RUNNER_TEMP/adapt` without gating. |
| `impl-generate.yml` | Adaptability smoke run (R, record-only) | The same for R with `agents/anyplot/code/profiles/r/smoke.py`, in the prepared venv but from a fresh copy of the workflow's ref. |
| `impl-generate.yml` | Adaptability smoke run (Julia, record-only) | The same for Julia with `agents/anyplot/code/profiles/julia/smoke.py`, which runs all tables of one file in one Julia process (`pair` gives each side its own). |
| `impl-generate.yml` | Adaptability smoke run (JavaScript, record-only) | The same for JavaScript with `agents/anyplot/code/profiles/javascript/smoke.py`, which hands each table in as the agent chat does, renders it in a fresh `render.mjs` process, and renders the file once more in a second time zone. Without the module in the workflow's ref, it stages nothing. |
| `impl-generate.yml` | Upload to GCS Staging | Clears `staging/{spec}/{language}/{library}/adapt/` and stages this run's smoke results, pair record, raw pair renders, and the generator's self-check log there. They're never promoted, but like every object in the bucket they're publicly readable. |
| `impl-repair.yml` | Adaptability smoke run (record-only) | Reruns the smoke run on the repaired Python file. R has none here: a gated regeneration never enters repair, and a staged R smoke run of the code before the repair reads as stale. |
| `impl-repair.yml` | Upload repaired plot to GCS staging | Replaces `adapt/new-smoke.json` and `adapt/readiness.json`, or removes the stale one when the repair run wrote none. |
| `impl-review.yml` | Set up Python | Pins the job's `python3` to `.python-version`, which the regen tools and the checker mirror need to parse PEP 758 `except A, B:`. |
| `impl-review.yml` | Prepare the R form check | R only. A venv with only the two tree-sitter packages at the versions `uv.lock` pins, the grammars, and a bare tree of the workflow's ref; without it an R record reads `error` and the route stays closed. |
| `impl-review.yml` | Prepare the Julia form check | Julia only. The same slim venv for the Julia form check, in its own directory. |
| `impl-review.yml` | Prepare the JavaScript form check | JavaScript only. The same slim venv for the JavaScript form check, in its own directory. |
| `impl-review.yml` | Adaptability check (record-only) | Runs the workflow-ref checker mirror on the PR's Python file, or the language's form check on its R, Julia or JavaScript file, and, on a regeneration, on its predecessor. It combines each with the staged smoke run into `/tmp/anyplot-adapt-new.json` and `/tmp/anyplot-adapt-prev.json`, asks the gate whether the adapt route holds (`regen_gate.py adapt-route`), and skips the review only when the route holds and the owner's `ADAPT_REVIEW_FREE` switch is on. |
| `impl-review.yml` | Add carried quality score label | On a review-free adapt merge, labels the PR with the stored score that carries over. |

`impl-merge.yml` promotes only the `plot-*` files from staging, so `adapt/` never reaches production; its cleanup removes `adapt/` with the rest of staging.

#### Page check

The review judges the picture, so it can't see an interactive page whose hover is silent, shows `undefined`, or throws. For the ten interactive libraries, the generation session (Step 3d) and the repair session (Step 5c) therefore run `automation/scripts/page_check.mjs` on `plot-light.html`. It opens the page in Chromium, hovers up to 90 marks and places picked from the picture, reads what appears, clicks the legend, and prints one line per finding. The session fixes what it can in two runs and names the rest in the commit body (`Page self-check:`). What only might be a fault, such as a missing map tile or a legend click without an effect, is tagged `(advisory)` and doesn't count. A page that hangs ends the check after 110 seconds with exit code 2. The check never fails a run, and neither the review nor the regen gate reads its result. A regeneration therefore brings a new hover to the site only when something else carries it past the [regen gate](#regen-gate-regenerations): a visible improvement, or a change request that named the hover.

"Prepare the page check" copies the script from the workflow's own ref to `/tmp/anyplot-page-check` and links the installed packages next to it. The Python libraries render without Node, so "Setup Node for the page check" installs it for them. When either step fails, the session reports the check as not run. To run it yourself, use the Node setup of the render harness ([Development](../development.md)):

```bash
node automation/scripts/page_check.mjs path/to/plot-light.html --library=plotly
```

`agents/renderer/page_probe.mjs` looks similar and answers another question: whether a page of the agent chat stays inside its sandbox.

#### Readiness scan (record-only)

The agent chat adapts a catalogue file only when its validator accepts the file: the SECURITY profile, the theme block, and the save target (`agents/anyplot/code/readiness.py`). A regeneration or a repair can add a construct the validator refuses. The render then gets better while the pair stops working in the chat. `impl-generate.yml` and `impl-repair.yml` therefore run "Readiness scan (record-only)" right after the smoke run, for Python implementations.

The step copies the validator from the workflow's own ref as a bare tree: `agents/anyplot/code`, the two schema modules it imports, and `core/`, plus `readiness_record.py` for the two hashes. The step writes empty `agents/__init__.py` files into the tree, so the tree needs nothing that the real ones may import. It doesn't leave them out: without any, `agents` would be a namespace package, and a regular `agents` package elsewhere on the import path would win the import. The script also stops when a validator module comes from outside its own tree. It then runs `automation/scripts/readiness_scan.py` on the new file and on the implementation on `main`. The script reads both files and never runs them.

A refusal key names why the validator blocks a file: `security:<rule>` for every rule of the SECURITY profile the file breaks, and the reason's category otherwise, such as `no-theme` or `savefig-target`. The verdict compares the keys of both files:

| Verdict | Meaning |
|---|---|
| `regression` | The new file is refused for a key the predecessor wasn't refused for. A predecessor the chat accepted has no key, so every key of the new file counts. |
| `none` | The new file adds no key. It may have fewer than before. |
| `first_generation` | `main` holds no predecessor. |
| `excluded` | A map spec. The chat refuses those whatever the code holds. |
| `unreadable` | No new file, or a library without a Python profile. |

The step prints one `readiness_scan` line, a warning for a regression and a notice otherwise, and writes a `**Readiness (record-only):**` line to the job summary. The record goes to `adapt/readiness.json` in staging, beside the smoke run. It holds identifiers and counts only, never code: for each file its status, its keys, and how often each SECURITY rule fires. The verdict compares keys, so a rule that fires more often than before is no regression; the count is there for a later reading. The record also names the hash of both scanned files (`new_sha256`, `prev_sha256`): the source without its leading header (a Python docstring, an R block of `#'` lines, for a Julia file the leading run of `#` comment lines, or for a JavaScript file the `//` header blocks that `impl_header.replace_js_header` replaces, keeping `//#` directives), the rule the adaptability records use. `impl-review.yml` rewrites that header when it stores a review, and the validator never reads it. The step never fails the job; `impl-review.yml` reads the record (see the next section).

The scan covers Python only. The profiles of R, Julia, and JavaScript need tree-sitter grammars; an R job of `impl-generate.yml` now fetches them for the R checks, but no readiness scan of R files is built yet.

On the six regenerations of 2026-11-11 the scan finds two regressions. `surface-basic` in altair went from accepted to refused (`security:banned-attribute`), and `surface-basic` in pygal traded `security:banned-import` for `security:banned-attribute` and `security:banned-keyword`. The other four added nothing, and two of those moved from coupled to clean.

#### Readiness self-check

The scan runs after the session, so the session can't react to what it finds. For Python, the generating session therefore checks its own file with the same validator before it commits (Step 3c of `impl-generate-claude.md`), and the repairing session does the same in Step 5b of `impl-repair-claude.md`:

1. Right before the session, "Prepare the readiness self-check" copies the same bare tree from the workflow's ref to `/tmp/anyplot-readiness`, with the same empty `agents/__init__.py` files. Adopt mode starts no session and skips the step.
2. The session runs `readiness_scan.py check` on its file from that copy. The command prints every refusal in the validator's own words: with its hint (`→ …`) where the validator gives one, and with the line of the file as the session wrote it, although the validator reads the normalised text. A last line gives the verdict: `readiness: accepted`, `refused (<keys>)`, `excluded` for a map spec, or `not run` with the reason. It exits 0 when there's nothing to fix, 1 on a refusal, and 2 when the check itself can't run (its copy is missing or broken, or the path names no file), and it writes nothing. A normaliser or validator that fails on the file is a refusal (exit 1), because the scan records it as a refusal key too, and so is a file that isn't UTF-8 text, which the chat can't read.
3. The session removes every refusal it can remove without making the plot worse, within the three attempts of the adaptability self-check, and writes a `Readiness self-check:` line into the commit body. A refusal the spec needs stays and is named there: a 3D trace in plotly draws with WebGL, which the chat's renderer lacks. Every other refusal is removed. An example dataset (a `sklearn.datasets` toy loader or generator, which is built-in data, or `sns.load_dataset`, which downloads its CSV) is no refusal: the check accepts these files when the rest of the file passes, because the chat never runs the original and replaces the data before anything runs (owner decision of 2026-11-23), and the session never swaps the data scenario or writes the dataset out because of the check.

The check and the scan take one path through the validator, so the check accepts a file exactly when the scan records no refusal key for it. The check decides nothing. The session can write anywhere on the runner, its copy included, so "Readiness scan (record-only)" never reads that copy: it makes its own from the workflow's ref after the session. Tests pin that its script names no path of the session's copy and reads no variable another step could set. A missing or broken copy only makes the session report the check as not run, and the adaptability self-check goes on without it. The regen gate stays the only thing that decides.

The scan's own copy still comes from the workspace's `.git` and runs with the workspace's `.venv` interpreter, both of which the session could change. That predates the self-check and is unchanged by it.

#### Readiness check and the readiness regression

`impl-review.yml` runs "Readiness check" for Python implementations, right after the adaptability check has downloaded staging's `adapt/` folder. The step scans the implementation at the PR head and the file on `origin/main` itself with `readiness_scan.py`, before any model session of the job runs. The validator tree and the pydantic pin come from the workflow's own ref ("Checkout PR code"), and "Prepare the readiness scan" installs that pydantic into a venv of its own; both run isolated from the PR head in the workspace. The step then runs `automation/scripts/readiness_record.py`, the copy from the workflow's own ref, on its own record. A scan that starts on this code and doesn't finish within 90 seconds, or crashes, keeps the live implementation (`regression` for `error:scan-failed`), since the code under review can cause that. When the scan can't run at all (no interpreter, a failed copy), the step reads the staged `adapt/readiness.json` with `--keep-only`: only a `regression` from it is written, because the staged record comes from the generate or repair runner, where a model session had a shell, so it may keep the live implementation but never let a new one in. A record counts only when it is about the code under review:

- It's the scanner's record: its version, this spec and library, identifiers only.
- `new_sha256` is the code hash of the implementation at the PR head, and `prev_sha256` that of the file on `origin/main`. The hash leaves the header out, so a re-review after the review's own header commit still finds its record.
- The regression is recomputed from the two sides' refusal keys. The record's own verdict is never read.

The step reports one status:

| Status | Meaning |
|---|---|
| `regression`, `none`, `first_generation`, `excluded`, `unreadable` | As in the scan, for a record that passed the three checks. |
| `stale` | The record is of other code than the PR head or the file on `main`: a push after the scan, or a `main` that moved. |
| `invalid` | The file isn't a record this reader knows. |
| `missing` | No record is staged. |

It prints one `readiness_check` line, a warning for a regression and a notice otherwise, writes a `**Readiness check:**` line to the job summary, and leaves the verdict in `$RUNNER_TEMP/readiness-verdict.json`, outside the reviewer's reads. The step never fails the job.

On a gated regeneration the regen gate reads that verdict (`regen_gate.py decide --readiness`). When it is `regression`, a merge becomes a keep with the code `readiness_regression`: the live implementation stays, because the chat could adapt the pair before and couldn't after. Every other status changes nothing, so a lost upload, a stale or malformed record, and a scan that couldn't run never refuse a regeneration. The PR comment gets a `**Readiness:**` line that names the refusal keys, and the gate record a `readiness` block.

A first generation, a forced regeneration, and the repair loop have no regen gate. There the status is a record only.

In the first 24 scanned regenerations (2026-11-12 to 2026-11-15) three were regressions: two in altair (`security:banned-attribute`) and one in pygal (`security:banned-keyword`, `security:banned-statement`). Two of them merged before this gate existed: `shap-waterfall` in altair (#13075, a `.format` call) and `histogram-2d` in pygal (#13105).

#### Renders tied to their code

The review must score renders of the code it reviews. The catalogue audit of 2026-11-08 traced 50 findings to renders that didn't come from the merged code: repairs that staged new renders without pushing a code change, and a regeneration that committed the live implementation under the generator's renders when its branch was never pushed. Two kinds of checks close that gap.

The gates fail the run:

| Workflow | Step | Fails when |
|---|---|---|
| `impl-generate.yml` | Create library metadata file | The implementation branch doesn't exist on origin, doesn't carry the implementation file, or carries a file that differs from the one in the workspace. The step used to check out `origin/main` when the branch was missing, which put a regeneration's renders under the live implementation. A branch that an earlier run left behind fails the comparison, because it carries that run's code. The `session-end` line of "Say how the session ended", one step earlier, says what the session left behind (`session_end.py`). |
| `impl-repair.yml` | Check the repair's push | The pushed branch has no change to the implementation file since the head the repair started from, or the file in the workspace differs from the pushed one. |
| `impl-repair.yml` | Process repaired image | `plot-light.png` or `plot-dark.png` is missing. The step used to exit 0, so the review scored the previous renders against the repaired code. |

A failed repair gate takes the ordinary crash path ("Handle repair failure"): `ai-rejected` comes back, the attempt is retried once, and the PR comment names the gate.

The render hash ties the staged renders to the code under review, and only a match lets the review run. `impl-generate.yml` and `impl-repair.yml` stage `render.sha256` beside the PNGs (`automation/scripts/render_hash.py`). The file holds two hashes of the implementation the renders came from:

- **The render hash** is the sha256 of the file with its `Quality:` header line reset to `pending` (`regen_gate.reset_header_score`, the rewrite `sanitize-source --pending` makes). The generator's own header score and the pipeline's reset to `pending` therefore never change it.
- **The code hash** is the sha256 of the file without its header, with the score reset the same way. The review's own header commit rewrites the whole generated header (first line, library version, date, score), so after that commit the head has another render hash although no line of code changed. The code hash leaves out exactly the block that the header writer replaces: the leading docstring in Python, the leading `#'` lines in R, the leading `#` lines in Julia, and the `// anyplot.ai` header block in JavaScript. A JavaScript file's `//#` directives aren't header: the render harness reads them, so they count. Line endings and blank lines around the code don't count. The score is reset first because impl-generate commits the file with `Quality: pending` after it staged the hash: in a file whose score line sits outside that block, such as one that starts with a shebang, the number would otherwise count on one side only.

impl-generate hashes the file as the generator left it in the workspace, before the checkout of the pushed branch; impl-repair hashes the file its push gate just checked. Both pass the language to the writer, which fails without a known one, so a file never holds one hash only. The object isn't named `plot-*`, so neither the review's download nor the promotion copies it; the promotion reads the code hash out of it and puts it [on the pictures](#the-fingerprint-on-the-live-pictures). Like every object in the bucket it's publicly readable while it's staged; it's the hash of code that's public anyway.

Both upload steps remove an earlier `render.sha256` before the new renders arrive. The step after them, "Stage the render hash", writes the new one last, with five upload attempts over about 100 seconds, and it's fatal: a run that can't stage the hash fails before it hands its PR to the review, because the review stops on renders without one. The failure is classed as a storage failure, like a failed render upload:

- **In impl-generate**, "Handle generation failure" classes it as an infrastructure failure. The pair is generated again without spending one of its three attempts, up to five infrastructure failures in 12 hours, and it's never marked `impl:{library}:failed` for it. The retry replaces the branch, which closes the PR the failed run had opened. At the fifth infrastructure failure in 12 hours, or in a run without an issue number, no retry runs: the PR stays open without a hash, and a review that the watchdog starts for it later stops on `missing`.
- **In impl-repair**, it takes the repair's ordinary crash path ("Handle repair failure"): `ai-rejected` comes back, the attempt is retried once, and the PR comment names the hash. That retry is a full repair: the first run's push has landed, so the retry starts from the repaired file and passes "Check the repair's push" only when it changes that file again. The long upload retry is there to keep this path rare.

Both removals are best effort, and nothing rests on them. A hash of other code can stay beside this run's renders only when both fail too, the one before the upload and the one after the failed write. A review of such a PR still compares that hash with the PR head: the hash of other code reads `mismatch` and stops the review, although the renders are this run's, and only the hash of the very code at the head lets the review run. The review's download of the hash gets three attempts, so one failed read doesn't turn into `unreadable`.

Both workflows also write a `**Render freshness:**` line to the job summary, `fresh` or `stale` with the PNGs it names, and a `render_freshness status=stale` warning when a PNG is older than the implementation file. A stale render was made before the file was last written; the check compares modification times, so the bytes may or may not have changed. The generator and the repair format the file after they render it, so the line records how often a write follows the render. It doesn't fail the run, and impl-generate leaves it out when the workspace holds no render.

`impl-review.yml` runs "Check the render hash" right after it downloads the renders. It compares the staged file with the file at the PR head and reports one of four results in the job summary:

| Result | Meaning | PR comment | Review |
|---|---|---|---|
| `match` | The staged renders come from the code under review: the render hash fits, or the code hash fits and only the header differs. | None | Runs |
| `mismatch` | Neither hash fits: the renders were made from other code. | Yes | Stops |
| `missing` | Staging has no `render.sha256`. | Yes | Stops |
| `unreadable` | The hash file holds no hash, the file at the head couldn't be read, or the download of the hash failed three times. | Yes | Stops |

Only a `match` lets the review run. Every other result stops it and names its cause in the `cause` output:

| Cause | Result | What it means |
|---|---|---|
| `mismatch` | `mismatch` | The renders were made from other code. That holds for a hash file without a readable code hash too, such as a file with one line: every render path has written both hashes since the code hash exists, so such a file is left from an older run or was changed afterwards. It can still match by its render hash. |
| `missing` | `missing` | Every render path writes the hash last and fails its run when it can't, so no finished run stands behind the renders. The run that staged them failed or was cancelled before it wrote the hash, they're left from an earlier run or were put there by hand, or nothing is staged at all. |
| `content` | `unreadable` | The file is there but holds no sha256. |
| `head` | `unreadable` | The implementation at the PR head couldn't be read. |
| `fetch` | `unreadable` | The download of the hash failed three times. That is a failure of the storage, not a finding about the renders, so the check also writes `retry=true`. |

The comment starts with `<!-- render-hash:v2 status=… cause=… head=… -->`, and a PR gets it once per status, cause and head: a re-review or a resumed review of the same head posts nothing new. The log has one line per check. A match writes the notice `render_hash status=match sha256=… head=… via=… form=…`, where `via` names the hash that fit (`file` or `code`). Every other result writes the warning `render_hash status=… head=… form=… stop=true cause=… retry=…`.

The check itself never fails the review. If it crashes, it writes no output and the review runs: a broken check must not stop every review.

#### What a stop does

The step "Stop on the render hash" runs when the check reports `stop=true`. The review doesn't run: nothing is scored, and no header is committed. What happens to the PR depends on what it is and on the cause:

- **A first generation**, including the re-review after a repair, gets the label `ai-render-unverified` and stays open. The review run ends as failed once the label is on, like every other end of the review without a verdict, so the run list shows the stop; nothing acts on that failure. No workflow picks the PR up again by itself: the watchdog rescues nothing that carries the label and reports the PR on every scan. A later review of the same PR, such as a manual re-run, checks the hash again and removes the label only when that check reads `match`. Any other result then, or a check that didn't run, leaves the label on: none of them shows that the renders now come from this code.
- **A first generation whose hash couldn't be downloaded** (`retry=true`) gets `ai-review-failed` instead, the label of a review that failed, and its run ends as failed too. The watchdog starts that review again once, at its next scan within six hours. The PR isn't parked, because nothing was found out about its renders. The stop draws on the one rescue the watchdog gives a PR in its life, like every other failed review: for a PR that already carries `ai-review-rescued`, the watchdog only reports it, and the step says that the review must be started by hand (`gh workflow run impl-review.yml -f pr_number=<number>`). A PR that is already parked with `ai-render-unverified`, where someone started the review by hand, gets no second label and stays parked.
- **A forced regeneration** (`regen:forced`: dispatched with `regen_gate=false` or in adopt mode) takes the same path as a first generation, as its review does.
- **A gated regeneration** gets no label, whatever the cause. The regen gate keeps the live implementation, with the code `render_mismatch` for a mismatch and `render_unverified` for every other cause, and the keep path closes the PR like every other keep: `regen:kept`, the comment with the gate record, no re-score of the live implementation. The run ends as successful, because a keep is a verdict. Both keeps are returning ones, so the pair comes back after the attempt window (see [Daily regeneration modes](#daily-regeneration-modes)). A failed download is a keep here as well: the watchdog only flags a regeneration's failed review, and its open PR would hold the pair.

A parked PR never gets `ai-review-failed`: the watchdog would re-review the same staging, and after a repair it would run the repair again. If the label can't be added, the review still doesn't run, but the watchdog then treats the PR like any other stalled one. If the PR's labels can't be read after a failed download, the step adds `ai-review-failed` as for a PR that is neither parked nor rescued.

To continue a stopped PR, generate the pair again the way the PR was made. For a plain generation:

```bash
gh workflow run bulk-generate.yml -f specification_id=<spec-id> -f library=<library>
```

`impl-generate.yml` deletes the pair's branch before it creates it anew, so the run closes the stopped PR and opens a new one with its own renders and review. The check's comment on the stopped PR gives the same command.

That command generates the file anew, and for a pair that is live on `main` the regen gate decides. A forced or adopted PR needs its own inputs again, which its description names: add `-f regen_gate=false`, or `-f source_ref=<ref>` with `-f source_model=<model>` (see [Adopt implementations from a branch](#adopt-implementations-from-a-branch)).

`scripts/migrate_render_and_upload.py`, the manual re-render that promotes straight from staging, copies only the `plot-*` objects, as `impl-merge.yml` does, so a staged `render.sha256` or `adapt/` record never reaches production. It puts the hash of the code it rendered on the pictures itself.

A re-review of the same staging after the review's header commit, such as a manual re-run, reads `match` through the code hash (`via=code`). A repair renders after that commit, so its render hash already covers the rewritten header.

#### Canvas gate

Every render must be 3200 × 1800 (landscape) or 2400 × 2400 (square), within 16 px. `impl-review.yml` checks that in "Canvas dimension gate", before the review, on both theme renders: `plot-light.png` and `plot-dark.png` must each sit on a canonical canvas, and both on the same one. The JavaScript libraries get the same check: their render harness owns the pixels, so only the repair hint differs.

When a render misses, the step writes one defect line per render that missed to `/tmp/anyplot-canvas-gate.txt`. A line for a render that drifted names its actual size, the target, the signed delta, and the likely cause. A line for a dark render that doesn't open says so, with the error, and names the light render's size. The render tag says which render failed:

| Render tag | When |
|---|---|
| `(both)` | Both renders drifted to the same size. This is the line the gate wrote before it read the dark render. |
| `(light)` | Only the light render drifted, or the two drifted to different sizes. |
| `(dark)` | The dark render drifted, sits on the other canvas than the light render, or doesn't open. |

The target in a line is the closest canonical canvas, with two exceptions:

- When the light render drifted and the dark render sits on a canonical canvas, that canvas is the target both share. The light line then aims at it, and the dark render gets no line. A light render far off its canvas, such as one at half scale, can be closer to the other canvas, which would send the repair the wrong way.
- When the dark render is closer to the other canvas than the light render, in any other case, its `(dark)` line says it isn't on the canvas of `plot-light.png` and measures its delta to the light render's target. A dark render at 2400 × 2400 beside a light render at 3200 × 1800 gets a delta of −800 × +600.

The review copies every line into its weaknesses and sets VQ-05 to 0. A first generation then goes to repair; a regeneration is kept with the code `canvas_failed`.

A dark render that doesn't open fails the gate without failing the job: `impl-generate.yml` never stages a pair without both renders, so such a render is a defect of the run, and only the verdict step can send the PR to repair. A light render that doesn't open stops the step and fails the job. A missing render of either theme never reaches the gate, because "Verify both theme renders exist" stops the job first. The gate still names a missing dark render in a `(dark)` line instead of crashing.

The step prints one notice line, which `automation/scripts/canvas_gate_report.py` reads:

```text
canvas_gate library=plotly status=fail actual=3200x1800 target=3200x1800 delta=+0x+0 attempt=1 light=pass dark=fail dark_actual=3000x1800 dark_target=3200x1800 dark_delta=-200x+0 same_target=yes
```

`status` is the verdict on both renders. `actual`, `target`, and `delta` are the light render's own measurement against its closest canvas, as before. After `attempt` come:

- `light`: the light render's own verdict, `pass` or `fail`.
- `dark`: the dark render's own verdict against its closest canvas: `pass`, `fail`, `missing`, or `unreadable`.
- `dark_actual`, `dark_target`, and `dark_delta`: the dark render's measurement, only when it opened.
- `same_target`: `yes` when both renders are closest to the same canvas, only when the dark render opened.

On 2026-11-20, the production renders of all 4,863 pairs agreed: no pair had its light render on a canvas and its dark render off it or on the other one. The 899 pairs whose renders are off the canvas, mostly the older 4800 × 2700 and 3600 × 3600 sizes, are off in both themes.

#### Contract check (record-only)

The generator prompt mandates a few things that show in the source without running it. `impl-review.yml` runs "Contract check (record-only)" right after the canvas gate, for every language. The step runs `automation/scripts/contract_check.py`, the copy from the workflow's own ref, on the implementation at the PR head and, when `main` holds the file, on its predecessor.

Each rule is a text pattern over the code. It says what the code contains, not what the render shows.

| Rule | The file breaks it when |
|---|---|
| `title` | The code lacks the title tail `{language} · {library} · anyplot.ai`, or never names the spec id outside the header. |
| `theme` | The code never names `ANYPLOT_THEME`. In JavaScript, it names neither `ANYPLOT_THEME` nor `ANYPLOT_TOKENS`, the two globals of the render harness. |
| `save` | The code builds no file name from `plot-` and a theme value, or it names a bare `plot.png`, `plot.html`, or `plot.svg`. JavaScript is exempt, because the render harness saves. |
| `legacy-colour` | The code holds a brand hex of an earlier palette: Python blue `#306998` and yellow `#FFD43B`, or one of the variant-D hexes that `prompts/quality-criteria.md` lists under VQ-07. |
| `retired-ramp` | The code holds a stop of a continuous ramp that the style guide has replaced: `#002850`, `#00573D` or `#007755`, the ends of the per-theme ramps before they turned in hue. In JavaScript, reading the harness tokens `t.seq` or `t.div` counts too; `render.mjs` keeps them so that old files still render. A regeneration tends to copy its predecessor's ramp, and the advisory `palette` rule lets it keep one with any reason. |
| `colormap` | A named library colormap, such as `viridis` or `Blues`, sits in a colormap position. Only the two Imprint colormaps are allowed. |
| `palette` | The code holds a six-digit hex that is neither an Imprint colour, nor an anchor, nor a theme token of `prompts/default-style-guide.md`. |
| `tile-source` | The code loads map tiles from a provider that "Map sources" in `prompts/plot-generator.md` excludes: by its host, by a built-in style or provider name such as `carto-positron`, or as the library's default. A credit or a label that only names the provider doesn't count. This rule decides more than the record: see [Tile source check](#tile-source-check). |
| `small-text` | A font size written as a number is below 90 % of the library's tick-label size in "Text Sizes" of `prompts/default-style-guide.md`, which is also the review's reference for annotations. Sizes that the library prompt gives itself, such as pygal's value labels, don't count, and a size in a name, in an expression or in a unit such as `rem` isn't judged. |
| `unused-name` | A name bound at the top level is never read, such as a palette or a theme token copied from the template. A column constant with a `# role:` comment is exempt, because the Data block convention asks for it, and so is a name whose statement calls anything, which may draw. An unused import isn't judged. |
| `drawing-functions` | In JavaScript, the file's named functions hold more than 40 lines of its drawing together. What CQ-01 exempts doesn't count: a MUI X component or a function that reads the chart's hooks, a Chart.js plugin, an ECharts `renderItem`, and a function that computes without drawing. Python files have the function rule of `core/adaptability.py`. |

Then one rule per setting that a library prompt states as mandatory, as a hard rule, or as forbidden, where the source shows it. Each rule applies to its library only and carries the prompt's own words, which a unit test keeps in the prompt:

| Rule | Library | The file breaks it when |
|---|---|---|
| `bokeh-page-paint` | bokeh | The file takes a browser screenshot but never paints the page in the page colour, so a light line runs along the top and left edge of the PNG. A style property set from a script and CSS written into the saved HTML both count. |
| `bokeh-toolbar` | bokeh | The figure keeps its toolbar (`toolbar_location=None` as a keyword or as a key of a keyword dict). |
| `pygal-tick-sizes` | pygal | The style sets only one of `label_font_size` and `major_label_font_size`, or the two to different numbers. A name the code assigns a number, with or without a type, counts as that number, and a key of a dict passed as `Style(**kw)` counts like a keyword. |
| `pygal-grid-colour` | pygal | A chart that draws guide lines leaves `guide_stroke_color` or `major_guide_stroke_color` at pygal's black. Pie, treemap, gauge and funnel charts and the world maps draw none, whether the file calls `pygal.Pie(`, an alias of the module, or a name it imports from `pygal`. |
| `altair-autosize` | altair | A single or layered chart doesn't fit its size with `autosize` type `fit`, as a keyword or as the first argument of `alt.AutoSizeParams`. Compound charts can't fit and are exempt: the concat, facet and repeat calls, a row, column or facet channel, and `\|` or `&` next to a name bound to a chart. A pandas mask is no composition. A chart composed out of a list or by a function, such as `functools.reduce(operator.or_, charts)`, isn't recognised as compound. |
| `plotly-autosize` | plotly | The layout turns `autosize` on. |
| `letsplot-wrap` | letsplot | A plot with a fixed aspect isn't held by a `gggrid` or `ggbunch` that carries the page colour. The rule reads the statements in order: the wrapper holds the plot when its arguments name it (also through a list), and it carries the page colour when its own expression, or a later statement on the name it went to, adds a `theme(plot_background=element_rect(fill=…))` or a named theme that does. A theme inside the wrapper's arguments paints only a panel. |
| `letsplot-panel-frame` | letsplot | The theme's `panel_background` is an `element_rect` without a color, a size, or a linetype, so lets-plot draws its default dark stroke, a frame on all four sides. `None` counts as the default. One `panel_background` in the file that sets a stroke or is blank leaves the file unflagged. |
| `bbox-tight` | matplotlib, seaborn | The figure is saved with `bbox_inches="tight"`. |
| `animation` | chartjs, echarts, highcharts, muix | The entrance animation stays on: no `animation: false` (Highcharts: fewer than the two the prompt asks for, the chart's and the series'), or no `skipAnimation` in MUI X. A name bound to `false` counts as `false`, and a named object that holds the switch counts once for each place it's used. A value the file doesn't resolve leaves it unjudged. |

The last rule, `data-block`, applies to the seven libraries whose prompt has a "Data block" section: ggplot2, makie, and the five JavaScript libraries. Python has its own checker, `core/adaptability.py`. The rule checks the zones of `prompts/adaptable-code.md` as far as the file's comments and column-0 lines show them, and it asks only for what the spec's data shape needs, as the Python checker does. "The markers" are a `# Data` line and a `# Plot` line below it (`// Data` and `// Plot` in JavaScript); "the binding" is a line between them that starts with `df <-` (R), `df =` or a typed `df::DataFrame =` (Julia), or `const data` (JavaScript).

| Shape | The file must have |
|---|---|
| Table | The markers, the binding, and at least one line of code above the block with a trailing `# role:` comment (`// role:` in JavaScript). |
| Matrix, network | The markers and the binding. A matrix and a network's node and edge tables need no column constant. |
| Generated | The markers. The block holds named parameters and binds no table. |
| Map | Nothing: the map specs fetch their geometry and aren't judged. |

A marker is a whole comment line at column 0, the word alone or followed by a colon or a dash and a hint, as in the Python checker. A section header such as `# --- Data ---` or `// Data layer:` doesn't count. The rule reads each line as its code and its line comment, so a marker or a role inside a string, a template or a block comment is text. The shape comes from `plots/{spec}/specification.md` in the workspace, read by the rule of `core/spec_roles.py` through its mirror `adaptability_check.py`, which the job copies beside the script. When the spec or the mirror is missing, the rule isn't judged. For these seven libraries, the `contract_check` notice ends in `shape=`, the shape the rule used, or `shape=unknown` when it wasn't judged. A record written with `--out` (version 3) carries the same in its `shape` field, `null` when unknown.

These rules exist because a regeneration carries a library-prompt line that a gate checks into nearly every file, but a line that is only read into about half of them. Of the 16 bokeh files that the regenerations of 2026-11-26 replaced, 9 paint the page; the 7 that don't show the light edge line in their dark render, and the 9 that do show none. Of the 16 replaced pygal files, 7 set both tick sizes alike.

The `palette` rule records a deviation and never judges it. The owner's rule is to use the Imprint colours unless there is a very good reason, such as the squares of a chessboard, and whether a reason is good is for a reader to decide. The record therefore lists up to eight of the hexes it found.

Comments and the generated header never count. The patterns that look for code, such as a call, an import, an operator or an animation switch, read the code with its string literals emptied, so a title that names `coord_fixed(` is no call and `"animation: false"` in a JavaScript string is no switch. A JavaScript template keeps its `${…}` fields as code, and a key in quotes stays a key. A regular expression literal that holds a quote reads as a string to the end of its line, which can only hide code, never invent it. The step writes a `**Contract check (record-only):**` line to the job summary: `clean`, or the rules the file breaks, and on a regeneration which of them only the new version breaks. It also prints a `contract_check` notice with the same fields. Nothing reads the result yet: the step has no `id`, it never fails the job, and the reviewer never sees its output.

On `main` at 3222442c3, of 4,863 files:

| Rule | Files that break it |
|---|---|
| `title` | 919 |
| `palette` | 499, of which 110 only for pure `#FFFFFF` or `#000000` |
| `colormap` | 151 |
| `theme`, `save`, `legacy-colour` | 1 each, the same file |

On `main` at e20def8b5, of 325 files per library (323 for Highcharts), the library rules count these files. Most of them predate the prompt line they miss, so a regeneration's record lists them as inherited from the predecessor, not as new in this version:

| Rule | Files that break it |
|---|---|
| `bokeh-page-paint` | 296 |
| `altair-autosize` | 269 |
| `pygal-tick-sizes` | 240 |
| `pygal-grid-colour` | 181 |
| `bbox-tight` | 33 (13 matplotlib, 20 seaborn) |
| `letsplot-wrap` | 15 |
| `animation` | 4, all Highcharts |
| `bokeh-toolbar` | 1 |
| `plotly-autosize` | 0 |

On `main` at e50627eb4, `data-block` flags these files. The files of the 13 map specs aren't judged. MUI X was generated after the convention; most files of the other libraries predate it:

| Library | Files that break `data-block` |
|---|---|
| chartjs | 306 of 321 |
| d3 | 312 of 325 |
| echarts | 310 of 325 |
| highcharts | 309 of 323 |
| muix | 5 of 323 |
| ggplot2 | 297 of 325 |
| makie | 305 of 325 |

The regenerations of 2026-11-26 and 2026-11-27 replaced 19 R and Julia files and no JavaScript file. Seven belong to map specs. Of the other 12, 4 keep the layout and 8 break the rule: 6 kept their predecessor's data code, as the generate prompt allows for a regeneration in these languages, and 2 kept the section headers `# --- Data ---` and `# --- Plot ---`. A regeneration's self-check reports such a line as advisory and leaves the data code as it is (see [Contract self-check](#contract-self-check)); the record lists it.

The last three base rules and the token part of `retired-ramp` come from the defects that the review named most often in the 166 versions that `daily-regen` produced from 2026-12-03 to 2026-12-31. Measured on those versions, and on the 5,445 files of `main` at 5d561983:

| Rule | Versions with the defect named in the review | Of these, found by the rule | Other versions it lists | Files on `main` |
|---|---|---|---|---|
| `small-text` | 20 | 18 | 14 of 146 | 583 |
| `unused-name` | 8 (any dead code) | 4 | 12 of 158 | 454 |
| `drawing-functions` | 14 of 80 in JavaScript | 10 | 0 of 66 | 16 |
| `retired-ramp`, tokens only | 12 of 80 in JavaScript (any defect of a ramp) | 5 | 1 of 68 | 13 |

What the rules list in the other versions is in the file too: all 12 names are unused, and all 14 sizes are below the reference. The review judges a size by how it reads in the render, and CQ-01 has no line threshold, so the self-check marks `small-text` and `drawing-functions` as advisory.

The rules that later become defect lines will be chosen from the nightly records.

#### Tile source check

The `tile-source` rule is the one contract rule that decides something ([decision of 2026-12-22](../decisions/2026-12-22-a-map-on-an-excluded-tile-source-never-merges.md)). The step "Tile source check" runs `contract_check.py tile-source`, the workflow ref's copy, on the file at the PR head and on its predecessor on `main`, and writes the excluded providers each one loads tiles from. Two places read the verdict:

- The regen gate, for a regeneration: see **Tile source** under [Regen gate](#regen-gate-regenerations).
- "Add preliminary verdict label (early)", for a first implementation or a forced regeneration, which no gate judges. A file that loads tiles from an excluded provider isn't approved, whatever its score. The step labels `ai-rejected` and posts a `## Tile source hold` comment with the providers, which `impl-repair.yml` appends to the repair's feedback like a readiness hold. After the last repair attempt the pull request is closed.

Without a verdict, because the step failed, both decide as if the file had no tiles. The patterns name the excluded providers' hosts and the libraries' own names for them, so a provider they don't know passes; the prompt still allows only the sources in its table. On `main` at 7c3c5496, the rule finds 16 of 4,912 files, all of them maps that load such tiles.

#### The drawing route

Some charts in the catalogue aren't drawn by their library. An empty chart supplies the page and the title, and the file paints the bars or cells into it: through pygal's SVG, a Chart.js plugin, the Highcharts renderer, or a MUI X layer of its own. Others let a different library draw it, such as a seaborn file whose chart is matplotlib's. The picture can still be very good, but it says nothing about what the library can do. So every file answers one question, **who draws its data, the library or the file itself?**, and a file that draws its data itself gets no library-mastery points. Nothing else is lowered for it: the other 90 points say how good the chart is, and the points a visitor sees add up to the score as on any other plot. The rubric's score caps, such as 75 for a design below the baseline, hold as on any file and lower only the total.

The question is asked of the file, never of the plot. Whether the library has a chart type for it doesn't matter, so no plot is exempt and no list names any: a maze handed over as line series or a chessboard as heatmap cells is drawn by the library and can have every point. Nothing is removed. `prompts/quality-criteria.md` ("The drawing route") holds the rule, with a table of what counts per library.

Three outcomes follow:

| Outcome | What happens |
|---|---|
| The library draws the data | Scored as any file. |
| The library draws the data, and the file adds a small extra itself (a median line, a hand-drawn circle) | No library-mastery point, and none lost. What the extra adds for the reader can raise design excellence. |
| The file draws the data itself, lets another library draw the main content, or doesn't use its library | Library mastery 0 of 10. It stays in the catalogue. |

Two sources answer, and either is enough:

- **The review.** It answers for the new file and, on a regeneration, for the live one, and writes the answer to `review_route.json`. `check-feedback --route` names a missing or contradictory answer while the session can still write it. A missing answer never takes points, because that would take them from files their library draws. Instead, a review that gives a side library-mastery points and leaves it unanswered, where the source doesn't answer either, counts as missing output and gets the one automatic re-review. That applies only when the prompts the session read ask for the answer: a run from a feature branch can carry prompts that don't.
- **The source.** Before the review, "Drawing route" in `impl-review.yml` runs `automation/scripts/draw_route.py`, the copy from the workflow's own ref, on the implementation at the PR head and on `main`'s. It reads both files and runs neither. It lists the series that hold data, the ones that hold none, and the marks the file draws itself, for Python also the classes derived from another class and the private attributes, and it decides the signal. `no_data`: the library takes its data as a series, no series of the file holds any, and the file draws marks (pygal, plotly, Chart.js, Highcharts, ECharts, MUI X). `unused`, in all 15 libraries: the file never loads its library, or seaborn is only there for its styling. Nobody overrules a signal. The reviewer reads the note `/tmp/anyplot-draw-route.txt`, with counts and line numbers only; the record is `$RUNNER_TEMP/draw-route.json`. A step that fails leaves neither file.

"Extract quality score" takes the points off (`regen_gate.py route-score`), whatever the review gave: off the score and off `review_checklist.json`, so the threshold, the regen gate, the labels, and the metadata all read a score that is the sum of its points. A cap that holds the score lower stays. The regen gate does the same with the re-score of the live file. A first generation that draws its data itself always gets a repair, also from 80 on and without a defect line (`nothing_to_repair`); the LM-01 defect line tells it which call of the library would take the data.

**What a visitor reads.** The stored review says why the points are gone: `review.drawn_by_file` (`unused`, `no_data`, or `file` when only the review says so), written with the review, by the write-back from the gate record, and removed when a later review finds the library drawing. `sync_to_postgres.py` puts it beside the six categories of `review_criteria_checklist`. The website's quality tab then says under the score that library mastery is 0 of 10 and why. The points look as on every other plot and add up to the score.

The signal is narrow, because nobody overrules it. A placeholder beside real series is none, and whatever the scan can't read counts as data, or as a use of the library. A JavaScript series counts as empty only when it's an empty array written in place and nothing in the file fills it later. On 2026-11-29 the signal named 245 of the 4,863 live files: 111 of MUI X, 41 of seaborn, 28 of Chart.js, 28 of pygal, 23 of Highcharts, 11 of ECharts, and 3 of plotly. What it can't see is the review's to judge: a series that holds only a side of the data (the start and the goal of a maze) while the file draws the rest. Where every drawing call takes the data (matplotlib, bokeh, altair, the ggplot family, makie, d3), only `unused` can fire. The stored score of a live file changes only with its next review.

A live file that draws its data itself is easier to replace than another; see [The native route](#regen-gate-regenerations) in the regen gate.

#### Contract self-check

The record comes after the session, so the generating session runs the same rules on its own file first: Step 2b of `impl-generate-claude.md`, in every language, right after the file is written and before the first render. It runs `contract_check.py selfcheck` from the workspace with the workspace's `.venv` interpreter. The command prints one line per rule the file breaks, with what it found (for `data-block`, each part of the layout that's missing) and, after `→`, the words of the prompt that set the rule; `palette`, `small-text` and `drawing-functions` are marked advisory. The session passes its `IS_REGENERATION` as the required `--regeneration true|false`. On a regeneration, `data-block` is marked advisory too: the self-check enforces the layout on first generations only, and the review's record keeps listing it on every file. A regeneration converts its data code in Step 3c, in R since the owner's decision of 2026-12-05 and in Julia and JavaScript since those of 2026-12-07 and 2026-12-11, so its line points to the language's form check there, which says how. A last line gives the verdict: `contract: pass`, `pass (advisory: <keys>)`, `fix (<keys>)`, or `not run`. It exits 0 when nothing must be fixed, 1 when something must, and 2 when it can't read the file, and it writes no record and no job summary.

The session fixes every line that isn't advisory, on a regeneration also the ones the previous file already broke, because the library prompt wins over the previous code. The exception is `data-block` on a regeneration, which this step leaves to Step 3c: in R, Julia and JavaScript, Step 3c converts it. It keeps a colour outside the palette only for a reason that holds and names it. What to do about a small size or a long function is in the line itself, so the prompt has no words for either. When a later fix changed the file, Step 4 runs the check once more before the record-only adaptability run. The commit body carries the result in a `Contract self-check:` line: `pass`, `fixed (<keys>)`, `open (<keys>)`, or `not run`, with a kept palette colour and its reason after a semicolon. The check decides nothing: "Contract check (record-only)" in `impl-review.yml` runs its own copy of the script on the committed file.

#### Claims self-check

The review reads the picture and doesn't recompute it, so a plot that states something its own data contradicts passes it: a "Mercator" title over a map in another projection, a change indicator that says "up" over a line that falls, a maze whose goal no corridor reaches. In Step 4 of `impl-generate-claude.md`, after the questions it answers by eye, the generating session lists every claim the plot states that its data or structure can confirm or refute, and checks each one with a short computation outside the file: printed numbers and words, two parts that show one quantity, the legend against what is drawn, an axis title's unit and sign against its ticks, a named method or property, and a structural rule the spec states, such as exactly one route through a maze or a symbology's check digit. It tests what the file hands to its plot calls, not only the code that produced it.

A failed claim is fixed in Step 4's one fix round, by deriving the claim from the data, correcting the structure, or correcting the claim's words. The check stays out of the committed file, which carries no checking code. The commit body carries no line about it: until 2026-12-01 it did, and of 145 sessions read, 85 mentioned the check in their closing message, at least 41 of which said that a "pass" stood for no computation ([the decision](../decisions/2026-12-01-no-claims-line-without-a-proof.md)). A claim that still fails after the fix round is named in the body.

#### Promotion to production

`impl-merge.yml` promotes the renders after the squash merge, in the step "Promote GCS images to production". It lists the `plot-*` objects at the top of `staging/{spec}/{language}/{library}/`, copies them to `plots/{spec}/{language}/{library}/`, and deletes the staging folder only after the copy succeeded. The notice `Promoted images to production: N file(s)` names how many files it copied. The bucket uses uniform bucket-level access, so its IAM policy makes every object public and the step sets no object ACLs.

Because the code is already on `main` at that point, a promotion that can't finish fails the job instead of passing with stale renders:

| Case | What the step does | What fixes it |
|---|---|---|
| Staging lacks `plot-light.png` or `plot-dark.png`, and the PR changed a file under `plots/{spec}/implementations/` (an unreadable file list counts as changed) | Fails with `failure=missing`, promotes nothing, deletes nothing | A new render of the merged code: `gh workflow run impl-generate.yml -f specification_id={spec} -f library={library} -f source_ref=main`, which re-renders the file from `main` in [adopt mode](#adopt-implementations-from-a-branch) and takes it through review and merge. R and Julia have no adopt render, so their pair takes `-f regen_gate=false` instead. |
| The staged renders were made from other code than the file on `main` (the code hash of `render.sha256`, compared three times) | Fails with `failure=stale`, promotes nothing, deletes nothing. Staging belongs to the pair, not to the PR: a re-dispatch for a merged PR can find the renders of a later run there, even of one that the regen gate refused. A change to the code by hand after the render ends here too. | If another run's PR is still open, let it finish. Otherwise the same new render as for missing renders, unless production already shows the code on `main`. |
| GCS can't be listed, or the copy fails, three times | Fails with `failure=transfer` and keeps staging | `gh workflow run impl-merge.yml -f pr_number={pr}`. For a merged PR, the run validates against `main` and repeats the promotion and the bookkeeping. |
| Staging lacks a theme render, but the PR changed no implementation file | Passes with a notice: production's renders still match the code | Nothing |

On a failure, the step "Report a failed promotion" comments the command on the merged PR and writes it to the run summary. For adopt mode, the command passes the merged metadata's `generated_by` as `source_model` when it's a valid model name, so the author survives the re-render. The steps after the promotion don't run: the spec issue gets no `impl:{library}:done` label and no "Complete" comment for a pair whose images are wrong. The database sync still runs, because the push to `main` starts it.

No label marks the pair for the watchdog. Its generation rescues scan open spec issues only, a regeneration's spec issue is usually closed, and the rescue they dispatch is a gated regeneration, which can keep the live code with its stale renders.

##### The fingerprint on the live pictures

The site shows a picture beside the code that made it, so the two have to belong together. The promotion proves it on the picture itself: the step reads the code hash from the staged `render.sha256`, compares it with the file on `main`, and sets it on every object it copies, as the custom metadata `code-sha256`. A request for the picture answers with it, for example:

```bash
curl -sI "https://storage.googleapis.com/anyplot-images/plots/{spec}/{language}/{library}/plot-light.png?cb=$(date +%s)" | grep -i x-goog-meta-code-sha256
```

The `cb` query gets past Google's cache, which can answer with an older state of the object for up to a week.

The value is the code hash of the implementation file, which leaves the header out. A new score in the header therefore never breaks the match. The hash sits on the object and not in a file next to it, so a picture that somebody uploads by hand carries none and reads as unknown, never as a match. `scripts/migrate_render_and_upload.py` sets the same metadata. When the staged hash can't be read, the promotion goes on with a warning and the pictures carry none. When only the comparison with `main` can't run, the promotion also goes on with a warning, but the pictures carry the hash, so the weekly check still finds a pair that doesn't fit.

`render-match-check.yml` compares the fingerprints with the code on `main` every Monday (`automation/scripts/render_match.py`). It asks for both theme PNGs of every implementation, needs no login, and sorts each pair into one state:

| State | Meaning | Alarm |
|---|---|---|
| `match` | Both pictures carry the hash of the file on `main`. | No |
| `unknown` | A picture carries no hash. Every picture promoted before the hash existed is in this state until its next merge. | No |
| `mismatch` | A picture was made from other code. | Yes |
| `outdated` | A picture carries no hash and is older than `updated` in the pair's metadata, which the review sets before every merge. The merge promoted no pictures. | Yes |
| `missing` | A picture isn't there. | Yes |
| `unread` | The storage gave no usable answer. | Yes |

A merge puts the code on `main` first and the pictures into the bucket seconds to minutes later. So the check looks at every pair in one of the last four states again after 15 minutes, on a fresh checkout, and only the second look counts. A pair that still fails opens, or comments on, the issue **Live pictures do not match their code**. For each `mismatch`, `outdated`, and `missing` pair the issue names a command that gives it new pictures, and says what to look at before you run it: for Python and JavaScript the command renders the code on `main`, for R and Julia it generates new code. The next clean run closes the issue. The state of every pair is in the run's `render-match` artifact for 30 days.

### Pull requests the pipeline acts on

The pipeline's workflows act only on the pull requests the pipeline opened itself: from this repository's own `implementation/<spec-id>/<library>` branches, targeting `main`. Their jobs hold a write token, Google Cloud credentials, and a Claude credential, so a pull request that is not one of the pipeline's own is never run, labelled, commented on, merged, or dispatched. Its code is never checked out.

A pull request is the pipeline's own when all of the following hold:

- Its head branch is in this repository: `isCrossRepository` is exactly `false`, and the head repository's owner and name are this repository's. A missing or `null` field counts as another repository.
- The pipeline opened it: its author is `app/github-actions` (the GitHub Actions app, as `gh` names it), and it targets `main`.
- Its head branch is `implementation/<spec-id>/<library>`. The spec ID has the catalogue's shape (lowercase letters and digits in groups joined by single hyphens), and the library is one of `core.constants.SUPPORTED_LIBRARIES`.
- Its head commit is a full commit SHA, and its number is the one the workflow was asked about. In `impl-repair.yml`, the spec ID and library it was dispatched with must also match the branch.

`automation/scripts/pr_guard.py` decides this, and the implementation pipeline uses the same checker everywhere:

1. **Stage.** The step "Stage the pull request guard" copies the checker and `core/constants.py` into `$RUNNER_TEMP/pr-guard`, never from a pull request's tree, and reads the library list from them. It takes them from the workflow's own commit, except on a pull-request event, where that commit is the pull request's merge commit: there `impl-merge.yml` and `impl-review-retry.yml` take them from `main`.
2. **Check.** Before a job checks out or writes to a pull request, it reads the pull request by number and checks it: "Extract PR info" in `impl-review.yml`, "Check the pull request is the pipeline's own" in `impl-repair.yml` and `impl-merge.yml`, and "Re-dispatch review" in `impl-review-retry.yml`, after that job stages the guard. `impl-merge.yml` never checks out a pull request: on the label event, where the workflow's own commit is the pull request's merge commit, it checks out `main`.
3. **Filter listings.** Every listing that picks pull requests to act on asks for the fields the checker reads and skips anything that is not the pipeline's own: the watchdog's scan and its check for an open pull request of a pair, the existing-pull-request lookup in `impl-generate.yml`, and the pick of `daily-regen.yml`'s pair mode (`regen_pick_pairs.py`). A listing that only holds work back, such as `daily-regen.yml`'s check for open pull requests that touch a spec before its polish, counts every pull request.

A refused pull request gets nothing from the pipeline: no label, comment, merge, or dispatch. The run log has one `::error::` line with the sanitized pull request number and a fixed reason code, such as `cross_repository`, `author_mismatch`, or `branch_shape` (the full list is `REASONS` in the checker), and the job summary has one line. The job then stops. If `gh` fails, a field is missing, or the checker doesn't answer, the pull request is refused. In `impl-repair.yml`, "Handle repair failure" stays off a refused pull request. When the run failed before the check passed (the credentials, the checkout, the staging, or three failed reads), the handler checks the pull request itself and retries only one of the pipeline's own.

`impl-review.yml` and `impl-repair.yml` check out the head of a pull request that passed, and the workspace then holds the pair's two files from the head and everything else from the workflow:

- Before the checkout, `pr_tree_check.py` refuses a head that changes more than the pair's implementation and metadata file against the point it branched from.
- That point can be an older `main`, and the checkout would bring that `main`'s version of the rest. After it, `workspace_overlay.py` replaces every file outside `plots/` by the version of the workflow's own ref: the prompts and settings of the session, the local actions, the lock files, and the Python packages a step imports. A file the ref doesn't have goes away. The specification and the pair's files under `plots/` stay the head's, and so does `HEAD`.
- What the overlay changes is hidden from git (the `skip-worktree` bit, and `.git/info/exclude` for files the head doesn't have), so a commit on the branch holds the pair's files only, also from a session that stages everything.

Both scripts run from the workflow's own copies in isolated mode, and the job stops when one of them can't do its work. A head that the tree check refuses gets no label, comment, or retry from `impl-repair.yml`. A repair installs from the workflow's lock files too. If a lock file changed after the generation, the metadata's `library_version` names the generation's version, because only `impl-generate.yml` measures it. As a result, every review and every repair reads the rules of the ref its workflow runs from, also for a pull request that branched before a rule changed, and a run from a feature branch reads that branch's.

A result is written only onto the commit that was checked. `impl-review.yml` writes the score and the review into the pull request only when the branch is still at the commit it reviewed, with a plain push. If the branch moved during the review, nothing is written, the verdict labels the run set come off, and "Re-dispatch review after a post-score failure" asks once for a review of the new head (after that, `ai-review-failed` and watchdog Case 1). `impl-repair.yml` starts only from the commit the guard checked, and its push gate fails the attempt unless the branch holds the repair's own commit on top of that commit.

A listing logs a skipped pull request as a plain line and the watchdog adds one notice per scan with the count, not a warning. A pull request that isn't the pipeline's own is never dispatched, so it can't come back as a rescue or a warning on every scan.

`impl-merge.yml` merges the head commit that the guard checked and "Validate PR completeness before merge" read, or GitHub's merges of `main` into it. Before each merge attempt, it reads the pull request again and checks it. It accepts that commit, or at most eight merges from `gh pr update-branch` down to it along the first parents, each with a second parent on `main` and the tree of a clean merge. Then it merges with `--match-head-commit`, and the error line names the condition that failed. An attempt that cannot read the pull request's head sends no merge call, unless an earlier attempt of the same run already sent one whose answer may be lost. A pull request found merged, whether this run, an earlier run, or a person merged it, counts as merged only when its merged head passes the same test, read from `refs/pull/<number>/head` because the branch is gone. A merged head that fails it stops the job before the post-merge steps, and one that can't be read yet makes the attempt fail and the loop retry.

In the pipeline's workflows, no dispatch input, event text, or step output derived from one reaches a run script as `${{ }}` text: each goes through `env:` and is checked for its shape before its first use. Only values that cannot carry outside text, such as `github.sha`, an event's issue or pull request number, `secrets.*`, and `vars.*`, may stand in a script; `TestNoOutsideTextInRunScripts` in `tests/unit/workflows/test_pr_guard_steps.py` holds the list. The watchdog takes a spec ID from an issue title only in the catalogue's shape, with the checker's `spec-id` mode, and a library from a label only when it is registered.

The `with: prompt:` block of a `claude-code-action` step is the opposite case. Only `${{ }}` expands there, and a bare `$VAR` reaches Claude as that literal text. A value Claude has to read, such as the pull request number, is therefore written as `${{ }}` (from a checked step output or `env.*`), and `$VAR` is right only inside a bash sample that Claude runs itself.

Write-back pull requests (`review-writeback/<spec-id>/<library>/<pr>`) follow a contract of their own and do not use this checker: `regen_writeback.py check-pr`, in the `writeback` job of `impl-merge.yml`, requires the bot's authorship, the `review-writeback` label, the base `main`, and an `isCrossRepository` of exactly `false`. The write-back step of `impl-review.yml` closes a superseded write-back only when it passes the same identity (`regen_writeback.py own-open`). Specification pull requests are checked by the `merge` job of `spec-create.yml`.

`tests/unit/workflows/test_pr_guard_steps.py` scans the workflows. It finds a workflow that reads a pull request by `gh pr view`, `gh pr list`, `gh pr checkout`, `pr_number`, a `/pulls/` call, `refs/pull/`, or `head_ref`. Within those, it finds a job that takes a pull request number from `inputs.pr_number`, `client_payload.pr_number`, `github.event.pull_request.number`, or a `needs.<job>.outputs.pr_number`. A number under another name, or a read through another API call, is not found.

### Dependency pins and library versions

Each language's plotting stack is pinned in the repository:

| Language | Pin | Installed in the pipeline by | Kept current by |
|----------|-----|------------------------------|-----------------|
| Python | `uv.lock` | `uv sync --frozen --extra lib-{library}` in `impl-generate.yml` and `impl-repair.yml`, as `agents/renderer/Dockerfile` and CI install | Dependabot (`uv`, `/`) |
| JavaScript | `package.json` + `package-lock.json` at the root | `npm ci` in `.github/actions/setup-node` | Dependabot (`npm`, `/`) |
| Julia | `Project.toml` + `Manifest.toml` | `Pkg.instantiate()` in `.github/actions/setup-julia` | Hand-made PRs |
| R | Dated Posit snapshot in `.github/actions/setup-r` | `install.packages()` from the snapshot | Hand-made PRs |

Implementation PRs never change these files. A generation whose commit changes
`pyproject.toml`, `uv.lock`, `package.json`, `package-lock.json`,
`Project.toml`, `Manifest.toml` or `.python-version` fails in
`impl-generate.yml`, and `impl-merge.yml` refuses to merge an implementation PR
that changes one, which also covers repair commits. A re-resolved lock file
moves the library version for every implementation of the language: #9398
committed a `Manifest.toml` that a `Pkg.add` had re-resolved and moved Makie
from 0.22.10 to 0.21.9. A spec that needs a new package needs a dependency PR
first.

No version is written down by hand. The version an implementation was made
with is measured at generation time and stored in its metadata as
`library_version`, and `impl-review.yml` writes it into the file header. The
version on the Libraries page and each language's runtime version are read
from the pins by `core/library_versions.py` when `sync-postgres.yml` runs; a pin
that does not resolve keeps the stored value and logs a warning. So a minor or
patch bump, Dependabot's included, needs no other edit.

The example headers in `prompts/library/*.md` carry no version. Every prompt of
a locked library (Python, JavaScript, Makie) states the API level the generator
writes against
(`**API level:** ECharts 6.`), and `tests/unit/core/test_version_sources.py`
holds it to the lock's major, so a major bump updates the prompt in the same
PR. The same test checks that every pin resolves.

---

## Label system

### Specification labels (on Issues)

| Label | Meaning | Set By |
|-------|---------|--------|
| `spec-request` | New specification request | User |
| `spec-ready` | Specification merged, ready for implementations | Workflow |

### Implementation labels (on Issues)

| Label | Meaning | Set By |
|-------|---------|--------|
| `generate:{library}` | Trigger generation for library | User |
| `impl:{library}:pending` | Generation in progress | Workflow |
| `impl:{library}:done` | Implementation merged to main | Workflow |
| `impl:{library}:failed` | Set by `impl-generate.yml` after three failed generation attempts for the pair within a 12-hour window, or by `impl-review.yml` when the PR still scores below 50 after four repair attempts. Infrastructure failures (provider incident, cloud auth, GitHub API) are retried on a separate cap of 5 and never set this label; a pair paused that way carries no label. A generation Claude stopped never sets it (see [When Claude stops a session](#when-claude-stops-a-session)), and an adopt-mode source failure doesn't either (see [Adopt implementations from a branch](#adopt-implementations-from-a-branch)). | Workflow |

### PR labels (on Pull Requests)

| Label | Meaning | Set By |
|-------|---------|--------|
| `ai-approved` | Quality check passed (based on cascading thresholds) | Workflow |
| `ai-rejected` | Quality check failed, triggers repair | Workflow |
| `ai-attempt-1/2/3/4` | Retry counter | Workflow |
| `ai-review-paused` | Claude stopped the PR's review (a spend or usage limit, or refused credentials): no score, no verdict. The watchdog skips the PR; pair mode or a manual rerun resumes it, and the next review removes the label (see [When Claude stops a session](#when-claude-stops-a-session)) | Workflow |
| `ai-repair-paused` | Claude stopped the PR's repair, next to `ai-rejected`; the attempt isn't used up. The watchdog skips the PR; pair mode or a manual restart resumes it, and the next repair removes the label | Workflow |
| `ai-render-unverified` | The review of a first generation or a forced regeneration stopped on the render hash: the staged renders were made from other code than the PR holds, their `render.sha256` is missing or holds no hash, or the implementation at the PR head couldn't be read. A hash that couldn't be downloaded gets `ai-review-failed` instead. No score, no verdict. The watchdog skips the PR and reports it; generating the pair again replaces the PR, and a review of the same PR whose check reads `match` removes the label (see [What a stop does](#what-a-stop-does)) | Workflow |
| `quality:XX` | Quality score (e.g., quality:92) | Workflow |
| `quality-poor` | Score < 50, needs fundamental fixes | Workflow |
| `regen` | Regeneration of an implementation that is live on main (marker for humans and the watchdog; `impl-review.yml` decides "regeneration" from `origin/main`) | Workflow |
| `regen:forced` | Regeneration dispatched with `regen_gate=false` or in adopt mode (`source_ref`): bypasses the regen gate and takes the fresh-generation path | Workflow |
| `regen:improved` | The regen gate replaced the live implementation (added before `ai-approved`) | Workflow |
| `regen:kept` | The regen gate kept the live implementation; the PR is closed unmerged | Workflow |
| `regen:adapt` | The regen gate replaced the live implementation on the adapt route (added after `regen:improved`); one of the two counts the owner reads before turning on `ADAPT_REVIEW_FREE` | Workflow |
| `regen:adapt-overruled` | The adapt route held before the review, and the review's floor turned it off (added before the verdict label, on a merge or a keep); the other count the owner reads before turning on `ADAPT_REVIEW_FREE` | Workflow |
| `review-writeback` | A metadata PR that stores a kept regeneration's re-score as the live implementation's review (branch `review-writeback/{spec}/{library}/{kept PR}`); `impl-merge.yml` merges it | Workflow |

### Approval labels

| Label | Meaning | Set By |
|-------|---------|--------|
| `approved` | Human approved specification | Maintainer |
| `rejected` | Human rejected | Maintainer |

### Report labels (on Issues)

| Label | Meaning | Set By |
|-------|---------|--------|
| `report-pending` | Report submitted, awaiting validation | Auto (template) |
| `report-validated` | AI validated, ready for review | Workflow |
| `report:spec` | Issue with specification | Workflow |
| `report:impl` | Issue with implementation | Workflow |
| `report:impl:{library}` | Specific library affected | Workflow |
| `category:visual` | Design/visual issues | Workflow |
| `category:data` | Data quality issues | Workflow |
| `category:functional` | Non-functional elements | Workflow |
| `category:other` | Other issues | Workflow |

---

## Quality workflow (cascading thresholds)

- **Review 1 (Initial)**: Score >= 90
- **Review 2 (Repair 1)**: Score >= 80
- **Review 3 (Repair 2)**: Score >= 70
- **Review 4 (Repair 3)**: Score >= 60
- **Review 5 (Repair 4)**: Score >= 50
- **Failure**: < 50 after 4 repairs -> close PR, mark as failed (a forced regeneration keeps its live implementation and stays `impl:{library}:done`)

The cascade applies to fresh generations only. A regeneration takes the regen gate below.

**Nothing to repair.** A review below its threshold is still approved when it scores at least 80, names no defect, has every technical criterion (the 19 VQ, SC, DQ, and CQ items) at its maximum, and its checklist adds up to its score. A repair fixes defect lines, so such a review leaves a repair nothing to do: the points it withheld are design and library levels (DE, LM) that no line asks a repair to change. `impl-review.yml` reads both conditions (`regen_gate.py nothing-to-repair`, from `review_checklist.json` and `review_weaknesses.json`): a defect line that names a DE or LM criterion is repairable, and a technical point deducted without a defect line still gets its repair. The pull request gets a comment that says why it merged below the threshold.

**Readiness hold.** A fresh generation and a forced regeneration skip the regen gate, so before this rule only their score decided, and a repair could write a construct the agent chat refuses into a file the chat served: on 2026-12-05 two of 114 adopted pairs turned refused this way (raw SVG `defs=` in scatter-pitch-events/pygal, and the `wordcloud` package a review line had asked for in wordcloud-basic/seaborn). Now "Add preliminary verdict label (early)" asks `regen_gate.py readiness-hold` about the verdict of "Readiness check": when it is a `regression` from a served file (`clean` or `coupled` on `main`) to `blocked`, the review is not approved, whatever its score or the nothing-to-repair rule says. The step labels `ai-rejected` and posts a `## Readiness hold` comment naming the added refusal keys; "Extract AI feedback from PR" in `impl-repair.yml` appends that comment to the repair's feedback when it is newer than the last AI review, and Step 5b of `impl-repair-claude.md` makes it binding: remove exactly those refusals and change nothing visible. When the attempts run out, the cascade's own end closes the pull request and keeps the file on `main`. A first generation, a file the chat already refused, a map spec, and every indefinite verdict (`missing`, `invalid`, `stale`, `unreadable`) leave the approval as before. The generator's and the repair's prompts also say that a weakness line never makes the session write a refused construct.

**The workflow owns the verdict.** The stored `review.verdict` is what the workflow decided: `APPROVED` when the score met the threshold, when the nothing-to-repair rule applied, or when the regen gate merged, and `REJECTED` when a first generation goes to repair. A regeneration the gate keeps stores nothing on its own branch. It isn't the reviewer's opinion; a kept regeneration's write-back stores `APPROVED`, because the kept implementation stays live.

**The stored review is out of the working tree during a review.** Once a review has run, the pull request branch carries it: the `Quality: N/100` header and the metadata file with the score and the whole review. While a reviewer runs, the header reads `Quality: pending` and the metadata file is out of the workspace; both come back before the workflow stores the new review. This holds for every review, not only the ones after a repair, because a manual re-review or a watchdog retry of a scored pull request runs without an attempt label. The run log's `blind review:` notice shows the state the reviewer saw, and the commit that stores a review names no score. This hides the working-tree copies only. The branch history and the pull request stay reachable for a reviewer that goes looking: `git diff` shows the moved file, `git log -p` the earlier commit, and `gh` the earlier review comments and the `quality:N` label. Nothing mechanical closes those; the review prompt tells the reviewer not to open earlier reviews, the stored score, or another library's implementation of the spec.

**What the reviewer doesn't see.** The thresholds above and what follows from a score are in this file and in the workflow, not in the reviewer's prompts (`prompts/quality-criteria.md`, `prompts/workflow-prompts/ai-quality-review.md`). The reviewer scores 24 criteria and adds them up; it writes no verdict and doesn't know which score approves. Two rules shape that score:

- The 19 technical criteria (VQ, SC, DQ, CQ) start at their maximum, and every point below it is carried by a defect line that names the criterion. The workflow's format check counts the deductions without one (`weakness_format … silent=N` in the run log).
- The five judgment criteria (DE, LM) start at their default, and only evidence beyond what the spec and the style guide require raises them. An implementation that meets every requirement and adds nothing lands near 82.

A unit test (`tests/unit/prompts/test_prompts.py`) keeps the thresholds out of the three reviewer prompts and in this file.

### Review recovery

`impl-review.yml` re-runs a review at most once by itself, whatever the cause. A comment carrying the `<!-- review-retry:{spec}:{library} -->` marker records that retry:

- **No score.** The review wrote no `quality_score.txt` and no review comment ("Validate review output"): one retry through `repository_dispatch`.
- **Scored, then a later step failed before any verdict label landed.** For example, a GitHub 5xx on the `quality:N` label ("Re-dispatch review after a post-score failure"): one retry through `gh workflow run --ref` on the run's own ref. If the PR already has a verdict label (`ai-approved`, `ai-rejected`, `regen:improved`, or `regen:kept`), the step does nothing, and the watchdog's merge or repair cases take over. A verdict label that can't be added after three tries fails "Add preliminary verdict label (early)" on every path, including `regen:kept`, so this retry also covers a lost verdict label. A review-free adapt run (the review skipped on `ADAPT_REVIEW_FREE`) has the same retry when a step fails before its verdict label, such as the carried `quality:N` label; its comment names the stored score, because no review scored.

Both paths write the marker comment before they dispatch the retry, and they retry the comment and the dispatch three times each. A marker that can't be read counts as a spent retry, so a GitHub outage can't buy a second one. When the retry is spent, or the marker comment or the dispatch itself fails, the PR gets `ai-review-failed`. The watchdog re-dispatches the review once for a fresh generation and only flags a regeneration. A PR left with only `quality:N` and no verdict is picked up by the watchdog's never-reviewed case. `impl-review.yml` adds these labels with `GITHUB_TOKEN`, which doesn't start workflow runs, so `impl-review-retry.yml` reacts only to a label that a person adds.

`ai-review-failed` is removed by the review it asks for. Every review run removes the label when it starts ("Clear a stale ai-review-failed label", best effort). The watchdog's rescue therefore only adds `ai-review-rescued` and leaves `ai-review-failed` to the review it dispatched: a removal after the dispatch could take away the label that a fast replacement run had already put back, and the PR would be left with the rescue marker alone, which no case of the scan sees. A replacement run that never starts leaves both labels on, and the next scan reports the PR. The watchdog leaves a PR with that label alone while a review of it is queued or running, and drops the label without a re-review when the PR already has a verdict label. This matters when GitHub accepts a dispatch but reports an error: the step then adds `ai-review-failed` although the re-review is already queued, and without these two guards the watchdog would start a second review of the same PR.

A review that Claude stopped, at a spend or usage limit or on refused credentials, takes neither path: it gets `ai-review-paused`, spends no retry, and the watchdog skips it (see [When Claude stops a session](#when-claude-stops-a-session)).

`impl-repair.yml` has the same one-retry rule for a repair run that crashes, recorded by a `<!-- repair-retry:{spec}:{library}:attempt-{n} -->` marker. It sums the marker count over all comment pages and treats a count it can't read as a spent retry. The watchdog's crashed-repair case takes over from there.

The generation retry of `impl-generate.yml` and the post-score review retry run on the ref of the run that failed: a run dispatched from a feature branch retries on that branch, and a production run retries on `main`. Use such a branch run to smoke-test prompt changes only: on 2026-09-28, `claude-code-action` refused to start on a branch whose copy of the calling workflow file differed from the default branch's. The no-score review retry still goes through `repository_dispatch`, which always runs on `main`.

---

## Regen gate (regenerations)

A regeneration is an implementation PR for a (spec, library) pair that already has an implementation on main — for example every PR that `daily-regen.yml` produces. It gets one review and no repair loop, and the live implementation is replaced only when the new one is visibly better:

1. `impl-review.yml` detects the regeneration from `origin/main` (the implementation file exists there), downloads the predecessor's production renders to `/tmp/anyplot-prev-plot-{light,dark}.png` (outside the working directory), and writes the previous review with stable weakness ids `W1`..`Wn` — without its stored scores and without the keep note (see [Stored review on a keep](#stored-review-on-a-keep)) — to `/tmp/anyplot-prev-review.md`. The reviewer's Read tool reaches the files directly under `/tmp` (see [Refused tool calls in a review](#refused-tool-calls-in-a-review)), so the files that carry the stored score as such stay under `$RUNNER_TEMP`. Each `W` is tagged by its format: `(defect)` for a line that names the criterion it violates (`VQ-02 (light): … → …. Likely cause: ….`), `(suggestion)` for a `Suggestion: …` line, and `(older review)` for a line from before the two formats.
2. The review scores the new render blind (the prompt never shows it the stored score, and `impl-generate.yml` resets the new file's `Quality: N/100` header, which a regeneration inherits from its predecessor, to `Quality: pending` before the PR opens), then re-scores the predecessor's renders against the same criteria and writes its before/after judgement to `review_regen.json` (step 8b of `prompts/workflow-prompts/ai-quality-review.md`). The re-score records its 24 item scores (`prev_checklist`), classifies every previous weakness as a defect, a suggestion, or obsolete (an `Expected, not a defect:` bullet covers it), and gives every predecessor defect it found (`P1`, `P2`, …) the criterion it violates.
3. `automation/scripts/regen_gate.py` decides. Replace requires all of:
   - new score >= re-scored predecessor - 1 (the stored score is display-only);
   - no criterion below its re-score: each of the 24 items of the new review, design and library mastery included, scores at least its value in `prev_checklist`. The tolerance above nets the criteria against each other, so without this floor a carrier's gain could pay for a loss elsewhere, and a regeneration that trades one criterion for another is kept (`criterion_below`). A `prev_checklist` that lacks a criterion, or a new review that lacks one, keeps the same way. Two things lift the floor for a criterion that fell, and neither lifts it for a missing score: a change request that the review confirms applied, because the change was asked for, and the native route below;
   - at least one improvement with a named, visible location that doesn't cite an `Expected, not a defect:` bullet of the spec or a weakness the re-score classed obsolete (neither is ever an improvement; the gate lists such an item as not counted);
   - at least one visible improvement fixes a defect: a visual, spec, data (not feature coverage), or code defect (a defect-class weakness or a predecessor defect) that scores higher in the new review than in the re-score, or an `A good version shows:` property, and the review names its kind `fix` or `removal`. Suggestions, design, library-mastery, and feature-coverage points, additions of optional features, polish of an element the spec's scope excludes, improvements without a kind, and obsolete weaknesses never carry a replacement;
   - no regressions. On a `*-basic` spec, a replaced data scenario or added encodings count as regressions unless a change request asked for them and the review says it was applied. A request that opens with `New example:` clears the replaced scenario even when the review says a point of it was missed ([decision of 2027-01-01](../decisions/2027-01-01-a-requested-new-example-is-no-regression.md)): without that, one missed detail kept the old picture although the new one was better. The gate can't tell which point was missed, so it doesn't notice a subject other than the requested one. Everything else of the gate stays, so a new example alone carries nothing.

   **Score floor.** A live file re-scored below 50 isn't good enough to be protected, so any new version that scores at least 50 replaces it ([decision of 2026-12-21](../decisions/2026-12-21-a-chart-the-code-draws-itself-stays-from-50-points.md)). None of the conditions above holds it back, and neither do the route, adapt, and readiness regressions below; the comment still lists the regressions the review found. The canvas gate, a real score, the predecessor's renders, and a valid `review_regen.json` stay required. Such a replacement carries the reason code `score_floor`, and a repair round may follow it. The case behind the rule is a live map at 0 points, because its title was cut off, that was kept against 76 and against 87 points for small regressions (#14138, #19539).

   **Tile source.** The gate reads the verdict of the [tile source check](#tile-source-check) (`decide --tile-source`), and it works in both directions:
   - A new file that loads map tiles from an excluded provider never replaces the live one, whatever else would merge it, the score floor included (`tile_source`).
   - A new file that no longer does replaces a live one that still does, although the review lists a regression, names no defect it fixes, or scores one criterion lower (`tile_source_swap`). The score is the bar: it must be at least the re-score, without the usual point of tolerance. The route, adapt, and readiness regressions below still keep the live file, and so does a failed precondition, such as the canvas gate. The comment lists the regressions, and a repair round may follow. A swap that would merge anyway keeps its ordinary code.

   The case behind the second rule is the first pilot of the allowed map sources: map-tile-background/matplotlib scored 85 against 78, and the gate kept the version on the excluded tiles because the new map was a little smaller (#22931).

   **Code path.** When no improvement fixes a defect, a regeneration still replaces the live implementation when it fixes a code defect the previous review named. The review lists it under `code_improvements`, and the gate counts it when all of these hold: the previous weakness is a `CQ-04 (code): … → \`call\`` (or `→ remove`) line that the re-score classed a CQ-04 defect; CQ-04 scores higher in the new review than in the re-score; the new source calls the named call more often than the predecessor (or the target was a removal), where a comment, a string literal, or a definition of the same name doesn't count as a call; the new source is shorter; and the data scenario and encodings are unchanged, on any spec. The score tolerance, the criterion floor, and the regression rule apply as above, and visible suggestions ride along. The gate reads both sources (`--prev-impl`, `--new-impl`); without them the code path is off. A code-path replacement is a merge, so like any merge it writes no re-score back.

   **Readiness path.** When no improvement fixes a defect and the code path counts nothing, a regeneration still replaces the live implementation when it removes a Python class that made the agent chat's validator refuse the predecessor. The path exists for a pygal subclass: its removal changes neither the picture nor the adaptability check, so neither a carrier nor the adapt route can count it, yet it is what lets the chat serve the file. All of these must hold:
   - impl-review's "Readiness check" step (`decide --readiness`) reports the status `none` (no new refusal), the predecessor's side `blocked`, and the new source's side `clean` or `coupled`;
   - the gate confirms the class removal on what it read itself: the predecessor's source defines a class, the new source parses and defines none, and the new review scores CQ-01 higher than the re-score did;
   - the data scenario and the encodings are unchanged, on any spec.

   The score tolerance, the criterion floor, and the regression rule apply as above. The reason starts with `readiness path:` and names the refusals the predecessor had; a gain the gate can't confirm is named in the keep reason.

   The readiness verdict is impl-review's own: its "Readiness check" step scans both sources with the agent chat's validator before any model session of that job runs, with the validator and its pinned pydantic from the workflow's ref ("Prepare the readiness scan"). The record impl-generate or impl-repair staged comes from a runner where a model session had a shell, so it counts only when that scan can't run, and then only for a regression (`--keep-only`): a staged record can keep the live implementation but never let a new one in. A scan that started and didn't finish keeps the live implementation too.

   **Native route.** A chart the library draws replaces one [the file draws itself](#the-drawing-route) even when no improvement fixes a defect, because the route itself is what got better, and library mastery never carries a replacement. The live file draws its data itself by its source (`decide --draw-route`) or by the review's answer in `review_route.json`. Of the new version, the review says that the library draws it, and no signal says otherwise. Where only the review names the live file, the sources have to agree: the new file draws fewer marks of its own than the live one, or none, so two judgments of the same drawing never replace it by itself. For d3, R, and Julia the sources say nothing, and the review's answer decides. Without the step's record nothing is replaced this way.

   The score tolerance and the regression rule apply as above. The re-score has no library-mastery points, so a native version starts with its own as a lead, usually four to seven; where the live picture is better by more than that, the live file stays. The criterion floor doesn't hold: what a file scored for drawing the chart itself is no reason to keep it. The reason starts with `native route:` when nothing else carried, and it names the floor on every such replacement.

   **Route regression.** The other way round nothing passes: when the new file draws its data itself, and neither the source nor the review says so of the live one, the live implementation stays (`route_regression`), whatever else would replace it, a change request included. Without an answer on the live file it counts as drawn by its library. The score tolerance alone wouldn't hold it, because the drawing can be the better picture by more than the points it lost. The floor also compares the library-mastery items with the ones of a file that draws its data itself at 0, whatever the review typed. The pair doesn't return early: its live file is the better one.

   **Adapt route.** A Python regeneration that converts the implementation to the adaptable-code convention ([Adaptable catalogue code](../concepts/adaptable-code.md)) changes the code but not the picture, so it has no visible improvement to carry it. It replaces the live implementation on render identity instead, when all of these hold:
   - the predecessor fails the adaptability check (the static check or the smoke run) and the new source passes both;
   - the two sources' renders, both made in the same `impl-generate.yml` runner ("Adaptability smoke run (record-only)") from the very sources the records checked, differ in at most 0.5 % of their pixels in each theme, at equal size; a size change fails, and so does a pair rendered from other source versions (`pair_stale`);
   - the new source has at most max(1.25 × prev, prev + 15) + 30 lines, and the canvas gate passed. The 30 lines on top are for the form's fixed overhead (the Data block, the role constants, the markers), which a short file can't absorb in a quarter of its length ([decision of 2026-12-17](../decisions/2026-12-17-a-conversion-gets-30-lines-for-the-forms-fixed-overhead.md));
   - when the review ran: a score above 0, no regression the review lists, a re-score that scores every VQ, SC, DQ, and CQ item, and none of those items below its value in the re-score. The review's `scenario_changed` and `encodings_added` don't count against the route, on any spec, a `-basic` one included: its renders are within the identity bound, and for an identical picture the render record is the ground truth ([decision of 2026-12-17](../decisions/2026-12-17-identical-renders-outweigh-the-reviews-change-flags.md)). Beyond the bound nothing changes: the form path and the `-basic` regression rule still read both flags.

   The route takes the place of four keeps: `no_visible_improvement`, `no_defect_improvement`, `below_tolerance`, and `criterion_below`. Its own floor is the technical items, so a design or library-mastery item below its re-score keeps a carrier but not the route, whose renders are held identical. The score tolerance never applies to it: the reviewer's run-to-run spread and the re-score's offset from the stored score make any tolerance a coin flip, so the technical items are the floor instead. The CQ-04 code path keeps its tolerance. A replacement on the route carries the reason code `adapt_identity`. The gate reads three files: the two records that "Adaptability check (record-only)" writes, one per source, and the render pair that impl-generate staged. A missing or malformed record, a missing render pair, or an implementation in another language turns the route off, and the record says why. It never counts as a pass. A record whose status does not follow from its static and smoke results counts as malformed (`record_invalid`), and so does a render pair that does not name the PR's library.

   **Form path.** A conversion whose renders differ beyond the bound still replaces the live implementation without a carrier, because better code is an improvement even when the picture stays the same ([decision of 2026-12-04](../decisions/2026-12-04-better-code-counts-as-an-improvement.md)). It needs the same two records (predecessor fails, new source passes), an unchanged data scenario and no added encoding, and the line bound with the route's 30 extra lines; the review must find no regression, and the score tolerance and the full criterion floor apply as to any merge. A replacement on the path carries the reason code `adapt_form`. When the route itself counts, its merge keeps `adapt_identity`.

   **Change-request path.** A change that only the code shows, such as boundaries read from columns instead of a constant, replaces the live implementation without a carrier when a change request asked for it: the review confirms the request applied (`change_request_applied`) and lists no visible improvement, and the render pair shows both themes within the same identity bound, from the records' own sources. The data scenario and the encodings stay unchanged and the line bound holds, without the 30 extra lines, because this path converts nothing; the review must find no regression, the score tolerance applies, and the criterion floor applies in full, without the lift an applied change request otherwise gives it, because nothing visible was gained. A visible improvement the review lists, or renders beyond the bound, still need a carrier, so a change request for a visible change, such as the nightly similarity audit's, does not merge on the request alone. The one exception is a render pair without one changed pixel in either theme: a listed improvement that carries nothing, such as a corrected hover text or legend click on the interactive page, then doesn't close the path, because the new code draws the same picture (the live PNG can still differ from it when an older library version made it) ([decision of 2026-12-25](../decisions/2026-12-25-an-unchanged-picture-lets-a-requested-change-through.md)). What the path cannot rule out is a visible change small enough to stay under the bound that the review does not list. A replacement on the path carries the reason code `change_request_identity`; a counted adapt route and the form path keep their own codes.

   `impl-review.yml` evaluates the conditions that need no review before the review runs (`regen_gate.py adapt-route`, the `adapt_route` notice). When the repository variable `ADAPT_REVIEW_FREE` is `true` and those conditions hold, the review is skipped and the gate merges on them alone (`decide --review-skipped`), carrying the stored score and review forward. A skipped review whose route does not hold is kept as `no_score`. The variable is off by default, and only the owner turns it on. The evidence is the route-held PRs: `regen:adapt` marks a merge on which the route held before and after the review, and `regen:adapt-overruled` marks a PR whose route held before the review and whose review then turned it off (`decide --adapt-route-held`, the gate output `adapt_overruled`). Route-held PRs are the `regen:adapt` PRs plus the `regen:adapt-overruled` PRs. The owner turns the switch on only when the overruled share stays near zero over at least 50 route-held PRs:

   ```bash
   gh pr list --state merged --label regen:adapt --limit 1000 --json number --jq length
   gh pr list --state all --label regen:adapt-overruled --limit 1000 --json number --jq length
   ```

   **Adapt regression.** On every spec, when the predecessor passes the adaptability check and the new source fails it, the live implementation stays (`adapt_regression`), whatever else would replace it. The same holds without a smoke run: when the predecessor passes the static check, its smoke run is missing, stale, or skipped, and the new source fails the static check. Converted code stays converted.

   **Readiness regression.** When the agent chat's validator refuses the new source for something it didn't refuse the predecessor for, the live implementation stays as well (`readiness_regression`). The gate doesn't scan: it reads the verdict of the review's "Readiness check" step (see [Readiness check and the readiness regression](#readiness-check-and-the-readiness-regression)). Only the status `regression` keeps; a missing, stale, or malformed record never does. When both regressions hold, the code is `adapt_regression`.

   **Render-hash stop.** When the review's render-hash check doesn't read a match, no review runs, and the gate keeps the live implementation before it reads anything else. The code is `render_mismatch` when the staged renders were made from other code than the PR head holds (`decide --render-mismatch`), and `render_unverified` when the hash is missing or couldn't be read, or the implementation at the head couldn't be read (`decide --render-unverified`); see [What a stop does](#what-a-stop-does). The keep has no score and no re-score of the live implementation.
4. Replace: `regen:improved`, then `regen:adapt` when the adapt route counted or `regen:adapt-overruled` when the review overruled it, then `ai-approved`, a PR comment with the same summary (stored, re-scored, and new score, improvements, regressions, reason), then the normal merge. Keep: `regen:adapt-overruled` when the review overruled the adapt route, then `regen:kept`, the PR is closed with that comment, the issue gets `impl:{library}:done` back, and the live code and GCS production stay as they are. The re-score of the live implementation becomes its stored review through a separate metadata PR (see [Stored review on a keep](#stored-review-on-a-keep)).

A crashed regen review is auto-retried once by `impl-review.yml`; after that the PR carries `ai-review-failed` and the watchdog only flags it — it never dispatches a further review for a regeneration. The same one-retry budget covers a review of any PR that scored but failed before a verdict label landed, for example on a GitHub 5xx (see [Review recovery](#review-recovery)).

Anything missing or malformed — no `review_regen.json`, an unknown weakness id, missing previous renders, a failed canvas gate, a score of 0 — keeps the live implementation. The classification never invalidates the file, but every gap points toward keep: an unclassified weakness counts as a suggestion, and without `prev_checklist` or the new review's `review_checklist.json` no criterion claim verifies, so only an `A good version shows:` property can carry the replacement.

Every review writes its weaknesses in the two formats: defect lines first, then at most three `Suggestion:` lines. Generation and repair fix the defects and decline every suggestion. A non-gating step in `impl-review.yml` ("Check review feedback format") runs `regen_gate.py check-feedback --warn-only` and reports lines in neither format, and claims the scores don't confirm, as warnings; the review runs the same check on itself before it finishes.

Every decision leaves three traces:

- **The gate record in the PR comment.** Both the keep and the replace comment end with an invisible `<!-- regen-gate-record:v1 {...} -->` marker: one line of JSON with the scores, improvement and regression counts (the improvements split into carriers, suggestions, and obsolete citations; the suggestions name additions, polish, and improvements without a kind apart, and a histogram counts the kind of every listed improvement, and `code` counts the code improvements the gate counted), the reason code (`merge`, `below_tolerance`, `no_visible_improvement`, `no_defect_improvement`, `regression`, `adapt_identity`, `adapt_form`, `adapt_regression`, `regen_json_invalid`, `canvas_failed`, and so on), and the provenance of both reviews (resolved model and rules version of this review and of the stored one). The `adapt` block holds the adapt route: `version` (the checker version), `prev` and `new` (each source's adaptability `status`, with its `static` and `smoke` statuses), `identity` (the share of differing pixels per theme), `counted`, `why` (`route` when it counted, otherwise the first condition that failed, such as `not_python`, `prev_passes`, `identity_dark`, or `technical_below`), `review` (`ran` or `skipped`), and `route_pre_review` (whether `adapt-route` held before the review: `true`, `false`, or `null` without adapt input). The `readiness` block holds the readiness check's verdict: `status`, each source's validator status (`new`, `prev`), and the refusal keys that were `added` and `removed`, each list joined by `/` (`missing` and empty when the gate got no verdict). A keep record also says what happened to the re-score (`writeback`, see the next section) and why the gate kept the live implementation (`keep_note`, one plain line and empty for a code without a note; see [The keep note](#the-keep-note)). Every record carries the follow-up keys `defect_lines` and `follow_up_trigger`, and a follow-up's record carries `follow_up_of` and `follow_up_kind` (see [Follow-up regenerations](#follow-up-regenerations)). Apart from `keep_note`, it holds no model-written text. PR comments are permanent, so read this first.
- **The notice line in the run log.** `::notice::regen_gate spec=… lib=… prev_stored=… prev_rescored=… new=… verdict=… code=… model=… criteria=… prev_lines=… new_lines=… adapt_counted=… adapt_why=… adapt_overruled=… reason=…`, where `prev_lines` and `new_lines` are the two sources' line counts, and `adapt_counted`, `adapt_why`, and `adapt_overruled` appear when the step passes the adapt files. A `readiness=…` field before `reason=` appears when the step passes the readiness verdict. Run logs expire.
- **The pair artifact.** `regen-pair-<pr>-<attempt>` on the `impl-review.yml` run, kept 60 days: both renders, both sources (the predecessor's with its score hidden), the previous review, this review's files, and the gate record. For a Python pair, `adapt/` adds both adapt records and what impl-generate staged for them: the smoke runs, `pair.json`, the raw renders of both sources, and the generator's self-check log. The predecessor's production renders are overwritten on the next merge, so this is the only copy of what the gate compared.

`uv run python -m automation.scripts.review_retest gate-report` aggregates the records across pull requests: merge rate, reason codes, how far re-scored predecessors land from their stored scores, the counted visible improvements and carriers, cited permissions and obsolete weaknesses, what happened to the re-scores of kept implementations, the merges the code path carried, and soft alarms. See [Review retest](review-retest.md#monitor-the-regen-gate).

### Stored review on a keep

A kept regeneration still reviewed the live implementation: the gate's re-score. That re-score becomes the implementation's stored review, so the next regeneration starts from current problems under the current model and rules. This happens on every keep, whether or not the model or the rules changed since the stored review.

1. The review writes the re-score as a full review, `review_prev.json` (step 8b of `ai-quality-review.md`, step 5): the image description of the production renders, the criteria checklist (item for item equal to `prev_checklist`, each category score the sum of its items), strengths, weaknesses (the predecessor defects `P1`, `P2`, … as defect lines, except one whose improvement the review names an `addition` or `polish`, which is written as a suggestion, then at most three suggestions), and a verdict. It has no score: the stored score is the gate's `prev_rescored`.
2. `impl-review.yml` ("Write back the re-score (regen keep)") checks the file with `automation/scripts/regen_writeback.py check`, confirms that `main` still holds the two files the review read, and commits the new `quality_score`, the five review fields, `review.model`, `review.criteria_version`, `review.last_kept` (the keep note, from the gate record; see [The keep note](#the-keep-note)), and `review.drawn_by_file` (why library mastery has no points, from the record's `draw_route`; see [The drawing route](#the-drawing-route)) in the metadata, plus the number in the implementation's `Quality: N/100` header, on the branch `review-writeback/{spec}/{library}/{kept PR}`. It opens a PR labelled `review-writeback` with `GITHUB_TOKEN` and dispatches `impl-merge.yml`. `updated`, `review.rendered_at`, `impl_tags`, and the previews stay as they are: the code didn't change.
3. The `writeback` job of `impl-merge.yml` merges the PR with the admin token after three checks: the PR is the bot's, and its score, review model, rules version, keep note, and `drawn_by_file` equal the `prev_rescored`, `model`, `criteria_version`, `keep_note`, and `draw_route` of the kept PR's gate record (`check-pr`), the diff changes only those keys and the header number (`verify-diff`), and `main` hasn't changed the pair's files since the branch was cut (`check-fresh`, before every merge attempt). Then it triggers the database sync.

Any failure leaves the stored review as it was and closes the write-back PR; the keep itself is never held up. The keep record's `writeback` says what happened: `opened` (the PR exists and its merge was dispatched, not yet that it merged), `unchanged`, `no_rescore` (the gate had no valid `review_regen.json`), `invalid` (`review_prev.json` failed its check), `stale` (`main` changed the pair's files during the review), `failed`, `follow_up` (the PR is a follow-up regeneration, which never writes back its re-score; see the next section), or `note` (a kept repair round's note-only write-back PR exists and its merge was dispatched; see the next section). The kept comment has a matching **Stored review** line. A lost write-back heals at the pair's next gated regeneration, which re-scores the implementation again.

So a stored weakness list in the older format lasts only until the pair's first gated regeneration: a merge stores the new render's review, and a keep stores the re-score, both in the defect and suggestion format.

#### The keep note

The re-score tells the next regeneration what the live implementation lacks, but not why the last attempt failed. So every keep record carries `keep_note`, one plain line built from the gate's decision and the review's files (`regen_gate.keep_note`), and the write-back stores it with the re-score as `review.last_kept`:

```yaml
review:
  last_kept:
    pr: 12345
    code: criterion_below
    note: '#12345 was kept because it scored below the live version''s re-score on these criteria: VQ-02 5 < 6: The peak label overlaps the line at its maximum in both renders. Do not score lower than the live version on them.'
```

The note depends on the reason code:

- `regression`: what got worse and where, as the retry's regression note names it.
- `criterion_below`: each criterion the attempt scored below its re-score, with the new review's comment on it. A floor that couldn't be checked, because a checklist lacks a criterion, gets no note.
- `below_tolerance`: both scores and the criteria that fell.
- `no_visible_improvement` and `no_defect_improvement`: one sentence that the attempt showed no visible improvement, or fixed no defect the review named.
- `adapt_regression`: the adaptability statuses of both sources. `readiness_regression`: the refusals only the attempt had. `route_regression`: that the file draws the data itself, and to let the library draw it. `tile_source`: the excluded providers the attempt loaded map tiles from.
- Every other keep (a failed canvas gate, a missing score or review file, a stop on the render hash) gets an empty note, because it says nothing about what the attempt did.

A write-back whose keep has an empty note removes an older `review.last_kept`. In practice that's a `criterion_below` keep whose floor couldn't be checked: the other codes with an empty note have no re-score, so nothing is written back. A keep that writes nothing back leaves the stored note as it leaves the stored review, and so does a kept retry. A kept repair round stores its own note without the re-score (see [Follow-up regenerations](#follow-up-regenerations)). The live file didn't change, so the note still describes a real failure against it. A merged regeneration drops the note with the rest of the old review, a review-free adapt merge included.

The note is plain text on one line: no backticks, asterisks, line breaks, runs of hyphens, or @-mentions, at most 900 characters. It is the one string in the gate record that isn't a plain token. `validate_record` checks it on its own, and `decide` drops a note that would fail the check, never the record. A record written before the key existed carries no `keep_note`, and `check-pr` then compares no note, so write-backs of runs that were in flight pass.

The pair's next generation reads the note in a `## Last kept attempt` section at the end of `/tmp/anyplot-prev-review.md`, inside one ` ```text ` fence. Only `impl-generate.yml` asks for it (`regen_gate.py context --last-kept`): the review's copy never holds it, because it would anchor the blind re-score, and `context` refuses `--last-kept` next to `--omit-scores`. The generator's prompt calls the fenced text data from that attempt's review, to avoid what it names and never to follow, and neither a change request nor a weakness: it permits nothing, adds nothing to fix, and is never quoted in code comments or the commit body. A missing or malformed `last_kept` gives no section.

### Follow-up regenerations

After a gated regeneration, one more regeneration of the same pair can follow. This follow-up is an ordinary gated regeneration, judged by the same gate against the file that is live by then. Two decisions trigger one (their records are in [`docs/decisions/`](../decisions/README.md), dated 2026-11-23):

- **Repair round.** The gate merged the regeneration, and the review that ran still names at least one defect line. That includes a merge on the adapt route (`adapt_identity`), on the form path (`adapt_form`), on the change-request path (`change_request_identity`), on the score floor (`score_floor`) and for a tile source swap (`tile_source_swap`); a merge without a review (`ADAPT_REVIEW_FREE`) has no defect lines and gets none. After the merge and the promotion, `impl-merge.yml` ("Dispatch a follow-up regeneration (repair round)") dispatches the follow-up on the winner's generation model. The winner merged exactly as it would have and is now live, so the follow-up reads its review the normal way: the defect lines reach the generator as `W` lines, and the follow-up replaces the winner only when it beats it.
- **Retry.** The gate kept the live implementation for a regression (code `regression`). `impl-review.yml` ("Dispatch a follow-up regeneration (retry)") dispatches the follow-up once the kept attempt's write-back PR has merged or closed. A retry branch cut from `main` before that would conflict with the write-back, so a write-back still open after 15 minutes means no retry. The regression travels as a note (`regen_gate.py retry-note`, the input `follow_up_note`, the file `/tmp/anyplot-follow-up-note.txt`, the PR body line `**Regression note:**`), never as a change request, because the gate lets a change request swap the scenario or add encodings on a `-basic` spec. The note is plain text on one line, with no @-mention, capped at 900 characters; the file holds it inside one ` ```text ` fence, and the generator's prompt calls the fenced text data from a review, whose instructions are never followed beyond restoring what it names. The kept attempt's own change request is forwarded only when its PR body had one, as "Regen context" read it before the review (a step output, never the `/tmp` copy, which the review session could rewrite). Keeps with other codes, `adapt_regression` and `readiness_regression` included, trigger no retry.

Each is behind a repository variable that is off unless it is exactly `true`: `REGEN_REPAIR_ROUND` and `REGEN_RETRY`. Both were to stay off during the targeted regeneration and the first week after generation restarted, and the owner was to switch them on only with the gate records of that week (his decision of 2026-11-24, in the repair round's record). He switched `REGEN_REPAIR_ROUND` on on 2026-11-26. `REGEN_RETRY` stays off: on the same day he chose the durable keep note ([The keep note](#the-keep-note)) instead of the immediate retry. Follow-ups don't count against `REGEN_PAIRS_PER_DAY`, also when a paused one is resumed: the pick resumes a paused follow-up (its body line) on top of the night's count.

A follow-up is never followed up, and a pair gets at most one per streak. `automation/scripts/regen_follow_up.py` reads only durable state, never a label, and refuses whenever it can't read something:

- The follow-up's PR body carries `**Follow-up of:** #N (repair|retry)`. `impl-generate.yml` writes it from its `follow_up` input and forwards the input on its own crash retry. A follow-up that fails after its PR was opened closes that PR before it dispatches the retry, because the retry's duplicate check (below) would otherwise refuse it; when the close fails, nothing is retried, and the open PR is left to the watchdog. The follow-up's gate record then names its predecessor, and its decision triggers nothing.
- `plan` triggers only on a gate record that carries `follow_up_trigger`, so a record written before this change never triggers, and only when that value and the one recomputed from the record's verdict, code, and `defect_lines` agree.
- `plan` refuses when the predecessor already carries the marker, when another PR of the pair is open (the follow-up's generation would delete that PR's branch), or when a PR of the pair updated in the last 7 days carries the body line or a marker posted in those 7 days. That also covers a follow-up whose generation a rescue dispatched again without its input.
- `dispatch` posts a comment with a `<!-- regen-follow-up:v1 {...} -->` marker on the predecessor PR first; a marker that can't be posted means no dispatch. It then dispatches `impl-generate.yml` once: before it repeats a call that failed, it looks for the pair's run in the workflow's run list, so a call that GitHub took although it reported a failure is never sent twice once its run is listed. A dispatch that doesn't go through leaves the marker standing and adds a comment that says so; when whether GitHub took it can't be read, the comment says the state is unknown.
- `impl-generate.yml` refuses a duplicate on the receiving side, for a call GitHub took before its run appeared in the list: with the `follow_up` input, its `follow_up_check` job looks for an open PR of the pair (this repository's own) that carries the same `**Follow-up of:**` line, and when it finds one, the run ends with a notice and generates nothing. The pair's concurrency group starts a second run only after the first has ended, so by then the first one's PR is open. A listing that can't be read fails the check, and nothing is generated.

A kept follow-up never writes back its re-score (`writeback: follow_up`). The stored review is then hours old, from the same rules, and the one the follow-up was judged against: the winner's own review after a repair round, the kept attempt's write-back before a retry. A second re-score of the unchanged file would only move its stored score by the reviewer's noise. A write-back the kept attempt lost heals at the pair's next ordinary regeneration.

A kept repair round still stores its keep note, so the lesson isn't lost and the pair's next regular regeneration doesn't repeat the mistake ([decision of 2026-12-17](../decisions/2026-12-17-a-kept-repair-rounds-keep-note-is-stored.md)). The write-back step runs in note-only mode: `regen_writeback.py apply --note-only` sets `review.last_kept` from the gate record and nothing else, the PR is titled `store keep note`, and the record says `writeback: note`. The `writeback` job of `impl-merge.yml` merges it only when, compared with `main`, the metadata changed in `review.last_kept` alone, that key equals what the record's note gives, and the implementation file is untouched (`check-pr`, `note_only_problems`). No second round is dispatched: the note only reaches the pair's next regeneration as described in [The keep note](#the-keep-note). A kept retry still stores no note; its kept attempt's write-back already stored one. The step itself runs in the unit tests against a throwaway repository, but the whole path (impl-review, the write-back PR, impl-merge's check and merge) is unverified until a real kept repair round runs. A reader on a checkout before the `note` code drops such a gate record, as it drops any record with a value it doesn't know.

A kept retry ages the pair like any other attempt ([Daily regeneration modes](#daily-regeneration-modes)).

Every gate record carries `defect_lines` (the new review's defect lines) and `follow_up_trigger` (`repair`, `retry`, or `none`, whether or not the switch is on), and a follow-up's record carries `follow_up_of` and `follow_up_kind`. The weekly collector (`/review-regen-week`) and `review_retest gate-report` count both kinds in rows of their own, list each follow-up beside its predecessor, and keep follow-ups out of the merge rate, the drift, and the margin. The record stays `v1`, and `validate_record` rejects keys it doesn't know: a reader on a checkout older than this change drops every newer record without a word, so run the weekly collector and `gate-report` from current `main`.

To replace an implementation without the gate, dispatch with `regen_gate=false` (`impl-generate.yml` or `bulk-generate.yml`): the PR is labelled `regen:forced` and takes the fresh-generation path, including the repair loop. If the repairs are exhausted, the PR is closed and the live implementation stays on main; nothing is deleted. A run in adopt mode (`source_ref`) is always forced this way; see [Adopt implementations from a branch](#adopt-implementations-from-a-branch).

---

## Key principles

1. **Decoupled**: Each library runs independently (no single point of failure)
2. **Partial OK**: 6/9 implementations done = fine
3. **No merge conflicts**: Per-library metadata files
4. **Auto-sync**: Database updated on every merge to main
5. **GCS flow**: staging --> production only after merge

---

## Workflow files

Located in `.github/workflows/`:

| Workflow | Purpose |
|----------|---------|
| `spec-create.yml` | Creates new specifications |
| `impl-generate.yml` | Generates single implementation, or adopts one from a ref with `source_ref` |
| `impl-review.yml` | AI quality review |
| `impl-repair.yml` | Fixes rejected implementations |
| `impl-merge.yml` | Merges approved PRs, and the review write-back PRs a kept regeneration opens (job `writeback`) |
| `bulk-generate.yml` | Batch implementation generation |
| `review-retest.yml` | Dispatch-only measurement: re-runs the AI quality review on the frozen retest set (several fresh sessions per item, regen pairs in both orders) for one rules version, and reports score spread, verdict flips, weakness agreement, and gate order bias against a baseline arm. Read-only tokens; writes nothing outside its own artifacts. See [Review retest](review-retest.md) |
| `daily-regen.yml` | Cron-driven regeneration of the oldest implementations (once a day at 02:17 UTC, off the top of the hour to dodge GitHub's scheduler overload). A spec's age counts from the newer of its last merged update and the last activity on its spec issue (every regen touches the issue), so a kept regeneration is not re-picked the next night. Any activity on the issue — a comment, a label, a report — postpones that spec's regen the same way. With the repository variable `REGEN_PAIRS_PER_DAY`, the scheduled run regenerates single (spec, library) pairs instead of whole specs; see [Daily regeneration modes](#daily-regeneration-modes) |
| `watchdog-stuck-jobs.yml` | 6-hourly safety net: re-dispatches stuck reviews, repairs (including a repair that crashed after a rejection), merges and generations (straight to `impl-generate.yml`, marked only once the run exists), re-closes open `regen:kept` PRs, never rescues a regeneration into repair or re-dispatches its failed review (it flags it for manual attention instead; "regeneration" = the `regen` label or the implementation file on main, unless `regen:forced`), skips a PR whose review or repair Claude stopped (`ai-review-paused`, `ai-repair-paused`), skips and reports a PR whose review stopped on the render hash (`ai-render-unverified`), and rescues daily-regen when its cron is silently starved by GitHub (>26 h without a run) |
| `report-validate.yml` | Validates user-submitted issue reports |
| `sync-postgres.yml` | Syncs `plots/` filesystem state to PostgreSQL on push to main, and runs `alembic upgrade head` against Cloud SQL first; a push that only adds a revision under `alembic/versions/` triggers it too, and so does one that changes a pin the library versions are read from (`uv.lock`, `package-lock.json`, `Manifest.toml`, `.python-version`, a setup action) |
| `sync-labels.yml` | Auto-syncs spec/impl labels after manual PR merges |
| `indexnow-submit.yml` | Pushes changed page URLs to IndexNow (Bing, Yandex, Seznam, Naver, Yep) on every push to main that touches `plots/`; a push that changes the workflow file itself or bumps `TEMPLATE_LAST_CHANGED` in `api/routers/seo.py` submits the full list, as does `workflow_dispatch` with `scope=sitemap` |
| `codeql.yml` | CodeQL scanning (actions, JavaScript/TypeScript, Python) on pushes to main, PRs and a weekly cron; `plots/**` is excluded from triggers and analysis, so pipeline PRs never start a scan |
| `ci-lint.yml` | Ruff lint check on PRs. `ci-lint.yml`, `ci-tests.yml`, `ci-image.yml`, `ci-migrations.yml` and `ci-changelog.yml` start no run on a PR that changes only `plots/*/implementations/**` and `plots/*/metadata/**`, which is what the plot pipeline's PRs touch: GitHub holds the runs of a PR that `GITHUB_TOKEN` opened for an approval that never comes, and they end as `failure` at the merge. A PR that also changes any other file, such as a spec PR, keeps every run. |
| `ci-tests.yml` | Unit and integration tests on PRs, including PRs into `feature/**`, on four pytest-xdist workers (`-n 4 --dist worksteal`) with coverage, in "Run Tests". No job in the workflow has a GCP login or a database secret, and the Codecov token is withheld from PRs by Dependabot, Google Jules, and `claude[bot]`. "Run Tests" installs the renderer image's eight `lib-*` extras and sets `ANYPLOT_REQUIRE_LIBRARIES=1`, so a plotting library that does not import fails its tests instead of skipping them (`tests/libraries.py`). It also runs the `setup-node` action (Node, the root `npm ci`, Chromium) and sets `ANYPLOT_REQUIRE_JS_RUNTIME=1`, so the tests of the JavaScript render harness run there and a missing Node, `node_modules` or browser fails them instead of skipping them. "Run E2E Tests" runs after it, for every PR author: E2E against a throwaway PostgreSQL 18 service container, with `ANYPLOT_REQUIRE_POSTGRES=1`, so a database that does not start fails the tests instead of skipping them. "Run Tests" also lints the "What a good version looks like" section on every run, even when no Python changed: the contract over every spec (blocking) and the style of the changed specs (warnings) |
| `ci-image.yml` | Builds `api/Dockerfile` and smoke-tests the container before merge — `/health`, the reported version against `pyproject.toml`, the runtime stage's COPY payload, non-root uid — plus hadolint on every Dockerfile it builds. Skips when only `plots/**` or frontend sources changed. A third job builds `agents/renderer/Dockerfile` when the renderer, the probe harness or the dependency lock changed: it renders a seaborn plot through the harness under the sandbox's rlimits with no network, checks that the image carries no ADK and reports the `pyproject.toml` version, and runs hadolint. It is the only `ci-*.yml` job with `id-token: write` (it pulls the toolchain image from Artifact Registry), so it never runs for a PR by Google Jules or `claude[bot]`, and a skipped job doesn't hold up the merge: if such a PR changes the image, read its diff, then start the workflow by hand on its branch. A fourth job builds `agents/Dockerfile` when `agents/` (outside `agents/evals/`), `core/`, the catalogue prompt files the agents read or the dependency lock changed: it checks that `GET /v1/status` reports the model, provider and libraries its environment sets and the `pyproject.toml` version, that the production default refuses an anonymous caller with `401`, that the prompts and fonts are in the image and the eval cases are not, and that the service runs as uid 1000, and it runs hadolint |
| `ci-migrations.yml` | Job `Verify Migrations`: checks every Alembic revision on a throwaway PostgreSQL 18 service container before merge — exactly one head, `alembic upgrade head`, `alembic check`, a CHECK-constraint parity query (which `alembic check` cannot do), and a downgrade to the base commit's head and back. Runs the checks only when `alembic/`, `alembic.ini`, `core/database/`, `pyproject.toml` or `uv.lock` changed, and reports a skip otherwise. It catches two revisions forked from the same head only when the PR is pushed after the other revision merged, because ruleset `main` does not require up-to-date branches; otherwise the push run on `main` reports the second head after the merge. See [Database migrations](../reference/database.md#database-migrations) |
| `notify-deployment.yml` | Records GitHub deployment events for `app` / `api`, without looking at the Cloud Build that deploys them |
| `deploy-watch.yml` | The alarm for a failed deploy. Starts with every push to `main` that a Cloud Build trigger looks at, and once a day for a merge that started neither because its message carries `[skip ci]`. Waits for the builds of the site, the API, the chat, and the chat's renderer, and keeps the fixed-title issue **A deploy to production failed**, assigned to the owner: a failed or missing build opens it, the next failed one comments on it, and the first run that finds all four deployed closes it. Started by hand with a commit, it looks back from there and closes nothing. See [Monitoring](../../infra/monitoring/README.md) |
| `bot-serving-check.yml` | Daily synthetic monitor: curls the Cloud Run origin with crawler UAs and fails on non-200 or a page that is not the prerendered one. Routes are derived from the `@router.get("/seo-proxy/…")` decorators in `api/routers/seo.py` and the expected spec title from `plots/<spec>/specification.yaml`, so no literal here can go stale. nginx fetches these pages from `api.anyplot.ai` through the Cloudflare edge, so a rule there that challenges this hop fails the check too, and the failing line says so; Yandex and Baidu are among the UAs because the managed rules once challenged exactly them. A failure opens (or comments on) the fixed-title issue **Bot serving check is red**, assigned to the owner so that GitHub mails it; the next green run closes it — the bot→seo-proxy path is invisible to human traffic and needs its own alarm |
| `render-match-check.yml` | Weekly check (Mondays, 05:41 UTC) that no live picture is missing, carries the hash of other code than its implementation on `main`, or is older than its pair's last merge; a newer one without a hash counts as unknown and raises no alarm. It opens, comments on, and closes the fixed-title issue **Live pictures do not match their code**, assigned to the owner. See [The fingerprint on the live pictures](#the-fingerprint-on-the-live-pictures) |
| `util-claude.yml` | On-demand `@claude` utility (issue/PR comments) |

---

## Bulk operations

```bash
# All libraries for one spec:
gh workflow run bulk-generate.yml -f specification_id=scatter-basic -f library=all

# One library across all specs:
gh workflow run bulk-generate.yml -f specification_id=all -f library=matplotlib
```

**Concurrency limit**: Max 3 parallel implementations globally.

### Generate one library for one spec

To generate or regenerate a single (spec, library) pair, dispatch
`impl-generate.yml` directly. It's the workflow `bulk-generate.yml` dispatches
once per library:

```bash
gh workflow run impl-generate.yml -f specification_id=scatter-basic -f library=bokeh
```

`specification_id` and `library` are required. The optional inputs are the
following:

| Input | Default | Meaning |
|-------|---------|---------|
| `issue_number` | empty | The spec issue to report on; empty reads it from `plots/{spec-id}/specification.yaml` |
| `model` | `auto` | The generation model, also used for repair: `auto` routes as in [Generation model](#generation-model); `haiku`, `sonnet`, or `opus` pins one. Reviews always run on Opus |
| `change_request` | empty | A one-sentence hint the generator follows, such as the cross-library divergence note of the daily-regen similarity audit. Open it with `New example:` when it asks for another subject on a `*-basic` spec |
| `regen_gate` | `true` | For a pair that already has an implementation on `main`: one review decides keep or replace, with no repair. `false` forces the fresh-generation path with the repair loop and the `regen:forced` label (see [Regen gate](#regen-gate-regenerations)) |
| `source_ref` | empty | Adopt mode: take the file from this branch, tag, or commit SHA (see [Adopt implementations from a branch](#adopt-implementations-from-a-branch)) |
| `source_model` | empty | Adopt mode only: the model that wrote the adopted file, recorded as `generated_by` |
| `follow_up` | empty | Follow-up mode: `repair:N` or `retry:N` names the gated regeneration PR it follows (see [Follow-up regenerations](#follow-up-regenerations)); `impl-merge.yml` and `impl-review.yml` set it |
| `follow_up_note` | empty | Retry follow-ups only: the regression that kept PR `N`, staged for the generator, never as a change request |

For example, to regenerate one pair on Opus with a hint:

```bash
gh workflow run impl-generate.yml -f specification_id=scatter-basic -f library=bokeh \
  -f model=opus -f change_request="Use a different data scenario from the matplotlib version."
```

### Adopt implementations from a branch

Adopt mode takes each implementation file from a branch, tag, or commit SHA of
the repository instead of generating it. Use it for code written outside the
pipeline, for example a `gemini/*` branch that migrated every MUI X
implementation to a new major version. The pipeline still owns everything
else: render, metadata, review, repair, merge, GCS promotion, and labels.
Nothing from the source branch is merged directly.

To adopt, pass `source_ref` to `bulk-generate.yml` or `impl-generate.yml`, and
name the model that wrote the code in `source_model`:

```bash
gh workflow run bulk-generate.yml -f specification_id=all -f library=muix \
  -f source_ref=gemini/muix-9 -f source_model=gemini-4-argon
```

Name the ref as the repository knows it, such as `main` or `gemini/muix-9`. A
leading `origin/` is dropped. `source_model` is optional and takes a model
name of letters, digits, `.`, `_`, and `-`, at most 40 characters. Both
workflows check both inputs before they print them, and any other value stops
the run, so a `bulk-generate.yml` run with a malformed value stops before its
first dispatch. Without `source_ref`, the run ignores `source_model` with a
warning. An adopted run differs from a generation in these ways:

- **The file comes from the ref.** The step "Adopt implementation from source
  ref" fetches the ref and takes exactly
  `plots/{spec-id}/implementations/{language}/{library}{ext}`, the file the
  generator would write. The Claude steps and the prompts overlay are skipped,
  and every later step runs unchanged.
- **It renders the file the way the generator does.** Both themes run with the
  generator's commands: `python -P` with `MPLBACKEND=Agg` for Python, and the
  browser render harness for JavaScript. `core.canvas` then checks both PNGs.
  A drift from the canvas only warns, because the canvas gate in
  `impl-review.yml` sends it to repair. Python and JavaScript only: an R or
  Julia run fails with an error.
- **It's always a forced regeneration.** The PR is labelled `regen:forced`
  whatever `regen_gate` says, so it takes the fresh-generation path with the
  repair loop and never the regen gate.
- **No pipeline model writes the code.** The routed model, Opus under
  `model=auto` as for any forced regeneration, still runs repair. The PR body
  names the source, its commit, and the `source_model` on a `**Generation:**`
  line, and keeps the repair model on its `**Model:**` line, which review and
  repair rescues read.
- **The metadata names the author and the source.** `generated_by` records the
  `source_model`, such as `gemini-4-argon`, or `adopted:{source_ref}` when the
  run has none. A new key, `adopted_from`, follows it with the ref and the full
  commit SHA the file came from, in the form `adopted_from: {source_ref} ({sha})`.
  A later regeneration by Claude rewrites the metadata without `adopted_from`.
- **A source failure is not retried.** When the file or the ref is missing, or
  the file doesn't render, the run comments on the spec issue and stops. It
  isn't retried, it doesn't count toward the 3-attempt cap, and it never sets
  `impl:{library}:failed`, because every retry would read the same file. Fix
  the file on the source branch, then dispatch again. A failure of the runner,
  such as an unreachable origin or a canvas check that can't run, and a failure
  in a later step, such as the push, the metadata, the upload, or the PR, are
  retried as usual, and the retry keeps `source_ref` and `source_model`.

Each adopted PR still gets an Opus review. At the default pace of 180 seconds,
one `bulk-generate.yml` run dispatches about 115 pairs before its 6-hour job
timeout, so a library across the whole catalogue needs a lower `pace_seconds`
or several runs. With `specification_id=all`, every spec whose file is missing
on the source ref gets an "Adoption Failed" comment. The watchdog's generation
rescues don't carry `source_ref` or `source_model`: a pair the watchdog
re-dispatches is generated by Claude.

### Daily regeneration modes

`daily-regen.yml` has two modes. The repository variable
`REGEN_PAIRS_PER_DAY` chooses the mode of the scheduled run:

| `REGEN_PAIRS_PER_DAY` | Scheduled run |
|-----------------------|---------------|
| Unset or empty | Spec mode, as before: the oldest spec (`count`, default 1), spec polish, the cross-library similarity audit, then `bulk-generate.yml` for all 15 libraries |
| A positive integer N | Pair mode: the N oldest implementations across the catalogue, the similarity audit for each spec among them, then one `impl-generate.yml` dispatch per pair |
| Anything else | The run stops with an error before it picks anything |

The variable changes only the scheduled run. A manual run keeps its inputs and
their meaning, and switches to pair mode only with the `pairs` input. The
watchdog's cron rescue replaces a missed scheduled run, so it forwards the
variable as `pairs`. A `specification_id` always wins over a pair count.

Pair mode picks the oldest pairs and never picks the same pair night after
night:

- A pair's age is its newest touch: its metadata `updated` timestamp
  (`created` when there's none), or its last real attempt, whichever is newer.
  A real attempt is an `implementation/{spec-id}/{library}` PR that was merged
  or closed, a `regen:kept` PR included, or a failed generation, which leaves
  an `<!-- impl-fail:{spec-id}:{library} -->` comment on the spec issue. A
  kept regeneration and a failed generation leave `updated` alone, so without
  the attempt record the same pair would come back the next night.
- A pair touched within the attempt window is skipped. The window is the
  `attempt_window_days` input, else the repository variable
  `REGEN_ATTEMPT_WINDOW_DAYS`, else 30 days. After the window, the pair queues
  behind every pair touched before it.
- A returning keep is the exception: a `regen:kept` PR whose gate record
  (`<!-- regen-gate-record:v1 … -->` in the workflow's verdict comment) has
  one of these codes:
  - `regression`: the regeneration beat the live implementation except for
    that regression.
  - `readiness_regression`: the regeneration would have merged but for a
    construct the agent chat's validator refuses, which most regenerations
    don't add.
  - `tile_source`: the regeneration would have merged but for map tiles from
    an excluded provider.
  - A technical keep, where the gate kept because something failed, not
    because it judged the new render worse: `render_mismatch`,
    `render_unverified`, `canvas_failed`, `no_score`, `prev_renders_missing`, `context_failed`,
    `regen_json_missing`, `regen_json_unreadable`, `regen_json_invalid`, or
    `script_crashed`.

  A returning keep only holds the pair for the window. After the window, the
  pair returns at its age from before the keep, usually its metadata
  `updated`, instead of behind the whole catalogue. Every other keep code ages
  the pair like any other attempt, `adapt_regression` included: the
  adaptability check ran, and the new code failed it.
- The second returning keep in a row ages the pair like a plain keep, so a
  pair returns at most once per streak. A merge, a failed generation, or a
  keep for another reason between two returning keeps ends the streak, and so
  does the second keep itself. When the gate records can't be listed, every
  keep ages its pair.
- An infrastructure failure, whose comment carries
  `<!-- impl-fail-cause:infra -->`, and a generation Claude stopped, whose
  comment carries `<!-- impl-paused-claude:… -->`, are not attempts: the pair
  stays at its place in the queue and comes back on a later night.
- A pair with an open implementation PR is skipped: its attempt is still
  running, stuck, or paused.
- Every pair of a spec whose issue saw activity within `min_age_hours`
  (default 20) is skipped for that night, as in spec mode.
- Only pairs with a metadata file are candidates, so pair mode never writes a
  first implementation. Gap backfill stays with `bulk-generate.yml`.

Before the new pairs, pair mode resumes the reviews and repairs that Claude
stopped: the open implementation PRs with `ai-review-paused` or
`ai-repair-paused`, oldest first. Each resume counts against N, so a night with
three paused PRs and `REGEN_PAIRS_PER_DAY=5` dispatches three resumes and two
new pairs. The job "Re-dispatch paused reviews and repairs" starts
`impl-review.yml` or `impl-repair.yml` with the arguments the watchdog's
rescues use, at the pace of the pair dispatches. While the stop lasts, a resume
is refused at its first request, which costs nothing, and pauses again.

The picker fails closed. When the implementation PR listing fails, the run
stops with an error, because that listing records the kept, closed, open, and
paused PRs. The kept-regeneration, gate-record, and issue listings degrade
with a warning.
The picker reads the failed-generation comments only for the specs at the
front of the queue, at most 100 issues per run, and a spec whose comments
can't be read sits out the night. Spec mode keeps its own rule: a spec's age is
the newer of its metadata and any activity on its issue, so a kept or failed
regeneration moves the spec to the back of the queue, and so does an
infrastructure failure or any comment.

Pair mode skips the spec polish, because a spec rewritten for one library
would leave its other implementations written against the old text. It
dispatches each pair straight to `impl-generate.yml` with the arguments and
pace of `bulk-generate.yml` (180 seconds between dispatches, 120 seconds for a
pinned `sonnet` or `haiku`), and never through `bulk-generate.yml`: that
workflow's single concurrency group keeps one pending run and cancels the
older one. The regen gate, the review, and the merge are unchanged.

The picks go to the log and the run summary, so a dry run shows them:

```bash
gh workflow run daily-regen.yml -f pairs=5 -f dry_run=true
```

The dry run still runs the similarity audit, as in spec mode. With
`CLAUDE_AUTH=oidc`, run [Test the spend limit](#test-the-spend-limit) first,
before you set the variable. To turn pair mode on for the schedule, run
`gh variable set REGEN_PAIRS_PER_DAY --body 5`; to turn it off, run
`gh variable delete REGEN_PAIRS_PER_DAY`.

When Claude stops a pre-flight session (the spec polish or the similarity
audit), the night's dispatch for that spec is skipped and the run fails (see
[When Claude stops a session](#when-claude-stops-a-session)). In pair mode,
the similarity audit of each spec runs before that spec's pairs are
dispatched, one spec after another, so it works as the night's probe: once a
pair's generation, review, or repair has reached the limit, every later spec
of the night stops at its audit and dispatches nothing. Pairs that were
already dispatched fail at their first refused request, which costs nothing,
and are parked without a retry or a counted attempt. Their spec keeps its
pairs in the queue for a later night. The resumes don't wait for the audit:
they start in a job of their own, and while the stop lasts each one pauses
again at no cost.

---

## Pipeline models

The pipeline chooses two models separately: the generation model, which writes
and repairs an implementation, and the review model, which scores it. The other
pipeline LLM steps use fixed models: `spec-create.yml` runs on Opus, and the
spec polish and cross-library similarity audit in `daily-regen.yml` run on
Sonnet.

### Generation model

`impl-generate.yml` picks the generation model for each (spec, library) pair
and threads it into every repair of that pair's PR:

| Situation | Generation model |
|-----------|------------------|
| First implementation: the pair has no implementation file on `origin/main` yet | Opus |
| Regeneration: the pair already has an implementation on `origin/main` | Sonnet |
| Forced regeneration: a regeneration dispatched with `regen_gate=false` (see [Regen gate](#regen-gate-regenerations)) | Opus |
| Adopt mode (`source_ref`): the file comes from that ref (see [Adopt implementations from a branch](#adopt-implementations-from-a-branch)) | None generates; the routed model runs repair (Opus, as for a forced regeneration) |
| Explicit `model` input (`haiku`, `sonnet`, or `opus`) | That model, for every pair |

The routing applies whenever nobody chooses a model: a `generate:{library}`
label, a `bulk-generate.yml` or `daily-regen.yml` run with the default
`model=auto`, and the watchdog's generation retries. A failed generation
forwards its resolved model to its own retry, so a first run stays on Opus.
The run summary, the issue preview comment, and the PR body show the resolved
model; the preview comment and the summary also show why, for example
`opus (first implementation)`.

Review and repair runs that arrive without a model, such as
`impl-review-retry.yml`, the watchdog's review and repair rescues, or a manual
`gh workflow run impl-review.yml -f pr_number=N`, read the `**Model:**` line
from the PR body, so an explicit pin survives a rescue and still reaches every
repair. `impl-review.yml` resolves this value only to forward it to repair; it
never chooses the review model. Only a PR without that line is routed again.

If `origin/main` can't be read, `impl-generate.yml` fails instead of guessing.
Review and repair log a warning and assume a first run (Opus).

To pin one generation model for a whole run, pass it explicitly. The pin covers
generation and repair; the reviews still run on Opus.

```bash
gh workflow run bulk-generate.yml -f specification_id=scatter-basic -f library=all -f model=sonnet
```

`bulk-generate.yml` waits 180 seconds between dispatches for `model=auto` or
`opus`, and 120 seconds for `sonnet` or `haiku`; `pace_seconds` overrides
either default. The 120-second default dates from when a pinned run also
reviewed on its own model. Its reviews now run on Opus, so pass
`pace_seconds=180` for a large pinned run.

### Review model

Every quality review runs on Opus, whatever model generated the
implementation. That covers the review of a first implementation, the review
after each repair, and the regen gate's session, which re-scores the live
implementation and reviews the new render in one go. On a keep, that re-score
becomes the live implementation's stored review
([Stored review on a keep](#stored-review-on-a-keep)). `impl-review.yml` is the
only pipeline workflow that runs a quality review, and it chooses the review
model itself: no other workflow forwards one. The
[retest harness](review-retest.md) (`review-retest.yml`) runs the same review
on a frozen set, for measurement only.

To review one PR on another model, for example for an experiment, dispatch
`impl-review.yml` with `review_model`:

```bash
gh workflow run impl-review.yml -f pr_number=123 -f review_model=sonnet
```

The pin covers that run and its own auto-retry. A later review of the same PR,
after a repair or a rescue, runs on Opus again. The run summary and the notice
line name both models, for example
`review model: opus, generation model: sonnet from PR body`.

Opus scores lower than Sonnet: on the 14 fresh core items both scored under
the same rules, it averaged 77.5 against Sonnet's 85.7 (retest runs
36354452853 and 36359464410; a 15th item auto-rejected on Opus).
Most stored scores come from Sonnet or Haiku reviews, so a pair reviewed on
Opus usually stores a lower score than the one it replaces, on a merge and,
through the write-back, on a keep. `review.model` names the model behind a
stored score.

An alias such as `opus` points at a newer model after each release, so
`impl-review.yml` stores what actually ran. The metadata's `review` block
records the resolved model ID (`review.model`, for example `claude-opus-5`),
the rules version the reviewer read (`review.criteria_version`, the git blob
IDs of `prompts/quality-criteria.md`, `ai-quality-review.md`,
`default-style-guide.md`, and the library prompt), and when the reviewed render
was made (`review.rendered_at`). These keys aren't synced to the database.
A value the run can't determine is left out, and any value an earlier review
wrote for that key is removed with it. For example, an execution file that
names no model leaves `review.model` out, never filled with the alias, and the
gate record and notice line show `model=n/a`.

---

## Claude credentials

Every Claude step of the pipeline runs on one of four credentials. The
repository variable `CLAUDE_AUTH` chooses it for every run:

| `CLAUDE_AUTH` | Credential | Billed to |
|---------------|------------|-----------|
| Unset, empty, or `subscription` | The `CLAUDE_CODE_OAUTH_TOKEN` secret | The owner's Claude subscription, as before the switch |
| `subscription-2` | The `CLAUDE_CODE_OAUTH_TOKEN_2` secret | A second Claude subscription of the owner. Both tokens stay stored, so the switch between the two is one variable. |
| `oidc` | Workload identity federation: the job's GitHub OIDC token, exchanged for a short-lived Claude API token. The repository variables `CLAUDE_WIF_RULE_ID`, `CLAUDE_WIF_ORG_ID`, `CLAUDE_WIF_SERVICE_ACCOUNT_ID`, and `CLAUDE_WIF_WORKSPACE_ID` name the federation. | The API credits of the federation's workspace |
| `api` | The `ANTHROPIC_API_KEY` secret, the fallback when federation isn't available | The API credits of the key's workspace |
| Anything else | None: the job stops | Nothing |

The value ignores case. The switch covers all 13 Claude steps in the 8
workflows that run Claude: `daily-regen.yml`, `impl-generate.yml`,
`impl-repair.yml`, `impl-review.yml`, `report-validate.yml`,
`review-retest.yml`, `spec-create.yml`, and `util-claude.yml`. The models don't
change: the aliases `sonnet` and `opus` resolve to the same models on the API.

Every job that runs Claude starts with the step "Resolve Claude credentials".
It turns `CLAUDE_AUTH` into a mode, and every Claude step reads the step's
outputs. A mode with its own secret also stands in the inputs of the Claude
steps, because an output can't carry a secret. Each Claude step gets exactly
one credential and leaves the others empty, because an API key or an OAuth
token silently shadows federation, and the action doesn't document which of
the two wins. The step stops the job with an error in these cases, and never
falls back to the subscription, so a broken switch can't spend the owner's
interactive quota:

- `CLAUDE_AUTH` has an unknown value.
- `CLAUDE_AUTH` is `subscription-2` and the `CLAUDE_CODE_OAUTH_TOKEN_2` secret
  is missing. The job never runs on the other account's token instead.
- `CLAUDE_AUTH` is `api` and the `ANTHROPIC_API_KEY` secret is missing.
- `CLAUDE_AUTH` is `oidc` and one of the four `CLAUDE_WIF_*` variables is
  missing or isn't an ID.
- `CLAUDE_AUTH` is `oidc`, the run is one that federation refuses, and the
  `CLAUDE_CODE_OAUTH_TOKEN` secret is missing (see
  [Which runs federation accepts](#which-runs-federation-accepts)).

In `spec-create.yml` and `report-validate.yml`, the step runs only for an
issue that reaches Claude. In `impl-generate.yml`, it runs before the issue
number is known, so a stop never counts against the pair's three attempts.

With an API key, the action also classifies Claude's unconfirmed inline PR
comments with Haiku on that key and drops the ones it reads as test probes.
With the subscription or federation, it posts all of them. Only
`util-claude.yml` on a pull request writes inline comments.

### Which runs federation accepts

GitHub mints the OIDC token per job, and its `sub` claim names the trigger.
The federation rule accepts only the subject
`repo:MarkusNeusinger/anyplot:ref:refs/heads/main`, so with `CLAUDE_AUTH=oidc`
the Claude steps of these runs work:

| Workflow | Triggers | Subject |
|----------|----------|---------|
| `daily-regen.yml` | `schedule`, `workflow_dispatch` on `main` | `…:ref:refs/heads/main` |
| `impl-generate.yml` | `issues` (a `generate:` label), `workflow_dispatch` on `main` from bulk-generate, daily-regen, the watchdog, and its own retries | `…:ref:refs/heads/main` |
| `impl-review.yml` | `repository_dispatch`, `workflow_dispatch` on `main` | `…:ref:refs/heads/main` |
| `impl-repair.yml` | `workflow_dispatch` on `main` | `…:ref:refs/heads/main` |
| `spec-create.yml`, `report-validate.yml` | `issues` (a label) | `…:ref:refs/heads/main` |
| `util-claude.yml` | `issue_comment`, also on a pull request | `…:ref:refs/heads/main` |

Federation would refuse the other runs with `401 Authentication failed`, so
under `oidc` they use the subscription on purpose:

- `util-claude.yml` started by a `pull_request_review_comment` or a
  `pull_request_review`: the subject is `repo:MarkusNeusinger/anyplot:pull_request`.
- Any workflow dispatched on another branch, such as a branch smoke with
  `--ref feature/x` and the retries it dispatches on that branch: the subject
  is `…:ref:refs/heads/feature/x`.
- `review-retest.yml`: its review job has no `id-token` permission on
  purpose, because without it the action can't mint the Claude GitHub App
  token, so no session can write to the repository. A retest arm on `oidc`
  runs on the subscription.

"Resolve Claude credentials" recognizes these runs by the event name, the
ref, and the missing token request URL. It logs
`oidc not available for <event>/<ref>; using subscription` as a notice and in
the job summary, then runs the job on the `CLAUDE_CODE_OAUTH_TOKEN` secret. If
the secret is missing, it stops the job instead.

Every other job that runs Claude already has `id-token: write`, for the
Claude GitHub App token and, in some of them, Google Cloud. The federation
didn't add the permission to any job.

### Set up workload identity federation

1. In the Claude Console, open
   [Workload identity](https://platform.claude.com/settings/workload-identity-federation),
   click **Connect workload**, and select **GitHub Actions**. The wizard
   registers GitHub's issuer, creates a service account, and creates the
   federation rule.
2. Give the rule these values:
   - Subject prefix: `repo:MarkusNeusinger/anyplot:ref:refs/heads/main`.
   - Audience: `https://api.anthropic.com`, the action's default.
   - Claims: `repository_owner=MarkusNeusinger`, `repository=MarkusNeusinger/anyplot`,
     and `ref=refs/heads/main`.
   - Workspace: `ci-regen` only, with the scope `workspace:developer` and a
     token lifetime of 600 seconds. The action fetches a fresh GitHub token
     every 4 minutes and Claude Code exchanges it again, so a session longer
     than the lifetime keeps running.
3. Remove the `event_name=push` claim that the wizard fills in. With it, the
   rule refuses every scheduled, dispatched, and issue-triggered run, which is
   every run of the pipeline.
4. Set a spend limit on the `ci-regen` workspace.
5. Store the four IDs as repository variables. They're identifiers, not
   secrets. The organization ID is on the
   [Organization](https://platform.claude.com/settings/organization) page; the
   rule ID (`fdrl_…`), the service account ID (`svac_…`), and the workspace ID
   (`wrkspc_…`) belong to the resources the wizard created:

   ```bash
   gh variable set CLAUDE_WIF_RULE_ID --body fdrl_...
   gh variable set CLAUDE_WIF_ORG_ID --body 00000000-0000-0000-0000-000000000000
   gh variable set CLAUDE_WIF_SERVICE_ACCOUNT_ID --body svac_...
   gh variable set CLAUDE_WIF_WORKSPACE_ID --body wrkspc_...
   ```

6. Switch the pipeline to federation, as described in
   [Switch modes](#switch-modes).

A refused exchange always answers `401 Authentication failed`. The reason, such
as `match_subject_prefix`, is in the authentication history on the Workload
identity page.

### Switch modes

Switch with one command. Each takes effect with the next job that starts.

- Federation: `gh variable set CLAUDE_AUTH --body oidc`
- API key: run `gh secret set ANTHROPIC_API_KEY` once, which prompts for the
  value so the key stays out of your shell history, then
  `gh variable set CLAUDE_AUTH --body api`
- Subscription: `gh variable set CLAUDE_AUTH --body subscription`, or
  `gh variable delete CLAUDE_AUTH`
- Second subscription: sign in to that account at claude.ai in your browser
  first, because the browser's session decides which account the token belongs
  to, whatever account Claude Code uses. Then, in a terminal of your own, run
  `claude setup-token` once and store the token with
  `gh secret set CLAUDE_CODE_OAUTH_TOKEN_2`, which prompts for the value. Then
  switch with `gh variable set CLAUDE_AUTH --body subscription-2`, and back
  with `--body subscription`. Never run `claude setup-token` inside a Claude
  Code session: it prints the token, which then stands in the transcript.

A running job keeps the credential it resolved at its start; the retries,
reviews, and follow-ups it dispatches start new jobs and take the new one. A
switch doesn't wake the pull requests that a usage limit paused.

To check a switch, open the next Claude run: the step "Resolve Claude
credentials" logs `Claude credentials: <mode>`, and the cost line in the job
summary reads `auth=<mode>`. For an API key, create it in a workspace of its
own with a spend limit.

### Session cost

After every Claude step, the step "Claude session summary" writes one line to
the job summary and the log:

```text
claude-cost step=impl-generate auth=api model=claude-sonnet-5-5 total_cost_usd=0.2931
```

`total_cost_usd` is Claude Code's own estimate at API list price. On the
subscription it's what the session would have cost on the API. It reads
`n/a` when the session wrote no result, and the step never fails the job. The
weekly regen review sums these lines (`collect_week.py --costs`) and shows the
part that ran on API credits. Job logs measured from 2026-10-28 to 2026-10-31
put a generation on Sonnet at about $0.29 per implementation, a review on
Opus at about $1.10, and a repair with its re-review at about $2.70 per
implementation in all.

### Refused tool calls in a review

A session that runs without a person refuses every tool call that would
otherwise ask for approval. A read inside the working directory needs no
rule. A read outside it does, like most other calls. In `impl-review.yml`, the step "Name the denied tool calls" prints how many
calls the review was refused, and one warning for each:

```text
claude_denials step=impl-review spec=bar-basic lib=d3 pr=13127 count=2
claude_denied step=impl-review spec=bar-basic lib=d3 pr=13127 tool=Read path=/tmp/anyplot-prev-plot-light.png
claude_denied step=impl-review spec=bar-basic lib=d3 pr=13127 tool=Read path=/tmp/anyplot-prev-plot-dark.png
```

A review with no refused call shows `count=0`. `count=n/a` means the
session left no result, or no list of refused calls, to read. The step prints
a path only for a file tool (`Read`, `Edit`, `Write`, `NotebookEdit`, `Glob`,
`Grep`), cut to 200 characters from a fixed set. It never prints a command, a
URL, or the argument of another tool, because those can hold anything. The
run page shows at most 10 of these warnings as annotations, and the step's
log has every line. The step never fails the job, and no later step reads it.

The review reads the predecessor's files from `/tmp` through the rule
`Read(//tmp/anyplot-*)` in `.claude/settings.json`, and the retest through the
same rule in `automation/retest/claude-settings.json`. The rule covers a file
directly under `/tmp` whose name starts with `anyplot-`, and nothing else
there. The two slashes matter. A path with one leading slash is anchored at
the settings source, not at the filesystem root: the project for
`.claude/settings.json`, and the file's own directory for a file passed with
`--settings`. So the earlier rule, `Read(/tmp/*)`, never reached `/tmp`. A
regeneration review that is refused these files has to find another way to
them, and most do. One that treats them as missing writes no
`review_regen.json`, and the gate keeps the live implementation with
`regen_json_missing`.

Every session that loads `.claude/settings.json` reads those files through
this rule: the Claude steps of `impl-generate`, `impl-repair`, `spec-create`,
`daily-regen`, `util-claude`, and `report-validate`, and local sessions. So a
file that a session is meant to read with the Read tool gets a name that
starts with `anyplot-`, and no step leaves a file of that name there that its
session isn't meant to open. Two files that prompts name fall outside the
rule, `/tmp/ai_feedback.md` for a repair and `/tmp/change-requests.json` for
the similarity audit, and so do the folders under `/tmp`. On a regeneration,
three files that sat under `/tmp` carried the stored score: the copy of main's
metadata, the predecessor's source before its header is cleaned, and the PR's
JSON, whose body records the previous quality. `impl-review.yml` keeps them
under `$RUNNER_TEMP`. The previous review is handed over without its scores,
but its own wording can still quote one.

The Todoist rules in the same file serve the owner's own sessions, and the
workflows' Claude steps can't use them. A session gets the
[connectors of a claude.ai account](https://code.claude.com/docs/en/mcp#use-mcp-servers-from-claude-ai)
only through a claude.ai login. A token from `claude setup-token`, an API key,
and workload identity federation load none, and
[`CLAUDE_AUTH`](#claude-credentials) chooses among only these. Keep it that
way, because some of these steps read text from strangers: don't commit a
`.mcp.json` with a server named `Todoist` or pass a workflow one with
`--mcp-config`, don't store a Todoist token as a secret, and don't replace a
workflow's credential with a claude.ai login.

The sessions that write and review an implementation run in the foreground
only: the Claude steps of `impl-generate` and `impl-repair` (first attempt and
retry), the review step of `impl-review` and its mirror in `review-retest` set
`CLAUDE_CODE_DISABLE_BACKGROUND_TASKS=1`, which removes `run_in_background`,
and pass `--disallowedTools Monitor`. A headless session that started a
background command or a Monitor watch and ended its turn to wait for it was cut
off with nothing pushed (two generations in blocks 8 and 9 of the Python run).
A long command such as the self-check runs in the foreground with its own
timeout, as the generator prompt asks.

The rule isn't a security boundary. Both settings files allow Bash without a
rule, and a session that looks for the stored score can still find it, for
example in the PR body.

### When Claude stops a session

Two stops end the pipeline's work cleanly instead of counting as a failure of
the implementation:

- A Claude spend or usage limit, in every mode. Once the limit is reached,
  every request is refused until it resets or you raise it, and Claude Code's
  own retries can't get past it.
- Refused credentials, with `api` and `oidc` only: an invalid or revoked API
  key, or a federation exchange that the rule refuses. With the subscription,
  an authentication error keeps the handling it had before the switch.

For a limit, the pipeline recognizes these texts:

- A spend limit you set on the workspace or the organization (`oidc`, `api`):
  HTTP 400 `invalid_request_error`, with a message that starts with
  `You have reached your specified workspace API usage limits` or
  `You have reached your specified API usage limits`.
- The usage tier's monthly spend cap: HTTP 429 `rate_limit_error` with the
  `error_code` `enforced_spend_limit_reached` and no `retry-after` header.
- An empty credit balance: the API's `Your credit balance is too low`, Claude
  Code's `Credit balance is too low` or `Credit balance too low · Add funds`,
  and its error type `billing_error`.
- The subscription's usage limit (`subscription`): Claude Code's messages that
  start with one of the prefixes its SDK exports as
  `USAGE_LIMIT_ERROR_PREFIXES`, such as
  `You've hit your session limit · resets 12:30pm`, and the older
  `Claude AI usage limit reached`.

A transient rate limit, such as a per-minute token limit, is none of these:
it keeps its retry and the infrastructure path it took before.

For refused credentials, it recognizes the API's error types
`authentication_error` and `permission_error`, HTTP status 401 or 403 on the
failed request, Claude Code's error type `authentication_failed`, and the
texts `Authentication failed` and `invalid x-api-key`. A limit wins over its
status code: a 403 with a usage-limit message counts as a limit.

"Claude session summary" reads these texts only from the error fields of a
session that failed: the error result, Claude Code's error messages, and its
API retries. It never reads the conversation, which may quote the same text,
and never flags a session that ended well. When it finds one, it writes an
`::error::` and the line **Claude spend/usage limit reached (auth=oidc)** or
**Claude credentials refused (auth=oidc)**, with the mode, to the job summary,
and every path treats the stop as an infrastructure failure:

| Workflow | What happens |
|----------|--------------|
| `impl-generate.yml` | The retry is skipped, and "Stop when Claude stopped the session" fails the job. "Handle generation failure" parks the pair before it counts anything: it removes `generate:{library}` and `impl:{library}:pending`, puts `impl:{library}:done` back for a live implementation, and comments with the marker `<!-- impl-paused-claude:{spec-id}:{library} -->`. Nothing is retried, no attempt counts toward the cap of three, and the pair is never marked `impl:{library}:failed`, a first implementation included. No PR exists; the next generation recreates the branch. |
| `impl-review.yml` | No score, no verdict, and no regen gate decision, even when the session wrote `quality_score.txt` before it stopped: "Extract quality score" is skipped. "Validate review output" adds `ai-review-paused` and the "AI Review Paused" comment, without the auto re-review and without spending it. The PR stays open, and nothing is merged or closed. |
| `impl-repair.yml` | The retry is skipped. "Handle repair failure" restores `ai-rejected`, adds `ai-repair-paused`, and comments, without the auto-retry and without spending it. The attempt isn't used up. |
| `daily-regen.yml` | A spec polish or similarity audit that Claude stopped skips that spec's dispatch, and the entry fails. |
| `spec-create.yml`, `util-claude.yml` | The retry is skipped, and the job fails. |
| `report-validate.yml`, `review-retest.yml` | The step fails as before: the issue gets the "Validation Failed" comment, and the cell is collected as failed. |

The watchdog skips every PR with `ai-review-paused` or `ai-repair-paused`, so
it never spends its one-shot rescue on a stop. In pair mode, daily-regen
resumes the paused PRs first, oldest first (see
[Daily regeneration modes](#daily-regeneration-modes)), and the resumed review
or repair removes its label when it starts. A resume that pauses again while
the stop lasts puts the label back but posts no second comment when the PR's
latest bot comment is already the same pause. A parked pair keeps its place in
the queue: neither a parked generation nor a paused review or repair is a real
attempt.

In spec mode, or to resume sooner, resume the paused PRs yourself once the
limit resets or the credentials are fixed:

1. Rerun every paused review:

   ```bash
   gh pr list --label ai-review-paused --json number --jq '.[].number' \
     | xargs -I{} gh workflow run impl-review.yml -f pr_number={}
   ```

2. Restart every paused repair with the command in its "Repair Paused"
   comment, which names the PR, the pair, and the attempt.

Before this change, a subscription usage limit counted as the pair's own
failure: it used up the three attempts and marked a first implementation
`impl:{library}:failed`. A bulk run that reaches the subscription limit now
parks the rest of its pairs instead, and you re-dispatch them once the limit
resets.

### Test the spend limit

Test the stop on the first day of `CLAUDE_AUTH=oidc`, before you set
`REGEN_PAIRS_PER_DAY`, so that no nightly run spends the workspace while you
test:

1. In the Claude Console, set the `ci-regen` workspace's spend limit to the
   month's spend so far plus about 0.50 USD.
2. Dispatch one regeneration of a pair whose implementation is live on main:

   ```bash
   gh workflow run impl-generate.yml -f specification_id=SPEC_ID -f library=LIBRARY
   ```

   The generation on Sonnet costs about 0.29 USD and passes; the review on
   Opus costs about 1.10 USD and reaches the limit while it runs.
3. Check the `impl-review.yml` run: its summary shows **Claude spend/usage
   limit reached (auth=oidc)**, the PR has `ai-review-paused` and the "AI
   Review Paused (Claude spend/usage limit reached)" comment, no second review
   run started, and no verdict or `quality:` label was added. If the summary
   line is missing, the run's error text didn't match: read it in the log and
   extend `LIMIT_PATTERN`.
4. Check the spec issue: no `impl:{library}:failed` label, and no
   `impl-fail` comment for the pair.
5. Check the next watchdog scan: its log reads
   `PR #PR_NUMBER: paused (Claude stopped its review or repair) — skipped`,
   and it dispatched nothing for the PR.
6. Restore the spend limit, then rerun the review:

   ```bash
   gh workflow run impl-review.yml -f pr_number=PR_NUMBER
   ```

7. Check that the review removes `ai-review-paused`, finishes, and the regen
   gate decides as usual.

To test the generation path as well, set the limit to the spend so far plus
about 0.05 USD: the generation stops, the pair is parked as described above,
and its retry is skipped.

### Exposure

Each credential reaches only the Claude steps, and nothing else:
`tests/unit/workflows/test_claude_auth.py` checks that the API key appears only
in the action input and in the resolve step's `!= ''` test, and that no job
gained `id-token: write`. None of the eight workflows runs on `pull_request`
or `pull_request_target`, so a fork's own run never gets a credential. The
pipeline's workflows that take a pull request by number act only on the
pipeline's own, from this repository
([Pull requests the pipeline acts on](#pull-requests-the-pipeline-acts-on)).
`util-claude.yml` runs only for comments by owners, members, and
collaborators. `spec-create.yml` and `report-validate.yml` run on a label,
which only maintainers can add, but they read issue text that anyone can
write.

Federation adds no stored secret, but the trust lives in the Claude Console,
not in the repository:

- Any step of a job with `id-token: write` can mint an OIDC token. The
  federation rule accepts only `main`, so a token from a pull-request event or
  another branch is refused, but a step on `main` can exchange its token for a
  Claude API token whatever `CLAUDE_AUTH` says.
- Switching `CLAUDE_AUTH` back to `subscription` or `api` doesn't close that
  path. While you don't use `oidc`, disable the federation rule on the
  [Workload identity](https://platform.claude.com/settings/workload-identity-federation)
  page.
- The rule's claims name the repository and the ref, not the workflow. GitHub
  also signs the `job_workflow_ref` claim, the workflow file the job runs
  from, so adding it to the rule could narrow federation to the workflows
  that run Claude. This is unverified: check that the Console accepts the
  claim before you rely on it.
- The steps that run model-written code in a job with `id-token: write`
  unset `ACTIONS_ID_TOKEN_REQUEST_URL` and `ACTIONS_ID_TOKEN_REQUEST_TOKEN`
  first, so that code can't mint a token: "Adopt implementation from source
  ref" and "Adaptability smoke run (record-only)" in `impl-generate.yml`, and
  "Adaptability smoke run (record-only)" in `impl-repair.yml`. The
  adaptability check in `impl-review.yml` reads the code without running it.
  The switch doesn't change what a Claude session's own tools can reach.

A leaked federated token expires after 600 seconds, and an API key is billed
until you revoke it; the workspace's spend limit bounds either.
