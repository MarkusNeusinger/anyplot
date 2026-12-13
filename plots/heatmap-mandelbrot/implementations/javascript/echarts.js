// anyplot.ai
// heatmap-mandelbrot: Mandelbrot Set Fractal Visualization
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;
const size = window.ANYPLOT_SIZE || { width: 1600, height: 900 };

// Data: the complex-plane window and escape limit; replace to explore another region
const data = {
  xMin: -2.5,
  xMax: 1.0,
  yMin: -1.25,
  yMax: 1.25,
  maxIter: 100,
  gridHeight: 600, // pixel rows of the grid (with the 1.4:1 window: 840x600, above the spec's 800x600 minimum)
};

// Plot: everything below derives from data
const { xMin: X_MIN, xMax: X_MAX, yMin: Y_MIN, yMax: Y_MAX, maxIter: MAX_ITER, gridHeight: GRID_H } = data;
const DATA_ASPECT = (X_MAX - X_MIN) / (Y_MAX - Y_MIN);
const GRID_W = Math.round(GRID_H * DATA_ASPECT);

// Imprint sequential field ramp (theme stops) sampled to 256 even steps for the visualMap
const rampAt = (stops, v) => {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};
const ramp = Array.from({ length: 256 }, (_, k) => rampAt(t.seqFields, k / 255));
// a fixed solid near-black for the bounded interior keeps that data color identical across themes
const INSIDE = "#0B0B0A";

// z(n+1) = z(n)^2 + c. A large bailout radius makes the normalized (fractional) escape
// count continuous, so no bands appear at integer iteration boundaries.
const BAILOUT2 = 65536;
function escapeValue(cx, cy) {
  let zx = 0;
  let zy = 0;
  let n = 0;
  while (zx * zx + zy * zy <= BAILOUT2 && n < MAX_ITER) {
    const zxNext = zx * zx - zy * zy + cx;
    zy = 2 * zx * zy + cy;
    zx = zxNext;
    n++;
  }
  if (n === MAX_ITER) return null; // never escapes: drawn in the solid interior color
  const logZn = Math.log(zx * zx + zy * zy) / 2;
  const smoothN = n + 1 - Math.log(logZn / Math.LN2) / Math.LN2;
  // Gentle gamma so mid-range iteration counts don't crowd the dark end.
  return Math.pow(Math.max(0, Math.min(1, smoothN / MAX_ITER)), 0.42);
}

// One heatmap cell per pixel: [column, row, value]; rows run bottom (Im min) to top
const cells = [];
for (let row = 0; row < GRID_H; row++) {
  const cy = Y_MIN + (row / (GRID_H - 1)) * (Y_MAX - Y_MIN);
  for (let col = 0; col < GRID_W; col++) {
    const cx = X_MIN + (col / (GRID_W - 1)) * (X_MAX - X_MIN);
    const v = escapeValue(cx, cy);
    cells.push(v === null ? { value: [col, row, 0], itemStyle: { color: INSIDE } } : [col, row, v]);
  }
}
const clean = (v) => (Math.round(v * 100) / 100 || 0).toFixed(2);
const reAt = (col) => X_MIN + (col / (GRID_W - 1)) * (X_MAX - X_MIN);
const imAt = (row) => Y_MIN + (row / (GRID_H - 1)) * (Y_MAX - Y_MIN);
// tick on the category nearest each multiple of 0.5 in plane coordinates
const tickCols = new Set();
for (let v = Math.ceil(X_MIN * 2) / 2; v <= X_MAX + 1e-9; v += 0.5) tickCols.add(Math.round(((v - X_MIN) / (X_MAX - X_MIN)) * (GRID_W - 1)));
const tickRows = new Set();
for (let v = Math.ceil(Y_MIN * 4) / 4; v <= Y_MAX + 1e-9; v += 0.25) tickRows.add(Math.round(((v - Y_MIN) / (Y_MAX - Y_MIN)) * (GRID_H - 1)));

// --- Fit the plane's true aspect ratio inside the mount (letterboxed) --------
const MARGIN = { top: 130, bottom: 100, left: 120, right: 50 };
const availW = size.width - MARGIN.left - MARGIN.right;
const availH = size.height - MARGIN.top - MARGIN.bottom;
let plotW = availW;
let plotH = plotW / DATA_ASPECT;
if (plotH > availH) {
  plotH = availH;
  plotW = plotH * DATA_ASPECT;
}
const padW = (availW - plotW) / 2;
const padH = (availH - plotH) / 2;
const gridLeft = MARGIN.left + padW;
const gridRight = MARGIN.right + padW;
const gridTop = MARGIN.top + padH;
const gridBottom = MARGIN.bottom + padH;

// --- Init ---------------------------------------------------------------------
const chart = echarts.init(document.getElementById("container"));

// --- Option ---------------------------------------------------------------------
chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: "heatmap-mandelbrot · javascript · echarts · anyplot.ai",
    subtext: "Color: smooth escape-iteration count · Solid fill: bounded orbit (never escapes)",
    left: "center",
    top: 18,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: 500 },
    subtextStyle: { color: t.inkSoft, fontSize: 14 },
  },
  grid: { left: gridLeft, right: gridRight, top: gridTop, bottom: gridBottom },
  visualMap: {
    show: false,
    min: 0,
    max: 1,
    dimension: 2,
    inRange: { color: ramp },
  },
  xAxis: {
    type: "category",
    data: Array.from({ length: GRID_W }, (_, c) => c),
    name: "Real axis (Re)",
    nameLocation: "middle",
    nameGap: 36,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14, interval: (c) => tickCols.has(c), formatter: (c) => clean(reAt(Number(c))) },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { alignWithLabel: true, interval: (c) => tickCols.has(c), lineStyle: { color: t.inkSoft } },
    splitLine: { show: false },
  },
  yAxis: {
    type: "category",
    data: Array.from({ length: GRID_H }, (_, r) => r),
    name: "Imaginary axis (Im)",
    nameLocation: "middle",
    nameGap: 46,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14, interval: (r) => tickRows.has(r), formatter: (r) => clean(imAt(Number(r))) },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { alignWithLabel: true, interval: (r) => tickRows.has(r), lineStyle: { color: t.inkSoft } },
    splitLine: { show: false },
  },
  series: [
    {
      type: "heatmap",
      name: "Escape count",
      data: cells,
      progressive: 0,
      emphasis: { disabled: true },
    },
  ],
});
chart.on("finished", () => {
  window.__anyplotReady = true;
});
