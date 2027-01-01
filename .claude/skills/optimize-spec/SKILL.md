---
name: optimize-spec
description: Take one published spec and make it better as a whole — look at its text, the code, the renders and the scores of all libraries, compare them with real sources of the field on the web, sort every finding by its cause (spec, implementation, rubric), show the owner one list and stop; after his yes change the spec text first and then regenerate only the pictures he picked. Use when the owner asks to optimize or improve one spec, to look closely at a much-shared or important plot type, or whether a spec and its implementations could be better. One spec per call, never the whole catalogue.
---

# Optimize one spec

One spec goes in, one list for the owner comes out. After his yes, the
spec text changes first and the pictures second, because a regeneration
reads the text and is graded against it.

| Task | Skill |
|---|---|
| One published spec, text and all its pictures | this one |
| A new spec right after its first full run | `/babysit-pipeline`, section 6 |
| Many specs, picked by votes, scores or staleness | `/audit-catalogue` |

The scripts of the check (`check_spec.py`, `check_spec.js`) live in
`.claude/skills/audit-catalogue/`; this skill calls them there.

## Rules

- **Two stops for the owner.** He picks from the list (step 4), and he
  gives the word for the merge and the regenerations (steps 5 and 6),
  each named: which pull request, which pictures. A picture that the gate
  refused gets one second attempt with a better request without a new
  question; a third one is a new question. (The pipeline's own follow-up
  after a merge isn't an attempt: it runs without a request, and the gate
  keeps the better picture.)
- **What is good stays.** The full treatment is for the most used plot
  types. For the rest, a picture is drawn again only when it is wrong,
  misleading, or hard to read. Leave small findings to `daily-regen`, and
  say in the report how many pictures stay.
- **Read-only until the first stop.** No dispatch, no pull request, no
  comment. Everything goes into `DIR`, outside every checkout.
- **Pictures only through the pipeline.** Never edit a file under
  `implementations/` or `metadata/`, except a refused draft on an `adopt/`
  branch (see "Gotchas"), and never merge an implementation pull request.
- **Sources stay few.** The look at real sources is a fixed step, but
  the pages you read don't go into the spec. A source is linked when a
  sentence of the spec rests on it: the original paper, standard or book
  first, a second one only when it adds something of its own. The clear
  case is a plot that carries the name of the person who published it.
  Most specs need none, and in doubt link none. The place is the
  `sources` block in `specification.yaml`
  (`docs/reference/repository.md`, "The sources block").
- **No topic lists.** Different examples per library come from
  `core/example_field.py`, not from a list in the spec.

## 1 · Collect

```bash
DIR=~/anyplot-audit/optimize/$(date -u +%F)-<spec>
git fetch origin main
uv run --extra agents python .claude/skills/audit-catalogue/check_spec.py <spec> --out "$DIR"
curl -s -o "$DIR/preview.png" "https://api.anyplot.ai/og/<spec>.png"
```

Note the absolute path and use it from here on. The answer of the owner
may come after midnight UTC, and the first line would then name a new,
empty directory.

Look at `sheet-light.png` and `sheet-dark.png` yourself before any agent
runs: do all libraries show the same kind of chart, which one falls out,
do several copy the same example? Look at `preview.png` at 400 pixels
wide, the size at which a shared link shows it.

## 2 · Check and compare

Start both with the Workflow tool in one message; they don't depend on
each other. `scriptPath` is absolute.

| Script | `args` | Answers |
|---|---|---|
| `.claude/skills/audit-catalogue/check_spec.js` | `{spec, dir, note}` | What is wrong today: five agents, about 5 to 15 minutes |
| `.claude/skills/optimize-spec/optimize_spec.js` | `{step: "expert", spec, dir, repo, who}` | What a reader from the field misses, against real sources: two agents, about 10 minutes |

- `note` says that the spec is published and not new, and names an
  exception the reviewers need. List there what you saw on the sheets,
  as points to confirm or refute. Every step takes a `note`.
- Call each script directly with its `scriptPath`. A small workflow that
  starts the others from a file is refused in auto mode.
- `who` is the profession that uses the chart, such as "a molecular
  biologist who publishes sequence logos".
- Save the results as `$DIR/result.json` and `$DIR/expert.json`. With
  `complete: false`, get the missing answer before you read anything into
  the rest. An agent that died is asked again by resuming the run
  (`resumeFromRunId`). An agent that answered and left something out
  (`unanswered` names a proposal or a library) needs a new run, because a
  resumed one returns the cached answer.

Recompute one or two of the confirmed numbers yourself.

## 3 · Sort by cause

| Cause | How you know it | Where it goes |
|---|---|---|
| Implementation | The finding breaks a spec line or a rubric item | One targeted regeneration |
| Spec | `rule: none`, or several libraries read a sentence differently | A sentence in the spec, then the regeneration |
| Same cause in several specs | A `grep` finds the pattern elsewhere | One rule in `prompts/`, in its own pull request, not a sentence per spec |
| Rubric | The review named the defect and scored it as fine | The next retest round (`docs/workflows/review-retest.md`) |
| Taste | Only nicer, no reader is misled | Nowhere |

Without a written rule a regeneration can't win: the gate sees no
improvement and keeps the old picture.

## 4 · Show the list, then stop

Give the owner one short list in plain words: how good the set is, which
pictures are wrong and why, what the text should say, which source would
be linked, and what you recommend. Say how many pictures you would
regenerate and how long it takes: started one minute apart, each takes
about 10 minutes, and about 20 when the pipeline adds its follow-up. No
change is a valid result.

## 5 · The spec first

1. Make a worktree and a branch `spec/<slug>`, and edit
   `plots/<spec>/specification.md` with the Edit tool.
2. Run the lint, first as `contract` and then as `style`:
   `uv run python -m automation.scripts.spec_characteristics_lint contract plots/<spec>/specification.md`.
3. Let an agent that did not write the sentences hold them against all
   pictures: `optimize_spec.js` with
   `{step: "sentences", spec, dir, repo, worktree}`. Work its answer in.
   This is the step that pays most: in its first rounds it stopped
   sentences that would have marked down six good funnels and the
   cleanest arrows of a pedigree chart, and it found that two new
   sentences of the ridge map worked against each other (higher
   mountains hide the lake that has to be seen). After the last change of
   wording, hold the final sentences once more against the pictures that
   are meant to stay.
4. Open the pull request with `/open-pr`. It merges on the owner's word,
   and only while no implementation pull request of that spec is open.

How a sentence is written:

- It describes what the reader sees, not how to draw it, and it is soft:
  "stays clear of", not a number of pixels. A recipe ends up in the
  picture: eight ridge maps printed the spec's "Gaussian peaks and smooth
  noise" on the map.
- It says what a quantity should achieve. When two reviews give opposite
  advice (raise it here, lower it there), the spec asks for something
  without saying what for.
- It is conditional where the case may not occur: "where the lines have
  hover text, it names the trip". Static libraries lose nothing by it.
- It has one meaning and one rule. Two rules in one bullet are graded as
  one.
- It holds in both themes. A ramp turns around between light and dark, so
  "the strong end of the scale" works and "the dark end" doesn't.
- It names no colormap. The style guide holds the ramps.
- What looks odd but is right goes into "Expected, not a defect". That
  bullet wins over the others when a picture is graded, so it must not
  excuse what another one forbids.
- A Note has at most 300 characters and fits a visitor's own table. The
  chat that draws such a table reads the title, the description, the
  roles, and the Notes, and cuts each Note there.
- An example that a sentence names ends up in nearly all pictures, so a
  sentence names none where it can do without.
- A new `sources` block says where the example data come from
  (`data: invented`, `computed`, or `real`).

## 6 · Then the pictures he picked

1. Run `optimize_spec.js` with
   `{step: "requests", spec, dir, repo, worktree, libraries}`. `worktree`
   is the one that holds the new text: the spec branch while its pull
   request is open, the updated main checkout after the merge. The drafts
   can be made before the merge, but the regenerations can't, because the
   generator, the review, and the gate read the spec from `main`. For a
   second attempt, first collect
   into a new directory and use that one as `$DIR` from here on, because
   step 3 skips a library that the old directory's `regenerations.txt`
   already lists. Quote the gate's record of the refused attempt in the
   new `result.json`: the generator starts from the live code and knows
   nothing about that attempt. With many pictures, start one run per
   three or four libraries side by side; when all pictures show the same
   example, give each library its own subject in the `note`, and say in
   each run which subjects the others took.
2. Read every request and look at its trial in both themes, correct the
   request, and save it as `$DIR/requests/<library>.txt`.
3. From the repository root, in the background:
   `.claude/skills/optimize-spec/regenerate.sh "$DIR" <spec> <library>...`.
   Start before 01:15 UTC or after `daily-regen` (02:17 UTC, about 45
   minutes), so that the two don't share a usage window. When the wait
   was cut off, run the same command again: it dispatches nothing twice
   and goes on waiting. Only one plot type is in the pipeline at a time;
   the requests of the next ones can be drafted meanwhile.
4. When the script prints a library's line, its picture is final. After a
   merge whose review still names a defect, the pipeline starts one more
   regeneration by itself (`docs/workflows/overview.md`, "Follow-up
   regenerations"), and the script waits for that one too. `#7 MERGED
   [regen:improved], then #9 CLOSED [regen:kept]` means that the picture
   of #7 is live.
5. Wait a minute after the last merge, because the code lands on `main`
   first and the pictures follow. Collect again into a second directory
   (step 1), so that a stale render shows up, and look at every new
   picture in both themes, the whole picture and not only the reported
   spot: on the metro map, two of seven repairs moved a name off its
   neighbor and another name onto a line, and the pipeline's review
   passed both. `regen:kept` without a merge before it means that
   nothing changed: read the gate's notice in the review log, then report
   it. Test hover text and legend clicks of every new interactive page
   with `automation/scripts/page_check.mjs`.
6. Run `scripts/site-smoke.mjs` on `/<spec>` and two of its libraries,
   and report: what was wrong, what changed, what stayed and why.

## Gotchas

- **A regeneration keeps the old subject.** A new example in the spec
  changes no live picture. When all libraries show the same copied
  numbers, the request itself has to say what the data shall be.
- **A good score proves nothing.** Each review sees one library. In the
  first round (five specs, 75 pictures), the ten pictures with a serious
  defect, such as a funnel stage drawn two and a half times too wide,
  had merged with 78 to 89 points.
- **Let a program check what a program can check.** Decode the code,
  count the seats, recompute the projection. Ten Data Matrix plots that no
  barcode reader could read had 79 to 84 points, a net with every plane
  turned by 180 degrees had 83, and a parliament with 400 seats in its
  legend drew 399.
- **A real name promises real numbers.** Nine scatter matrices showed
  simulated values under the names of the real iris species, and eleven of
  twelve climate charts named after a real station did not match its
  published normals (for the twelfth, none could be found). Compare such
  a table with the published one. Then either the numbers become the
  published ones or the name becomes an invented one.
- **One regression keeps the old picture.** Ask for the most serious
  results only; a long request gives the gate more to refuse. The gate
  also refuses the whole picture when a single item of the request is
  missed: a flow chart that was better in every other way stayed out
  because its title lacked the two words asked for in front. On a
  `*-basic` spec, open a request for another subject with
  `New example:`; then the new subject itself no longer counts as a loss
  when another point is missed.
- **Correct a nearly good draft instead of drawing it again.** When the
  gate refused a draft for one small thing, such as a label on a line,
  offer the owner that draft with the one point corrected. Take the file
  from `refs/pull/<number>/head` onto a branch `adopt/<slug>`, correct the
  point with the Edit tool, render both themes, and look at every label.
  With his yes, push the branch and dispatch it in adopt mode
  (`docs/workflows/overview.md`, "Adopt implementations from a branch";
  Python and JavaScript only). `source_model` is the model that wrote the
  draft, spelled as `generated_by` has it, such as `claude-sonnet`. The
  gate never sees such a file, so you compare it with the live one: the
  picture, and for Python also `core.smoke_run`. The first four drafts
  merged within 15 minutes. Look at the result again, because the repair
  loop may move a label. Keep the branch: the metadata names its commit.
- **A better picture is refused when its code draws fewer tables.** The
  pipeline also runs each file on tables other than its own. When the live
  file passes and the new one fails, the live one stays, whatever else got
  better (`docs/workflows/overview.md`, "Adapt regression"). A redrawn
  sequence logo divided by zero on a table with fewer rows, which the
  static check can't see, so the drafting step runs its Python trials
  through the same smoke run.
- **Some Python imports are refused.** The pipeline checks a new Python
  file against the import list of the chat
  (`agents/anyplot/code/validate.py`). A request for a street map that
  needed `scipy.sparse.csgraph` could only fail, however good the picture
  was.
- **A better picture is refused when no rule asks for it.** Two street
  maps with better streets stayed out, because the gate filed what got
  better under data and library use and not under a property of the spec
  or a repaired defect. Get the sentence onto `main` first, and let the
  request ask for that property.
- **Name the stored defect first.** Only a repaired defect carries a new
  picture past the gate: an "A good version shows" bullet, or a VQ, SC,
  DQ, or CQ criterion other than DQ-01 whose score rises. Read
  `weaknesses` in the picture's metadata file before you write the
  request, and open with the entry that has such a criterion. A training
  curve was refused while its request said to keep the frame that VQ-05
  had marked down, and merged once the request named that frame first.
- **Read the spec's bullets on layout before you ask for a layout.** A
  timeline with all names on one side of its axis was easier to read and
  still refused, because the spec asks for alternating sides.
- **Name a ramp, not its hex values.** Where the spec has a color role,
  the chat's check wants the file to read the house palette by name. A
  request that lists hex values leads to a file with those values in it,
  and the gate refuses it as an adapt regression. Write "the field ramp"
  or "the diverging ramp" instead.
- **A real map needs its table in the request.** Left alone, a file
  comes with numbers its own comment calls approximate, of no named year.
  Download the published values yourself, check the license of each
  indicator, and put the rounded list into the request, with the source
  and the year.
- **The review doesn't open the interactive page.** Hover boxes that
  named the wrong patient, legend clicks that broke the chart, and blank
  pages all passed it. The generator and the repair now run
  `automation/scripts/page_check.mjs` on their own page, but the review
  and the gate don't read its result. Run the script yourself on the live
  page, before the list and after every repair, and read the texts it
  reports: it finds a silent page, but it can't know that a name is the
  wrong one. Three traps: pygal's hover box shows the
  internal position of a point that the code placed itself, an Altair line
  with `filled=True` opens no box inside its shape (an area with two edges
  does), and a hover text that the browser draws from an SVG `title` is
  missing in a headless screenshot although it works.
- **Text on the picture is where a new version fails.** A request for a
  new legend title cost one picture the words that explained its line
  widths, and the gate and the review passed it. Of 15 new Ashby charts,
  five were refused, four of them because a label sat on a line. Only one
  of the four was new text; the other three were labels that moved points
  and regions had run into. One chart that merged names materials beside
  other materials' points. All seven treemap requests that were tried out
  first led to a merge.
- **Read the site's own rules about a page before you read it.** When a
  site refuses automated reading, use another source.
