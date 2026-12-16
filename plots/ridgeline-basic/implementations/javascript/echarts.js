// anyplot.ai
// ridgeline-basic: Basic Ridgeline Plot
// Library: echarts 6.1.0 | JavaScript 22.23.1
// Quality: pending | Created: 2026-07-25

const t = window.ANYPLOT_TOKENS;
const size = window.ANYPLOT_SIZE;

// Columns: set these to your data's column names
const REGION = "Region"; // role: group
const WAIT = "Wait Time (minutes)"; // role: value

// Data: replace this block with your own records, one object per row
const data = (() => {
  // Deterministic PRNG: LCG + Box-Muller (no seeded RNG in the browser)
  let seed = 42;
  const nextUniform = () => {
    seed = (seed * 1103515245 + 12345) & 0x7fffffff;
    return seed / 0x7fffffff;
  };
  const nextGaussian = () => {
    const u1 = Math.max(nextUniform(), 1e-9);
    const u2 = nextUniform();
    return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
  };
  // Call-center wait times across 8 regional hubs, ordered by mean wait time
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
  hubs.forEach((hub) => {
    for (let i = 0; i < 300; i++) {
      rows.push({ [REGION]: hub.label, [WAIT]: Math.max(0.2, hub.mean + hub.std * nextGaussian()) });
    }
  });
  return rows;
})();

// Plot: reads only data and the constants above
const regions = [...new Set(data.map((d) => d[REGION]))];
const groupSamples = regions.map((r) =>
  data.filter((d) => d[REGION] === r && d[WAIT] != null).map((d) => d[WAIT])
);

// Shared support: whole 3-minute ticks around the data
const allValues = groupSamples.flat();
const X_MIN = Math.floor(Math.min(...allValues) / 3) * 3;
const sortedValues = [...allValues].sort((a, b) => a - b);
// 99.9th percentile, so a lone outlier does not stretch the axis over flat tails
const X_MAX = Math.ceil(sortedValues[Math.floor(0.999 * (sortedValues.length - 1))] / 3) * 3;
const GRID_POINTS = 120;
const xGrid = Array.from(
  { length: GRID_POINTS },
  (_, i) => X_MIN + (i * (X_MAX - X_MIN)) / (GRID_POINTS - 1)
);

// Gaussian KDE with Silverman's bandwidth (ECharts has no KDE)
function kde(samples, xValues) {
  const n = samples.length;
  const mean = samples.reduce((a, b) => a + b, 0) / n;
  const variance = samples.reduce((a, b) => a + (b - mean) ** 2, 0) / n;
  const bandwidth = 1.06 * Math.sqrt(variance) * Math.pow(n, -0.2);
  const norm = 1 / (n * bandwidth * Math.sqrt(2 * Math.PI));
  return xValues.map((xi) =>
    norm * samples.reduce((sum, s) => sum + Math.exp(-0.5 * ((xi - s) / bandwidth) ** 2), 0)
  );
}

const densities = groupSamples.map((samples) => kde(samples, xGrid));
const maxDensity = Math.max(...densities.flat());

// --- Layout: N overlapping grids, one per ridge -----------------------------
const N = regions.length;
const LEFT = 130;
const RIGHT = 50;
const TOP = 150;
const BOTTOM = 90;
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
    axisLabel: { color: t.inkSoft, fontSize: 15 },
    splitLine: { show: false },
    name: i === N - 1 ? WAIT : undefined,
    nameLocation: "middle",
    nameGap: 38,
    nameTextStyle: { color: t.ink, fontSize: 17 },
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
      fontSize: 16,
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
