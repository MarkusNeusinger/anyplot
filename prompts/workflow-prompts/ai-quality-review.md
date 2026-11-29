# AI Quality Review

Evaluate if the **${LIBRARY}** implementation matches the specification for `${SPEC_ID}`.

## Context

- **Spec ID:** ${SPEC_ID}
- **Library:** ${LIBRARY}
- **PR Number:** #${PR_NUMBER}
- **Attempt:** ${ATTEMPT} (used in the comment heading only; it does not change how you score: every review scores the files in front of it as if no review had happened before)
- **Regeneration:** ${IS_REGENERATION} (when `true`, steps 5f and 8b apply: one review, no repair)

## Your Task

### 1. Read the Specification
`plots/${SPEC_ID}/specification.md`
- Understand what the plot should show
- Note all required features
- Read the closing `## What a good version looks like` section carefully: it names the observable properties of a good render of this plot type and what it may show without penalty. **Judge against it, not against generic ideals.** Each bullet starts with its kind: `A good version shows:` bullets are *affirmative properties* (what a good version shows), `Expected, not a defect:` bullets are *permissions*. Nothing a permission names is ever a weakness; removing or violating an affirmative property deducts from the criterion it belongs to; the absence of a permitted thing never deducts (`prompts/quality-criteria.md` → "Plot-Type Characteristics"). Read an unlabeled section by meaning. If the spec has no such section, infer the characteristics from Description, Data and Notes before you score, and sort them into the same two kinds.

### 2. Read the Implementation
`plots/${SPEC_ID}/implementations/${LANGUAGE}/${LIBRARY}${EXT}` — the workflow supplies `${LANGUAGE}` and `${EXT}` for this run. Reference: `.py` for the Python libraries (matplotlib, seaborn, plotly, bokeh, altair, plotnine, pygal, letsplot), `.R` for ggplot2 (R), `.jl` for makie (Julia), `.js` for the JavaScript libraries (chartjs, d3, echarts, highcharts), and `.tsx` for muix (JavaScript, React)

### 3. Read Library-Specific Rules
`prompts/library/${LIBRARY}.md`

### 4. Read the Impl-Tags Guide
`prompts/impl-tags-generator.md` (for step 9)

### 5. MANDATORY: View BOTH Generated Plots (Light AND Dark)

You MUST use the Read tool to open **both** `plot_images/plot-light.png` AND `plot_images/plot-dark.png` and visually analyze each image.

- Compare both renders with the spec requirements.
- The Imprint categorical colors (positions 1–8) must be **identical** between light and dark — only chrome (background, text, grid, legend frames) flips, and the continuous ramps and the steps of ordered categories, which have their own stops per theme.
- A review without seeing both images is **invalid**.
- If one or both images cannot be read, STOP and report the error (pipeline failure — flag in `weaknesses`).
- Your review MUST include an "Image Description" section that describes **both** renders, proving you looked at them.

### 5b. Consult the Style Guide for Palette + Theme Rules

Read `prompts/default-style-guide.md` — the "Categorical Palette" (Imprint palette), "Continuous Data" (`imprint_seq` / `imprint_div` only, with the theme's stops for fields or for marks), "Ordered Categories", and "Theme-adaptive Chrome" sections are the authoritative reference for VQ-07 scoring. Always refer to the palette as **Imprint** (capitalised) in review notes — never "anyplot palette".

### 5c. MANDATORY: Theme-Readability Check (both renders)

Before you begin scoring, run this explicit check on **each** render. This is not the palette check (VQ-07) — it asks the simpler question: "is the plot actually readable in this theme?"

For `plot-light.png` (background should be `#FAF8F1`):
- [ ] Plot background is warm off-white, NOT pure white, NOT dark.
- [ ] Title, axis labels, and tick labels are clearly visible against the light background (dark text).
- [ ] Grid lines are subtle but visible (not invisible, not dominant).
- [ ] Data markers/lines are clearly distinguishable from the background.
- [ ] No text is "light on light" — e.g., near-white text on off-white background.

For `plot-dark.png` (background should be `#1A1A17`):
- [ ] Plot background is warm near-black, NOT pure black, NOT light.
- [ ] Title, axis labels, and tick labels are clearly visible against the dark background (light text).
- [ ] Grid lines are subtle but visible.
- [ ] Data markers/lines are clearly distinguishable from the background.
- [ ] **No text is "dark on dark"** — e.g., near-black text on near-black background. This is the most common theme-adaptation failure.
- [ ] Brand green `#009E73` is still visible (it reads well on both surfaces, so this should hold).

**If any checkbox fails for either render, score aggressively:**
- **VQ-01 (Text Legibility): drop to 0 if any title/label/tick is unreadable in either render** — the implementation failed to thread theme tokens through to that element.
- **VQ-07 (Palette Compliance): drop to 0 if chrome is wrong-theme** (dark-on-dark, light-on-light, pure-white, or pure-black background).
- **Flag the specific elements in `weaknesses`** as defect lines (8a) so the next generation knows exactly what to fix. Example: "VQ-01 (dark): tick labels render near-black on the #1A1A17 background and cannot be read → light text from the INK_SOFT token. Likely cause: ax.tick_params colors not set from INK_SOFT."

A plot that's perfect in one theme but unreadable in the other still **fails** — both renders must pass. Be strict: a plot that ships to the website broken on dark mode is the failure this check exists to catch.

### 5c2. MANDATORY: Canvas dimension gate (if present)

The workflow's pre-check step (`impl-review.yml` → "Canvas dimension gate") measures the saved `plot-light.png` and `plot-dark.png` against the two canonical canvas sizes (3200×1800 landscape, 2400×2400 square, ±16 px tolerance) and requires both renders on the same one. When the gate fails, it writes the synthetic weakness to `/tmp/anyplot-canvas-gate.txt`.

**Before scoring, check whether `/tmp/anyplot-canvas-gate.txt` exists:**

```bash
ls -la /tmp/anyplot-canvas-gate.txt 2>/dev/null && cat /tmp/anyplot-canvas-gate.txt
```

If it **does** exist:
- The file contains one line per render that failed, each already a defect line (8a): usually one, `VQ-05 (both): Canvas dimensions drifted from required target. Actual: WxH. Closest valid target: TWxTH (±16 px tolerance). Signed delta: ±dx × ±dy — direction. Most likely cause: …`. The render tag is `(light)` or `(dark)` when only that render failed or the two failed differently (two lines then). A `(light)` line may name `Target, the canvas of plot-dark.png` instead: the dark render is on a canvas, and gets no line of its own. A `(dark)` line also covers a dark render that does not open or is nearer the other canvas than the light one.
- **Copy every line verbatim into your `weaknesses` array as the FIRST items, in the file's order.** Do not paraphrase; the repair model needs the literal "actual=WxH" and signed delta numbers to know which knob to turn and which direction.
- **Set VQ-05 (Layout & Canvas) to 0/4 regardless of other observations.** Canvas drift is a hard rule.
- Keep scoring the other categories honestly — useful signal for repair is good signal — but do **not** lift VQ-05 just because the visual proportions look fine inside the wrong-sized canvas.
- On a regeneration (`IS_REGENERATION` is `true`) there is no repair: the regen gate reads the same file and keeps the live implementation. Still do step 8b — the comparison is recorded for the next attempt.

If it does **not** exist: the gate passed; no canvas-specific action — score VQ-05 normally based on the visual proportional checks in 5d below.

### 5d. MANDATORY: Proportional Sizing Check (both renders)

Visually estimate from each PNG — no pixel measurement needed. These are soft proportional checks **without hard thresholds**. Violations cost points in the existing VQ-01 (Text Legibility), VQ-02 (No Overlap), VQ-03 (Element Visibility), VQ-05 (Layout & Canvas) and SC-03 (Data Mapping) categories rather than triggering a separate pass/fail item. A single visual problem can reduce points in multiple categories simultaneously (holistic, not strict).

- **Title proportion:** Title comfortably occupies ~50–70% of the plot width. **Note:** the mandated `{spec-id} · {lang} · {lib} · anyplot.ai` title is ~67 chars; at the style-guide default fontsize it naturally fills ~70–85% on landscape. That is **expected and not a deduction** — the AI made the right tradeoff. Only deduct if either: (a) the title overflows beyond ~90% of plot width / clips edges, or (b) the fontsize is too generous for the title length (squeezed look, no breathing room) → VQ-01 + VQ-05.
- **Axis label proportionality:** Short labels with few words ("Date", "Year") must not dominate the axis with oversized fontsizes. Long descriptive labels ("Fläche von Häusern in Quadratmetern", "Average temperature in °C") are completely fine as long as they don't overflow — the "No overflow" check below covers that. Disproportionately oversized short labels → deduct VQ-05.
- **Axis label balance:** X-axis and Y-axis labels are visually similar in size. One much larger than the other without semantic reason → deduct VQ-05.
- **Tick label balance:** X-axis and Y-axis tick labels are visually similar in size. Exception: rotated long categorical labels may legitimately look wider.
- **No overlap:** No text overlaps with other text, with data elements, or with legend/annotation boxes → deduct VQ-02 (severe overlap = 0). **Data marks overlapping each other** is different: it is a weakness only when it hides information (an opaque blob where marks can no longer be told apart). For overlap-native types — bubble, dense scatter, strip, network — overlap handled with translucency or a thin outline (page- or ink-colored) is expected and not a deduction, especially when the spec's characteristic section says so.
- **No overflow:** No text extends beyond axis bounds, plot bounds, or the canvas frame → deduct VQ-05.
- **Marker / line density appropriateness:** Sparse data (< 50 points) should have prominent markers; dense data (> 500 points) should have smaller markers + `alpha < 1` to combat overplotting → deduct VQ-03 when poorly chosen.
- **Legend glyphs visible:** Look at every legend in **both** renders. Size circles, color swatches and line samples must be visible against the page and match the marks they explain (fill, outline, alpha, shape). A glyph drawn in the background color or without the marks' fill → deduct VQ-03 (+ SC-04 when the encoding becomes unreadable), and name the likely fix in the weakness (e.g. ggplot2 `guide_legend(override.aes = list(fill = ...))`).
- **Per-mark label density:** Value labels, dots on bar ends or shadows on every bar or point that crowd the marks → deduct VQ-03 in proportion (+ VQ-02 where they overlap), per the VQ-03 rule in `quality-criteria.md`. Labels that fit their marks, or a few labelled extremes, are no deduction. Labels that tell the reader nothing (a "100 %" on every bar of a 100 % stacked chart, a text that repeats exactly what an axis states) → deduct VQ-03 in proportion at any mark count.
- **Marks at their data values:** Check the code for force/collision simulations, nudge or declutter passes, or offsets applied to data marks after the data was generated. Displacement deducts SC-03 in proportion to how far marks move relative to the axis range — never list it as a strength. Changing the generated data, the marker size or the alpha is the endorsed answer to overlap. Exempt: categorical strip/swarm jitter, layout-positioned types (networks, treemaps, word clouds), and any jitter, dodge or offset the spec's Data or Notes ask for (then it is a required feature, not displacement).

**Required:** Note specific violations in `weaknesses` as defect lines (8a), with enough context for the next generation to fix them. Examples:
- "VQ-05 (both): x-axis label 'Date' at 18 pt dominates the axis for its short content → about 10 pt (−8 pt). Likely cause: xlabel fontsize=18."
- "VQ-01, VQ-05 (both): title overflows past the plot edge at about 95 % of the width → under 90 % (about −6 pt). Likely cause: title fontsize=18."
- "VQ-03 (both): 32 sparse points drawn at 4 px are barely visible → 10–14 px (+6 to +10 px). Likely cause: scatter s=4."

**Counter-examples (NOT deductions):**
- "Title spans ~80% of width at fontsize=14pt." → Expected for the long mandated anyplot title; no deduction.
- "Y-axis label 'Fläche von Häusern in Quadratmetern' takes ~40% of axis length at fontsize=12pt." → Genuinely long label at sensible fontsize; no deduction as long as it doesn't overflow the axis.

### 5e. Interactive & JavaScript Libraries — Fairness Rules

**Interactive libraries** (produce `plot-{theme}.html` alongside the PNG): altair, bokeh, chartjs, d3, echarts, highcharts, letsplot, muix, plotly, pygal.

- **DO NOT penalize** interactive features that aren't visible in the PNG — tooltips/hover info, zoom/pan/selection tools, interactive legends, crossfiltering. The PNG is a static preview; these features add real value in the HTML detail view. Treat well-configured interactivity as a strength (e.g. "Uses HoverTool for detailed data inspection in HTML output"). The exception is a control that changes what the chart shows (range selector buttons, range sliders, dropdown or button menus) on a `-basic` spec that does not ask for it: it is an excluded addition, in the PNG or only in the HTML, and earns no LM credit (`quality-criteria.md` → LM-02); hover, tooltips, spike lines, wheel or drag zoom, interactive legends and the default toolbar stay strengths.
- **Only criticize** interactivity when it hurts the static render: hover-only labels that leave the PNG unreadable, misconfigured features, or errors.

**JavaScript libraries** (chartjs, d3, echarts, highcharts as `.js`; muix as `.tsx`): the snippet renders into the browser harness's pre-sized `#container` mount node and never saves files itself — the harness (`automation/js-render/render.mjs`) captures `plot-{theme}.png` and `plot-{theme}.html`. For CQ-05, check the mount-node contract and current library API instead of `savefig`-style calls; animations must be disabled (`animation: false` or the library's equivalent) so the harness doesn't screenshot mid-animation.

### 5f. Regeneration (only when `IS_REGENERATION` is `true`)

Score this implementation exactly like any other in steps 6–8 — blind, without looking at its predecessor. The before/after comparison comes afterwards, in step 8b.

### 5g. Name the chart types made for this plot (every review)

Some plots have no chart type anywhere and are built in every library: a maze, a chessboard, a sudoku, a crossword, a QR code, a Feynman diagram. They are welcome in the catalogue and can score as high as any plot. Others have one in several libraries: a heatmap, a sankey, a gantt, a contour, a radar, a treemap. Only of those does the review ask whether the library drew the chart (`prompts/quality-criteria.md` → "A built plot").

Answer from the specification alone, before you look at how this file draws it: which of the 15 libraries (altair, bokeh, chartjs, d3, echarts, ggplot2, highcharts, letsplot, makie, matplotlib, muix, plotly, plotnine, pygal, seaborn) document a chart type, series type, layout or plotting call **made for this plot**? Name the library and the call, at most three libraries, and write them to `review_route.json` (repository root):

```json
{"chart_types": [{"library": "seaborn", "type": "sns.heatmap()"}, {"library": "echarts", "type": "series type heatmap"}]}
```

- **Made for this plot** means a reader of that library's documentation would look the plot up under that name or purpose. A general primitive that can be arranged into it is not: heatmap cells, rectangles, lines or text are no chart type for a chessboard, a maze or a crossword, and a scatter of circles is none for packed circles (d3's `pack` layout is).
- A plot that **is** a plain form of a general chart names that form: a Tanabe-Sugano diagram is a line chart of computed curves, a Mandelbrot set is a heatmap, a ridge of densities is a density plot.
- Count each library **as the catalogue loads it**: Highcharts with its core bundle (no `highcharts-more`, no modules), Chart.js with its eight core types, the plain ECharts bundle, d3's default bundle, MUI X community. `packedbubble` in Highcharts or a Pro chart of MUI X does not count.
- Name only what you know the library documents. When you cannot name it, it does not count, and in doubt it does not count.
- `{"chart_types": []}` is an answer: no library has one.
- Fewer than **two** libraries: the plot is a built one. Two or more: the drawing route is asked (step 6 and Library Mastery).
- The answer is about the plot, not about ${LIBRARY}: reviews of the other libraries of this spec should come to the same one.

### 6. Check for Auto-Reject (AR-06 by its signal, AR-08, AR-09)

**AR-06 — Not feasible, by the signal (read `/tmp/anyplot-draw-route.txt` when it is there):**

The workflow reads both sources before you start and leaves this note: by which route each file draws its chart, as counts and line numbers. The score is **0** when both hold: your answer of step 5g names at least two libraries, and the line of the new implementation says `signal NO DATA PASSES: yes` (no series it adds holds data, and it draws the marks itself). You do not judge the signal and you do not overrule it, however good the render looks, and your answer of 5g stays what it was. Fill in the 24 items as on any file, and write one defect line: `AR-06 (code): no data passes through ${LIBRARY} (<n> series with data, <m> marks drawn by the file, lines …) → draw the data with a chart type of the library, or report the spec as not feasible for it. Likely cause: …`.

On a built plot, with `signal NO DATA PASSES: no`, on a side that was not judged, and without the note, there is no AR-06 here. A chart drawn around its library is then at most a matter of "The drawing route" (`prompts/quality-criteria.md` → Library Mastery), never a score of 0, and on a built plot not even that: its files are scored by what they show.

**AR-08 — Fake interactivity (static libraries only — matplotlib, seaborn, plotnine, ggplot2, makie):**

Before scoring, check if the implementation fakes interactive features:
- Simulated tooltips (annotation boxes styled as hover tooltips)
- Simulated selection/hover states
- Drawn UI controls (buttons, sliders)
- Code comments mentioning "simulating hover/click/interactivity"

If found: Score = 0, note the AR-08 violation.

**AR-09 — Edge clipping (all libraries):**

Inspect both renders for any title, axis tick label, axis title, legend, or annotation that has **visible pixels chopped off at the canvas border** — i.e. the element was rendered partially outside the saved PNG's bounding box and the missing pixels are gone for good. This is the single most embarrassing failure mode for the catalog: a chart with chopped-off text publishes broken into the gallery.

**Strict definition:** AR-09 fires only when **pixels of the element are actually missing**. Proximity to the border, touching the border, or being rendered right up against the edge with all pixels visible is **not** AR-09 — that's at most a VQ-05 deduction. The bar is evidence of chopped content, not crowded margins.

Trigger AR-09 if you see ANY of:
- **Title cropped at the top edge** — top of letters cut off, descenders missing, or title not fully visible above the plot area.
- **Y-axis tick labels missing their leftmost digit/character** because the label extends past the left canvas edge (e.g. "500" rendered as "00", "1,000" as ",000").
- **X-axis label cut at the bottom edge** — axis title only partially visible, descender row chopped.
- **Legend entries hidden behind / merged into the canvas edge** with letters chopped off.
- **Any annotation, label, or category text whose bounding box is partially outside the saved PNG** so part of the text is gone.

If found: **Score = 0, note the AR-09 violation** and identify which element(s) were clipped and on which edge (e.g. "title clipped at top edge of light render — top ~10 px of letters missing"), so the next generation can fit the chart to the canvas (the library prompt names how) and nothing is pushed off it.

**False-positive guard — do NOT trigger AR-09 for:**
- Text that extends past the plot/axis bounds but stays *within* the canvas (VQ-05 deduction at most).
- Tooltips, legend swatches, or grid lines aligned with the canvas border by design.
- Tight-but-readable margins where every pixel of the text is visible — proximity ≠ clipping.
- Touching the border without any missing pixels — touching ≠ chopped.

### 7. Evaluate Using 6-Category Criteria

Read `prompts/quality-criteria.md` and evaluate, in this order:

1. **List the defects first**, in the format of 8a: everything in the renders or the code that visibly violates a named rule.
2. **Score the 19 technical items** (VQ, SC, DQ, CQ) from that list. Each starts at its maximum and loses points only for a defect line that names it; the size of the deduction is your proportional judgment.
3. **Score the five judgment items** (DE, LM). Each starts at its default and rises only on evidence you name in the item's comment.
4. **Add up.** The total is the sum of the 24 items, lowered to the lowest cap of step 8 that applies; a cap lowers the total only and never changes an item. You never pick the total, and you never adjust an item to reach one.

Score so that the reviews of the other libraries of this spec, written without seeing yours, would deduct the same criterion for the same gap: `prompts/quality-criteria.md` → "Which criterion a gap belongs to" decides it.

#### Visual Quality (30 pts)
| ID | Criterion | Max | Check |
|----|-----------|-----|-------|
| VQ-01 | Text Legibility | 8 | Font sizes explicitly set? Readable in the full-size render in BOTH themes? No text below its style-guide reference that reads small (a reduced view is never the test)? A label on a colored fill readable on that fill (`quality-criteria.md` → VQ-01)? Apply Proportional Sizing Check (5d). |
| VQ-02 | No Overlap | 6 | All text readable? No collisions with other text or with data? Data-mark overlap only counts when it hides information — expected overlap handled with alpha/outline is not a deduction. See 5d. |
| VQ-03 | Element Visibility | 6 | Markers/lines adapted to density? Legend glyphs (size circles, swatches, line samples) visible in BOTH themes and matching the marks? See 5d. |
| VQ-04 | Color Accessibility | 2 | Adequate contrast + CVD-safe (beyond palette)? No red-green as sole signal? |
| VQ-05 | Layout & Canvas | 4 | Does the drawing use the canvas, judged by eye without a percentage (would it, enlarged, still fit with its title, labels and legend)? Nothing cut off? Title proportion, balanced axis labels and no overflow are the separate checks of 5d. |
| VQ-06 | Axis Labels & Title | 2 | Descriptive with units? Text for a reader, not a raw column identifier (`Reaktionszeit_ms` → "Reaktionszeit (ms)")? |
| VQ-07 | Palette Compliance | 2 | First categorical series = `#009E73` (ordered categories excepted)? Multi-series uses Imprint palette (canonical order, or semantic-exception order when category labels imply real-world colors)? Ordered categories (Likert levels, grades, sizes) in ordered steps of one Imprint ramp, in their natural order, with a red or green pole on the matching side? Continuous data uses `imprint_seq` (single-polarity) or `imprint_div` (diverging), with the render's theme's stops for fields or for marks — no other colormaps allowed? Plot backgrounds are `#FAF8F1` (light) / `#1A1A17` (dark)? Both renders theme-correct? |

#### Design Excellence (20 pts)
| ID | Criterion | Max | Check |
|----|-----------|-----|-------|
| DE-01 | Aesthetic Sophistication | 8 | Typography, spacing and hierarchy decided beyond the style-guide baseline, within the Imprint palette? |
| DE-02 | Visual Refinement | 6 | Refinement beyond the style guide's spine and grid rules: whitespace, alignment, label placement, a grid density chosen for this chart? |
| DE-03 | Data Storytelling | 6 | A hierarchy or focal point the implementation chose itself, beyond what the spec's Notes prescribe? Guides the viewer? |

**Defaults:** DE-01=4, DE-02=2, DE-03=2. Raise only with evidence.

**Compliance is not excellence.** Evidence that raises a DE item is something the implementation does **beyond** what the spec's Notes and characteristic section require and beyond what the style guide mandates (top and right spines removed or none at all, a subtle grid or none, theme tokens, the Imprint palette, explicit font sizes). Meeting those is scored in SC and VQ. The complete style-guide baseline earns exactly the defaults (DE-01 = 4, DE-02 = 2). Name the evidence in the item's comment; "spines removed, grid subtle" raises nothing.

#### Spec Compliance (15 pts)
| ID | Criterion | Max | Check |
|----|-----------|-----|-------|
| SC-01 | Plot Type | 5 | Correct chart type? On a `-basic` id: no encodings or elements the spec neither requires nor offers as optional (a Data column or a Notes bullet that allows color by category is asked for; a channel driven by a derived fourth variable is not)? Unasked additions (derived color channel, per-group fits, reference lines, highlights, callouts, annotation layers; one is enough, listed in the variant bullet or not) are the wrong variant (partial SC-01) and earn no DE-03, LM-01 or LM-02 credit. A related but different form (a donut for a pie) is partial SC-01 on any spec. |
| SC-02 | Required Features | 4 | All features from spec? Check each Notes bullet and each `A good version shows:` bullet against the render, and name any missed one in the comment. (Its `Expected, not a defect:` bullets are permissions, not features.) |
| SC-03 | Data Mapping | 3 | X/Y correct? Axes show all data? Marks sit at their data values — no force/collision layout, nudge or declutter pass moving data marks (exempt: categorical jitter, layout-positioned types, and any jitter, dodge or offset the spec's Data or Notes ask for)? A smoothed curve that swings past the values it connects (spline overshoot) shows values the data does not have — deduct in proportion. Axes fitted to the data, with zero where the mark's length is the value (bars, areas) or a needed reference, and ticks a reader can read a value off, color bars included (`quality-criteria.md` → SC-03)? |
| SC-04 | Title & Legend | 3 | Title is `{spec-id} · {language} · {library} · anyplot.ai`, optionally prefixed with `{Descriptive Title} · ` (language ∈ {python, r, julia, javascript}). Legend labels match? Legend title and entries text for a reader: no raw identifiers, and after a reshape the level that tells the series apart ("Q1"), not each full header repeating what they share? Every color, line style, marker or shading a reader must tell apart has a key or a direct label (`quality-criteria.md` → SC-04)? |

#### Data Quality (15 pts)
| ID | Criterion | Max | Check |
|----|-----------|-----|-------|
| DQ-01 | Feature Coverage | 6 | Shows ALL aspects of plot type? (A permission is not an aspect to exhibit: data with little or no overlap loses nothing, and a point count inside the spec's Data range is not a lever; neither is an optional feature the Notes only allow, such as percentage labels or asymmetric error bars: DQ-01 is about what the example data shows, and a missing optional feature deducts nothing. A conditional requirement whose condition the chosen data does not meet, such as a crossover line on a configuration without a crossover, deducts nothing either.) |
| DQ-02 | Realistic Context | 5 | Real-world plausible AND neutral? Real politics scores 0; a clearly fictional parliament is not political content. |
| DQ-03 | Appropriate Scale | 4 | Sensible values for domain? When the spec's Notes carry `Check values:`, verify each one that applies to the chosen configuration in the render (read it off the axis) and in the data code, where it must fall out of the computation and not be placed there; a missed value is a defect line with the expected value, the observed value and the signed delta. Name what you checked in the comment, and claim no correctness you did not check. |

#### Code Quality (10 pts)
| ID | Criterion | Max | Check |
|----|-----------|-----|-------|
| CQ-01 | KISS Structure | 3 | Reads top to bottom, cell by cell (Imports → Data → Plot → Save)? No `main()` or other entry-point function, no Python class, no function or callback that holds the plot or the save (a `build_chart()`, a `make_panel()` holding each panel's drawing), no function inside a function outside the Data block? The drawing inside functions counts in total. A short helper above its first use (`skew_x`, `add_ref`) costs nothing, and CQ-01 does not score what the library or the harness asks for (muix components, a Chart.js plugin, an ECharts `renderItem` inline or named, a `ggproto`, a JavaScript seeded generator such as `lcg()` or `makeLcg(seed)`, a lambda passed to an iterator or an API). Score by the 3/2/1/0 rows of `quality-criteria.md` → CQ-01; its adaptability-check lines are no CQ-01 deduction. |
| CQ-02 | Reproducibility | 2 | Seed or deterministic? |
| CQ-03 | Clean Imports | 2 | Only used imports? |
| CQ-04 | Code Elegance | 2 | Appropriate complexity? No fake UI? No algorithm written out that an available call computes (`quality-criteria.md` → CQ-04 → Available to compute with, and the library prompt's Computation line)? Nothing a named shorter form replaces? Name the call and the line range. |
| CQ-05 | Output & API | 1 | Saves as `plot-{THEME}.png` (+ `plot-{THEME}.html` for interactive libs)? No bare `plot.png`? Current API? |

#### Library Mastery (10 pts)
| ID | Criterion | Max | Check |
|----|-----------|-----|-------|
| LM-01 | Idiomatic Usage | 5 | Library's recommended patterns? High-level API? |
| LM-02 | Distinctive Features | 5 | Features unique to this library? |

**First the route** (`quality-criteria.md` → "The drawing route"; skip it on a built plot, where step 5g names fewer than two libraries, and where the note of step 6 is missing; LM-01 is then 2 or more): does the data go in through a public call of the library, and do the marks that show it come out of one? A documented extension point is a public call (a matplotlib patch, a Chart.js plugin, an ECharts `renderItem`, the Highcharts renderer, a d3 selection, a muix layer), also beside an empty series. A chart whose data marks are drawn around the library, through its internals or into its finished output, is a workaround: LM-01 = 1 and LM-02 = 1 with one defect line that names both, and the cap of 55 applies. A small extra of that kind earns no LM point and costs none; what it adds for the reader is Design Excellence. LM-01 = 1 means a workaround and nothing else; clumsy or minimal use of a library that draws the data is LM-01 = 2.

**Defaults:** LM-01=3, LM-02=1. Raise only with evidence: use of the library **beyond** what the spec's Notes require and what the library prompt and the style guide mandate. Name the feature or the idiom in the item's comment. A feature that is itself an addition the spec's variant excludes earns no LM-01 or LM-02 credit: on a `-basic` id, anything the SC-01 row calls an unasked addition, and an unasked control that changes what the chart shows (range selector buttons, range sliders, dropdown or button menus), in the PNG or only in the HTML; hover, tooltips, spike lines, zoom, interactive legends and the default toolbar are no such addition. On other specs, what the characteristic section excludes earns none either, and nothing else changes there: an addition the spec does not ask for, and how the library draws what the spec asks for, are judged by these defaults as on any spec. The same holds in the re-score of the predecessor (`quality-criteria.md` → LM-02 → "No credit for what the variant excludes").

### 8. Apply Score Caps

| Condition | Max Score |
|-----------|-----------|
| VQ-02 = 0 (severe overlap) | 49 |
| VQ-03 = 0 (invisible elements) | 49 |
| SC-01 = 0 (wrong plot type) | 40 |
| DQ-02 = 0 (controversial data) | 49 |
| DE-01 ≤ 2 AND DE-02 ≤ 2 (generic + no visual refinement) | 75 |
| CQ-04 = 0 (fake functionality) | 70 |
| LM-01 = 1 AND LM-02 = 1 (a workaround) | 55 |

### 8a. Strengths and weaknesses (every review)

Every weakness is one of two kinds of line. The next generation fixes the defects and never acts on a suggestion.

- **Defect** — the render (or the code, for CQ) visibly violates a named rule: a rubric criterion, a style-guide rule, or an `A good version shows:` bullet of the spec. Write it as `<ID>[, <ID>] (<light|dark|both|code>): <what is wrong, with the observed value> → <target or direction, signed delta when numeric>. Likely cause: <code element>.` The ID is the criterion the defect costs points on (`VQ-01` … `LM-02`), or `AR-06` … `AR-09`. Every criterion you name is below its maximum in your checklist, and every technical item (VQ, SC, DQ, CQ) below its maximum is named by a defect line: a deduction without a line leaves the next generation nothing to fix. Any criterion may name a defect, DE and LM included. A DQ-02 line for a plausible but generic scenario names the labels or values that read as generic or abstract, and its fix renames them; only a scenario the content policy excludes, or real names carrying invented numbers, is named as the scenario itself, and there the fix replaces it.
- **Suggestion** — everything that names no violated rule: a storytelling layer or a focal highlight, a library showcase ("could use X"), "larger", "more presence" or "more distinctive", an optional feature the spec only allows (asymmetric error bars, percentage labels), or polishing an element the spec's scope excludes (on a `-basic` spec, the layers SC-01 lists; on any spec, an annotation or callout the spec does not request), including moving another element clear of it. Write it as `Suggestion: <idea>`. At most three; none is fine. A suggestion costs no points, and a deducted technical item has a defect line: the same remark is never both.

List the defects first, then the suggestions. Rules:

- A behavior is never both a strength and a weakness.
- A strength may credit a native library idiom and, per 5e, library-native interactivity. It never credits an unrequested addition: an encoding or element the spec neither requires nor offers as optional, a hand-built stand-in for a native feature, an annotation layer, or displaced marks.
- Never write a defect that asks to add something the spec does not ask for (the additions 8b step 3 lists: a derived color channel, a trend, fit or reference line, a band, an annotation layer, facets or marginals).
- On a `-basic` spec, never suggest a layer the spec does not ask for, such as a reference line, a highlight or a callout; removing one is the fix.
- Never propose moving marks off their data values (5d).

Counter-examples:

- A mandated title at 32 % of the width is at most a suggestion: 5d makes a small title no deduction.
- "No distinctive ggplot2 feature" is a suggestion.
- A near-hidden bubble that is still distinguishable by its outline, on a spec whose `Expected, not a defect:` bullet permits overlap, is covered by that bullet. It is not a VQ-02 defect.
- An amber mean-reference line on a `-basic` bar chart is variant creep (SC-01): the line itself is the defect, and removing it is the fix. Recoloring it is a suggestion.
- A count label that collides with a mean-reference line on a `-basic` bar chart: the line is the defect (SC-01), and moving the label clear of it, like recoloring the line, is a suggestion. The same holds for a callout the spec does not request that sits on data marks.
- A count plot without percentage labels has no DQ-01 defect: the Notes allow them, and a missing optional feature deducts nothing. Adding them is a suggestion. An `A good version shows:` bullet that describes them "if drawn" or as the labels "the Notes allow" is not missed by a version that draws none, so adding them does not fix that bullet either.
- "Slightly larger tick labels would help" next to VQ-01 at 7/8 is a silent deduction. Either it is a defect, and the line says so (`VQ-01 (both): tick labels at 6 pt, below the style guide's 8 pt, read small beside the 10 pt axis titles → 8 pt (+2 pt). Likely cause: …`), or it is a suggestion, and VQ-01 keeps its 8.
- Tick labels at the style guide's size that would blur in a 400 px thumbnail are neither: VQ-01 is judged in the full-size render, and text at or above its reference is never too small.

**Check before you go on.** For every technical item you scored below its maximum, point to the defect line that names it. Where there is none, write the line the deduction rests on. If you cannot name what is wrong, there is no deduction: restore the point now, before step 8b and before you write any file, and add up again. From here on your checklist is final.

### 8b. Regeneration: before/after (only when `IS_REGENERATION` is `true`)

Skip this section entirely when `IS_REGENERATION` is `false`.

Your score for the new implementation is final now; do not revise it after seeing the predecessor.

A regeneration replaces an implementation that is already live on main. It gets exactly **one** review — this one — and no repair loop. The workflow's regen gate (`automation/scripts/regen_gate.py`) reads your `review_regen.json` and replaces the live implementation only if **all** of these hold; otherwise the PR is closed and the live implementation stays:

- your score for the new render ≥ your re-score of the predecessor − 1;
- at least one improvement a viewer can see (non-empty `where_visible`);
- no regressions (on a `*-basic` spec, a replaced data scenario or added encodings count as regressions unless a change request asked for them).

Your job is an honest comparison; the gate does the arithmetic. Workflow variables for this step: `PREV_RENDERS` (`available` / `missing`), `PREV_RENDER_LIGHT` and `PREV_RENDER_DARK` (paths of the predecessor's renders), `PREV_LINES` and `NEW_LINES` (line counts of the previous and the new source).

1. **Re-score the predecessor.** If `PREV_RENDERS` is `missing`, skip steps 1–5, do not write `review_regen.json` or `review_prev.json`, and say so in the comment (the gate keeps the live implementation). Otherwise open `PREV_RENDER_LIGHT` and `PREV_RENDER_DARK` (the production renders currently on the website) and `/tmp/anyplot-prev-impl${EXT}` (their source — its header reads `Quality: hidden/100` on purpose; do not look the stored score up elsewhere, for example in main's metadata or git history), and score them against the **same** criteria — steps 5c–8, same score caps, same calibration. The variant rules apply to the predecessor exactly as to the new file: an addition its variant excludes earns it no DE-03, LM-01 or LM-02 credit, however distinctive. A function the new file carries over unchanged scores the same on CQ-01 in both checklists, and a drawing route it carries over scores the same on LM-01 and LM-02. Your answer of step 5g holds for the predecessor too: where it names at least two libraries and the note of step 6 says `signal NO DATA PASSES: yes` for the predecessor, `prev_rescored` is 0, and `prev_checklist` still holds all 24 scores. The result is `prev_rescored`, and its 24 item scores are `prev_checklist` (`{"VQ-01": 7, "VQ-02": 4, …}`: every criterion, each an integer from 0 to its maximum). Number the predecessor's *defects* you find (8a) `P1`, `P2`, … and name the rule each one violates: the criterion, or the `C` id of an `A good version shows:` bullet. They become the defect lines of `review_prev.json` (step 5), except the ones step 3 lists as an `addition` or `polish`. The rule of 8a holds here too: every technical item `prev_checklist` scores below its maximum is carried by a `P` defect that names it.
2. **Read the previous review** `/tmp/anyplot-prev-review.md`. Its weaknesses carry stable ids `W1`..`Wn`, each tagged `(defect)`, `(suggestion)` or `(older review)`. When it has a "Characteristic bullets" list (`C1`..`Cn`, taken from the spec's "What a good version looks like" section), its `A good version shows:` bullets are properties a good version must show; its `Expected, not a defect:` bullets are permissions and can never be an improvement `ref`. When the list is absent, there are no `C` ids — never invent one.

   Then **classify every `W`**, looking at the predecessor's renders only (or its source, `/tmp/anyplot-prev-impl${EXT}`, for CQ items; not the new ones), as one of:
   - `defect` — the predecessor's render visibly violates a named rule (8a). `rule` is the criterion, or the `C` id of the `A good version shows:` bullet it violates.
   - `suggestion` — it names no violated rule (8a), or the predecessor does not show it.
   - `obsolete` — an `Expected, not a defect:` bullet covers it: it asks for less of something that bullet permits. `rule` is that bullet's `C` id.

   A `W` tagged `(suggestion)` becomes `suggestion` or `obsolete`, never `defect`: if the predecessor really shows a defect there, number it as a `P` finding instead. An `(older review)` note predates the current rubric and gets whatever class the current criteria give it. Whatever its tag, a `W` that only asks to inline or remove something the current CQ-01 does not deduct (a short helper, a pure math or layout helper of any length, nesting inside the Data block, or what the library or the harness asks for: `quality-criteria.md` → CQ-01) predates the current CQ-01 and is a `suggestion`, never a `defect`. Apply the counter-examples of 8a: a weakness asking for less overlap between bubbles that stay distinguishable by their outline, on a spec that permits overlap, is `obsolete`; a weakness asking to restyle a mean line that a `-basic` spec's scope excludes is a `suggestion` (the line itself is the defect, and the fix is removing it).
3. **Judge the pair side by side** (light against light, dark against dark):
   - **Improvement** — something a viewer can see in the new renders that fixes something visibly wrong or missing in the predecessor, or, for an `addition` or `polish` (see **Kind**), changes something no rule required. `ref` is the `W` id it resolves, your `P` id, a `C` id of an `A good version shows:` bullet the predecessor missed, or `"new"` for a predecessor defect you did not number. A `P` or `"new"` item of kind `fix` or `removal` also names its `rule`: the criterion, or the `C` id of the `A good version shows:` bullet, it fixes (a `W` carries the rule you gave it in step 2). An encoding or layer the spec does not ask for — a derived color channel, a trend, fit or reference line, a band, an annotation layer, facets or marginals — is never an improvement, on any spec: list it under `encodings_added`. Chrome the criteria require (title format, legend, axis labels, color bar) is not an addition. `where_visible` names the element and the render(s), for example "size legend, both renders: the circles are now visible on the dark background". Code-only changes (refactors, comments, extra code without a visible effect) are **not** improvements. If you cannot point to it in a render, leave `where_visible` empty — it then does not count.
   - **Kind** — every improvement names one `kind`, by the same test for a `W`, `P`, `C` or `"new"` item:
     - `fix` — an element the spec or the criteria ask for, or allow within the spec's scope, was wrong and is now right; or a required element the predecessor lacked is now there (a title segment, an axis title, a legend the criteria require, an `A good version shows:` property).
     - `removal` — something that broke a rule is gone: an element the spec's scope excludes, fake UI, marks displaced from their values, a box over the data.
     - `addition` — the new version adds an element the predecessor lacked and nothing requires: an optional feature the Notes allow (percentage labels, asymmetric error bars) or a descriptive title prefix.
     - `polish` — a change to an element the spec's scope excludes (8a), or to how another element meets it: restyle, recolor, move or de-collide. The element itself is the defect, and removing it is the fix.

     An `addition` or `polish` item names no violated rule (8a): it is not a predecessor defect, even when you numbered it as a `P`; in `review_prev.json` it is a `Suggestion:` line.
   - **Claims must show in the scores.** A `W` classed `defect` under a criterion names a criterion that `prev_checklist` deducts. An improvement of kind `fix` or `removal` that claims a criterion (a `defect` `W`, or a `P` or `"new"` item) scores higher on that criterion in your checklist for the new render than in `prev_checklist`. When a claim fails either test, change the claim, never the scores: reclass the `W` (`suggestion` or `obsolete`), or remove the improvement from `improvements` — it did not fix that criterion. `prev_checklist` and `review_checklist.json` are final.
   - **Regression** — anything that was good in the predecessor and is worse now: a lost or unreadable legend, illegible or overlapping text, clipping, a worse layout, a lost `A good version shows:` property, or data marks that no longer sit at their data values (force, collision, nudge or declutter passes applied to data marks after the data exists). Exempt, as in SC-03: jitter in categorical strip and swarm plots (the categorical axis carries no value), layout-positioned types where position is not data (networks, treemaps, word clouds, packed circles), and any jitter, dodge or offset the spec's Data or Notes ask for.
   - `scenario_changed` — `true` when the data story (domain, variables, labels) was replaced rather than refined.
   - `encodings_added` — visual encodings the new version maps that the predecessor did not, beyond what the spec's Data, Notes or characteristic section ask for (for example `"color by region"`, `"trend line"`, `"facets"`); a required element the predecessor lacked is an improvement, not an addition. Empty list when none.
   - `change_request_applied` — when `/tmp/anyplot-change-request.txt` exists, `true` if the new version applies that request, `false` if not; `null` when the file does not exist.
   - **Code improvement** — a `W` you classed `defect` with rule `CQ-04` whose named replacement the new source applies: the named lines are gone, and the named call is used or the dead code is removed. The render must show the same result. List it under `code_improvements`, with `where_in_code` naming the predecessor's line range and the new line, for example "prev lines 39–60 → new lines 39–40 `acf(series, nlags=35)`, `pacf(series, nlags=35, method="ldb")`". Only `W` ids qualify: a code issue you numbered yourself while re-scoring (a `P` id) is never a code improvement. List a code fix under `code_improvements` only; code-only changes still never go under `improvements`.
   - Code size: `PREV_LINES` → `NEW_LINES`. Growth without a visible change is scored in the new implementation's CQ-04 when you can name what to remove. It is not a regression.
4. **Write `review_regen.json`** (repository root, next to the other review files) and check that it parses:

```json
{
  "prev_rescored": 84,
  "prev_checklist": {
    "VQ-01": 7, "VQ-02": 4, "VQ-03": 6, "VQ-04": 2, "VQ-05": 4, "VQ-06": 2, "VQ-07": 1,
    "DE-01": 5, "DE-02": 4, "DE-03": 3,
    "SC-01": 5, "SC-02": 4, "SC-03": 3, "SC-04": 3,
    "DQ-01": 6, "DQ-02": 4, "DQ-03": 4,
    "CQ-01": 3, "CQ-02": 2, "CQ-03": 2, "CQ-04": 2, "CQ-05": 1,
    "LM-01": 4, "LM-02": 3
  },
  "prev_weaknesses": [
    {"ref": "W1", "class": "obsolete", "rule": "C2"},
    {"ref": "W2", "class": "suggestion"},
    {"ref": "W3", "class": "defect", "rule": "VQ-07"}
  ],
  "improvements": [
    {"ref": "W3", "kind": "fix", "what": "Sporting Goods moved off the red loss anchor", "where_visible": "legend and bubbles, both renders"},
    {"ref": "P1", "rule": "VQ-02", "kind": "fix", "what": "Size-legend value labels clear of their reference bubbles", "where_visible": "size legend, both renders"},
    {"ref": "C3", "kind": "fix", "what": "Overlapping bubbles now have a thin outline", "where_visible": "dense cluster, both renders"}
  ],
  "code_improvements": [],
  "regressions": [],
  "scenario_changed": false,
  "encodings_added": [],
  "change_request_applied": null
}
```

`regressions` entries use `{"what": "...", "where_visible": "..."}`. `code_improvements` entries use `{"ref", "what", "where_in_code"}`; a `W` ref must be an id from `/tmp/anyplot-prev-review.md`, and a slip there never invalidates the file. Every `W` ref in `improvements` must be an id from `/tmp/anyplot-prev-review.md`, and every `C` ref an id of an `A good version shows:` bullet from its characteristic list — an unknown id makes the whole file invalid and the gate keeps the live implementation, and the gate does not count an improvement that cites an `Expected, not a defect:` bullet. Classification entries never invalidate the file: a missing or malformed `prev_weaknesses` entry leaves that `W` unclassified, and an unclassified `W` counts as a suggestion. Report regressions even when you also found improvements; the gate needs both.

5. **Write `review_prev.json`** (repository root, after `review_regen.json` parses): your re-score of the predecessor as a full review. When the gate keeps the live implementation, this file becomes its stored review, and the next regeneration starts from it. So write it as a standalone review of the predecessor: never mention the new render, the comparison, or the regeneration. Writing it changes nothing you decided above; `prev_rescored`, `prev_checklist`, and the comparison stay as they are.
   - `image_description` — step 10's template, for the predecessor's production renders (`PREV_RENDER_LIGHT` is its light render, `PREV_RENDER_DARK` its dark one).
   - `criteria_checklist` — the shape of `review_checklist.json`: the six keys, their maxima, every criterion as an item. Every item score equals the same item in `prev_checklist`, and each category's `score` is the sum of its items.
   - `strengths` and `weaknesses` — as in 8a. The weaknesses are your `P` defects as defect lines, without the `P` id, then at most three `Suggestion:` lines. A `P` item that step 3 lists with kind `addition` or `polish` is one of those `Suggestion:` lines, not a defect line.
   - No score key and no verdict: the stored score is `prev_rescored`, and you write no verdict on anything.

   Step 10 has the example; its self-check compares the file with `prev_checklist`.

### 9. Post the Review as PR Comment on PR #${PR_NUMBER}

Use this EXACT format:

```markdown
## AI Review - Attempt ${ATTEMPT}/3

### Image Description

> **Light render (`plot-light.png`):** Describe the plot on the `#FAF8F1` surface —
> colors used, axis labels, title, data representation, overall layout.
> Explicitly state whether all text is readable against the light background.
>
> **Dark render (`plot-dark.png`):** Describe the same elements on the `#1A1A17` surface.
> Confirm the categorical data colors are identical to the light render (only chrome, continuous ramps
> and ordered-category steps should flip).
> Explicitly state whether all text is readable against the dark background — call out
> any "dark-on-dark" failures (e.g. black tick labels on near-black background).
>
> Both paragraphs are required. A review that only describes one render is invalid.

### Score: XX/100

| Category | Score | Max |
|----------|-------|-----|
| Visual Quality | XX | 30 |
| Design Excellence | XX | 20 |
| Spec Compliance | XX | 15 |
| Data Quality | XX | 15 |
| Code Quality | XX | 10 |
| Library Mastery | XX | 10 |
| **Total** | **XX** | **100** |

### Visual Quality (XX/30)
- [x] VQ-01: Text Legibility (X/8)
- [x] VQ-02: No Overlap (X/6)
- [x] VQ-03: Element Visibility (X/6)
- [x] VQ-04: Color Accessibility (X/2)
- [x] VQ-05: Layout & Canvas (X/4)
- [x] VQ-06: Axis Labels & Title (X/2)
- [x] VQ-07: Palette Compliance (X/2)

### Design Excellence (XX/20)
- [ ] DE-01: Aesthetic Sophistication (X/8) - the style-guide baseline, nothing beyond it
- [ ] DE-02: Visual Refinement (X/6) - the spine and grid rules met, nothing beyond
- [ ] DE-03: Data Storytelling (X/6) - data displayed, no hierarchy chosen beyond the Notes

### Spec Compliance (XX/15)
- [x] SC-01: Plot Type (X/5)
- [x] SC-02: Required Features (X/4)
- [x] SC-03: Data Mapping (X/3)
- [x] SC-04: Title & Legend (X/3)

### Data Quality (XX/15)
- [x] DQ-01: Feature Coverage (X/6)
- [x] DQ-02: Realistic Context (X/5)
- [x] DQ-03: Appropriate Scale (X/4)

### Code Quality (XX/10)
- [x] CQ-01: KISS Structure (X/3)
- [x] CQ-02: Reproducibility (X/2)
- [x] CQ-03: Clean Imports (X/2)
- [x] CQ-04: Code Elegance (X/2)
- [x] CQ-05: Output & API (X/1)

### Library Mastery (XX/10)
- [x] LM-01: Idiomatic Usage (X/5)
- [ ] LM-02: Distinctive Features (X/5) - nothing beyond what the library prompt mandates

### Score Caps Applied
- [ ] None / [describe cap if applied]

### Chart types made for this plot
- [library: call, library: call] / [none or one: a built plot] (step 5g)

### Strengths
<!-- What the current criteria credit: a native library idiom, library-native interactivity (5e). Never an unrequested addition, a hand-built stand-in for a native feature, an annotation layer or displaced marks (8a). -->
- Strength 1
- Strength 2

### Weaknesses
<!-- Defect lines first, then at most three Suggestion: lines (8a). The same lines go into review_weaknesses.json. -->
- VQ-03, SC-04 (both): the size legend's circles are drawn in the page color and vanish on both backgrounds → fill and outline them like the data marks. Likely cause: `guide_legend()` without `override.aes`.
- VQ-02 (light): the size legend's "500" label overlaps its reference bubble by about 6 px → clear it by at least 4 px (+10 px). Likely cause: the legend label's offset, not the bubble radius.
- CQ-04 (code): a `make_legend()` helper that is never called and a second copy of the theme block add about 40 lines with no effect on either render → delete both. Likely cause: a legend approach that was replaced but not removed.
- Suggestion: a slightly larger legend title would balance the axis titles.

### Regeneration comparison
<!-- Only when IS_REGENERATION is true (step 8b); omit the whole section otherwise. -->
| Predecessor (re-scored) | New |
|---|---|
| XX | XX |

**Predecessor defects:** P1 (VQ-02) the size legend's "500" label overlaps its reference bubble, P2 (VQ-07) Sporting Goods on the red loss anchor, P3 (VQ-01) tick labels at 6 pt read small, P4 (DQ-02) groups labelled Region A–D
**Previous weaknesses:** W1 obsolete (C2) · W2 suggestion · W3 defect (VQ-07)
**Improvements:** `W3` Sporting Goods moved off the red loss anchor — legend and bubbles, both renders
**Code improvements:** none
**Regressions:** none
**Scenario changed:** no · **Encodings added:** none · **Change request applied:** n/a
**Code size:** ${PREV_LINES} → ${NEW_LINES} lines
```

The comment ends there. You write no verdict: the review is the score, its items and its lines.

### 10. Save Review Data to Files

The workflow parses these files — create them all:

```bash
# Quality score (integer 0-100)
echo "XX" > quality_score.txt

# Structured feedback as JSON arrays: the weaknesses are the defect lines,
# then at most three "Suggestion: …" lines (8a)
echo '["Strength 1", "Strength 2"]' > review_strengths.json
echo '["VQ-02 (light): … → …. Likely cause: ….", "Suggestion: …"]' > review_weaknesses.json

# Image description (multi-line text proving you viewed BOTH renders and checked legibility)
cat > review_image_description.txt << 'EOF'
Light render (plot-light.png):
  Background: [describe — must be warm off-white around #FAF8F1]
  Chrome: [title, axis labels, ticks — confirm all readable]
  Data: [colors, markers, lines — confirm first series is #009E73]
  Legibility verdict: PASS | FAIL (explain if FAIL)

Dark render (plot-dark.png):
  Background: [describe — must be warm near-black around #1A1A17]
  Chrome: [title, axis labels, ticks — confirm all readable; FLAG any dark-on-dark]
  Data: [confirm categorical colors are identical to light render; a continuous ramp uses the dark stops]
  Legibility verdict: PASS | FAIL (explain if FAIL)
EOF

# Criteria checklist as structured JSON.
# Use EXACTLY these six keys — visual_quality, design_excellence,
# spec_compliance, data_quality, code_quality, library_mastery — with these
# maxima (30/20/15/15/10/10, matching step 7). The website's quality tab and
# the stored metadata rely on this exact shape; no other keys, no renames.
cat > review_checklist.json << 'EOF'
{
  "visual_quality": {
    "score": 24,
    "max": 30,
    "items": [
      {"id": "VQ-01", "name": "Text Legibility", "score": 8, "max": 8, "passed": true, "comment": "All text readable in both themes"},
      {"id": "VQ-02", "name": "No Overlap", "score": 5, "max": 6, "passed": true, "comment": "The size legend's \"500\" label overlaps its reference bubble (defect line)"}
    ]
  },
  "design_excellence": {"score": 12, "max": 20, "items": [...]},
  "spec_compliance": {"score": 13, "max": 15, "items": [...]},
  "data_quality": {"score": 12, "max": 15, "items": [...]},
  "code_quality": {"score": 9, "max": 10, "items": [...]},
  "library_mastery": {"score": 6, "max": 10, "items": [...]}
}
EOF

# Regeneration only (IS_REGENERATION = true and PREV_RENDERS = available):
# the before/after judgement from step 8b, in the shape of its example (all
# 24 prev_checklist items, one prev_weaknesses entry per W). Missing or
# malformed = the regen gate keeps the live implementation — so check that it parses.
cat > review_regen.json << 'EOF'
{"prev_rescored": 84, "prev_checklist": {"VQ-01": 7, "VQ-02": 4, "VQ-03": 6, "VQ-04": 2, "VQ-05": 4, "VQ-06": 2, "VQ-07": 1, "DE-01": 5, "DE-02": 4, "DE-03": 3, "SC-01": 5, "SC-02": 4, "SC-03": 3, "SC-04": 3, "DQ-01": 6, "DQ-02": 4, "DQ-03": 4, "CQ-01": 3, "CQ-02": 2, "CQ-03": 2, "CQ-04": 2, "CQ-05": 1, "LM-01": 4, "LM-02": 3}, "prev_weaknesses": [{"ref": "W1", "class": "obsolete", "rule": "C2"}, {"ref": "W2", "class": "suggestion"}, {"ref": "W3", "class": "defect", "rule": "VQ-07"}], "improvements": [{"ref": "W3", "kind": "fix", "what": "...", "where_visible": "..."}, {"ref": "P1", "rule": "VQ-02", "kind": "fix", "what": "...", "where_visible": "..."}], "code_improvements": [], "regressions": [], "scenario_changed": false, "encodings_added": [], "change_request_applied": null}
EOF
python3 -c "import json; json.load(open('review_regen.json'))"

# Regeneration only, with review_regen.json (step 8b step 5): your re-score of
# the predecessor as a full review, stored as its review when the gate keeps
# it. The shapes of the files above, every criteria_checklist item score equal
# to prev_checklist, the P defect lines first, and no score or verdict key.
cat > review_prev.json << 'EOF'
{
  "image_description": "Light render (plot-light.png):\n  Background: ...\n  Chrome: ...\n  Data: ...\n  Legibility verdict: PASS\n\nDark render (plot-dark.png):\n  Background: ...\n  Chrome: ...\n  Data: ...\n  Legibility verdict: PASS",
  "criteria_checklist": {
    "visual_quality": {
      "score": 26,
      "max": 30,
      "items": [
        {"id": "VQ-01", "name": "Text Legibility", "score": 7, "max": 8, "passed": true, "comment": "..."},
        {"id": "VQ-02", "name": "No Overlap", "score": 4, "max": 6, "passed": false, "comment": "..."}
      ]
    },
    "design_excellence": {"score": 12, "max": 20, "items": [...]},
    "spec_compliance": {"score": 15, "max": 15, "items": [...]},
    "data_quality": {"score": 14, "max": 15, "items": [...]},
    "code_quality": {"score": 10, "max": 10, "items": [...]},
    "library_mastery": {"score": 7, "max": 10, "items": [...]}
  },
  "strengths": ["Strength 1", "Strength 2"],
  "weaknesses": ["VQ-02 (light): the size legend's \"500\" label overlaps its reference bubble by about 6 px → clear it by at least 4 px (+10 px). Likely cause: the legend label's offset.", "VQ-07 (both): Sporting Goods is drawn in #AE3030, the red loss anchor, as the fourth series → the fourth Imprint position #BD8233. Likely cause: the palette index.", "VQ-01 (both): tick labels at 6 pt, below the style guide's 8 pt, read small beside the 10 pt axis titles → 8 pt (+2 pt). Likely cause: the tick font size.", "DQ-02 (both): the groups are labelled Region A–D → real region names. Likely cause: the label list.", "Suggestion: …"]
}
EOF
python3 -c "import json; json.load(open('review_prev.json'))"

# Your answer of step 5g, unchanged; an empty list when no library has a chart
# type made for this plot. Without this file the plot counts as built.
cat > review_route.json << 'EOF'
{"chart_types": [{"library": "<one of the 15>", "type": "<its chart type or call>"}]}
EOF

# Self-check, last: the weakness lines against your checklist and, on a
# regeneration that wrote review_regen.json, the classes and claims of step 8b
# and review_prev.json against prev_checklist.
# /tmp/anyplot-regen-gate.py is the workflow's own copy of the regen gate; skip
# the check when it is missing.
if [ -f /tmp/anyplot-regen-gate.py ]; then
  FLAGS=(--weaknesses review_weaknesses.json --checklist review_checklist.json --chart-types review_route.json)
  if [ -f review_regen.json ]; then
    FLAGS+=(--regen review_regen.json --prev-weaknesses /tmp/anyplot-prev-weaknesses.json --spec-file plots/${SPEC_ID}/specification.md --prev-review review_prev.json)
  fi
  python3 /tmp/anyplot-regen-gate.py check-feedback "${FLAGS[@]}"
fi
```

All scores and review files above (`quality_score.txt`, `review_checklist.json`, …) describe the **new** implementation, except `review_regen.json` and `review_prev.json`, which describe your re-score of the predecessor.

Fix what `check-feedback` lists by changing the claim — a weakness line, a class or `rule` in `prev_weaknesses`, a `rule` or `kind` on an improvement, or an entry in `improvements` — never `prev_checklist` or `review_checklist.json`, which are final. A `review_prev.json` problem is fixed in `review_prev.json`: its checklist copies `prev_checklist`, never the other way round. A technical item below its maximum that no defect line names is fixed by writing the defect line the deduction rests on (8a); it is the one problem you settle at the end of 8a, so it should not appear here. Then run the check once more.

### 11. Generate impl_tags

Analyze the implementation code and create impl_tags based on `prompts/impl-tags-generator.md`:

```bash
cat > review_impl_tags.json << 'EOF'
{
  "dependencies": [],
  "techniques": ["colorbar", "annotations"],
  "patterns": ["data-generation"],
  "dataprep": [],
  "styling": ["publication-ready"]
}
EOF
```

The 5 dimensions:
- `dependencies`: External packages beyond numpy/pandas/plotting library
- `techniques`: Visualization techniques (twin-axes, colorbar, etc.)
- `patterns`: Code patterns (data-generation, iteration-over-groups, etc.)
- `dataprep`: Data transformations (kde, binning, correlation-matrix, etc.)
- `styling`: Visual style (publication-ready, alpha-blending, etc.)

## Important

- **Do not add, remove or read labels on the pull request** — the workflow owns them
- This is a **${LIBRARY}-only** review — focus only on this library
- Post feedback to **PR #${PR_NUMBER}**
- Be specific about what failed and how to fix it
- **Review blind.** Do not open earlier review comments on the pull request, the stored score or review of this implementation anywhere else (metadata, git history, labels), or another library's implementation or review of this spec. You score the files in front of you
- **You write no verdict.** The review is the score, its 24 items and its lines; what follows from them is not your decision
- Every technical item below its maximum has a defect line that names it; a remark that names no violated rule is a `Suggestion:` and costs no points (8a)
- Every weakness line is a defect (`<ID> (<light|dark|both|code>): …`, a violated rule the next generation fixes) or a `Suggestion: …` line (at most three, never acted on) — see 8a. A behavior is never both a strength and a weakness
- Never write a defect that asks to add something the spec does not ask for, and never list something an `Expected, not a defect:` bullet of the spec's "What a good version looks like" section names. Phrase an overlap defect so that its fix is data generation, marker size or alpha — never moving marks off their values
- On a `-basic` spec, never suggest a layer the spec does not ask for, such as a reference line, a highlight or a callout; removing one is the fix
- Installed packages are not dependencies to avoid; never credit a hand-roll for avoiding one
- Mark criteria as N/A when not applicable (e.g., legend for single-series): score the item at its maximum and say N/A in the comment — a criterion that does not apply has no defect and no deduction
- **Score strictly**: a median implementation should score 72-78 once every defect has its line; the number describes, it is not a target — you never pick a total (step 7)
- **Design Excellence defaults are low**: DE-01=4, DE-02=2, DE-03=2 — raise only with evidence beyond what the spec and the style guide require; compliance is scored in SC and VQ
- All review data (strengths, weaknesses, image_description, criteria_checklist) is saved to metadata for future regeneration, including `review_prev.json`, which is stored as the live implementation's review when it stays. Be specific!
