// anyplot.ai
// violin-basic: Basic Violin Plot
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-08-26
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const AGE_GROUP = "Runner Age Group"; // role: category
const FINISH = "Marathon Finish Time (minutes)"; // role: value

// Data: replace this block with your own records, one object per row
// Marathon finish times by age group; the 40-49 bracket mixes a competitive
// masters cluster with a recreational one, giving it a bimodal shape.
const makeLcg = (seed) => () => {
  seed = (seed * 1103515245 + 12345) & 0x7fffffff;
  return seed / 0x7fffffff;
};
const rand = makeLcg(42);
const normal = (mean, std) =>
  mean + Math.sqrt(-2 * Math.log(Math.max(rand(), 1e-9))) * Math.cos(2 * Math.PI * rand()) * std;
const GROUPS = [
  { name: "20-29", n: 220, mixture: [{ mean: 245, std: 28, weight: 1 }] },
  { name: "30-39", n: 260, mixture: [{ mean: 235, std: 24, weight: 1 }] },
  { name: "40-49", n: 300, mixture: [{ mean: 224, std: 16, weight: 0.4 }, { mean: 278, std: 26, weight: 0.6 }] },
  { name: "50-59", n: 200, mixture: [{ mean: 262, std: 30, weight: 1 }] },
  { name: "60+", n: 140, mixture: [{ mean: 288, std: 34, weight: 1 }] },
];
const data = GROUPS.flatMap((g) =>
  Array.from({ length: g.n }, () => {
    let r = rand();
    const part = g.mixture.find((m) => (r -= m.weight) <= 0) || g.mixture[g.mixture.length - 1];
    return { [AGE_GROUP]: g.name, [FINISH]: Math.min(420, Math.max(140, normal(part.mean, part.std))) };
  }),
);

// Plot: reads only data and the constants above
const quantile = (sorted, q) => {
  const pos = (sorted.length - 1) * q;
  const base = Math.floor(pos);
  return sorted[base] + (pos - base) * ((sorted[base + 1] ?? sorted[base]) - sorted[base]);
};
// Gaussian kernel density with Silverman's rule-of-thumb bandwidth.
const kde = (values, bandwidth, y) =>
  values.reduce((s, v) => s + Math.exp(-0.5 * ((y - v) / bandwidth) ** 2), 0) /
  (values.length * bandwidth * Math.sqrt(2 * Math.PI));

const STEPS = 120;
const HALF_WIDTH = 0.4; // widest half of a violin, in category units
const categories = [...new Set(data.map((d) => d[AGE_GROUP]))];
const violins = categories.map((name, i) => {
  const values = data.filter((d) => d[AGE_GROUP] === name).map((d) => d[FINISH]);
  const sorted = [...values].sort((a, b) => a - b);
  const mean = values.reduce((a, b) => a + b, 0) / values.length;
  const sd = Math.sqrt(values.reduce((a, b) => a + (b - mean) ** 2, 0) / values.length);
  const iqr = quantile(sorted, 0.75) - quantile(sorted, 0.25);
  const bandwidth = 0.9 * Math.min(sd, iqr / 1.34) * values.length ** -0.2;
  // The silhouette spans each group's own data range, so tails end at the data.
  const lo = sorted[0];
  const hi = sorted[sorted.length - 1];
  const grid = Array.from({ length: STEPS }, (_, k) => lo + ((hi - lo) * k) / (STEPS - 1));
  const peak = Math.max(...grid.map((y) => kde(values, bandwidth, y)));
  const halfAt = (y) => (Math.min(kde(values, bandwidth, y), peak) / peak) * HALF_WIDTH;
  return { name, center: i, color: t.palette[i], grid, halfAt, q1: quantile(sorted, 0.25), median: quantile(sorted, 0.5), q3: quantile(sorted, 0.75) };
});
const allValues = data.map((d) => d[FINISH]);
const yMin = Math.floor(Math.min(...allValues) / 20) * 20;
const yMax = Math.ceil(Math.max(...allValues) / 20) * 20;

// Each violin is two stroked area series (right and left half) filled back to
// the category's center line; the chart is inverted so the value axis is vertical.
const halves = violins.flatMap((v) =>
  [1, -1].map((side) => ({
    type: "area",
    name: v.name,
    color: v.color,
    fillOpacity: 0.82,
    lineColor: t.inkSoft,
    lineWidth: 1.5,
    threshold: v.center,
    data: v.grid.map((y) => [y, v.center + side * v.halfAt(y)]),
  })),
);
// Quartiles (dashed) and median (solid page-colored cut) as short lines across the violin.
const markers = violins.flatMap((v) =>
  [
    { value: v.q1, scale: 0.55, color: t.inkSoft, width: 2, dash: "Dash" },
    { value: v.q3, scale: 0.55, color: t.inkSoft, width: 2, dash: "Dash" },
    { value: v.median, scale: 0.75, color: t.pageBg, width: 4, dash: "Solid" },
  ].map((m) => ({
    type: "line",
    color: m.color,
    lineWidth: m.width,
    dashStyle: m.dash,
    data: [[m.value, v.center - v.halfAt(m.value) * m.scale], [m.value, v.center + v.halfAt(m.value) * m.scale]],
  })),
);

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: { inverted: true, backgroundColor: "transparent", animation: false, style: { fontFamily: "inherit" } },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "violin-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  // Inverted: the x axis is the vertical value axis, the y axis the category axis.
  xAxis: {
    reversed: false,
    min: yMin,
    max: yMax,
    lineWidth: 1,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineWidth: 1,
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    title: { text: FINISH, style: { color: t.inkSoft, fontSize: "16px" } },
  },
  yAxis: {
    min: -0.5,
    max: categories.length - 0.5,
    tickPositions: categories.map((_, i) => i),
    startOnTick: false,
    endOnTick: false,
    lineWidth: 1,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineWidth: 0,
    labels: { formatter: function () { return categories[this.value]; }, style: { color: t.inkSoft, fontSize: "14px" } },
    title: { text: AGE_GROUP, style: { color: t.inkSoft, fontSize: "16px" } },
  },
  legend: { enabled: false },
  tooltip: { enabled: false },
  plotOptions: {
    series: { animation: false, enableMouseTracking: false, marker: { enabled: false }, states: { inactive: { enabled: false } } },
    area: { fillOpacity: 0.82 },
  },
  series: [...halves, ...markers],
});
