// anyplot.ai
// histogram-kde: Histogram with KDE Overlay
// Library: highcharts 12.6.0 | JavaScript 22.23.1
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-08-05

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const DURATION = "Session Duration (minutes)"; // role: values

// Data: replace this block with your own records, one object per row
// Marketing analytics scenario: right-skewed customer session durations.
// Tiny LCG PRNG + Box-Muller: the browser has no seeded RNG.
let state = 42;
const rand = () => {
  state = (1103515245 * state + 12345) >>> 0;
  return state / 4294967296;
};
const randNormal = () => {
  let u1 = 0;
  while (u1 === 0) u1 = rand();
  const u2 = rand();
  return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
};
const data = Array.from({ length: 600 }, () => ({
  [DURATION]: Math.exp(2.85 + 0.5 * randNormal()),
}));

// Plot
const values = data.map((d) => d[DURATION]).filter((v) => v != null);
const n = values.length;
const dataMin = Math.min(...values);
const dataMax = Math.max(...values);

// Histogram, density-scaled (not counts)
const binCount = 28;
const binWidth = (dataMax - dataMin) / binCount;
const counts = new Array(binCount).fill(0);
values.forEach((v) => {
  counts[Math.min(binCount - 1, Math.floor((v - dataMin) / binWidth))]++;
});
const histogramData = counts.map((count, i) => [
  dataMin + (i + 0.5) * binWidth,
  count / (n * binWidth),
]);

// Gaussian KDE with Silverman's rule bandwidth
const mean = values.reduce((a, b) => a + b, 0) / n;
const std = Math.sqrt(values.reduce((a, b) => a + (b - mean) ** 2, 0) / (n - 1));
const sorted = [...values].sort((a, b) => a - b);
function quantile(arr, q) {
  const pos = (arr.length - 1) * q;
  const base = Math.floor(pos);
  const next = arr[base + 1] !== undefined ? arr[base + 1] : arr[base];
  return arr[base] + (pos - base) * (next - arr[base]);
}
const iqr = quantile(sorted, 0.75) - quantile(sorted, 0.25);
const bandwidth = 0.9 * Math.min(std, iqr / 1.34) * Math.pow(n, -0.2);

const gridPoints = 200;
const kdeMin = Math.max(0, dataMin - 3 * bandwidth);
const kdeMax = dataMax + 3 * bandwidth;
const kdeData = [];
for (let i = 0; i < gridPoints; i++) {
  const x = kdeMin + ((kdeMax - kdeMin) * i) / (gridPoints - 1);
  let sum = 0;
  for (const v of values) {
    const u = (x - v) / bandwidth;
    sum += Math.exp(-0.5 * u * u);
  }
  kdeData.push([x, sum / (n * bandwidth * Math.sqrt(2 * Math.PI))]);
}
const peakX = kdeData.reduce((best, p) => (p[1] > best[1] ? p : best))[0];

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
    text: "histogram-kde · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "26px", fontWeight: "600" },
  },
  xAxis: {
    type: "linear",
    title: { text: DURATION, style: { color: t.inkSoft, fontSize: "16px" } },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineWidth: 0,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    plotLines: [
      {
        value: peakX,
        color: t.inkSoft,
        dashStyle: "Dash",
        width: 1,
        zIndex: 5,
        label: {
          text: `Peak: ${peakX.toFixed(1)} min`,
          style: { color: t.inkSoft, fontSize: "12px" },
          y: -8,
        },
      },
    ],
  },
  yAxis: {
    title: { text: "Density", style: { color: t.inkSoft, fontSize: "16px" } },
    gridLineColor: t.grid,
    lineColor: t.inkSoft,
    tickAmount: 6,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  legend: {
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  tooltip: {
    headerFormat: "",
    pointFormat: "{series.name}: <b>{point.y:.3f}</b>",
  },
  plotOptions: {
    series: { animation: false },
    column: { pointPadding: 0, groupPadding: 0, borderWidth: 0 },
  },
  series: [
    {
      name: "Histogram",
      type: "column",
      data: histogramData,
      pointRange: binWidth,
      color: Highcharts.color(t.palette[0]).setOpacity(0.5).get("rgba"),
    },
    {
      name: "KDE",
      type: "spline",
      data: kdeData,
      color: t.palette[1],
      lineWidth: 2.5,
      marker: { enabled: false },
    },
  ],
});
