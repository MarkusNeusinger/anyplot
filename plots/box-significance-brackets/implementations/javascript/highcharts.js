// anyplot.ai
// box-significance-brackets: Box Plot with Significance Brackets for Pairwise Comparisons
// Library: Highcharts | Node
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-12-23
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Constants
const BOX_WIDTH = 0.5; // box width in category units, so the median line matches the box
const CAP_WIDTH = 0.24; // whisker cap width in category units

// Linear-interpolation quantile of an ascending array (the default of R and NumPy)
const quantile = (sorted, p) => {
  const pos = (sorted.length - 1) * p;
  const lo = Math.floor(pos);
  return sorted[lo] + (sorted[Math.min(lo + 1, sorted.length - 1)] - sorted[lo]) * (pos - lo);
};

// Two-sided p-value of Student's t: Simpson integration of the t density from 0 to |t|
const tPValue = (tStat, df) => {
  let ratio = df % 2 === 1 ? 1 / Math.sqrt(Math.PI) : Math.sqrt(Math.PI) / 2; // Γ((ν+1)/2) / Γ(ν/2)
  for (let nu = 2 - (df % 2); nu < df; nu += 2) ratio *= (nu + 1) / nu;
  const density = (x) => (ratio / Math.sqrt(df * Math.PI)) * (1 + (x * x) / df) ** (-(df + 1) / 2);
  const steps = 2000;
  const h = Math.abs(tStat) / steps;
  let area = density(0) + density(Math.abs(tStat));
  for (let k = 1; k < steps; k++) area += (k % 2 ? 4 : 2) * density(k * h);
  return Math.min(1, Math.max(0, 1 - (2 * area * h) / 3));
};

// Columns: set these to your data's column names
const HABITAT = "Habitat"; // role: group
const BODY_MASS = "Body mass (g)"; // role: value

// Data: replace this block with your own records, one object per row
const data = (() => {
  let seed = 20261223;
  const uniform = () => {
    seed = (seed * 1664525 + 1013904223) % 4294967296;
    return (seed + 0.5) / 4294967296;
  };
  const normal = () => Math.sqrt(-2 * Math.log(uniform())) * Math.cos(2 * Math.PI * uniform());
  const sites = [
    { name: "Oak woodland", mean: 24.6, sd: 2.3, n: 22 },
    { name: "Hedgerow", mean: 23.4, sd: 2.6, n: 20 },
    { name: "Conifer plantation", mean: 20.9, sd: 2.1, n: 18 },
    { name: "Arable field margin", mean: 21.8, sd: 2.8, n: 24 },
  ];
  return sites.flatMap((s) =>
    Array.from({ length: s.n }, () => ({
      [HABITAT]: s.name,
      [BODY_MASS]: Math.round((s.mean + s.sd * normal()) * 10) / 10,
    })),
  );
})();

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[HABITAT] != null && d[BODY_MASS] != null && Number.isFinite(d[BODY_MASS]));
const groups = [...new Set(rows.map((d) => d[HABITAT]))];
const stats = groups.map((g) => {
  const v = rows.filter((d) => d[HABITAT] === g).map((d) => d[BODY_MASS]).sort((a, b) => a - b);
  const q1 = quantile(v, 0.25);
  const q3 = quantile(v, 0.75);
  const fence = 1.5 * (q3 - q1);
  const inside = v.filter((x) => x >= q1 - fence && x <= q3 + fence);
  const mean = v.reduce((s, x) => s + x, 0) / v.length;
  return {
    n: v.length, mean, q1, q3, median: quantile(v, 0.5),
    low: inside[0], high: inside[inside.length - 1],
    outliers: v.filter((x) => x < q1 - fence || x > q3 + fence),
    ss: v.reduce((s, x) => s + (x - mean) ** 2, 0),
    max: v[v.length - 1], min: v[0],
  };
});

// Pairwise t tests with the SD pooled over all groups, Benjamini-Hochberg over all pairs
const dfPooled = rows.length - groups.length;
const sdPooled = Math.sqrt(stats.reduce((s, g) => s + g.ss, 0) / dfPooled);
const pairs = [];
groups.forEach((_, i) => groups.slice(i + 1).forEach((__, k) => {
  const j = i + 1 + k;
  const tStat = (stats[i].mean - stats[j].mean) / (sdPooled * Math.sqrt(1 / stats[i].n + 1 / stats[j].n));
  pairs.push({ i, j, p: dfPooled > 0 ? tPValue(tStat, dfPooled) : NaN });
}));
const byP = [...pairs].sort((a, b) => a.p - b.p);
let running = 1;
for (let r = byP.length - 1; r >= 0; r--) {
  running = Math.min(running, (byP[r].p * byP.length) / (r + 1));
  byP[r].padj = running;
}
const pLabel = (p) => (Number.isNaN(p) ? "P n/a" : p < 0.001 ? "P < 0.001" : `P = ${p.toFixed(3)}`);

// Bracket levels: shortest spans first, each above the marks it spans and above every bracket it overlaps
const dataMin = Math.min(...stats.map((g) => g.min));
const dataMax = Math.max(...stats.map((g) => g.max));
const span = Math.max(dataMax - dataMin, 1e-9);
const gap = span * 0.06;
const step = span * 0.085;
const tick = span * 0.025;
const placed = [];
[...pairs].sort((a, b) => a.j - a.i - (b.j - b.i) || a.i - b.i).forEach((pr) => {
  const localTop = Math.max(...stats.slice(pr.i, pr.j + 1).map((g) => g.max));
  const below = placed.filter((q) => q.i <= pr.j && q.j >= pr.i).map((q) => q.y + step);
  placed.push({ ...pr, y: Math.max(localTop + gap, ...below) });
});
const topBracket = placed.length ? Math.max(...placed.map((q) => q.y)) : dataMax;
const yMax = topBracket + (placed.length ? step * 0.9 : gap);
const yMin = dataMin - span * 0.06;

const axisStyle = { color: t.inkSoft, fontSize: "16px" };
const tickStyle = { color: t.inkSoft, fontSize: "14px" };
const withAlpha = (hex, a) => hex + Math.round(a * 255).toString(16).padStart(2, "0");

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: "transparent", animation: false, style: { fontFamily: "inherit" },
    spacing: [24, 40, 20, 24],
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "Wood Mouse Body Mass by Habitat · box-significance-brackets · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "20px", fontWeight: "600" },
  },
  caption: {
    text: `Brackets: two-sided t tests with the SD pooled over all ${groups.length} habitats (df = ${dfPooled}), `
      + `P adjusted by Benjamini–Hochberg over all ${pairs.length} pairs. `
      + "Boxes: quartiles and median; whiskers to 1.5 × IQR; points beyond are outliers.",
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  legend: { enabled: false },
  tooltip: { enabled: true },
  xAxis: {
    categories: groups,
    min: -0.5, max: groups.length - 0.5, startOnTick: false, endOnTick: false,
    lineColor: t.inkSoft, tickColor: t.inkSoft, tickLength: 0,
    title: { text: HABITAT, style: axisStyle },
    labels: {
      style: tickStyle,
      formatter() { return stats[this.pos] ? `${groups[this.pos]}<br>n = ${stats[this.pos].n}` : ""; },
    },
  },
  yAxis: {
    min: yMin, max: yMax, startOnTick: false, endOnTick: false,
    gridLineColor: t.grid, lineWidth: 0,
    title: { text: BODY_MASS, style: axisStyle },
    labels: { style: tickStyle },
  },
  plotOptions: {
    series: { animation: false, states: { inactive: { opacity: 1 } }, enableMouseTracking: true },
    column: { stacking: "normal", grouping: false, pointPadding: 0, groupPadding: (1 - BOX_WIDTH) / 2 },
    line: { marker: { enabled: false }, cropThreshold: Infinity },
  },
  series: [
    {
      type: "column", name: "Box", stack: "box", borderWidth: 2.5,
      data: stats.map((g, i) => ({ x: i, y: g.q3 - g.q1, color: withAlpha(t.palette[i % 8], 0.32), borderColor: t.palette[i % 8] })),
      tooltip: { pointFormatter() { const g = stats[this.x]; return `Q1 ${g.q1.toFixed(1)} · median ${g.median.toFixed(1)} · Q3 ${g.q3.toFixed(1)}`; } },
    },
    {
      type: "column", name: "Base", stack: "box", color: "transparent", borderWidth: 0, enableMouseTracking: false,
      data: stats.map((g, i) => ({ x: i, y: g.q1 })),
    },
    {
      type: "line", name: "Whiskers", lineWidth: 2.5, color: t.inkSoft, enableMouseTracking: false, zIndex: 1,
      data: stats.flatMap((g, i) => [
        [i, g.q1], [i, g.low], null, [i - CAP_WIDTH / 2, g.low], [i + CAP_WIDTH / 2, g.low], null,
        [i, g.q3], [i, g.high], null, [i - CAP_WIDTH / 2, g.high], [i + CAP_WIDTH / 2, g.high], null,
      ]),
    },
    {
      type: "line", name: "Median", lineWidth: 4, color: t.ink, enableMouseTracking: false, zIndex: 3,
      data: stats.flatMap((g, i) => [[i - BOX_WIDTH / 2, g.median], [i + BOX_WIDTH / 2, g.median], null]),
    },
    {
      type: "scatter", name: "Outliers", zIndex: 4,
      marker: { symbol: "circle", radius: 7, lineWidth: 1.5, lineColor: t.pageBg },
      data: stats.flatMap((g, i) => g.outliers.map((v) => ({ x: i, y: v, color: t.palette[i % 8] }))),
    },
    {
      type: "line", name: "Brackets", lineWidth: 2, color: t.ink, enableMouseTracking: false, zIndex: 5,
      data: placed.flatMap((q) => [[q.i, q.y - tick], [q.i, q.y], [q.j, q.y], [q.j, q.y - tick], null]),
    },
    {
      type: "scatter", name: "Adjusted P", zIndex: 6, marker: { enabled: false, states: { hover: { enabled: false } } },
      data: placed.map((q) => ({ x: (q.i + q.j) / 2, y: q.y, name: `${groups[q.i]} vs ${groups[q.j]}`, label: pLabel(q.padj) })),
      dataLabels: {
        enabled: true, format: "{point.label}", verticalAlign: "bottom", y: -2, crop: false, overflow: "allow",
        style: { color: t.ink, fontSize: "15px", fontWeight: "500", textOutline: "none" },
      },
      tooltip: { pointFormat: "{point.name}: {point.label}" },
    },
  ],
});
