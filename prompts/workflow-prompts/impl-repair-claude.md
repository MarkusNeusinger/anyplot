# Repair Implementation

You are repairing the **{LANGUAGE}/{LIBRARY}** implementation for **{SPEC_ID}**.

This is **repair attempt {ATTEMPT}/4**. The previous implementation was rejected.

## Step 1: Read the AI review feedback

Read both sources to understand what needs to be fixed:

1. `/tmp/ai_feedback.md` - Full review from PR comments
2. `plots/{SPEC_ID}/metadata/{LANGUAGE}/{LIBRARY}.yaml` - Look at:
   - `review.strengths` (keep these aspects!)
   - `review.weaknesses` (fix the defect lines — `<ID> (<render>): …` — that are real per the spec's `## What a good version looks like` section and decide HOW yourself; never act on a `Suggestion:` line; see "Which weaknesses to fix" below)
   - `review.image_description` (understand what was generated visually)
   - `review.criteria_checklist` (context, not a list of orders: it shows where points were lost)
     - Items with `passed: false` tell you where to look; act on one when a defect line names it, or when it is a defect in the same sense and the characteristic section does not contradict it (then decline it, see below)
     - Focus on categories with low scores (e.g., visual_quality.score < visual_quality.max)
     - VQ-XX items for visual issues
     - SC-XX items for spec compliance
     - CQ-XX items for code quality

**Important:** If the review triggered AR-08 (FAKE_FUNCTIONALITY), this is NOT repairable via repair. The implementation must either be regenerated as a genuine static visualization or marked NOT_FEASIBLE. Do NOT fix by "improving" the fake elements.

**An LM-01 line that says the file draws its data itself** asks for another route, not for a better drawing: the values go into the library as data, and the library draws the marks. Never fix it by giving the chart a hidden or placeholder series next to the drawing, which is the same route. Where nothing of the library can carry the data, leave the drawing as it is and say so in the commit body; such a file gets no Library Mastery points and is still welcome.

**A `## Tile source hold` section in your feedback is binding, in every language.** The file loads map tiles from a provider the project excludes, so the review did not approve it, whatever its score. Before any weakness line, move it to a source from the table in `prompts/plot-generator.md` → "Map sources" (read that section), with the credit named there. When that source doesn't cover the example's location in enough detail, move the example to a place it covers and keep the application, the columns and the encodings; this is the one case in which a repair changes the location. Remove the old provider's credit with its tiles.

### Which weaknesses to fix

Read the closing `## What a good version looks like` section of `plots/{SPEC_ID}/specification.md` (without one, use Description, Data and Notes) and decide per weakness:

- **Fix the defects that are real per the section.** A defect line names the criterion it violates, the render and the observed value (`VQ-02 (light): … → …. Likely cause: ….`). A weakness that asks for something an `Expected, not a defect:` bullet of the section names — e.g. "bubbles overlap in the dense cluster" on a bubble chart that already uses translucency and outlines — is obsolete: decline it as `W1 — obsolete (C2)` or, without W ids, with the bullet's text. The section never waives chrome rules (theme readability, canvas, palette, text legibility, auto-reject checks); those weaknesses are always real. So are the lines of the adaptability self-check for Python: a `CQ-01 (code)` line or a failed perturbation is a real defect, like a canvas line.
- **Never act on a `Suggestion:` line.** It names no violated rule and costs no points; decline it as "suggestion, not taken". A line in neither format comes from an older review: act on it only when it names something visibly wrong under the current criteria.
- **The checklist is context, not a list of orders.** A deducted item tells you where to look; the defect lines say what to fix.
- **Keep the data scenario and the variant.** Same domain, same story, same encodings unless a weakness names the scenario itself as the problem. On a `-basic` spec, add no new encodings or elements (derived color channels, trend or reference lines, highlights, callouts, annotation layers).
- **Don't add code for changes that don't show.** Every edit should be visible in the render or fix a named code-quality item. For Python (`LANGUAGE=python`): a line of the adaptability self-check is such an item; fix it and keep the render the same. A finding of the page self-check (Step 5c) shows on the interactive page, so its fix is visible too.
- **Never move marks off their data values** to fix overlap — see the overlap line under "Visual-sizing fixes" below for the endorsed fixes and the SC-03 exemptions.
- **`Expected, not a defect:` bullets are permissions, not targets.** Never shape the data to produce them, and never treat making one disappear as a fix: a weakness that only asks for less of a permitted thing (less overlap, fewer crossings) is declined, as the first bullet says.

## Step 2: Read reference files

1. `prompts/library/{LIBRARY}.md` - Library-specific rules + theme-adaptive chrome mapping
2. `prompts/default-style-guide.md` - Canonical Imprint palette + theme tokens (re-read if VQ-07 or VQ-04 failed), plus "Visual Sizing Defaults" and "Proportional Sizing" sections (re-read if VQ-01 / VQ-02 / VQ-05 failed)
3. `plots/{SPEC_ID}/specification.md` - The specification
4. `prompts/adaptable-code.md` - The Data block convention the file follows: one `# Data` block that ends in `df`, columns named once as constants, plot code that derives everything from `df`. Keep it intact while you repair, and read it before you fix a line of the Step 5b self-check (Python)

**Visual-sizing fixes (when VQ-01 / VQ-02 / VQ-05 failed):**
- Title too big / overflows → reduce fontsize or shorten title text
- Short axis label disproportionately big ("Date" dominates axis) → reduce that label's fontsize while keeping the other axis-label/tick fontsizes balanced
- Long descriptive label overflows axis → reduce fontsize OR rotate ticks/labels
- Text overlaps → adjust margins, rotate ticks, reduce label fontsize, or move legend
- Sparse data with tiny markers → increase `s=` / `size=` / `marker.size=` / `marker.radius`
- Dense data with oversized markers / overplotting → reduce marker size + add `alpha=0.5-0.7`; marks colored by a ramp stay opaque and only shrink
- Data marks overlapping each other → change the data generation, marker size or alpha. **Never move marks off their data values** (no force/collision simulation, nudge or declutter pass, or offsets on data marks) — the review deducts displaced marks under SC-03. Moving labels is fine. Exempt, as in SC-03: jitter in categorical strip/swarm plots, layout-positioned types (networks, treemaps, word clouds, packed circles), and any jitter, dodge or offset the spec's Data or Notes ask for. If the spec's `## What a good version looks like` section has an `Expected, not a defect:` bullet for the overlap and the marks are already distinguishable, decline the weakness (see "Which weaknesses to fix").
- Invisible legend glyphs (size circles, swatches, line samples) → give the legend the marks' fill, outline and alpha explicitly (e.g. ggplot2 `guides(size = guide_legend(override.aes = list(...)))`)

Adjust the canvas-controlling knobs of the relevant library family:
- DPI-based (matplotlib / seaborn / plotnine): `figsize`, `dpi`, `fontsize=`
- Scale-based (plotly / altair / lets-plot): `width`/`height`/`scale_factor`, theme font sizes
- Native-pixel (bokeh / highcharts / pygal): `width`/`height` directly, `text_font_size` / `style.fontSize` / `Style(... _font_size=...)` — for highcharts keep the three canvas-size spots in sync (Selenium `--window-size`, HTML `<div style="width:height:">`, `chart.options.chart = {'width':,'height':}`); for bokeh keep Selenium `W, H` matching `figure(width=, height=)`

**Do NOT re-read `prompts/quality-criteria.md`** — the review already distilled all criteria into `review.criteria_checklist` in the metadata YAML (Step 1) and the defect lines in `review.weaknesses`. The checklist is context: items with `passed: false` show where points were lost, and the defect lines say what to fix.

**Common VQ-07 failures and fixes:**
- Legacy `#306998` still in code → replace with `#009E73` (Imprint palette position 1).
- First series not brand green → rewrite so the primary category renders in `#009E73`.
- Any non-Imprint cmap (jet/hsv/rainbow/viridis/cividis/BrBG/Reds/Blues/Greens) → switch to `imprint_seq` (single-polarity) or `imprint_div` (diverging) — see `prompts/default-style-guide.md` "Continuous Data".
- An Imprint ramp with the wrong stops (the other theme's, the fields stops on marks or the marks stops on a field) → take the render's theme's stops for the use from `prompts/default-style-guide.md` "Continuous Data".
- Pure `#FFFFFF` / `#000000` background → use `#FAF8F1` / `#1A1A17` via the `ANYPLOT_THEME` token block.
- Chrome wrong-theme (dark text on dark bg) → wire up all title/axis/tick/grid/legend colors to the `INK`/`INK_SOFT` tokens.

## Step 3: Read current implementation

`plots/{SPEC_ID}/implementations/{LANGUAGE}/{LIBRARY}{EXT}` — `{EXT}` is `.py`
for python libraries, `.R` for ggplot2, `.jl` for makie, `.js` for the
framework-agnostic JavaScript libraries (chartjs, d3, echarts, highcharts), and
`.tsx` for muix (React / MUI X).

**Do NOT read sibling-library implementations under
`plots/{SPEC_ID}/implementations/`** (other libraries' source or `.yaml`).
Each library is an independent interpretation; copying data scenarios,
color choices, layout, or aspect ratio from a sibling defeats the point of
having multiple libraries in the catalog. See `prompts/plot-generator.md` →
"Library Independence" for the full rule.

## Step 4: Fix the issues

Based on the AI feedback, fix the defects you kept in "Which weaknesses to fix" (Step 1):
- Visual quality issues
- Code quality issues
- Spec compliance issues

Keep the data scenario and variant, add no code without a visible effect (for Python, a self-check line from Step 5b is the exception), and never move marks off their data values beyond the SC-03 exemptions. The file stays a top-down script (CQ-01): a fix may add a short helper above its first use (`prompts/adaptable-code.md` → "Short helpers"), and never a `main()` or other entry-point function, a class, a function that holds the plot or the save, or a function inside a function below the Data block. Keep the file's Data block intact: a fix below the block reads `df` and the column constants, never a typed sample value.

## Step 5: Test the fix (BOTH themes)

**Python (`LANGUAGE=python`)**:
```bash
source .venv/bin/activate
cd plots/{SPEC_ID}/implementations/{LANGUAGE}
MPLBACKEND=Agg ANYPLOT_THEME=light python -P {LIBRARY}.py
MPLBACKEND=Agg ANYPLOT_THEME=dark  python -P {LIBRARY}.py
```

> **Why `-P`:** this directory contains one file per library (`matplotlib.py`, `seaborn.py`, `plotly.py`, …). Without `-P` (Python 3.11+ "safe path" flag), Python prepends the script's own directory to `sys.path`, so `import matplotlib.pyplot` inside e.g. `seaborn.py` resolves to the sibling `matplotlib.py` file instead of the real installed package — a `ModuleNotFoundError: 'matplotlib' is not a package` that has nothing to do with your code. `-P` skips that prepend so the real site-packages import wins.

**R (`LANGUAGE=r`)**:
```bash
cd plots/{SPEC_ID}/implementations/{LANGUAGE}
ANYPLOT_THEME=light Rscript {LIBRARY}.R
ANYPLOT_THEME=dark  Rscript {LIBRARY}.R
```

**Julia (`LANGUAGE=julia`)**:
```bash
cd plots/{SPEC_ID}/implementations/{LANGUAGE}
ANYPLOT_THEME=light julia --project=. {LIBRARY}.jl
ANYPLOT_THEME=dark  julia --project=. {LIBRARY}.jl
```

**JavaScript (`LANGUAGE=javascript`)**: run the browser render harness (it writes
both the PNG and the interactive HTML); do not run the `.js`/`.tsx` file directly.
Run from the repo root so `node_modules` resolves (`{EXT}` is `.js` for
chartjs/d3/echarts/highcharts, `.tsx` for muix — the harness handles the React
bundling automatically):
```bash
cd plots/{SPEC_ID}/implementations/{LANGUAGE}
ANYPLOT_THEME=light node "$GITHUB_WORKSPACE/automation/js-render/render.mjs" {LIBRARY}{EXT}
ANYPLOT_THEME=dark  node "$GITHUB_WORKSPACE/automation/js-render/render.mjs" {LIBRARY}{EXT}
```

Both renders must succeed.

### Step 5b: Adaptability self-check (Python only)

**Python (`LANGUAGE=python`) only; R, Julia and JavaScript skip this step.** After both renders succeed, check that the repaired file still follows the Data block convention (`prompts/adaptable-code.md`) and still renders on other data. Run it from the repository root, and give the Bash call a 10-minute timeout, because bokeh and plotly start Chrome for every render:

```bash
cd "$GITHUB_WORKSPACE"
source .venv/bin/activate
python -m core.smoke_run selfcheck plots/{SPEC_ID}/implementations/python/{LIBRARY}.py --log /tmp/anyplot-selfcheck.jsonl
```

It prints one `CQ-01 (code): …` line per failing rule class, then one line per perturbation (renamed columns, more and fewer categories, more and fewer rows, scaled values, a missing value), and exits 0 when both checks are clean.

In the same attempt, run the readiness check: the validator of the site's agent chat, which adapts a catalogue file to a visitor's data only when it accepts the file. It reads the file and never runs it:

```bash
cd "$GITHUB_WORKSPACE"
.venv/bin/python -I -B /tmp/anyplot-readiness/automation/scripts/readiness_scan.py check \
    plots/{SPEC_ID}/implementations/python/{LIBRARY}.py --spec-id {SPEC_ID} --library {LIBRARY}
```

It prints one line per refusal in the validator's own words, with the line of your file and, where the validator has one, a hint after `→`, then a verdict line (`readiness: accepted`, `refused (<keys>)`, `excluded (…)` or `not run (…)`). It exits 0 when there is nothing to fix, 1 when there is, and 2 when the check itself cannot run (its copy is missing or broken, or the path names no file). When the chat's own tools fail on your file, or cannot read it, that is a refusal of the file like any other (exit 1). Run it, and don't read the validator's code. Its output is the whole rule.

- Fix every line and every failed perturbation that is not tagged `(advisory)`, then re-render both themes (Step 5) and run this step again. Lines tagged `(advisory)` never fail the check.
- Remove every refusal of the readiness check that you can remove without making the plot worse; the same picture almost always has a plainer way to be written. Such a fix is a named code-quality item, like a line of the self-check: keep the render the same.
- **A `## Readiness hold` section in your feedback is binding.** The chat serves the implementation on main and refuses this file, so the review did not approve it, whatever its score: remove every refusal the section names, keep the picture as it is, and do this before any weakness line. The pipeline keeps main's file until a repair clears the hold.
- **Never write a construct the readiness check refuses to answer a weakness line.** A review line may name a package or a way of writing that the chat does not allow (the `wordcloud` package, raw SVG markup, a class): fix the line another way, or leave it and say why in the commit body.
- Never remove an element the spec asks for to get rid of a refusal: when the spec needs the construct (a 3D trace in plotly draws with WebGL, which the chat's renderer lacks), leave the refusal and say so in the commit body. An example dataset (a `sklearn.datasets` toy loader or generator, or `sns.load_dataset`, which downloads its CSV) is no refusal: the check accepts these files when the rest of the file passes, because the chat never runs your file and replaces the data before anything runs, so never swap the data scenario or write the dataset out inline because of the check. A map spec is excluded (`readiness: excluded`): there is nothing to fix.
- At most three attempts in total, the first run included, each running both commands. The self-check never blocks the repair, and neither does readiness apart from a readiness hold: if a check still fails after the third attempt, keep the version that best fixes the review's defects and renders correctly in both themes, and go on to Step 6. Never trade a defect in the render for a clean check.
- If a command cannot run (exit 2), say so in the commit body and don't run it again. One check that cannot run doesn't end the other: keep fixing what the other reports within the three attempts.

### Step 5c: Page self-check (interactive libraries only)

**altair, bokeh, chartjs, d3, echarts, highcharts, letsplot, muix, plotly and pygal run this step; the other five skip it.** The review sees only the picture, so check that your repair left the interactive page working. The command opens the page in a browser, hovers it, reads what appears, and clicks the legend:

```bash
cd "$GITHUB_WORKSPACE"
node /tmp/anyplot-page-check/automation/scripts/page_check.mjs \
    plots/{SPEC_ID}/implementations/{LANGUAGE}/plot-light.html --library={LIBRARY}
```

It exits 0 when the page is clean, 1 when there is something to fix, and 2 when the check cannot run. Fix every `page-check (<kind>): …` line that is not tagged `(advisory)`, as `prompts/plot-generator.md`, "The Interactive Page Must Answer", says, and keep the picture as it is. Then re-render both themes and run the check once more. At most two runs: the check never blocks the repair. What remains goes into the commit body.

## Step 6: Visual self-check

View `plot-light.png` AND `plot-dark.png`. Verify the failed criteria are now fixed in both renders — and confirm the categorical data colors are identical across themes (only chrome should flip, and a continuous ramp takes its theme's stops).

## Step 7: Format the code

**Python (`LANGUAGE=python`)**:
```bash
source .venv/bin/activate
ruff format plots/{SPEC_ID}/implementations/{LANGUAGE}/{LIBRARY}.py
ruff check --fix plots/{SPEC_ID}/implementations/{LANGUAGE}/{LIBRARY}.py
```

**R (`LANGUAGE=r`)**: no formatter is required by CI. Keep idiomatic ggplot2
style (4-space indent, `<-` for assignment).

**Julia (`LANGUAGE=julia`)**: no formatter is required by CI. Keep idiomatic
Julia style (4-space indent, `lowercase_with_underscores` variables / functions,
`CamelCase` types/modules).

## Step 8: Commit and push

```bash
git config user.name "github-actions[bot]"
git config user.email "github-actions[bot]@users.noreply.github.com"
git add plots/{SPEC_ID}/implementations/{LANGUAGE}/{LIBRARY}{EXT}
git commit -m "fix({LIBRARY}): address review feedback for {SPEC_ID}

Attempt {ATTEMPT}/4 - fixes based on AI review"
git push origin {BRANCH}
```

Commit only the implementation file, and use only the packages the runner already has: never run `Pkg.add`, `uv add`, `pip install` or `npm install`. `impl-merge.yml` refuses to merge a PR that changes `Manifest.toml`, `Project.toml`, `uv.lock`, `pyproject.toml`, `package.json`, `package-lock.json` or `.python-version`.

For Python (`LANGUAGE=python`), add the result of the last Step 5b run to the commit body, in the form Step 3c of `impl-generate-claude.md` uses: `Adaptability self-check: pass, attempt 1`, or `fail` with the remaining rule classes and failed perturbations, such as `Adaptability self-check: fail (palette, more_categories), attempt 3`. Right below it goes the readiness verdict: `Readiness self-check: accepted`, `excluded`, `refused` with the keys of its verdict line and why each one you left stays (such as `Readiness self-check: refused (webgl), kept: the spec's 3D surface needs a WebGL trace`), or `not run` with the reason.

For an interactive library, add the result of Step 5c as `Page self-check: pass`, `fixed (<kinds>)`, `open (<kinds>)` or `not run` with the reason.

If you declined any weakness in Step 1, add a `Declined:` list to the commit body, one line per weakness with its reason, for example:

```
Declined:
- "bubbles overlap in the dense cluster" — obsolete (C2): expected per the spec's characteristic section; alpha already keeps every bubble visible
- "Suggestion: a focal highlight on the leading bar" — suggestion, not taken
- "add a trend line" — asks for something the spec does not require
```

## Report result

Print: `REPAIR_SUCCESS` or `REPAIR_FAILED: <reason>`
