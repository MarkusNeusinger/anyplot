# Apache ECharts

Apache ECharts is a powerful, feature-complete charting and data-visualization
library for the browser (Canvas/SVG, Apache-2.0). This is one of anyplot's first
JavaScript-language entries; the file extension is **`.js`** and the runtime is
the **browser render harness** (`node automation/js-render/render.mjs`), **not**
Python, Rscript, or julia.

**API level:** ECharts 6. The root `package-lock.json` pins this major; write
against its API.

ECharts charts render in a browser DOM — there is no headless CLI that writes a
PNG. You author an **idiomatic ECharts snippet** that initializes a chart on the
mount node `#container`; the harness wraps it in an HTML page, loads the pinned
`echarts` bundle, renders it under headless Chromium (Playwright), and
screenshots the mount node at the exact canvas size. It emits **both**
`plot-{theme}.png` and `plot-{theme}.html`. You never write to the filesystem.

## IMPORTANT: No Workarounds

**If ECharts cannot implement a plot type natively, DO NOT shell out to
Chart.js, D3, or any other library.** ECharts has an enormous built-in catalog
(line, bar, scatter, pie, radar, heatmap, boxplot, candlestick, sankey, graph,
treemap, sunburst, parallel, themeRiver, gauge, funnel, …). If the spec's core
value is genuine interactivity (hover/zoom/brush) with no static form, return
`NOT_FEASIBLE`. Do not simulate interaction.

Do **not** `import` extra ECharts extension packages or GL (`echarts-gl`) — only
the pinned `echarts` global is available, and `echarts-gl` is not installed.

**Computation:** ECharts computes box statistics for you with the built-in
dataset transform `{type: 'boxplot'}` (quartiles, whiskers and outliers from
raw values), and filters and sorts with the `filter` and `sort` transforms: for
a plain box series, use them rather than computing quartiles by hand. The
transform's whiskers end at the 1.5 × IQR fences clamped to the data range, not
at the last value inside them, and its output feeds a series, not JavaScript
variables, so a hand computation is fine when the chart needs other whiskers or
the numbers in code (a custom `renderItem`, a notch, a KDE bandwidth). ECharts
has no KDE, FFT, regression or clustering, so short written-out versions of
those are fine.

## The mount-node contract (how your snippet connects to the harness)

The harness gives you a pre-sized `<div id="container">` and these globals (the
browser has no `process.env`, so this is the JS analogue of `ANYPLOT_THEME`):

```js
window.ANYPLOT_THEME      // "light" | "dark"
window.ANYPLOT_TOKENS     // { pageBg, elevatedBg, ink, inkSoft, grid, palette[8], amber, seqFields, seqMarks, divFields, divMarks }
window.ANYPLOT_SIZE       // { width, height } — the CSS mount size
window.echarts            // the echarts global (already loaded)
```

Your snippet must:
1. `const chart = echarts.init(document.getElementById("container"))`.
2. `chart.setOption(option)` with `animation: false`.

Call `echarts.init` with **no explicit width/height** so it fills the mount, and
**do not pass `devicePixelRatio`** — the page already runs at 2× and ECharts
reads `window.devicePixelRatio` automatically. Passing it again double-scales and
fails the canvas gate.

## Canvas — hard rule, no deviation

The saved PNG must be **exactly** one of these two sizes (the `impl-review.yml`
gate rejects anything off by more than 16 px and re-triggers repair):

| Orientation | Pixels      | How                                        |
|-------------|-------------|--------------------------------------------|
| Landscape   | 3200 × 1800 | default                                    |
| Square      | 2400 × 2400 | add directive `//# anyplot-orientation: square` |

The harness produces these exactly via Playwright `deviceScaleFactor: 2` over a
fixed mount; ECharts auto-sizes to the mount. You only pick orientation. For a
square spec (pie/radar/heatmap/sunburst), put this on its own line directly
below the header block (see "Header Style"):

```js
//# anyplot-orientation: square
```

## Reproducibility

Generate data in-memory and deterministically. There is no seeded RNG in the
browser; use a tiny fixed-seed LCG such as
`seed = (seed * 1664525 + 1013904223) >>> 0` (a product above 2^53 is rounded,
and the sequence then ends in a short loop) or hard-code the data. **Never `fetch()` or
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
  { [QUARTER]: "Q1", [PRODUCT_LINE]: "Clothing", [SALES]: 178 },
  { [QUARTER]: "Q2", [PRODUCT_LINE]: "Clothing", [SALES]: 195 },
];

// Plot: reads only data and the constants above
const quarters = [...new Set(data.map((d) => d[QUARTER]))];
const lines = [...new Set(data.map((d) => d[PRODUCT_LINE]))];
const chart = echarts.init(document.getElementById("container"));
chart.setOption({
  color: t.palette,
  xAxis: { type: "category", data: quarters, name: QUARTER },
  yAxis: { type: "value", name: SALES },
  legend: { data: lines },
  series: lines.map((line) => ({
    type: "bar",
    name: line,
    data: quarters.map((q) => data.find((d) => d[QUARTER] === q && d[PRODUCT_LINE] === line)?.[SALES] ?? null),
  })),
  // … animation, chrome and grid as in "Theme-adaptive chrome"
});
```

- Categories, groups and their order come from the records (`new Set` keeps
  the order of appearance), never from a typed list.
- The palette goes in whole as `color: t.palette`; ECharts hands out the first
  n in order.
- Axis names and series names come from the constants.
- A missing value stays `null`, never `""`, which ECharts draws as a gap.
- A date in the block is an ISO string (`"2024-01-31"`, or a UTC timestamp
  ending in `Z`), never a `Date` object. A time axis is UTC: `useUTC: true` in
  the option, a `type: "time"` axis, and points of
  `[new Date(d[DAY]).getTime(), d[VISITS]]`, which reads a date as its UTC
  midnight. Without `useUTC`, ECharts places and labels the dates in the
  browser's time zone. Build the points from the rows with a date
  (`data.filter((d) => d[DAY] != null)`): `new Date(null)` is 1970, a false
  point, not a gap.
- Limits come from the data or stay automatic, never typed numbers. ECharts'
  default `scale: false` keeps zero on a value axis, which suits these bars,
  where the length of the mark is the value; a line or point value axis sets
  `scale: true` or takes its `min` and `max` from the data.

A single series can also read the records directly: `dataset: { source: data }`
with `encode: { x: DAY, y: VISITS }` on the series. The Step 3c smoke run and
the "Use with my data" agent replace the block with
`const data = window.ANYPLOT_DATA;` and hand in other tables the same way:
dates as ISO strings, absent values as `null`. Do not read that global
yourself: a plain render does not set it.

## Colors — Imprint palette (from `window.ANYPLOT_TOKENS`)

The first categorical series is **always** `#009E73` (`tokens.palette[0]`). Set
ECharts' top-level `color` array to the Imprint palette. Categorical colors are
**identical** between light and dark — only chrome flips, and the continuous
ramps, whose tokens hold the theme's stops.

```js
const t = window.ANYPLOT_TOKENS;
option.color = t.palette;                 // categorical cycle, first = brand green
// continuous — the Imprint ramps as [position, hex] stops, low → high, with the theme's
// stops already chosen: t.seqFields / t.divFields for colored cells that fill the plot
// (heatmap, map), t.seqMarks / t.divMarks for points, lines, outlines and bars on the page.
// visualMap takes evenly spaced colors only, so sample the stops at 256 even steps:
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
const even = (stops) => Array.from({ length: 256 }, (_, k) => rampAt(stops, k / 255));
option.visualMap = { min, max, inRange: { color: even(t.seqFields) } };  // sequential
// diverging: { min: -m, max: m, inRange: { color: even(t.divFields) } } — midpoint on 0
```

Never use ECharts' default palette or named gradients like `viridis`/`rainbow`.
`t.seq` (the first release's two-stop ramp) and `t.div` (the diverging colors
without positions) stay only so old files render as before; never use them in
new code.

## Theme-adaptive chrome (ECharts mapping)

Map tokens onto the chart chrome. The `#container` background is already
`t.pageBg` — leave `backgroundColor` transparent (the page shows through) or set
it to `t.pageBg`; never white.

```js
const t = window.ANYPLOT_TOKENS;
const option = {
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: { text: "spec-id · javascript · echarts · anyplot.ai", left: "center",
           textStyle: { color: t.ink, fontSize: 22 } },
  legend: { textStyle: { color: t.ink, fontSize: 16 } },
  textStyle: { color: t.inkSoft },
  xAxis: { axisLabel: { color: t.inkSoft, fontSize: 14 }, axisLine: { lineStyle: { color: t.inkSoft } },
           splitLine: { lineStyle: { color: t.grid } } },
  yAxis: { axisLabel: { color: t.inkSoft, fontSize: 14 }, axisLine: { lineStyle: { color: t.inkSoft } },
           splitLine: { lineStyle: { color: t.grid } } },
  series: [/* … */],
};
```

Pie/radar/sunburst have no `xAxis`/`yAxis` — drop those and style via `label` /
`itemStyle` instead.

## Script Skeleton

A complete ECharts implementation in the zones of "Data block" above:

```js
// anyplot.ai
// bar-basic: Basic Bar Chart
// Library: echarts | JavaScript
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
const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: { text: "bar-basic · javascript · echarts · anyplot.ai", left: "center",
           textStyle: { color: t.ink, fontSize: 22 } },
  grid: { left: 80, right: 60, top: 90, bottom: 70 },
  xAxis: { type: "category", data: data.map((d) => d[DAY]), name: DAY,
           nameLocation: "middle", nameGap: 36, nameTextStyle: { color: t.ink, fontSize: 16 },
           axisLabel: { color: t.inkSoft, fontSize: 14 },
           axisLine: { lineStyle: { color: t.inkSoft } },
           splitLine: { show: false } },
  yAxis: { type: "value", name: VISITS,
           nameTextStyle: { color: t.ink, fontSize: 16 },
           axisLabel: { color: t.inkSoft, fontSize: 14 },
           axisLine: { lineStyle: { color: t.inkSoft } },
           splitLine: { lineStyle: { color: t.grid } } },
  series: [{ type: "bar", name: VISITS, data: data.map((d) => d[VISITS]), itemStyle: { color: t.palette[0] } }],
});
```

## Output Files

- Implementation: `plots/{spec-id}/implementations/javascript/echarts.js` —
  rendered twice by the harness with different `ANYPLOT_THEME`.
- Generated artifacts (written by the harness, not the snippet):
  `plot-light.png` + `plot-dark.png` and `plot-light.html` + `plot-dark.html`
  (ECharts is in `INTERACTIVE_LIBRARIES`).

## Header Style

```js
// anyplot.ai
// bar-basic: Basic Bar Chart
// Library: echarts | JavaScript
// Quality: pending | Created: 2026-06-02
```

After the review scores the plot, `impl-review.yml` replaces the header block,
from `// anyplot.ai` through the `// Quality:` line, with a four-line header that
carries the score. The rewrite keeps every `//#` directive line: the header stays
on line 1, and a directive written above it moves directly below it. Put the
`//# anyplot-orientation:` directive on its own line directly below the header
block, as the script skeleton shows.

## ECharts-Specific Gotchas

- **`animation: false` is mandatory** — otherwise the screenshot catches a
  mid-animation frame.
- Call `echarts.init(el)` with **no** explicit size and **no** `devicePixelRatio`
  — the mount is pre-sized and the page already renders at 2×.
- No `import`/`require`, no `<script src=…>` — `echarts` is already a global.
- Initialize exactly one chart on `#container`.
- **A `scatter` series draws its symbols and their labels at 80 % opacity by
  default**, so on the light page `#009E73` shows as `#32B08C` and a line shines
  through the marker. Set `itemStyle: { opacity: 1 }` for points colored by a
  ramp (`visualMap` keeps the 80 %), for sparse markers and for a page-colored
  center. Dense points keep a lower value, as the style guide's density rules
  ask; add `label: { opacity: 1 }` so their labels don't fade too.
- **Without a `tooltip` option the page answers no hover.** Set
  `tooltip: { trigger: "item" }`, or `"axis"` for lines and grouped bars, with a
  `valueFormatter: (value) => value?.toFixed(1) ?? "–"` that rounds as the labels
  do; without the guard a gap in a line throws. A `custom` series and points
  given as arrays show bare numbers: write a `formatter` that names them. In
  `"item"` mode a line answers only on its symbols, so with `symbol: "none"` use
  `"axis"`.
- Toolbox/dataZoom/tooltip don't appear in the static PNG; that's expected —
  don't try to force them open for the screenshot.
