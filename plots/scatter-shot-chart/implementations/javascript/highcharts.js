// anyplot.ai
// scatter-shot-chart: Basketball Shot Chart
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Fixed-seed LCG for deterministic data generation (no Math.random())
let _s = 42;
function rnd() {
  _s = (Math.imul(1664525, _s) + 1013904223) >>> 0;
  return _s / 4294967296;
}
function rn() { // standard normal via Box-Muller
  const u = rnd() || 1e-10;
  return Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * rnd());
}

// --- Court geometry helper ---
function arc(cx, cy, r, a0, a1, steps) {
  const pts = [];
  for (let i = 0; i <= steps; i++) {
    const a = (a0 + (a1 - a0) * i / steps) * Math.PI / 180;
    pts.push([+(cx + r * Math.cos(a)).toFixed(3), +(cy + r * Math.sin(a)).toFixed(3)]);
  }
  return pts;
}

// --- NBA half-court dimensions (feet, basket at origin) ---
const BL = -4.75;                                    // baseline Y
const HC = 42.25;                                    // half-court line Y
const FT = BL + 19;                                  // free-throw line Y (19 ft from baseline)
const CY = Math.sqrt(23.75 * 23.75 - 22 * 22);      // three-point corner Y ≈ 8.95
const A0 = Math.atan2(CY,  22) * 180 / Math.PI;     // arc start angle ≈ 22.1°
const A1 = Math.atan2(CY, -22) * 180 / Math.PI;     // arc end angle  ≈ 157.9°

// Court line series template (neutral ink-soft colour so shots stand out)
const CL = {
  type: 'line',
  color: t.inkSoft,
  lineWidth: 2,
  marker: { enabled: false },
  enableMouseTracking: false,
  showInLegend: false,
  states: { hover: { enabled: false } },
};

const courtSeries = [
  // Outer half-court boundary
  { ...CL, data: [[-25, BL], [25, BL], [25, HC], [-25, HC], [-25, BL]] },
  // Three-point corners (straight segments)
  { ...CL, data: [[-22, BL], [-22, CY]] },
  { ...CL, data: [[22, BL],  [22, CY]] },
  // Three-point arc
  { ...CL, data: arc(0, 0, 23.75, A0, A1, 60) },
  // Paint / key rectangle (sides + free-throw end, 19 ft from the baseline)
  { ...CL, data: [[-8, BL], [-8, FT], [8, FT], [8, BL]] },
  // Free-throw circle — upper half (solid, away from basket)
  { ...CL, data: arc(0, FT, 6, 0, 180, 40) },
  // Free-throw circle — lower half (dashed, toward basket)
  { ...CL, dashStyle: 'Dash', data: arc(0, FT, 6, 180, 360, 40) },
  // Restricted area (4 ft arc from basket)
  { ...CL, data: arc(0, 0, 4, 0, 180, 30) },
  // Backboard (4 ft from the baseline)
  { ...CL, lineWidth: 3, data: [[-3, BL + 4], [3, BL + 4]] },
  // Basket rim (small circle)
  { ...CL, lineWidth: 2, data: arc(0, 0, 0.75, 0, 360, 36) },
];

// Columns: set these to your data's column names
const X = "Court x (ft)";  // role: x
const Y = "Court y (ft)";  // role: y
const MADE = "Made";  // role: made
const SHOT_TYPE = "Shot type";  // role: shot_type

// Data: replace this block with your own records, one object per row
// [attempts, center x, center y, sd x, sd y, make rate, shot type]
const zones = [
  [80,  0,    3,    2.5, 2,   0.65, "2-pointer"],   // under basket
  [45, -13,  12,   3,   3,   0.42, "2-pointer"],    // left mid-range
  [45,  13,  12,   3,   3,   0.42, "2-pointer"],    // right mid-range
  [30,  0,   17,   3.5, 2,   0.44, "2-pointer"],    // top of key
  [40, -22,   4,   1.5, 2.5, 0.38, "3-pointer"],    // left corner three
  [40,  22,   4,   1.5, 2.5, 0.38, "3-pointer"],    // right corner three
  [35, -18,  22,   2,   2,   0.36, "3-pointer"],    // left above-break three
  [35,  18,  22,   2,   2,   0.36, "3-pointer"],    // right above-break three
  [35,  0,   24,   4,   2,   0.35, "3-pointer"],    // top-of-arc three
  [22,  0,   FT,   0.4, 0.3, 0.78, "free-throw"],   // free throws (~78% NBA avg)
];
// A shot's type must match where it was taken relative to the three-point line
const typeFits = (type, x, y) =>
  type === "free-throw" ||
  (type === "3-pointer"
    ? Math.abs(x) >= 22.3 || Math.hypot(x, y) >= 24.05
    : Math.abs(x) <= 21.7 && Math.hypot(x, y) <= 23.45);
const data = zones.flatMap(([n, cx, cy, sx, sy, pct, type]) =>
  Array.from({ length: n }, () => {
    let x, y;
    do {
      x = cx + rn() * sx;
      y = cy + rn() * sy;
    } while (!typeFits(type, x, y) || Math.abs(x) > 24 || y < BL + 0.5 || y > 41);
    return { [X]: +x.toFixed(2), [Y]: +y.toFixed(2), [MADE]: rnd() < pct, [SHOT_TYPE]: type };
  })
);

// Plot: one scatter series per outcome and shot type; shape encodes the type
const types = [...new Set(data.map((d) => d[SHOT_TYPE]))];
const symbols = ["circle", "triangle", "square"];
const outcomes = [
  { made: true, name: MADE, color: t.palette[0], opacity: 0.8 },     // Imprint green
  { made: false, name: "Missed", color: t.palette[4], opacity: 0.7 },  // Imprint matte red
];
const shotSeries = outcomes.flatMap((o) =>
  types.map((type, k) => ({
    type: "scatter",
    name: o.name,
    linkedTo: k === 0 ? undefined : ":previous",
    data: data.filter((d) => d[MADE] === o.made && d[SHOT_TYPE] === type).map((d) => [d[X], d[Y]]),
    color: o.color,
    opacity: o.opacity,
    marker: { radius: 6, symbol: symbols[k % symbols.length], lineWidth: 1, lineColor: t.pageBg },
  }))
);

// Legend key for the shot-type shapes: empty series in the neutral ink colour
const typeKey = types.map((type, k) => ({
  type: "scatter",
  name: type,
  data: [],
  color: t.inkSoft,
  marker: { radius: 6, symbol: symbols[k % symbols.length], lineWidth: 1, lineColor: t.pageBg },
}));

// --- Chart ---
Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: 'scatter',
    backgroundColor: 'transparent',
    animation: false,
    style: { fontFamily: 'inherit' },
    margin: [75, 42, 75, 42],
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: 'scatter-shot-chart · javascript · highcharts · anyplot.ai',
    style: { color: t.ink, fontSize: '22px', fontWeight: '600' },
  },
  xAxis: {
    min: -25.5, max: 25.5,
    startOnTick: false, endOnTick: false,
    lineColor: 'transparent',
    tickColor: 'transparent',
    gridLineColor: 'transparent',
    labels: { enabled: false },
    title: { enabled: false },
  },
  yAxis: {
    min: BL - 0.5, max: HC + 0.5,
    startOnTick: false, endOnTick: false,
    lineColor: 'transparent',
    tickColor: 'transparent',
    gridLineColor: 'transparent',
    labels: { enabled: false },
    title: { text: null },
  },
  legend: {
    enabled: true,
    itemStyle: { color: t.inkSoft, fontSize: '14px', fontWeight: 'normal' },
    itemHoverStyle: { color: t.ink },
    symbolRadius: 4,
    verticalAlign: 'bottom',
    align: 'center',
  },
  tooltip: { enabled: false },
  plotOptions: {
    series: { animation: false },
    scatter: {
      marker: { radius: 6, lineWidth: 1, lineColor: t.pageBg },
    },
  },
  series: [...courtSeries, ...shotSeries, ...typeKey],
});
