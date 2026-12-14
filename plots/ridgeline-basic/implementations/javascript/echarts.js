// anyplot.ai
// ridgeline-basic: Basic Ridgeline Plot
// Library: echarts 6.1.0 | JavaScript 22.23.1
// Quality: pending | Created: 2026-07-25

const t = window.ANYPLOT_TOKENS;
const size = window.ANYPLOT_SIZE;

// Constants
const TICK_STEP = 3; // x-axis tick interval, in wait-time minutes
const GRID_POINTS = 120; // resolution of the shared density grid

// Columns: set these to your data's column names
const REGION = "Region"; // role: group
const WAIT = "Wait Time (minutes)"; // role: value

// Data: replace this block with your own records, one object per call
// Call-center wait times across 8 regional hubs, ordered by mean wait, best to worst.
const data = (() => {
  let seed = 42; // fixed-seed LCG + Box-Muller: no seeded RNG in the browser
  const nextUniform = () => {
    seed = (seed * 1103515245 + 12345) & 0x7fffffff;
    return seed / 0x7fffffff;
  };
  const nextGaussian = () => {
    const u1 = Math.max(nextUniform(), 1e-9);
    const u2 = nextUniform();
    return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
  };
  const hubs = [
    { label: "North", mean: 4.5, std: 1.4 },
    { label: "East", mean: 5.2, std: 1.3 },
    { label: "Pacific", mean: 5.8, std: 1.6 },
    { label: "South", mean: 6.0, std: 1.8 },
    { label: "Atlantic", mean: 6.8, std: 1.7 },
    { label: "Central", mean: 7.0, std: 1.9 },
    { label: "West", mean: 8.5, std: 2.4 },
    { label: "Mountain", mean: 9.5, std: 2.6 },
  ];
  const rows = [];
  for (const hub of hubs) {
    for (let i = 0; i < 300; i++) {
      rows.push({ [REGION]: hub.label, [WAIT]: Math.max(0.2, hub.mean + hub.std * nextGaussian()) });
    }
  }
  return rows;
})();

// Plot: reads only data and the constants above
const regions = [...new Set(data.map((d) => d[REGION]))];
const groupSamples = regions.map((r) =>
  data.filter((d) => d[REGION] === r && d[WAIT] != null).map((d) => d[WAIT])
);

// Gaussian KDE over a shared support
const X_MIN = 0;
const X_MAX = Math.ceil(Math.max(...groupSamples.flat()) / TICK_STEP) * TICK_STEP;
const xGrid = Array.from(
  { length: GRID_POINTS },
  (_, i) => X_MIN + (i * (X_MAX - X_MIN)) / (GRID_POINTS - 1)
);

function kde(samples, xValues) {
  const n = samples.length;
  const mean = samples.reduce((a, b) => a + b, 0) / n;
  const variance = samples.reduce((a, b) => a + (b - mean) ** 2, 0) / n;
  const std = Math.sqrt(variance);
  const bandwidth = 1.06 * std * Math.pow(n, -0.2); // Silverman's rule of thumb
  const norm = 1 / (n * bandwidth * Math.sqrt(2 * Math.PI));
  return xValues.map((xi) =>
    norm * samples.reduce((sum, s) => sum + Math.exp(-0.5 * ((xi - s) / bandwidth) ** 2), 0)
  );
}

const densities = groupSamples.map((samples) => kde(samples, xGrid));
const maxDensity = Math.max(...densities.flat());

// --- Layout: N overlapping grids, one per ridge -----------------------------
const N = regions.length;
const LEFT = 150;
const RIGHT = 50;
const TOP = 150;
const BOTTOM = 100;
const OVERLAP = 2.0; // ridgeHeight / bandStep -> ~50% vertical overlap
const plotW = size.width - LEFT - RIGHT;
const plotH = size.height - TOP - BOTTOM;
const bandStep = plotH / N;
const ridgeHeight = bandStep * OVERLAP;

const grids = [];
const xAxes = [];
const yAxes = [];
const series = [];

regions.forEach((region, i) => {
  const baseline = TOP + bandStep * (i + 1);

  grids.push({
    left: LEFT,
    width: plotW,
    top: baseline - ridgeHeight,
    height: ridgeHeight,
  });

  xAxes.push({
    gridIndex: i,
    type: "value",
    min: X_MIN,
    max: X_MAX,
    show: i === N - 1,
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    interval: TICK_STEP,
    axisLabel: { color: t.inkSoft, fontSize: 18 },
    splitLine: { show: false },
    name: i === N - 1 ? WAIT : undefined,
    nameLocation: "middle",
    nameGap: 44,
    nameTextStyle: { color: t.ink, fontSize: 20 },
  });

  yAxes.push({
    gridIndex: i,
    type: "value",
    min: 0,
    max: maxDensity * 1.05,
    show: true,
    axisLine: { show: false },
    axisTick: { show: false },
    splitLine: { show: false },
    axisLabel: {
      formatter: (_value, idx) => (idx === 0 ? region : ""),
      color: t.ink,
      fontSize: 19,
      fontWeight: 500,
      margin: 14,
    },
  });

  series.push({
    type: "line",
    xAxisIndex: i,
    yAxisIndex: i,
    data: xGrid.map((x, j) => [x, densities[i][j]]),
    smooth: true,
    symbol: "none",
    lineStyle: { width: 2, color: t.palette[i] },
    areaStyle: { color: t.palette[i], opacity: 0.68 },
    z: i + 2,
  });
});

// --- Title (fontsize scales with length, see plot-generator.md) -------------
const TITLE = "Call Center Wait Times · ridgeline-basic · javascript · echarts · anyplot.ai";
const titleFontSize = Math.max(15, Math.round(22 * Math.min(1, 67 / TITLE.length)));

// --- Init ---------------------------------------------------------------------
const chart = echarts.init(document.getElementById("container"));

// --- Option ---------------------------------------------------------------------
chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: TITLE,
    left: "center",
    top: 28,
    textStyle: { color: t.ink, fontSize: titleFontSize, fontWeight: 500 },
  },
  grid: grids,
  xAxis: xAxes,
  yAxis: yAxes,
  series: series,
});
