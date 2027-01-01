# Chart.js

Chart.js is the most popular open-source JavaScript charting library — simple,
flexible, HTML5-canvas based. This is one of anyplot's first JavaScript-language
entries; the file extension is **`.js`** and the runtime is the **browser render
harness** (`node automation/js-render/render.mjs`), **not** Python, Rscript, or
julia.

**API level:** Chart.js 4. The root `package-lock.json` pins this major; write
against its API.

JavaScript charts render in a browser DOM — there is no headless CLI that writes
a PNG. You author an **idiomatic Chart.js snippet** that draws into the mount
node `#container`; the harness wraps it in an HTML page, loads the pinned
`chart.js` bundle, renders it under headless Chromium (Playwright), and
screenshots the mount node at the exact canvas size. It emits **both**
`plot-{theme}.png` (gallery + og:image) and `plot-{theme}.html` (interactive
detail view). You never call `savefig`/`save` — you never even touch the
filesystem.

## IMPORTANT: No Workarounds

**If Chart.js cannot implement a plot type natively, DO NOT shell out to D3,
ECharts, a plugin, or any other library.** Chart.js ships eight core chart
types (bar, line, scatter, bubble, pie, doughnut, radar, polarArea) plus mixed
charts. A plot outside them is still drawn (`plot-generator.md` → "A missing
chart type is no reason to stop"): compute its shapes in the snippet and look
for a form the datasets can carry first. A chart your own inline plugin paints
beside empty datasets is possible too, but gets no Library Mastery points
(`plot-generator.md` → "Let the library draw the data").

Out of scope for this entry:
- D3-style bespoke/low-level SVG layouts → that is the `d3` entry.
- Chart types that only exist in `chartjs-chart-*` community plugins (sankey,
  treemap, matrix, etc.) — those plugins are **not** installed in the runtime.
  Do not `import` them: compute the layout yourself and draw it as above.

**Computation:** Chart.js has no statistics helpers, so short written-out
binning, box statistics, densities or fits are fine.

## The mount-node contract (how your snippet connects to the harness)

The harness gives you a pre-sized `<div id="container">` and these globals (the
browser has no `process.env`, so this is the JS analogue of `ANYPLOT_THEME`):

```js
window.ANYPLOT_THEME      // "light" | "dark"
window.ANYPLOT_TOKENS     // { pageBg, elevatedBg, ink, inkSoft, grid, palette[8], amber, seqFields, seqMarks, divFields, divMarks }
window.ANYPLOT_SIZE       // { width, height } — the CSS mount size
window.Chart              // the Chart.js global (already loaded)
```

Your snippet must:
1. Create a `<canvas>` and append it to `#container`.
2. Build the chart with `new Chart(canvas, config)`.
3. Set `responsive: true`, `maintainAspectRatio: false`, **`animation: false`**.

Do **not** set the canvas `width`/`height` attributes and do **not** size the
container — the harness owns exact pixels. `animation: false` is mandatory: the
harness screenshots after a render-settle, and an animating chart screenshots
mid-tween.

## Canvas — hard rule, no deviation

The saved PNG must be **exactly** one of these two sizes (the `impl-review.yml`
gate rejects anything off by more than 16 px and re-triggers repair):

| Orientation | Pixels      | How                                        |
|-------------|-------------|--------------------------------------------|
| Landscape   | 3200 × 1800 | default                                    |
| Square      | 2400 × 2400 | add directive `//# anyplot-orientation: square` |

The harness produces these exactly via Playwright `deviceScaleFactor: 2` over a
fixed mount (1600×900 or 1200×1200 CSS). You do **not** compute pixels — you only
pick orientation. For a square spec (pie/doughnut/radar/polarArea), put this on
its own line directly below the header block (see "Header Style"):

```js
//# anyplot-orientation: square
```

## Reproducibility

Generate data in-memory and deterministically. There is no seeded RNG in the
browser; if you need pseudo-randomness, use a tiny fixed-seed LCG such as
`seed = (seed * 1664525 + 1013904223) >>> 0` (a product above 2^53 is rounded,
and the sequence then ends in a short loop) or hard-code the data array. **Never `fetch()` or
load from a CDN/network** — the runtime is offline and the HTML must be
self-contained.

## Data block

The file follows the six zones of `prompts/adaptable-code.md` in JavaScript
syntax: role constants above the block, one `// Data` block that ends in
`const data`, an array of records (one object per row, keyed by the
constants), and plot code below `// Plot` that reads fields with `d[QUARTER]`:

```js
// Columns: set these to your data's column names
const QUARTER = "Quarter";  // role: category
const PRODUCT_LINE = "Product line";  // role: group
const SALES = "Sales (thousand USD)";  // role: value

// Data: replace this block with your own records, one object per row
const data = [
  { [QUARTER]: "Q1", [PRODUCT_LINE]: "Electronics", [SALES]: 245 },
  { [QUARTER]: "Q2", [PRODUCT_LINE]: "Electronics", [SALES]: 312 },
  { [QUARTER]: "Q3", [PRODUCT_LINE]: "Electronics", [SALES]: 287 },
  { [QUARTER]: "Q4", [PRODUCT_LINE]: "Electronics", [SALES]: 425 },
  { [QUARTER]: "Q1", [PRODUCT_LINE]: "Clothing", [SALES]: 178 },
  { [QUARTER]: "Q2", [PRODUCT_LINE]: "Clothing", [SALES]: 195 },
  { [QUARTER]: "Q3", [PRODUCT_LINE]: "Clothing", [SALES]: 285 },
  { [QUARTER]: "Q4", [PRODUCT_LINE]: "Clothing", [SALES]: 310 },
];

// Plot: reads only data and the constants above
const quarters = [...new Set(data.map((d) => d[QUARTER]))];
const lines = [...new Set(data.map((d) => d[PRODUCT_LINE]))];
const datasets = lines.map((line, i) => ({
  label: line,
  data: quarters.map((q) => data.find((d) => d[QUARTER] === q && d[PRODUCT_LINE] === line)?.[SALES] ?? null),
  backgroundColor: t.palette[i],
}));
// … new Chart(canvas, { type: "bar", data: { labels: quarters, datasets }, options: { scales: {
//   x: { title: { display: true, text: QUARTER } }, y: { title: { display: true, text: SALES } } } } })
```

- Categories, groups and their order come from the records (`new Set` keeps the
  order of appearance), never from a typed list.
- Each group takes its palette position (`t.palette[i]`).
- Axis titles and series labels come from the constants.
- A missing value stays `null`, never `""`, which Chart.js draws as a gap.
- Limits come from the data or stay automatic, never typed numbers.
- A date in the block is an ISO string (`"2024-01-31"`, or a UTC timestamp
  ending in `Z`), never a `Date` object. The page has no date adapter, so a
  `type: "time"` axis fails: put dates on the category axis as text, cut from
  the string itself (`labels: data.map((d) => d[DAY].slice(0, 10))`, which
  keeps the date of a timestamp), or, for uneven spacing, on a linear axis as
  `new Date(d[DAY]).getTime()` with a tick callback that writes the date back
  in UTC (`callback: (v) => new Date(v).toISOString().slice(0, 10)`). Never
  format a date with `toLocaleDateString` or `getDate()`, which follow the
  browser's time zone. A row whose date is `null` has no place on the axis:
  drop it first (`const dated = data.filter((d) => d[DAY] != null)`) and build
  both the labels and every dataset from `dated`, so they stay aligned;
  `.slice()` on `null` throws, and `new Date(null)` is 1970.

The Step 3c smoke run and the "Use with my data" agent replace the block with
`const data = window.ANYPLOT_DATA;` and hand in other tables the same way:
dates as ISO strings, absent values as `null`. Do not read that global
yourself: a plain render does not set it.

## Colors — Imprint palette (from `window.ANYPLOT_TOKENS`)

The first categorical series is **always** `#009E73` (`tokens.palette[0]`).
Multi-series follows the palette order. Categorical colors are **identical** between
light and dark — only chrome (text, grid, background) flips, and the continuous
ramps, whose tokens hold the theme's stops.

```js
const t = window.ANYPLOT_TOKENS;
// single series
backgroundColor: t.palette[0]            // #009E73 brand green
// multi series: one palette position per series, never recycled (no `i % t.palette.length`)
const datasets = lines.map((line, i) => ({ label: line, backgroundColor: t.palette[i] /* , data: … */ }));
// one dataset colored per category (pie, doughnut): the same rule per label
backgroundColor: quarters.map((_, i) => t.palette[i])
```

Never use `viridis`/`rainbow`/`jet` or arbitrary hex. For continuous color use
the Imprint ramps, which the tokens hold as `[position, hex]` stops, low → high,
with the theme's stops already chosen (style guide, "Continuous Data"):
`t.seqFields` / `t.divFields` for colored cells that fill the plot (a matrix or
heatmap), `t.seqMarks` / `t.divMarks` for points, lines, outlines and bars on the
page — most Chart.js charts. The diverging midpoint is the page for fields and
a grey that keeps 3:1 for marks. `t.seq` (the first release's two-stop ramp) and
`t.div` (the diverging colors without positions) stay only so old files render
as before; never use them in new code.
Chart.js has no color scale, so color each element yourself:

```js
// the color at v (0..1) along [position, hex] stops, blended linearly in sRGB
const rampAt = (stops, v) => {
  // a missing value draws nothing, never the low end; "transparent", because a canvas ignores "none" and keeps the last fill
  if (!Number.isFinite(v)) return "transparent";
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};
const known = values.filter(Number.isFinite);
const [lo, hi] = [Math.min(...known), Math.max(...known)];
// null - lo is a number in JavaScript, so check the value itself before you scale it
const share = (v) => (Number.isFinite(v) ? (v - lo) / (hi - lo || 1) : NaN);
backgroundColor: values.map((v) => rampAt(t.seqMarks, share(v)))
```

## Theme-adaptive chrome (Chart.js mapping)

Read the tokens and map them onto Chart.js options. The page background is the
mount background (`t.pageBg`) — do not paint a white plot area.

```js
const t = window.ANYPLOT_TOKENS;
options: {
  responsive: true,
  maintainAspectRatio: false,
  animation: false,
  plugins: {
    title:  { display: true, text: "spec-id · javascript · chartjs · anyplot.ai", color: t.ink, font: { size: 22 } },
    legend: { labels: { color: t.ink, font: { size: 16 } } },
  },
  scales: {
    x: { ticks: { color: t.inkSoft, font: { size: 14 } }, grid: { color: t.grid }, title: { display: true, text: DAY, color: t.ink } },
    y: { ticks: { color: t.inkSoft, font: { size: 14 } }, grid: { color: t.grid }, title: { display: true, text: VISITS, color: t.ink } },
  },
}
```

Pie/doughnut/radar/polarArea have no cartesian scales — drop the `scales` block
and rely on `plugins` + per-arc `backgroundColor`.

## Script Skeleton

A complete Chart.js implementation reads the theme tokens, generates data,
appends a canvas to `#container`, and builds the chart. The same single `.js`
file handles both themes (the harness sets `window.ANYPLOT_THEME` per render).
It follows the zones of "Data block" above.

```js
// anyplot.ai
// bar-basic: Basic Bar Chart
// Library: chartjs | JavaScript
// Quality: pending | Created: 2026-06-02
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const DAY = "Day";  // role: category
const VISITS = "Visits";  // role: value

// Data: replace this block with your own records, one object per row
const data = [
  { [DAY]: "Mon", [VISITS]: 12 },
  { [DAY]: "Tue", [VISITS]: 19 },
  { [DAY]: "Wed", [VISITS]: 7 },
  { [DAY]: "Thu", [VISITS]: 15 },
  { [DAY]: "Fri", [VISITS]: 11 },
];

// Plot: reads only data and the constants above
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "bar",
  data: {
    labels: data.map((d) => d[DAY]),
    datasets: [{ label: VISITS, data: data.map((d) => d[VISITS]), backgroundColor: t.palette[0], borderWidth: 0 }],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    plugins: {
      title:  { display: true, text: "bar-basic · javascript · chartjs · anyplot.ai", color: t.ink, font: { size: 22 } },
      legend: { labels: { color: t.ink, font: { size: 16 } } },
    },
    scales: {
      x: { ticks: { color: t.inkSoft, font: { size: 14 } }, grid: { color: t.grid },
           title: { display: true, text: DAY, color: t.ink } },
      y: { ticks: { color: t.inkSoft, font: { size: 14 } }, grid: { color: t.grid }, beginAtZero: true,
           title: { display: true, text: VISITS, color: t.ink } },
    },
  },
});
```

## Output Files

- Implementation: `plots/{spec-id}/implementations/javascript/chartjs.js` —
  rendered twice by the harness with different `ANYPLOT_THEME`.
- Generated artifacts (written by the harness, not the snippet):
  `plot-light.png` + `plot-dark.png` and `plot-light.html` + `plot-dark.html`
  (Chart.js is in `INTERACTIVE_LIBRARIES`).

## Header Style

JavaScript has no docstring; anyplot uses a leading `//` comment block, mirroring
the Python/R/Julia conventions:

```js
// anyplot.ai
// bar-basic: Basic Bar Chart
// Library: chartjs | JavaScript
// Quality: pending | Created: 2026-06-02
```

After the review scores the plot, `impl-review.yml` replaces the header block,
from `// anyplot.ai` through the `// Quality:` line, with a four-line header that
carries the score. The rewrite keeps every `//#` directive line: the header stays
on line 1, and a directive written above it moves directly below it. Put the
`//# anyplot-orientation:` directive on its own line directly below the header
block, not merged into it, as the script skeleton shows.

## Chart.js-Specific Gotchas

- **`animation: false` is mandatory.** Without it the screenshot catches a
  half-grown bar / partially-swept arc.
- Do **not** set `canvas.width` / `canvas.height` or a fixed container size — the
  harness sizes the mount and owns the final pixels.
- Chart.js auto-handles `devicePixelRatio`; do not pass `devicePixelRatio` in the
  config (the page already runs at 2×).
- Append exactly one canvas to `#container`; do not leave stray DOM nodes.
- No `import`/`require` and no `<script src=…>` — `Chart` is already a global.
- Tooltips never appear in the static PNG; that is expected. Do not try to force
  a tooltip open for the screenshot, and **do not switch
  `plugins.tooltip` off either**: the HTML page needs it. Where the default text
  says too little (points of a scatter chart, stacked helpers), write
  `callbacks.label`, and `filter` out helper datasets. A callback runs for every
  dataset, so it must not read a field that only one of them has.
- Under the pointer a point takes `pointHoverRadius`, 4 by default, so a larger
  marker shrinks on the HTML page. Set it to at least `pointRadius`. A `bubble`
  chart adds the value to each `r` instead: leave it out there.
- **Never call `chart.update()` inside a plugin hook such as `afterLayout`.** The
  nested update moves the legend's click areas twice, away from the entries, so
  no click on the legend does anything. To correct the layout once (equal scales,
  for example), do it right after `const chart = new Chart(...)`: read
  `chart.chartArea`, change the options, and call `chart.update("none")`.
- Keep the legend clickable where its entries stand for datasets. Chart.js's own
  click handler reads `datasetIndex`, so an entry that `generateLabels` builds
  needs it, or a click throws an error. When several datasets stand behind one
  entry, write a `legend.onClick` that shows and hides all of them. Where the
  entries only explain a color or a shape, set `legend.onClick: null`, not an
  empty function: the page check then knows that the click is off on purpose.
