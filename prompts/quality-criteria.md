# Quality Criteria

Two-stage evaluation: Auto-Reject + Quality Scoring.

This file is the rubric: what a score is made of. What the pipeline does with a score is the workflow's business and is documented for people in `docs/workflows/overview.md` ("Quality workflow"); it is not part of the rubric and not something a review weighs.

## Overview

```text
Implementation
     │
     ▼
┌─────────────────────┐
│  Stage 1: Auto-Reject  │  ──► FAIL → Score = 0
│  (8 checks)            │       AR-01..AR-04, AR-07: checked by the workflow
│                        │       AR-06, AR-08, AR-09: decided in the review (AI)
└─────────────────────┘
     │ PASS
     ▼
┌─────────────────────┐
│  Stage 2: Quality      │  ──► Score = the sum of 24 criteria, after the caps
│  (0-100 points)        │
└─────────────────────┘
```

---

## Stage 1: Auto-Reject

Checks that gate quality scoring. On fail: Score=0. The workflow runs AR-01..AR-04 and AR-07 before a review. The AI sets score 0 inside the review for AR-06, AR-08 and AR-09.

| ID | Check | Description | Verification |
|----|-------|-------------|--------------|
| AR-01 | SYNTAX_ERROR | Code cannot be parsed | Language parser (`python -m py_compile`, `Rscript -e parse`, `node --check`, …) |
| AR-02 | RUNTIME_ERROR | Code throws exception | Execution with timeout |
| AR-03 | NO_OUTPUT | No `plot.png` created | File exists? |
| AR-04 | EMPTY_PLOT | Image empty | < 10KB or > 95% white |
| AR-05 | NO_LIBRARY | Library not used | No rejection: no Library Mastery points ("The drawing route" under Library Mastery) |
| AR-06 | NOT_FEASIBLE | Library cannot implement spec | AI decision |
| AR-07 | WRONG_FORMAT | Wrong output type | Not .png for static libraries |
| AR-08 | FAKE_FUNCTIONALITY | Static library simulates interactive features | AI decision |
| AR-09 | EDGE_CLIPPING | Title / axis label / legend clipped at canvas border | AI decision (visual) |

**Check order:** AR-01 → AR-02 → AR-03 → AR-04 → AR-06 → AR-07 → AR-08 → AR-09

### AR-05: Library Usage

A file that does not use its library is not rejected: it draws its data itself and gets no Library Mastery points ("The drawing route" under Library Mastery, with a table of what counts per library).

**Note:** Using data loading utilities (e.g., `sns.load_dataset()`, `sklearn.datasets`) from other libraries is allowed and does not count as library usage. Only the library's **plotting functions** do.

### AR-06: Not Feasible

When a library cannot technically implement a spec and the file shows something else in its place (e.g., a flat chart where the spec asks for a 3D surface), this is an Auto-Reject. A file that draws the chart the spec asks for itself is never this one, whatever its library can do: "The drawing route" under Library Mastery scores it.

### AR-08: Fake Functionality

A static library (matplotlib, seaborn, plotnine, ggplot2, makie) simulates interactive features that cannot work in a PNG image.

**Triggers (auto-reject):**
- Simulated tooltips (annotation boxes styled to look like hover tooltips)
- Simulated selection/hover state (one element highlighted as if "clicked" or "hovered")
- Simulated UI controls (drawn buttons, sliders, dropdown menus)
- Code comments containing "simulating hover", "simulating click", "simulating interactivity", or similar

**NOT auto-reject (legitimate techniques):**
- Small multiples / faceted grids as static alternative to animation
- Cell annotations in heatmaps (these are native text, not fake tooltips)
- Color encoding of time direction (arrows, gradients showing progression)
- Honest notes like "See Plotly version for interactive features"

### AR-09: Edge Clipping

Any text element — title, axis title, axis tick labels, legend, annotations — is **clipped at the canvas border**, meaning visible pixels of the element are missing because they were rendered outside the saved PNG's bounding box and chopped off.

This is distinct from VQ-05's soft "no overflow" check (deducts when text leaves its *axis* but stays on the canvas). AR-09 rejects outright when pixels are missing at the *canvas* edge. The post-render canvas-size gate enforces dimensions but cannot see what is at those edges — that's the reviewer's job.

**Triggers (auto-reject, Score = 0):**
- Title cropped at top edge (top of letters cut, descenders missing, title not fully visible above the plot area)
- Y-axis tick labels missing leftmost digit because they touch the left canvas edge ("500" rendered as "00")
- X-axis label cut at bottom edge (axis title only half-visible at the canvas bottom)
- Legend entries hidden behind / merged into the canvas edge
- Any annotation, label, or category text whose bounding box is partially outside the saved PNG

**NOT auto-reject (legitimate / handled by VQ-05 instead):**
- Tooltips or hover affordances drawn intentionally near the edge
- Decorative gridlines or borders aligned with the canvas edge
- Text that overflows its *axis bounds* but stays fully within the canvas — that's a VQ-05 deduction at most, not AR-09
- Tight-but-readable margins: every pixel of the text is visible, just close to the edge
- Touching the border without missing pixels (proximity ≠ clipping)

The bar is strict: AR-09 requires evidence that pixels were *removed*, not merely that an element sits near the boundary.

---

## Allowed Image Formats

| Format | Size | Aspect Ratio |
|--------|------|--------------|
| **Landscape** | 3200 × 1800 px | 16:9 |
| **Square** | 2400 × 2400 px | 1:1 |

**Both have ~5.76M pixels** → same font sizes work for both.

**AI decides freely** which format is best for the specific plot.

---

## Stage 2: Quality Scoring (100 Points)

**Only if Stage 1 passed.** Focus purely on quality.

### Scoring principles

- Full points only for a **perfect** implementation.
- A flaw deducts in proportion to what a viewer loses by it.
- The score describes the implementation in front of you and nothing else. What happens to an implementation after the review is not your concern and is not in this file.
- The total is the sum of the 24 criteria, lowered to the lowest score cap that applies ("Score Caps"). A cap lowers the total only; it never changes an item. You never pick it.

**Two kinds of criteria, two starting points:**

- **Technical items** — the 19 criteria of Visual Quality, Spec Compliance, Data Quality and Code Quality (70 points). Each starts at its **maximum**. Every point below the maximum is carried by a defect line that names that criterion (`workflow-prompts/ai-quality-review.md` step 8a): what is wrong, with the observed value, and what would be right. A deduction you cannot write that line for is no deduction, and the item keeps the point. The size of a deduction stays a proportional judgment, and one problem may cost points on several criteria (one line, several IDs).
- **Judgment items** — the five criteria of Design Excellence and Library Mastery (30 points). Each starts at its **default** (DE-01 = 4, DE-02 = 2, DE-03 = 2, LM-01 = 3, LM-02 = 1). Every point above the default is carried by evidence named in the item's comment.

So a remark such as "larger tick labels would help" is one of two things, never both: a defect line under VQ-01 with the observed size and a signed delta, which costs points, or a `Suggestion:` line, which costs none.

### Point Distribution

| Category | Points | Focus |
|----------|--------|-------|
| Visual Quality | 30 | Readability, clarity, no defects |
| Design Excellence | 20 | Aesthetic sophistication, storytelling, polish |
| Spec Compliance | 15 | Matches the spec? |
| Data Quality | 15 | Good example data? |
| Code Quality | 10 | Clean code? |
| Library Mastery | 10 | Uses library strengths creatively? |
| **Total** | **100** | |

---

## Visual Quality (30 Points)

| ID | Criterion | Max | Scoring |
|----|-----------|-----|---------|
| VQ-01 | Text Legibility | 8 | 8=perfect (sizes explicitly set), 5=good, 3=ok, 0=poor |
| VQ-02 | No Overlap | 6 | 6=no overlap, 3=minimal, 0=overlap |
| VQ-03 | Element Visibility | 6 | 6=optimal sizing, 3=visible, 0=barely visible |
| VQ-04 | Color Accessibility | 2 | 2=colorblind-safe contrast, 1=ok, 0=red-green only |
| VQ-05 | Layout & Canvas | 4 | 4=perfect, 2=ok, 0=cut-off |
| VQ-06 | Axis Labels & Title | 2 | 2=with units, 1=descriptive, 0=x/y |
| VQ-07 | Palette Compliance | 2 | 2=correct Imprint palette / `imprint_seq` or `imprint_div` cmap with the theme's stops + theme-correct chrome, 1=partial, 0=non-compliant |

### VQ-01: Text Legibility (8 Points)

All text must be clearly readable in the full-size render (3200×1800 or 2400×2400 px), in both themes. Judge it there and nowhere else. The site also shows a plot as a thumbnail about 400 px wide, where no plot's tick labels can be read, so a reduced view is never the test: "blurs in the thumbnail" is not a defect and not the reason for one.

**What is too small.** The reference is the size that `prompts/default-style-guide.md` → "Text Sizes" and the library's own prompt give that kind of text: title, axis title, tick label, legend. Text without a row of its own (an annotation, a value label, a caption) is measured against the tick-label size. Text at or above its reference is never too small, and neither is a title shrunk to fit a long text. That settles its size only: such text still fails when its color makes it faint or lost against the background in a theme (step 5c of the review), when it overlaps (VQ-02) or when it is cut off (VQ-05). A label printed on a colored fill stays readable on that fill in both themes: its color follows the fill (light on dark, dark on light), or a halo or box carries it. Look at each such label in both renders and ask whether it reads easily where it sits, by eye rather than by a contrast figure; a label inked in the hue of its own fill is the plainest failure. Deduct VQ-01 in proportion to the labels that are hard to read. Text below its reference is a defect when it reads small in the full-size render, beside the plot's other text or for what it carries: labels that are the plot's main content weigh more than a caption. Its defect line names the observed size, the reference and the signed delta. "Proportional Sizing" in the style guide holds the proportional checks.

**Source-of-values is irrelevant** for the visual checks of VQ-01: a size tuned by hand and a size left at the style-guide default score the same when the result is the same — what matters is the visual result. If the AI deviates from the style-guide defaults because the plot looks better that way (e.g. shrinking the title to fit a long mandated string, or growing tick labels for a sparse plot), that is **not** a deduction. Only sizes set nowhere in the code (the row for 5 below) are a defect, and that defect line names the elements and the size they inherit.

| Points | Criterion |
|--------|-----------|
| 8 | All font sizes explicitly set, all text clearly readable in both themes, and the result looks well-proportioned: no overflow, balanced X/Y axis labels + ticks, no text below its reference that reads small. Title fits without clipping — for the long mandated `{spec-id} · {lang} · {lib} · anyplot.ai` format ~70–85% of width is expected and fine; shorter custom titles aim for ~50–70%. Deviations from style-guide defaults are fine if they improve the result. |
| 5 | All readable but relying on library defaults rather than explicit sizing |
| 3 | Partially too small (well below its reference and hard to read at full size) OR proportions clearly off (e.g. short axis label "Date" disproportionately oversized, title overflowing >90% of width or clipping the canvas edges) |
| 0 | Text hard to read at the canvas size, or text element unreadable in one of the two themes |

**Key distinction:** Score of 8 requires **explicitly setting** font sizes, not just lucky defaults.

### VQ-02: No Overlap (6 Points)

No overlapping text elements.

| Points | Criterion |
|--------|-----------|
| 6 | No overlap - all text fully readable |
| 3 | Minimal overlap, main content readable |
| 0 | Significant overlap, text unreadable |

**Common problems:**
- X-axis labels overlap with many categories
- Tick labels overlap each other
- Legend overlaps data

**Overlap of data marks** (bubbles, points, violins, network nodes) is a weakness only when it **hides information** — a cluster so opaque that the extent or the presence of distinct marks can no longer be read. For overlap-native types (bubble charts, dense scatters, strip plots, networks) overlap in dense regions is expected: when translucency, a thin outline (page- or ink-colored) or a smaller marker keeps every mark distinguishable, it is **not a deduction**. Never suggest moving marks off their data values to reduce overlap — the fixes are data generation, marker size and alpha (see SC-03).

### VQ-03: Element Visibility (6 Points)

Data elements must be visible and adapted to data density.

| Points | Criterion |
|--------|-----------|
| 6 | Markers/lines perfectly adapted to data density |
| 3 | Visible, but not optimal (too big/small) |
| 0 | Elements barely visible or completely overlapping |

**Guidelines for Scatter:**

| Data points | Marker Size (s=) | Alpha |
|-------------|------------------|-------|
| < 30 | 200-400 | 0.9-1.0 |
| 30-100 | 100-200 | 0.7-0.9 |
| 100-300 | 50-100 | 0.5-0.7 |
| 300+ | 20-50 | 0.3-0.5 |

The alpha column holds for marks not colored by a ramp. Points colored by a ramp (`imprint_seq`, `imprint_div`, the steps of ordered categories) stay opaque at every density, as the style guide's "Opacity" rule asks, because transparency would mix their color with the page and part them from the key; they answer density with the smaller marker sizes of the table, and a thin edge where they pile up. An opaque ramp-colored scatter is no VQ-03 or VQ-04 deduction for its missing alpha.

**Legend glyphs count as elements.** Size-legend circles, color swatches and line samples must be visible in **both** themes and must match the marks they explain (same fill, outline, alpha and shape). A glyph drawn in the page color, at near-zero alpha, or without the marks' fill is an invisible element: deduct VQ-03 in proportion, and also SC-04 when the encoding it explains becomes unreadable. Look at the legend in each render — do not assume it inherited the marks' styling. The weakness should name the likely fix (e.g. ggplot2 `guides(size = guide_legend(override.aes = list(fill = ..., alpha = ...)))`, or setting the legend marker color explicitly from the palette).

**Per-mark labels and decorations count as elements.** Value labels, dots on bar ends and shadows drawn once per bar or point must stay legible at the plot's number of marks (style guide, "Per-mark Labels and Decorations"). When they crowd the marks (a label wider than its bar's slot, rotated or shrunk to squeeze in, a band of text over many bars), deduct VQ-03 in proportion to how much of the plot they bury, and VQ-02 where they overlap. Labels that fit, or a few labelled extremes, are no deduction. A label that tells the reader nothing is clutter at any mark count — a value the same by construction on every mark (each bar of a 100 % stacked chart labelled "100 %"), or a text that repeats exactly what an axis already states: deduct VQ-03 in proportion to how much of the plot it fills.

### VQ-04: Color Accessibility (2 Points)

This check covers **contrast and CVD safety beyond palette choice** — e.g., adequate luminance difference between overlapping series, sufficient alpha for overlapping markers, no red-green as the sole distinguishing signal when overriding the palette.

| Points | Criterion |
|--------|-----------|
| 2 | Good contrast, CVD-safe — elements distinguishable without relying on hue alone |
| 1 | Acceptable but not optimal |
| 0 | Red-green as only distinguishing feature, or critical contrast failures |

**Note:** Palette choice itself (correct Imprint palette, correct continuous cmap) is scored separately in **VQ-07**. VQ-04 is about how the palette is *applied* — spacing, alpha, luminance — not which palette was picked.

### VQ-05: Layout Balance & Canvas Utilization (4 Points)

| Points | Criterion |
|--------|-----------|
| 4 | The drawing uses the canvas: the margins hold the title, the tick labels and the legend and little else, and they are balanced |
| 2 | Visible waste: the drawing sits small in the canvas, with an empty band on one side, between the title and the plot, or all around a centred chart |
| 0 | **Severe**: a small drawing lost in a mostly empty canvas, OR content cut-off, OR legend isolated |

**Canvas Utilization Rules:**
- Judge by eye in the full-size render, without a percentage: would the same drawing, enlarged, still fit with its title, labels and legend? If clearly yes, the canvas is under-used; deduct in proportion to how much larger it could be.
- Whitespace should be **balanced** around the plot (not all on one side)
- Legend should be **near** the plot, not floating isolated in empty space, and its frame no larger than its content
- A drawing with equal axes or a round shape belongs on a canvas of its own shape: a square drawing in the middle of the landscape canvas, with empty quarters left and right, is under-used
- Negative example: a chart centred in the canvas with an empty frame on all four sides several times as wide as its title is tall, and a title set in from the top. Positive example: the same chart with its title near the top edge and its axes reaching toward the sides.
- Not a deduction: the corner an UpSet or marginal layout leaves free, the corners around a circle on the square canvas, and margins that keep text clear of the canvas edge (AR-09).

### VQ-06: Axis Labels & Title (2 Points)

| Points | Criterion |
|--------|-----------|
| 2 | Descriptive with units: "Temperature (°C)" |
| 1 | Descriptive without units: "Temperature" |
| 0 | Generic: "x", "y", or empty |

An axis title is text for a reader (style guide, "Axis and Legend Titles"): a raw column identifier such as `Reaktionszeit_ms`, with underscores or a unit glued on, is not descriptive with units even though the unit is in it, and scores 1 at most; "Reaktionszeit (ms)" scores 2. The same holds for a legend title, which SC-04 scores.

### VQ-07: Palette Compliance (2 Points)

The implementation must use the **Imprint categorical palette** (defined in `prompts/default-style-guide.md` "Categorical Palette") for categorical data and one of the **Imprint continuous colormaps** (`imprint_seq` or `imprint_div`) for continuous data — no other cmaps. Both light and dark renders are inspected — the categorical colors (positions 1–8) must be identical across themes; besides the theme-adaptive chrome (background, text, grid, legend box), only the continuous ramps and the steps of ordered categories flip, because each theme has its own stops (style guide, "Continuous Data"). Three semantic anchors (`#DDCC77` amber, theme-adaptive `neutral` and `muted`) sit outside the categorical pool and are only used intentionally for their semantic role. Always refer to the palette as **Imprint** (capitalised) in your review notes — never "anyplot palette".

| Points | Criterion |
|--------|-----------|
| 2 | Perfect palette + perfect theme chrome: first categorical series is `#009E73` (ordered categories excepted, below); if multi-series, colors come from the Imprint palette — canonical order (`#C475FD`, `#4467A3`, `#BD8233`, `#AE3030`, `#2ABCCD`, `#954477`, `#99B314`) by default, or reassigned to palette members that match strong semantic cues (grass→green, wood→ochre, blood→red, sky→blue); ordered categories (Likert levels, grades, sizes) in ordered steps of an Imprint ramp in their natural order (style guide, "Ordered Categories"); continuous data uses `imprint_seq` (single-polarity) or `imprint_div` (diverging) with the stops of the render's theme, the fields stops where colored cells fill the plot and the marks stops where colored marks sit on the page — no other cmaps; plot background is `#FAF8F1` (light) or `#1A1A17` (dark) — never pure white/black; text, grid, and legend-box colors are theme-correct in both renders |
| 1 | Partial compliance: palette is the Imprint palette but first series is not `#009E73` on unordered categories; OR continuous data uses an Imprint cmap but the wrong polarity (e.g. `imprint_seq` on diverging-polarity data), the other theme's stops (a mapping turned so that small values take the strong end, as the style guide allows, is not), or the fields stops on marks (or the marks stops on a field); OR ordered categories drawn in the categorical palette as if they were unrelated groups, or in an order that is not theirs; OR chrome is mostly theme-correct with one or two off elements (e.g., dark render has one black label) |
| 0 | Non-compliant: legacy `#306998` (Python Blue) or legacy variant-D hexes (`#9418DB`, `#B71D27`, `#16B8F3`, `#D359A7`, `#BA843E`) still present; categorical palette is arbitrary custom hexes, `Set2`, `tab10`, or `colorblind`; continuous data uses `jet`/`hsv`/`rainbow`; categorical palette applied to continuous data (banding); semantic poles inverted (the good or agree side on the red anchor, the bad or disagree side on green); plot background is pure `#FFFFFF`/`#000000`; or chrome is wrong-theme (e.g., dark page with dark text) |

The earlier two-stop `imprint_seq` (`#009E73` to `#4467A3`, the same in both themes, also the JavaScript token `t.seq`) counts as partial (1): an Imprint ramp with stops the style guide no longer lists.

**Ordered categories** (style guide, "Ordered Categories") — Likert levels, grades, small / medium / large, age bands — are colored by discrete steps of one Imprint ramp in their natural order, and the first-series and canonical-order checks do not apply to them: steps of the marks ramp of `imprint_seq` for one direction (low → high); steps of the marks ramp of `imprint_div` around a neutral midpoint (disagree ↔ agree), whose middle level is the grey midpoint of the marks ramp (`#6B6A63` light, `#686762` dark) rather than the page-colored midpoint of the fields ramp. The steps take the stops of the render's theme. When the poles mean bad and good, matte red `#AE3030` may anchor the bad side and brand green `#009E73` the good side instead of red ↔ blue. Steps stay distinguishable from their neighbours and the background in both themes. Test it on each render, whatever the number of levels: take each pair of neighbouring levels in the key, find both on the plot at the size their marks are drawn, and ask whether they read as two colors. Where two neighbours read as one, the reader loses that step: deduct VQ-04 in proportion to the levels that merge. The fix stays inside the ramp (steps spread over the ramp's whole length, a thin edge between touching fills, direct labels), never a switch to categorical hues.

**Evaluation steps for VQ-07:**
1. Look at `plot-light.png`: does the primary data series render in `#009E73` (unless the categories are ordered, step 3)? Does the background look like `#FAF8F1`?
2. Look at `plot-dark.png`: are the categorical palette colors identical to light? Theme-adaptive anchors (`neutral`, `muted`), continuous ramps and the steps of an ordered ramp take their dark-theme values. Is the background `#1A1A17`? Is all text light-colored?
3. If multi-series, confirm the next colors in order match Imprint palette positions 2–N (or the semantic-exception assignment when category labels imply real-world colors). If the categories have a natural order (Likert levels, grades, sizes), confirm instead that they run through the steps of one ramp in that order and that a red or green pole sits on the matching side.
4. If continuous: check the source code for `cmap=` / `scheme=` / `color_continuous_scale=` / the gradient scale. Reject anything other than `imprint_seq` (single-polarity) or `imprint_div` (diverging). Confirm the stops are the ones the style guide lists for the render's theme: the fields stops where colored cells fill the plot (heatmaps, filled contours, maps, tiles), the marks stops where colored points, lines, outlines or bars sit on the page; for `imprint_div` the midpoint is then the page color (fields) or the grey `#6B6A63` (light) / `#686762` (dark) (marks). A spec that asks for "light to dark" means low to high, and a dark render that runs dark to bright fulfils it. Common rejections: `jet`/`hsv`/`rainbow`/`viridis`/`cividis`/`BrBG`/`Reds`/`Blues`/`Greens` — all forbidden.
5. If either render fails theme-chrome (unreadable text, wrong background), score drops accordingly.

---

## Design Excellence (20 Points)

This category evaluates aesthetic sophistication beyond mere correctness. A plot can be technically correct but visually generic — Design Excellence separates "works" from "beautiful."

**Compliance is not excellence.** Evidence that raises a DE item above its default is something the implementation does **beyond** what the spec's Notes and characteristic section require and beyond what the style guide mandates (top and right spines removed or none at all, a subtle grid or none, theme tokens, the Imprint palette, explicit font sizes). Meeting those is scored in SC and VQ, once. Name the evidence in the item's comment; "spines removed, grid subtle" raises nothing, and neither does a hierarchy, a labelling scheme or a typesetting rule the spec's Notes prescribe.

**The complete style-guide baseline earns exactly the defaults: DE-01 = 4 and DE-02 = 2.** An implementation that meets the baseline and adds nothing sits there; one that falls short of the baseline sits below.

| ID | Criterion | Max | Description |
|----|-----------|-----|-------------|
| DE-01 | Aesthetic Sophistication | 8 | Color harmony, typography, professional polish |
| DE-02 | Visual Refinement | 6 | Grid styling, whitespace, attention to detail |
| DE-03 | Data Storytelling | 6 | Visual hierarchy, data choice, emphasis on insight |

### DE-01: Aesthetic Sophistication (8 Points)

| Points | Criterion |
|--------|-----------|
| 8 | Publication-ready: typography, spacing and hierarchy decided beyond the baseline, within the Imprint palette; FiveThirtyEight-level design |
| 6 | Strong design: color assignment, typography and spacing visibly decided for this chart, clearly beyond the baseline |
| 4 | The complete style-guide baseline (Imprint palette, theme tokens, explicit font sizes) and nothing decided beyond it |
| 2 | Generic/boring: short of the baseline, no design thought |
| 0 | Ugly: clashing colors, poor typography, looks broken |

**Calibration:** DE-01 > 6 is rare on first attempt. Most implementations will score 2-4. A palette outside Imprint is never design credit: it is VQ-07 = 0.

### DE-02: Visual Refinement (6 Points)

| Points | Criterion |
|--------|-----------|
| 6 | Perfect: every detail decided rather than inherited — whitespace, alignment, label placement, grid density, line weights |
| 4 | Good: refinement beyond the style-guide baseline: whitespace, alignment, label placement, a grid density chosen for this chart |
| 2 | The style-guide baseline (top and right spines removed or none at all, a subtle grid or none) and nothing beyond it |
| 0 | Sloppy: short of the baseline — a bold or high-contrast grid, all four spines where nothing requires them, a cramped layout |

### DE-03: Data Storytelling (6 Points)

| Points | Criterion |
|--------|-----------|
| 6 | Excellent: plot tells a clear story through data choice, visual hierarchy, and emphasis — viewer immediately sees the insight |
| 4 | Good: visual hierarchy guides the reader — color contrast, size variation, or focal points create emphasis |
| 2 | Default: data is displayed but not interpreted — viewer must find their own story |
| 0 | None: raw data dump with no context |

**Calibration:** DE-03 = 2 is the default. Most implementations just display data without storytelling. Score of 4+ does NOT require annotations — visual hierarchy (color contrast, size variation, focal points) is sufficient. Annotations are only expected when the spec explicitly requests them (e.g., spec-id contains "annotated"). A hierarchy the spec's Notes prescribe (thick solid lines for one class, thin dashed for the other) is compliance, scored in SC-02: DE-03 rises for emphasis the implementation chose itself, through its data or its design.

---

## Spec Compliance (15 Points)

| ID | Criterion | Max | Description |
|----|-----------|-----|-------------|
| SC-01 | Plot Type | 5 | Correct chart type |
| SC-02 | Required Features | 4 | All spec features present |
| SC-03 | Data Mapping | 3 | X/Y correctly assigned |
| SC-04 | Title & Legend | 3 | Title format correct, legend labels match data |

### SC-01: Plot Type (5 Points)

| Points | Criterion |
|--------|-----------|
| 5 | Correct chart type, all subtypes present |
| 3 | Correct base type but missing variant (e.g., grouped bar instead of stacked) |
| 0 | Wrong chart type entirely |

**Related but different form.** A related chart type that is not the one the spec names — a donut for a pie, split-violin halves that do not meet — scores SC-01 partially (typically 3) on any spec, not only on `-basic` ones.

**Variant creep on `-basic` specs.** When the spec id ends in `-basic`, encodings or elements the spec neither requires nor offers as optional (a Data column or a Notes bullet that allows color by category is asked for; a channel driven by a derived fourth variable is not) — a color channel driven by a derived fourth variable, per-group fits or trend lines, reference or mean lines, highlighted marks or bands, callouts or other annotation layers; one such addition is enough — make it the wrong variant: score SC-01 partially (typically 3) and give that addition **no** DE-03, LM-01 or LM-02 credit (see LM-02 → "No credit for what the variant excludes"). When the spec's characteristic section lists what its variant excludes, the list names the likeliest additions, not all of them: anything the spec neither requires nor offers as optional is still creep. A basic chart earns storytelling through its data and design, not through extra channels (see `prompts/plot-generator.md` → "Respect the spec variant").

### SC-02: Required Features (4 Points)

| Points | Criterion |
|--------|-----------|
| 4 | All features from spec present and working |
| 2 | Most features present, minor omissions |
| 0 | Key features missing |

### SC-03: Data Mapping (3 Points)

| Points | Criterion |
|--------|-----------|
| 3 | X/Y correctly assigned, axes show all data |
| 1 | Minor mapping issues |
| 0 | X/Y swapped or data not visible |

**Data-value integrity: marks sit at their data values.** Changing the generated data (a different seed, a spread-out scenario, rejection sampling) is allowed — the spec does not pin the data. Displacing marks **after** the data exists is not: force or collision layouts applied to data marks, nudge or declutter passes that rewrite plotted x/y values, or offsets that move a mark away from the value its tooltip or axis reports. Deduct SC-03 in proportion to how far marks move relative to the axis range (a few marks shifted by a hair is a small deduction; a cloud rearranged by a simulation loses most of SC-03), and never list such displacement as a strength. A smoothed curve that swings past the values it connects (spline overshoot) also shows values the data does not have; deduct SC-03 in proportion to the overshoot. **Exempt:** jitter in categorical strip and swarm plots (the categorical axis carries no value), and layout-positioned types where position is not data — networks, treemaps, word clouds, packed circles — and any jitter, dodge or offset the spec's Data or Notes ask for (then it is a required feature, not displacement). Moving **labels** to avoid collisions is fine; moving the **marks** is not.

**Axes fitted to the data.** An axis shows all the data and not much besides. It starts at zero where the length of the mark is the value (bars, filled areas) or where zero is a reference the reader needs; otherwise it follows the data with a little room. An axis that runs far past the data, so that part of the plot area stays empty and the data is squeezed, deducts SC-03 in proportion to the area lost. Negative example: both axes of a scatter start at 0 while the points lie between 19 and 98, and the lower part of the plot is empty. Positive example: the same scatter with limits a little outside its smallest and largest point. Not a deduction: a zero baseline for bars, one shared axis across panels that a comparison needs, a range the spec's Notes give, and a probability or share axis kept at its whole scale where the plot type's convention shows it (survival, ROC, calibration).

**Ticks a reader can use.** An axis carries enough labelled ticks to read a value off, at round values, through the whole range the data covers, and large numbers carry separators or a unit suffix. Deduct SC-03 in proportion when values cannot be read off. Negative example: a log axis labelled only at 1 and 2 under curves that end near 0.3; ticks at 403, 806 and 1194; `3000000` as a tick label. Positive example: 0.2, 0.5, 1 and 2 on that log axis; 400, 800 and 1200; `3M`. A color bar is an axis too: labelled round ticks span its range, so a value can be read off any color.

### SC-04: Title & Legend (3 Points)

| Points | Criterion |
|--------|-----------|
| 3 | Title is `{spec-id} · {language} · {library} · anyplot.ai`, optionally prefixed with `{Descriptive Title} · ` (language ∈ {python, r, julia, javascript}). Legend labels correct |
| 2 | Title format correct but legend issues, or vice versa |
| 1 | Partially correct |
| 0 | Missing or wrong |

**Legend labels are text for a reader** (style guide, "Axis and Legend Titles"). A legend title that is a raw column identifier (`Reaktionszeit_ms`) is a legend issue, and so are entries for series reshaped from wide columns that repeat each full original header (`Umsatz Q1 (CHF)`, `Umsatz Q2 (CHF)`) where the level that tells them apart (`Q1`, `Q2`) would do. A full header that is itself readable and is the only distinguishing text ("Temperature (°C)" beside "Rainfall (mm)") is correct.

**Every encoding has a key.** A color, line style, marker shape or shading that a reader must tell apart to read the plot has a legend entry or a direct label. So does a reference or threshold line, and so does the no-data color of a map. Deduct SC-04 in proportion to what stays unexplained. Negative example: volume bars in green and purple with nothing saying which is an up day. Positive example: the same bars with a two-entry legend, or with "green: close at or above open" in the axis title. Not a deduction: a color that only repeats what an axis or direct labels already say, and the one series of a single-series plot.

---

## Data Quality (15 Points)

| ID | Criterion | Max | Scoring |
|----|-----------|-----|---------|
| DQ-01 | Feature Coverage | 6 | 6=shows ALL aspects, 3=most, 0=one-sided |
| DQ-02 | Realistic Context | 5 | 5=real scenario (or the fictional one the spec asks for), 3=plausible, 1=abstract labels, 0=nonsense |
| DQ-03 | Appropriate Scale & Factual Correctness | 4 | 4=factually correct proportions, 2=plausible, 0=nonsense/impossible |

### DQ-01: Feature Coverage (6 Points)

Example data must show ALL features of the plot type.

**A permission is not an aspect to exhibit.** An `Expected, not a defect:` bullet in the spec's characteristic section (see "Plot-Type Characteristics") names something the data may produce, not something it has to show: data with little or no overlap loses nothing. A point count inside the spec's Data range is not a DQ-01 lever either — never deduct "only N points" for a count in range, and never credit dense clusters or overlap as coverage.

**An optional feature is not an aspect to exhibit either.** A feature the Notes only allow, such as percentage labels or asymmetric error bars, is a display choice: a version without it loses nothing on DQ-01.

**A conditional requirement whose condition the data does not meet is not an aspect to exhibit either.** A crossover line asked "for d⁴–d⁷" on a d² chart, labels asked "if drawn" on a version that draws none: nothing is missing, on DQ-01 or on SC-02.

| Points | Criterion |
|--------|-----------|
| 6 | Shows all aspects (e.g., boxplot with outliers AND different distributions) |
| 3 | Shows main features, but not all edge cases |
| 0 | All groups look the same, no variation |

**Examples:**
- Candlestick: Bullish AND bearish candles
- Boxplot: Outliers AND different spreads
- Histogram: Multimodal distribution when appropriate

### DQ-02: Realistic Context (5 Points)

| Points | Criterion |
|--------|-----------|
| 5 | Real, comprehensible, **neutral** scenario (science, business, nature), or a comprehensible fictional one the spec asks for |
| 3 | Plausible, but generic |
| 1 | Abstract labels only ("Category A", "Group 1", "Series X"), or real names beside invented numbers |
| 0 | Nonsensical data OR controversial/sensitive topic (real politics, race, religion, gender stereotypes) |

**Content Policy:** Data must avoid controversial, divisive, or sensitive topics:
- ❌ Real politics (real parties, politicians, elections, a real legislature — national, regional, or supranational — partisan messaging)
- ❌ Religion, race/ethnicity comparisons
- ❌ Gender/sexuality stereotypes
- ❌ Violence, war, weapons
- ✅ Science, business, nature, technology, food, education (generic)

A clearly fictional parliament (invented party names that carry no real-world ideology, invented seat counts, no real country, election, or politician) is not political content: it never scores 0 or triggers the cap. When the spec asks for invented data, being fictional is not a deduction: it scores on comprehensibility like any other scenario, and the fix for flat invented names is better invented names, never real ones.

**Real names carry real numbers.** Name and numbers are either both real or both invented. A real name points to one identifiable thing outside the chart, so that a reader could look the number up or take it as a claim about that thing: a company, brand, product, or medicine, a person or a team, a country, a city, or another place, an event, a ticker or a currency pair, and likewise a gene, a species, a programming language, or a material. Real numbers are published, typical, or computed values, rounded if need be. Read the data block to tell: a random generator, a comment such as "synthetic" or "simulated", or typed values that don't match the thing, beside real names, are the mix. A note such as "illustrative" doesn't undo it, and a spec whose example names real things asks for their real numbers, never for made-up ones. The mix scores 1, and 0 where it also takes a side or reads as advice (invented figures on migration, a ranking of real medicines, a forecast for a real share). Name it, with the names, in a DQ-02 defect; the fix is realistic invented names or the true values, whichever changes less. Not a mix:

- Common words for kinds of things: apples, a marketing department, a control group, steel beams in an invented test.
- Real names whose numbers a named source or common knowledge supports. A single wrong value among them is a DQ-03 defect.
- Real outlines and coordinates on a map. A quantity drawn at a real place is a number about that place.
- Invented names that read like the field's own, such as an invented product line, town, or gene symbol: they score like any realistic scenario. A placeholder such as `GENE-A` or `City 3` is a generic label, and its fix is a better invented name.

### DQ-03: Appropriate Scale & Factual Correctness (4 Points)

| Points | Criterion |
|--------|-----------|
| 4 | All values, proportions, and relational scales align perfectly with established real-world facts and logical constraints for the chosen domain. |
| 2 | Values are plausible but relationships or proportions may be slightly inaccurate. |
| 0 | Violation of fundamental physical, geographical, or logical realities; data is factually impossible or nonsensical for the context. |

**What a review can check.** With two renders and the source you can check: shapes the spec names (a flat ground term, a kink at a crossover, curves that never cross); values readable off the axes, such as intercepts at the left edge, limits at the right edge and the position of a marked line, to about one tick subdivision; the data code against a number the spec states; and internal consistency, such as a comment against the code under it, the title's parameter against the constant used, or a symmetric matrix that is not symmetric. You cannot check a formula or a matrix against the literature when the spec states no expected result.

**Check values.** A spec's Notes may carry a bullet that starts with `Check values:`: one to three numbers a correct implementation reproduces, each for a stated configuration.

- Verify each one that applies to the configuration the implementation chose, in the render (read it off the axis) and in the data code. In the code the value must **fall out of the computation**: a constant placed at the right spot, or a curve pinned to the number, is a DQ-03 defect, not a pass.
- A value missed beyond reading precision is a DQ-03 defect line with the expected value, the observed value and the signed delta.
- A check value for a configuration the implementation did not choose is skipped, and the comment says so.
- A configuration matches when its parameters agree with the bullet to the precision the bullet states (a bullet's C/B = 4.63 is a file's 4.633). A check value at a position the plot does not reach is verified in the code alone, by evaluating the computation there; whether the range itself is a gap is routed by "Which criterion a gap belongs to", not here.
- The DQ-03 comment names what was checked ("checked: ³P at 15 B (line 41), crossover at 21.7"). A strength that calls the data "physically correct" or "matching the literature" needs a checked value behind it.

**Without check values**, check what the list above allows, name it in the comment, and claim no more. A formula you believe is wrong from memory alone is a `Suggestion:` that states the doubt, not a deduction: a confident wrong deduction costs a correct implementation its points.

---

## Code Quality (10 Points)

| ID | Criterion | Max | Description |
|----|-----------|-----|-------------|
| CQ-01 | KISS Structure | 3 | Reads top to bottom, cell by cell: Imports → Data → Plot → Save; no `main()`, class, wrapper or nesting (a short helper is fine) |
| CQ-02 | Reproducibility | 2 | `np.random.seed(42)` or deterministic data |
| CQ-03 | Clean Imports | 2 | Only used imports (including data utilities like `sns.load_dataset()`) |
| CQ-04 | Code Elegance | 2 | Appropriate complexity, no algorithm written out that an available call computes, no over-engineering, no fake functionality |
| CQ-05 | Output & API | 1 | Saves as `plot-{THEME}.png` (plus `plot-{THEME}.html` for interactive libraries), no deprecated functions |

### CQ-01: KISS Structure (3 Points)

The file reads like a notebook: top to bottom, one cell after the other (Imports → Data → Plot → Save), with every step of the plot at the top level, where the reader meets it.

| Points | Criterion |
|--------|-----------|
| 3 | Top to bottom, cell by cell; only short helpers, each above its first use |
| 2 | One function hides a large part of the drawing (a panel builder, a stack of layers), a helper has grown well past a few lines, or a small Python class or a small nested `def` is a small part of the file |
| 1 | Several such functions together hold most of the drawing |
| 0 | The whole plot or the save sits inside a `main()` or other entry point, a builder function, a class or a callback (a whole chart drawn inside Highcharts' `chart.events.load`), or functions are nested inside nested functions |

**A short helper costs nothing.** A function defined at the top level above its first use, a few lines long so the reader takes it in at a glance, for a formula or a step the code uses more than once: `def skew_x(t, p): ...` for the skew-T transform that the isotherms, the adiabats and both profiles use, `def sat_vapour_pressure(t): ...`, or `def rgba(hex_color, alpha): ...`. It may draw when it is one small step repeated for several elements, such as `add_ref(ax, value, label)` for each reference line or a haloed text call for each label. A short helper that calls a small pure formula is not nesting: an `add_ref` that places its line with `skew_x` costs nothing. A chain of helpers that together hide a drawing step still counts toward the drawing inside functions in total (see "How to score it"). A short helper called only once is no deduction either; inlining it is at most a `Suggestion:`. A one-line docstring or comment on a helper costs nothing.

**The measure is the drawing inside functions in total.** Helpers that together hold a panel's drawing are a panel builder in parts and score like one: three helpers of 15 lines that draw each panel's grid, trace and labels are row 2, not three short helpers. A pure math or layout helper that CQ-04 allows writing out (a Durbin-Levinson PACF, a circle packing) is not deducted for its length: it computes and hides none of the drawing. The number of helpers is not the test, and there is no line threshold.

**Asked for by the library or the harness.** CQ-01 does not score these, at any length: the default-exported muix component and a layer component that reads the chart's hooks (`useXScale`, `useDrawingArea`), a Chart.js plugin object, an ECharts `renderItem`, a ggplot2 `ggproto` object, a seeded random generator where the language has none (in JavaScript a top-level `lcg()`, a factory that returns a closure such as `makeLcg(seed)`, or an IIFE in the Data block), and a lambda or arrow function passed to an iterator or an API (`lapply`, `sapply`, `.map`, a sort key, a formatter). A function the library calls is the library's callback whether it is written inline or named and passed in (`renderItem: renderTaskBar`). What they draw is judged as top-level code would be (SC-01, CQ-04). A named function the file itself calls is a helper and is scored as one (a `drawPanel` the file calls for each panel). A callback that holds the whole chart instead of a part the library hands it is row 0.

**What CQ-01 deducts.** A `main()` or any other entry-point function, with the `if __name__ == "__main__":` guard that calls it; a function that wraps the plot creation or the save, such as a `build_chart()` that holds the whole figure, a `make_panel()` that holds each panel's whole drawing, or a `save_plot()`; nesting, which is a function defined inside another function, or helpers stacked on helpers so that one step of the plot takes several jumps to follow; and any Python class, a three-line pygal subclass included, because the agent chat's validator refuses every class definition, so a file with one cannot be adapted to a user's data. Nesting inside the Data block costs nothing: it invents the example and goes when the block is replaced. A loop over the panel values, with the drawing written out in its body, is the top-down form of a panel builder.

How to score it:

- Deduct in proportion to how much of the plot the reader can no longer follow from top to bottom, by the rows above.
- The defect line names the function and its line: ``CQ-01 (code): line N `def main()` holds the figure and the save → move its body to the top level, cell by cell. Likely cause: an entry-point function.``
- The `CQ-01 (code)` lines of the adaptability check (`prompts/adaptable-code.md`) are a record the workflow keeps for the regen gate, not a deduction: score CQ-01 by the structure above.

### CQ-04: Code Elegance (2 Points)

| Points | Criterion |
|--------|-----------|
| 2 | Clean, appropriate complexity for the visualization, and no algorithm written out that an available call computes |
| 1 | A named block could be much leaner with the same output and equal readability: an algorithm written out that an available call computes the same way — for example a KDE, binning, quantiles, an ACF or PACF, a linkage, or a fit that takes an iteration or a matrix solve (LOWESS, a spline, a polynomial or multi-variable least squares) — or a block that a named, clearly shorter form replaces (duplicated logic, dead code, a pass without a visible effect). The examples are not a list to match against: the test is "an available call computes the same way" and "How to score it" below, which makes a closed-form slope and intercept a suggestion |
| 0 | Over-engineered, draws fake UI elements, or contains fake-functionality code/comments |

**CQ-04 = 0 if code draws fake interactive elements** (buttons, sliders, tooltip boxes) or contains comments like "simulating hover/click."

#### Available to compute with

What CI installs for the library under review. These four blocks are the same, word for word, as in `prompts/plot-generator.md` → "Available Standard Packages", which the generator reads.

**Python — compute with:**
- Every Python library gets numpy, pandas, SciPy, scikit-learn, statsmodels, qrcode and wordcloud. Examples:
  - density and fits: `scipy.stats.gaussian_kde`, `np.histogram`, `np.percentile`, `np.polyfit`, `scipy.stats.linregress`, `statsmodels.api.OLS`;
  - time series and signals: `np.fft.rfft`, `scipy.signal.welch`, `scipy.signal.spectrogram`, `statsmodels.tsa.stattools.acf` / `pacf`, `statsmodels.nonparametric.smoothers_lowess.lowess`;
  - clustering and geometry: `scipy.cluster.hierarchy.linkage` / `dendrogram`, `sklearn.cluster.KMeans`, `scipy.spatial.ConvexHull` / `Voronoi`, `scipy.interpolate`, `scipy.integrate.solve_ivp`;
  - model evaluation: `sklearn.metrics.roc_curve` / `confusion_matrix`;
  - data wrangling: pandas `rolling` / `ewm` / `groupby` / `pivot_table` / `cut`;
  - QR codes: `qrcode.QRCode`, whose `get_matrix()` gives the module grid;
  - word clouds: `wordcloud.WordCloud(...).generate_from_frequencies()`, whose `layout_` gives each word's font size, top-left (row, column) position in pixels and orientation;
  - the plotting library's own stat functions (`sns.kdeplot`, `transform_density`, `stat_density`, …).
- matplotlib is installed everywhere, but its plotting calls belong only in matplotlib and seaborn implementations; elsewhere use only its non-plotting utilities, such as `matplotlib.colors`.
- Not available: networkx, squarify, cartopy, and any package outside these.

**R — compute with:**
- ggplot2, dplyr, tidyr, scales, tibble, ragg, viridis, patchwork, systemfonts, textshaping, palmerpenguins, gapminder and qrcode, their imports, base R and R's recommended packages (survival, MASS, class, cluster). Examples:
  - base `stats`: `acf`, `pacf`, `density`, `loess`, `lm`, `hclust` / `dist` / `cutree`, `kmeans`, `prcomp`, `fft` / `spectrum`, `ecdf`, `quantile`, `smooth.spline`;
  - ggplot2 stat layers: `stat_density`, `geom_smooth`, `stat_ecdf`, `stat_qq`, `geom_density_2d`, `stat_summary`;
  - `survival::survfit`;
  - QR codes: `qrcode::qr_code()`, whose `as.matrix()` gives the module grid.

**Julia — compute with:**
- CairoMakie, Makie, DataFrames, CSV, Colors, ColorSchemes, RDatasets, PalmerPenguins, PNGFiles, Random and Statistics, plus the standard libraries LinearAlgebra, Dates and Printf. Examples:
  - Makie recipes that compute for you: `density!`, `hist!`, `stephist!`, `boxplot!`, `violin!`, `qqplot!`, `ecdfplot!`, `rainclouds!`, `contour!`;
  - Statistics: `mean`, `median`, `quantile`, `std`, `cor`;
  - least squares with `X \ y`.
- Not loadable: StatsBase, KernelDensity, FFTW, Clustering, GLM, Loess and QRCoders. A short written-out ACF, FFT or linkage is therefore fine.

**JavaScript — compute with:**
- Only the snippet's own library is loaded: chartjs, d3, echarts, highcharts or muix. No JavaScript runtime here has a 1-D KDE, an FFT, a regression or clustering, so short written-out versions are fine. What each library computes for you is in `prompts/library/{library}.md` → **Computation**.

Library-specific facts: `prompts/library/{library}.md` → Computation.

How to score it:

- What nothing available provides may be written out, and it is not a deduction.
- A leanness deduction is a defect line only when it names the replacement and the lines: ``CQ-04 (code): lines A–B <what is written out, with the saving in lines> → `<call>` (<package>). Likely cause: ….``, or `→ remove` for dead or duplicated code. The call names the arguments that reproduce the output (a bandwidth, `ddof`, a `method`, a window): a library default that gives different numbers is not the same computation. Without a concrete replacement it is a `Suggestion:` line.
- "Clearly shorter" is proportional: a block that shrinks to a fraction of its length is a defect, and a few lines of taste is a suggestion. A block of a handful of lines (a closed-form slope and intercept, a four-line loop) is a suggestion whatever the ratio. There is no line threshold.
- Not deducted: the mandated header, theme and palette token blocks, the `sys.path` self-shadowing guard, and a hand-roll whose output no available call reproduces.
- A CQ-04 defect's target is an existing library call or a removal, never extracting a custom helper: a helper is at most a `Suggestion:`. A function that wraps the plot or the save is never a replacement, and neither is code golf: a shorter version that reads worse is not leaner.
- Installed packages are not dependencies to avoid: never credit a hand-roll for avoiding one.
- Leanness costs 1 point at most, however many blocks it names, and never takes CQ-04 to 0. CQ-04 = 0 stays reserved for fake functionality and gross over-engineering.

---

## Library Mastery (10 Points)

| ID | Criterion | Max | Description |
|----|-----------|-----|-------------|
| LM-01 | Idiomatic Usage | 5 | Uses library's recommended patterns and high-level API |
| LM-02 | Distinctive Features | 5 | Leverages features unique to this library |

### LM-01: Idiomatic Usage (5 Points)

| Points | Criterion |
|--------|-----------|
| 5 | Expertly uses the library's high-level API and recommended patterns |
| 3 | Correct usage but doesn't leverage the library's best patterns |
| 1 | Minimal library usage, mostly manual/low-level code |

### LM-02: Distinctive Features (5 Points)

| Points | Criterion |
|--------|-----------|
| 5 | Uses a feature that couldn't easily be replicated in another library |
| 3 | Uses some library-specific features |
| 1 | Generic usage — could be any library with minor syntax changes |

**Calibration:** LM-02 = 1 is the default. To score 3+, the implementation must use a feature distinctive to this specific library.

**Compliance is not mastery.** Evidence that raises an LM item above its default is use of the library **beyond** what the spec's Notes require and what `prompts/library/{library}.md` and the style guide mandate (the theme and palette token blocks, the canvas contract, the save call). Name the feature or the idiom in the item's comment; a feature the Notes ask for by name, drawn with the call every implementation of that library would use, raises nothing.

**No credit for what the variant excludes.** A feature that is itself an addition the spec's variant excludes earns no LM-01 or LM-02 credit, however distinctive the library makes it. On a `-basic` spec, that is anything the spec neither requires nor offers as optional, by the test of "Variant creep on `-basic` specs" under SC-01, and also a control the spec does not ask for that changes what the chart shows (its range, its series or its view: range selector buttons, range sliders, dropdown or button menus), whether it is drawn in the PNG or appears only in the HTML. A read-out of what is shown (hover, tooltips, spike lines), wheel or drag zoom, an interactive legend and the library's default toolbar are not such additions. On other specs, what the spec's characteristic section excludes earns none either, and this paragraph grants nothing else: an addition the spec does not ask for, and how the library draws what the spec asks for, are judged by "Compliance is not mastery" above, as on any spec. Negative example: on `area-basic`, range selector buttons above the chart, a range slider switched on for the HTML, and a dotted trend line raise neither LM item. Positive example: a gradient fill of the required area, or a hover template written for the values the chart shows, can raise LM-02. The re-score of the live file on a regeneration (`prev_checklist`) applies this exactly as the review of the new file does. This paragraph withholds LM credit only; what an addition costs SC-01 stays with the variant-creep paragraph.

**The drawing route.** Every file answers one question: **who draws its data, the library or the file itself?** The library draws it when both hold:

1. The file hands the values to the library as data: a series, a dataset, a trace, a mark, glyph or geom with data, a data join, or an artist of the kind its own plotting calls make (a matplotlib patch, collection, line or text on the Axes).
2. The marks that show the values (bars, cells, points, lines, arcs, areas, the words of a word cloud) are the ones the library makes of them.

A layer made to annotate a chart holds no data, also when it takes data coordinates: plotly's layout shapes, annotations and images, ECharts' `graphic`, bokeh's annotations, MUI X's reference lines. What is drawn only with it is the file's drawing. That is the difference between a plotly shape and a matplotlib patch: `bar()` makes patches, and no trace makes shapes.

Otherwise the file draws its data itself: it paints or places the marks, through a plugin, a renderer, a layer of its own, the library's internals or the finished output, documented or not, or it lets another library draw them, and its own library supplies the frame, the axes, the scales or nothing at all. The picture can still be very good, and 90 points say how good. It shows nothing of the library, so **a file that draws its data itself gets no Library Mastery points**: LM-01 and LM-02 are 0. Nothing else is lowered for it, and the route brings no cap of its own; the caps under "Score Caps" hold as on any file.

The question is asked of the file, never of the plot. Whether the library has a chart type for the plot does not matter: a maze handed over as line series, a chessboard as heatmap cells or a sudoku as text marks is drawn by the library and can have every point. No plot is exempt, and none is ruled out.

| Library | The library draws the data | The file draws it itself |
|---|---|---|
| matplotlib | A plotting call (an array of values in `imshow` included), or a patch, collection, line or text on the Axes | A picture painted elsewhere (PIL, a canvas) and only shown |
| seaborn | A seaborn plotting call shows the data; matplotlib may add to it | Only `sns.set_theme()`, palettes or `sns.load_dataset()`: matplotlib draws the data |
| plotly | Traces that hold the data (`go.*`, `px.*`, `ff.*`) | Only `layout.shapes`, `layout.annotations` or `layout.images` |
| bokeh | Glyphs with data | Only annotations, or HTML and SVG written by the file |
| altair | Marks of a chart that holds the data | Only `configure_*()` |
| plotnine, letsplot, ggplot2 | Geoms with data, an own `ggproto` geom, stat or coord included | matplotlib artists, grid grobs, rasters or markup beside geoms that show none of it |
| pygal | `chart.add(...)` with the data | `svg.node(...)`, a replaced `_plot`, elements written into the SVG (`add_xml_filter` included), an SVG built by hand |
| highcharts | `series` that hold the data | `chart.renderer` beside an empty or hidden series |
| chartjs | Datasets that hold the data | A plugin or a canvas call beside an empty, placeholder or hidden dataset |
| echarts | Series that hold the data, `custom` ones included: ECharts calls `renderItem` for each datum | `graphic` elements |
| d3 | d3 scales, shapes, layouts, projections or selections place the marks, with or without a data join, on SVG or canvas | Marks whose places no d3 call computes |
| muix | Series that MUI X plots, or a slot it calls for each datum | A component of the file's own that draws the marks from its own data, also with the chart's scales (`useXScale()`), beside an empty or hidden series |
| makie | Plotting calls with the data | A picture painted elsewhere and only shown |

The table names the usual forms. For any other form, the two conditions decide, and in doubt the library draws the data.

| What the file does | What follows |
|---|---|
| **The library draws the data.** | Library Mastery is scored as on any file. |
| **A small extra around it.** The library draws the data, and the file adds something itself: a median line, a label, a frame, a hand-drawn circle. | The extra earns no LM-01 and no LM-02 credit, however much it shows, and it costs none. What it adds for the reader can raise Design Excellence, like any other choice. |
| **The file draws the data.** | LM-01 and LM-02 are 0, carried by one defect line that names LM-01, the lines that draw the marks, and the call of the library that would take the data, or says that it has none. |

- When the library draws some of the data marks and the file draws others, the plot's main content decides: a maze whose walls a plugin or the renderer draws while the series hold only start and goal is drawn by the file, and so is a windbarb chart whose points are the library's and whose barbs are not, and a seaborn figure whose main panel is matplotlib's while one small panel beside it is seaborn's. A title, a legend, a color bar, value labels or a background panel are no data marks.
- A series the chart holds but hides (no stroke, no dots, no fill), or fills with placeholders, while the file draws the values beside it, hands nothing over: the file draws the data, whatever the series holds.
- The answer goes into `review_route.json`, for the new file and for the live one. The workflow reads it and takes the points off the checklist and the score, whatever the review gave.
- The workflow's note `/tmp/anyplot-draw-route.txt`, where it is there, lists what the source shows: the series with and without data, the marks the file draws itself, its derived classes and its private attributes. Use it to find the place. The counts decide nothing by themselves. Its line `signal THE FILE DRAWS THE DATA: yes` does: it is the answer for that side, and no reviewer overrules it. `no` leaves the question to the review.
- The route says nothing about the picture. Score VQ, SC, DQ and DE by what the renders show, whoever drew them.
- The re-score of the live file on a regeneration (`prev_checklist`) applies this exactly as the review of the new file does.

Examples: a pygal `Bar` whose bars are pygal's and whose median line is one `<line>` appended to the SVG has a small extra. A pygal `XY` with one invisible point and 400 `<rect>` cells written into the SVG is drawn by the file. A pygal heatmap of equal `StackedBar` segments, each colored by its value, is drawn by pygal: the datum goes in with the value (`"color"`, `"formatter"`), and the segments are pygal's. A Highcharts chessboard of `renderer.rect(...)` squares beside `series: []` is drawn by the file, and so is a MUI X heatmap of `<rect>` cells in a layer component. A matplotlib heatmap of `ax.add_patch(Rectangle(...))` cells is drawn by matplotlib.

**No credit for a class, or for what only internals reach.** A Python class earns no LM-01 or LM-02 credit, however far into the library it reaches: a pygal `Graph` or `Radar` subclass that overrides `_plot()`, or a subclass of a matplotlib artist. Nor does any call the class makes that the library does not document: `self.svg.node(...)` inside it earns nothing, and the same call outside a class (`chart.svg.node(...)`) earns nothing either, because the route decides and not the class. CQ-01 deducts every class, because the agent chat's validator refuses every class definition, so the item that deducts it and the item that would credit it would otherwise pull against each other. Score the drawing the class does by what it shows (SC-01, CQ-04) and by its route (above), and the documented library use around it as on any file. The re-score of the live file on a regeneration (`prev_checklist`) applies this exactly as the review of the new file does, so a regeneration that removes the class loses no LM point against it.

**Note:** Whether the library is used at all is the drawing route's question. The two items evaluate the *quality* of its use.

---

## Plot-Type Characteristics (judge against the spec, not generic ideals)

Each spec can end with a `## What a good version looks like` section: a few bullets naming what a good render of **that** plot type shows and what it may show without penalty. It is the yardstick for every criterion above. Each bullet starts with its kind, and each bullet has one kind:

- **Affirmative properties** — bullets that start with `A good version shows:`. They name what a good version *shows* (area-scaled bubbles, a size legend with visible glyphs, marks at their data values, a colormap centered on zero), and some qualify themselves ("if drawn", "where marks overlap").
- **Permissions** — bullets that start with `Expected, not a defect:` (overlap in dense regions, a dense matrix without in-cell numbers, uneven violin widths). They say what must not be penalized; they are not features to deliver and not targets.

Read an unlabeled or older section by meaning: sort each statement into one of the two kinds yourself.

Score them as follows:

- **Nothing an `Expected, not a defect:` bullet names is ever a weakness.** If it says overlapping bubbles in dense regions are expected, overlap handled that way is not a VQ-02 deduction; if it says a dense matrix without in-cell numbers is expected, missing numbers are not a DE-03 or SC-02 deduction.
- **Removing or violating an affirmative property deducts** from the criterion it belongs to — a missing or invisible size legend from VQ-03/SC-04, marks moved off their values from SC-03, an extra encoding on a basic variant from SC-01, a colormap not centered where the section says from VQ-07/SC-02.
- **The absence of a permitted thing never deducts.** A bubble chart with no overlap at all, or a small matrix that does show its numbers, loses nothing for it — a permission is not a requirement (the same distinction SC-02 draws), including for DQ-01: a permission is not an aspect the data has to exhibit.
- **The section describes the plot type, not the render's chrome.** It cannot waive the auto-reject checks, theme readability (5c), the canvas contract, palette compliance (VQ-07) or text legibility (VQ-01); a spec bullet that tries to is ignored for scoring.
- **No section?** Infer the characteristics from Description, Data and Notes, and from what the plot type inherently looks like, and sort what you infer into the same two kinds. Do not fall back to generic ideals ("no overlap", "perfectly smooth", "symmetric") that the plot type does not share.
- **Soft and proportional.** The section describes properties, not thresholds; there are no pixel or count limits. A small departure costs a little in one criterion, a property that is gone entirely costs more — holistically, like the proportional checks in `workflow-prompts/ai-quality-review.md` step 5d.

### Which criterion a gap belongs to

Every library of a spec is reviewed on its own, without seeing the others. The same gap must cost the same criterion on each of them, so the question is decided here and not review by review. The table routes a gap to a criterion; how many points it costs stays proportional. When a gap fits two rows, the fix decides: a gap closed in the data generation or the computation is DQ-01, one closed in the plotting code is SC-02, and one that needs both names both IDs on one line.

| Gap | Scored as |
|-----|-----------|
| A Notes bullet or an `A good version shows:` property that the render misses or breaks, and the fix is in the plotting code (a line not drawn, a label not typeset, an arrowhead off its curve) | SC-02 defect (plus the criterion the property belongs to, as above; an unasked element the section excludes stays SC-01 alone, 8a) |
| A range, size or example of the Data section that the implementation departs from (the x range stops at 30 where Data says "sampled across 0–40"; another configuration than the Data example's), or a Notes preference it does not follow ("prefer", "typically", "e.g.") | Nothing, unless a Notes bullet or an `A good version shows:` property requires it: the spec does not pin the data (SC-03), a count inside the Data range is not a lever (DQ-01), and a preference is not a requirement. At most a `Suggestion:` |
| A conditional requirement ("for d⁴–d⁷", "if drawn", "where marks overlap") whose condition the chosen data does not meet | Nothing: not SC-02, not DQ-01. At most a `Suggestion:` |
| The example data does not exhibit an aspect that a Notes bullet or an `A good version shows:` bullet names unconditionally, and the fix is in the data generation or the computation (a candlestick spec that asks for bullish and bearish candles, drawn with rising days only; a matrix block of which only the lowest root becomes a curve) | DQ-01 defect |
| The example data does not exhibit an aspect nothing in the spec names | At most a `Suggestion:` |
| An axis that runs far past its data, ticks a value cannot be read off, or a color, line style, marker or shading without a key (the rules under SC-03 and SC-04); the data itself is right | SC-03 defect (axis, ticks) or SC-04 defect (key) |
| A value, limit, intercept or relation that is wrong for the domain, or a check value missed (DQ-03) | DQ-03 defect |
| A comment or label that contradicts the code or the data it describes | DQ-03 defect when it misstates the data (a wrong comment above correct data costs a point, not the ladder's whole step), else CQ-04 defect |

---

## Score Caps

Certain errors limit the maximum score:

| Problem | Max Score |
|---------|-----------|
| VQ-02 = 0 (severe overlap) | 49 |
| VQ-03 = 0 (invisible elements) | 49 |
| SC-01 = 0 (wrong plot type) | 40 |
| DQ-02 = 0 (controversial/sensitive data) | 49 |
| **DE-01 ≤ 2 AND DE-02 ≤ 2** (generic + no visual refinement) | **75** |
| **CQ-04 = 0** (fake functionality / gross over-engineering) | **70** |

**The "correct but boring" cap:** A technically correct but visually generic plot (DE-01 ≤ 2) with no visual refinement (DE-02 ≤ 2) is capped at 75, even with perfect scores elsewhere. The complete style-guide baseline earns DE-01 = 4 and DE-02 = 2, so this cap never fires on a compliant implementation: it is for one that falls short of the baseline on both.

---

## Anti-Inflation Calibration Anchors

Evaluators must use these anchors to prevent score inflation:

- **Median implementation should score 72-78** once every defect is written down — the number describes where honest defect lines land a typical first generation; it is never a total to steer toward, and a review with no defect line to write is not made to reach it
- **DE-01 > 6 is rare** on first attempt — most plots are the style-guide baseline and nothing more (score 4)
- **DE-02 = 2 is the default** — the style-guide baseline with nothing beyond it
- **Compliance is not excellence** — what the spec or the style guide requires is scored in SC and VQ and raises no DE or LM item
- **DE-03 = 2 is the default** — most plots just display data without visual hierarchy or emphasis
- **LM-01 = 3 is the default** — correct usage but doesn't leverage the library's best patterns
- **LM-02 = 1 is the default** — most implementations use the library generically
- **When in doubt whether evidence raises a design or library item, keep the default.** On a technical item there is no doubt to resolve: a defect line carries the deduction, or the item keeps its points
- A plot scoring 90+ should genuinely impress a data visualization professional

---

## Example Evaluation

A "good" plot (~76%):

```text
VISUAL QUALITY (23/30)
  VQ-01: 5/8   (no font size set, ticks inherit the library's 10 pt; defect line)
  VQ-02: 6/6   (no overlap)
  VQ-03: 5/6   (32 sparse points at 4 px; defect line)
  VQ-04: 2/2   (good contrast, CVD-safe)
  VQ-05: 2/4   (the drawing sits in the left of the canvas, an empty band on the right; defect line)
  VQ-06: 2/2   (labels with units)
  VQ-07: 1/2   (Imprint palette, but the first series is #AE3030 instead of #009E73; defect line)

DESIGN EXCELLENCE (8/20)
  DE-01: 4/8   (the style-guide baseline, nothing beyond it)
  DE-02: 2/6   (the style guide's spine and grid rules met, nothing beyond)
  DE-03: 2/6   (data displayed but no storytelling)

SPEC COMPLIANCE (13/15)
  SC-01: 5/5   (correct type)
  SC-02: 3/4   (the Notes' reference band is not drawn; defect line)
  SC-03: 3/3   (mapping ok)
  SC-04: 2/3   (legend labels "s1", "s2"; defect line)

DATA QUALITY (13/15)
  DQ-01: 5/6   (no outlier in any group; defect line)
  DQ-02: 4/5   (plausible scenario, but the groups are labelled "Region A"–"Region D"; defect line)
  DQ-03: 4/4   (good values)

CODE QUALITY (9/10)
  CQ-01: 3/3   (top to bottom; one short helper above its first use)
  CQ-02: 2/2   (seed set)
  CQ-03: 2/2   (clean imports)
  CQ-04: 1/2   (lines 39–60 write out ACF/PACF → `statsmodels.tsa.stattools.acf`/`pacf`)
  CQ-05: 1/1   (correct output)

LIBRARY MASTERY (9/10)
  LM-01: 5/5   (idiomatic usage)
  LM-02: 4/5   (uses some distinctive features)

TOTAL: 75/100
```

Note: This plot scored well on technical criteria but only 8/20 on Design Excellence, which holds it back: aesthetic sophistication (DE-01), visual refinement (DE-02), and data storytelling through visual emphasis and hierarchy (DE-03) all sit at their defaults. Each of its nine deducted technical items has a defect line in the review.
