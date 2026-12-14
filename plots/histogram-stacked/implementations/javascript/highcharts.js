// anyplot.ai
// histogram-stacked: Stacked Histogram
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-09-05

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const MINUTES = "Commute Time (minutes)"; // role: values
const MODE = "Mode"; // role: group

// Data: replace this block with your own records, one object per row
// Fixed-seed LCG — the browser has no seeded Math.random
let seed = 42;
function lcgRandom() {
  seed = (seed * 1664525 + 1013904223) % 4294967296;
  return seed / 4294967296;
}
function randNormal(mean, stdDev) {
  const u1 = lcgRandom() || 1e-9;
  const u2 = lcgRandom();
  const z = Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
  return mean + z * stdDev;
}
const modeParams = {
  Car: { mean: 22, stdDev: 6, count: 220 },
  Bus: { mean: 34, stdDev: 8, count: 180 },
  Train: { mean: 28, stdDev: 5, count: 150 },
};
const data = Object.entries(modeParams).flatMap(([mode, { mean, stdDev, count }]) =>
  Array.from({ length: count }, () => ({ [MODE]: mode, [MINUTES]: Math.max(2, randNormal(mean, stdDev)) })),
);

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[MINUTES] != null);
const modes = [...new Set(rows.map((d) => d[MODE]))];

// Shared bin boundaries applied to every group
const binWidth = 5;
const values = rows.map((d) => d[MINUTES]);
const minValue = Math.floor(Math.min(...values) / binWidth) * binWidth;
const maxValue = Math.ceil(Math.max(...values) / binWidth) * binWidth;
const binCount = Math.max(1, Math.round((maxValue - minValue) / binWidth));
const binLabels = Array.from(
  { length: binCount },
  (_, i) => `${minValue + i * binWidth}-${minValue + (i + 1) * binWidth}`,
);

const counts = {};
modes.forEach((mode) => {
  counts[mode] = new Array(binCount).fill(0);
});
rows.forEach((d) => {
  const binIndex = Math.min(Math.max(Math.floor((d[MINUTES] - minValue) / binWidth), 0), binCount - 1);
  counts[d[MODE]][binIndex] += 1;
});

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "column",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "histogram-stacked · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  xAxis: {
    categories: binLabels,
    title: { text: MINUTES, style: { color: t.inkSoft, fontSize: "16px" } },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  yAxis: {
    title: { text: "Number of Commuters", style: { color: t.inkSoft, fontSize: "16px" } },
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    stackLabels: {
      enabled: true,
      style: { color: t.inkSoft, fontSize: "14px", fontWeight: "600", textOutline: "none" },
    },
  },
  legend: {
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  plotOptions: {
    series: { animation: false, stacking: "normal" },
    column: {
      borderWidth: 0,
      pointPadding: 0.05,
      groupPadding: 0,
      borderRadius: { radius: 4, scope: "stack" },
    },
  },
  series: modes.map((mode) => ({ name: mode, data: counts[mode] })),
});
