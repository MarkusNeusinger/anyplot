// anyplot.ai
// ice-basic: Individual Conditional Expectation (ICE) Plot
// Library: echarts 6.1.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-08-17

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const OBSERVATION = "House"; // role: observation_id
const SQFT = "Square Footage (sq ft)"; // role: feature_value
const PRICE = "Predicted Price ($)"; // role: prediction
const OBSERVED_SQFT = "Observed square footage (sq ft)"; // role: extra

// Data: replace this block with your own records, one object per grid point of each house
// Simulated GradientBoostingRegressor predictions: each house gets its own
// baseline value, price-per-sqft slope, and saturation curvature, producing
// heterogeneous, non-linear individual curves around a shared trend — some
// houses keep appreciating with size, others hit a price ceiling.
let seed = 42;
const lcg = () => {
  seed = (seed * 1103515245 + 12345) % 2147483648;
  return seed / 2147483648;
};
const N_OBS = 60;
const N_GRID = 60;
const SQFT_MIN = 800;
const SQFT_MAX = 4000;
const houseParams = Array.from({ length: N_OBS }, () => ({
  base: 180000 + (lcg() - 0.5) * 50000,
  slope: 120 + lcg() * 40,
  curvature: 0.3 + lcg() * 1.0,
  observed: SQFT_MIN + lcg() * (SQFT_MAX - SQFT_MIN),
}));
const data = houseParams.flatMap((p, i) =>
  Array.from({ length: N_GRID }, (_, j) => {
    const sqft = SQFT_MIN + (j / (N_GRID - 1)) * (SQFT_MAX - SQFT_MIN);
    const delta = sqft - SQFT_MIN;
    return {
      [OBSERVATION]: i + 1,
      [SQFT]: sqft,
      [PRICE]: p.base + p.slope * delta * (1 - (p.curvature * delta) / 6000),
      [OBSERVED_SQFT]: p.observed,
    };
  }),
);

// Plot: reads only data and the constants above
const houses = [...new Set(data.map((d) => d[OBSERVATION]))];
const grid = [...new Set(data.map((d) => d[SQFT]))].sort((a, b) => a - b);
const curves = houses.map((h) =>
  data
    .filter((d) => d[OBSERVATION] === h && d[SQFT] != null && d[PRICE] != null)
    .sort((a, b) => a[SQFT] - b[SQFT])
    .map((d) => [d[SQFT], d[PRICE]]),
);

// Partial dependence: mean prediction over the houses at each grid value
const pdp = grid.map((x) => {
  const ys = data.filter((d) => d[SQFT] === x && d[PRICE] != null).map((d) => d[PRICE]);
  return [x, ys.reduce((a, b) => a + b, 0) / ys.length];
});

const prices = data.map((d) => d[PRICE]).filter((v) => v != null);
const yMin = Math.min(...prices);
const yRange = Math.max(...prices) - yMin;
const rugY = yMin - yRange * 0.05;
const yAxisMin = yMin - yRange * 0.14;

// One observed feature value per house for the rug
const observedSqft = houses
  .map((h) => data.find((d) => d[OBSERVATION] === h)[OBSERVED_SQFT])
  .filter((v) => v != null);

// --- Series -------------------------------------------------------------------
const iceSeries = curves.map((curve) => ({
  name: "Individual houses (ICE)",
  type: "line",
  data: curve,
  showSymbol: false,
  silent: true,
  lineStyle: { color: t.palette[0], width: 1.3, opacity: 0.18 },
  itemStyle: { color: t.palette[0] },
  z: 1,
}));

const pdpSeries = {
  name: "Average prediction (PDP)",
  type: "line",
  data: pdp,
  showSymbol: false,
  lineStyle: { color: t.ink, width: 4 },
  itemStyle: { color: t.ink },
  z: 3,
};

const rugSeries = {
  name: "Observed square footage",
  type: "scatter",
  data: observedSqft.map((x) => [x, rugY]),
  symbol: "rect",
  symbolSize: [3, 16],
  itemStyle: { color: t.muted, opacity: 0.55 },
  silent: true,
  z: 2,
};

// --- Init -------------------------------------------------------------------
const chart = echarts.init(document.getElementById("container"));

// --- Option -----------------------------------------------------------------
chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "House Price ICE · ice-basic · javascript · echarts · anyplot.ai",
    left: "center",
    top: 24,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: 500 },
  },
  legend: {
    data: ["Individual houses (ICE)", "Average prediction (PDP)"],
    top: 66,
    left: "center",
    textStyle: { color: t.ink, fontSize: 15 },
    itemWidth: 30,
    itemHeight: 14,
  },
  tooltip: {
    trigger: "item",
    formatter: (params) => {
      const [sqft, price] = params.data;
      return `${params.seriesName}<br/>${Math.round(sqft).toLocaleString()} sq ft → $${Math.round(price).toLocaleString()}`;
    },
  },
  grid: { left: 115, right: 60, top: 130, bottom: 90 },
  xAxis: {
    type: "value",
    min: grid[0],
    max: grid[grid.length - 1],
    name: SQFT,
    nameLocation: "middle",
    nameGap: 40,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { show: false },
  },
  yAxis: {
    type: "value",
    min: yAxisMin,
    name: PRICE,
    nameLocation: "middle",
    nameGap: 70,
    nameRotate: 90,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: {
      color: t.inkSoft,
      fontSize: 14,
      formatter: (value) => "$" + Math.round(value / 1000) + "k",
    },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { lineStyle: { color: t.grid } },
  },
  series: [...iceSeries, pdpSeries, rugSeries],
});
