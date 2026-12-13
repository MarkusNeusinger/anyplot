// anyplot.ai
// density-basic: Basic Density Plot
// Library: echarts 6.1.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-08-24

const t = window.ANYPLOT_TOKENS;

// Seeded generator: the browser has no seedable Math.random
function mulberry32(seed) {
  return function () {
    seed |= 0;
    seed = (seed + 0x6d2b79f5) | 0;
    let x = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    x = (x + Math.imul(x ^ (x >>> 7), 61 | x)) ^ x;
    return ((x ^ (x >>> 14)) >>> 0) / 4294967296;
  };
}

// Columns: set these to your data's column names
const LATENCY = "Response Latency (ms)"; // role: values

// Data: server response latency (ms), right-skewed; replace with your own records
const rand = mulberry32(42);
function randNormal() {
  let u = 0;
  let v = 0;
  while (u === 0) u = rand();
  while (v === 0) v = rand();
  return Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * v);
}
const data = Array.from({ length: 400 }, () => ({
  [LATENCY]: Math.exp(Math.log(120) + 0.35 * randNormal()),
}));

// Plot: reads only data and the constants above
const values = data.map((d) => d[LATENCY]).filter((v) => v != null);
const n = values.length;

// Gaussian KDE with Silverman's rule-of-thumb bandwidth
const mean = values.reduce((a, b) => a + b, 0) / n;
const std = Math.sqrt(values.reduce((a, b) => a + (b - mean) ** 2, 0) / (n - 1));
const bandwidth = 1.06 * std * Math.pow(n, -1 / 5);
const gridStart = Math.max(0, Math.min(...values) - 3 * bandwidth);
const gridEnd = Math.max(...values) + 3 * bandwidth;
const gridCount = 200;
const step = (gridEnd - gridStart) / (gridCount - 1);

const densityCurve = [];
let peakDensity = 0;
for (let i = 0; i < gridCount; i++) {
  const x = gridStart + i * step;
  let sum = 0;
  for (const v of values) {
    sum += Math.exp(-0.5 * ((x - v) / bandwidth) ** 2) / Math.sqrt(2 * Math.PI);
  }
  const density = sum / (n * bandwidth);
  peakDensity = Math.max(peakDensity, density);
  densityCurve.push([x, density]);
}

// Rug: individual observations as ticks just below the density baseline
const rugY = -peakDensity * 0.06;
const rugData = values.map((v) => [v, rugY]);
const xMax = Math.ceil(gridEnd / 50) * 50;

// Vertical gradient fill: fuller near the curve, fading toward the baseline
function hexToRgba(hex, alpha) {
  const c = parseInt(hex.slice(1), 16);
  return `rgba(${(c >> 16) & 255}, ${(c >> 8) & 255}, ${c & 255}, ${alpha})`;
}
const areaGradient = new echarts.graphic.LinearGradient(0, 0, 0, 1, [
  { offset: 0, color: hexToRgba(t.palette[0], 0.4) },
  { offset: 1, color: hexToRgba(t.palette[0], 0.06) },
]);

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "Server Response Latency · density-basic · javascript · echarts · anyplot.ai",
    left: "center",
    top: 30,
    textStyle: { color: t.ink, fontSize: 20, fontWeight: 500 },
  },
  grid: { left: 110, right: 70, top: 110, bottom: 100 },
  xAxis: {
    type: "value",
    name: LATENCY,
    nameLocation: "middle",
    nameGap: 45,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    min: 0,
    max: xMax,
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { show: false },
  },
  yAxis: {
    type: "value",
    name: "Density",
    nameLocation: "middle",
    nameGap: 70,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    min: rugY * 1.6,
    axisLabel: {
      color: t.inkSoft,
      fontSize: 14,
      formatter: (v) => (v < 0 ? "" : v.toFixed(3)),
    },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { lineStyle: { color: t.grid } },
  },
  series: [
    {
      name: "Density",
      type: "line",
      data: densityCurve,
      symbol: "none",
      lineStyle: { color: t.palette[0], width: 3.5 },
      areaStyle: { color: areaGradient },
      z: 2,
    },
    {
      name: "Observations",
      type: "scatter",
      data: rugData,
      symbol: "rect",
      symbolSize: [1, 10],
      itemStyle: { color: t.inkSoft, opacity: 0.32 },
      z: 1,
    },
  ],
});
