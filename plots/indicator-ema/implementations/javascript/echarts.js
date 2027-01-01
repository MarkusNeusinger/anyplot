// anyplot.ai
// indicator-ema: Exponential Moving Average (EMA) Indicator Chart
// Library: echarts 6.1.0 | JavaScript 22.24.0
// Quality: pending | Updated: 2027-01-01

const t = window.ANYPLOT_TOKENS;

// Constants: periods of the two moving averages
const SHORT_PERIOD = 12;
const LONG_PERIOD = 26;

// Exponential moving average, seeded with the simple average of the first `period` values
function ema(values, period) {
  const k = 2 / (period + 1);
  const out = new Array(values.length).fill(null);
  const seedAvg = values.slice(0, period).reduce((a, b) => a + b, 0) / period;
  out[period - 1] = seedAvg;
  for (let i = period; i < values.length; i++) {
    out[i] = values[i] * k + out[i - 1] * (1 - k);
  }
  return out;
}

// Columns: set these to your data's column names
const DATE = "Date"; // role: date
const CLOSE = "Price (USD)"; // role: close

// Data: replace this block with your own records, one object per row
// Daily close price: a random walk with three drift regimes (an opening
// pullback, a rally, a second pullback) so the EMA lines cross both ways.
// Simple LCG so the sample is reproducible without Math.random().
let seed = 42;
function rand() {
  seed = (seed * 1103515245 + 12345) & 0x7fffffff;
  return seed / 0x7fffffff;
}
const PERIODS = 120;
const prices = [148.5];
for (let i = 1; i < PERIODS; i++) {
  let drift;
  if (i < PERIODS * 0.3) drift = -0.4;
  else if (i < PERIODS * 0.7) drift = 0.45;
  else drift = -0.35;
  const noise = (rand() - 0.5) * 3.2;
  prices.push(Math.max(prices[i - 1] + drift + noise, 5));
}
const startDate = Date.UTC(2026, 0, 5);
const data = prices.map((price, i) => ({
  [DATE]: new Date(startDate + i * 86400000).toISOString().slice(0, 10),
  [CLOSE]: price,
}));

// Plot: reads only data and the constants above
const dates = data.map((d) => d[DATE]);
const close = data.map((d) => d[CLOSE]);
const emaShort = ema(close, SHORT_PERIOD);
const emaLong = ema(close, LONG_PERIOD);

// Crossover points: short EMA moving from below to above the long EMA is a
// golden cross (bullish); above to below is a death cross (bearish).
const goldenCrosses = [];
const deathCrosses = [];
for (let i = LONG_PERIOD; i < data.length; i++) {
  const prevDiff = emaShort[i - 1] - emaLong[i - 1];
  const diff = emaShort[i] - emaLong[i];
  if (prevDiff <= 0 && diff > 0) goldenCrosses.push([dates[i], emaShort[i]]);
  if (prevDiff >= 0 && diff < 0) deathCrosses.push([dates[i], emaShort[i]]);
}

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  color: t.palette,
  title: {
    text: "indicator-ema · javascript · echarts · anyplot.ai",
    left: "center",
    top: 20,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: 500 },
  },
  tooltip: {
    trigger: "axis",
    axisPointer: { type: "cross" },
    valueFormatter: (value) => {
      const v = Array.isArray(value) ? value[value.length - 1] : value;
      return typeof v === "number" && Number.isFinite(v) ? `$${v.toFixed(2)}` : "no value yet";
    },
  },
  legend: {
    data: [
      "Close",
      `EMA (${SHORT_PERIOD})`,
      `EMA (${LONG_PERIOD})`,
      { name: "Golden cross", icon: "triangle" },
      { name: "Death cross", icon: "path://M0,0 L10,0 L5,10 Z" },
    ],
    top: 66,
    left: "center",
    textStyle: { color: t.ink, fontSize: 16 },
    itemWidth: 22,
    itemHeight: 12,
  },
  grid: {
    left: 90,
    right: 60,
    top: 130,
    bottom: 90,
    containLabel: true,
  },
  xAxis: {
    type: "category",
    data: dates,
    boundaryGap: false,
    name: DATE,
    nameLocation: "middle",
    nameGap: 56,
    nameTextStyle: { color: t.inkSoft, fontSize: 16 },
    axisLabel: {
      color: t.inkSoft,
      fontSize: 14,
      rotate: 45,
      interval: (index) => index % 10 === 0,
    },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: false },
  },
  yAxis: {
    type: "value",
    scale: true,
    name: CLOSE,
    nameLocation: "middle",
    nameGap: 60,
    nameTextStyle: { color: t.inkSoft, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14, formatter: (v) => `$${v}` },
    axisLine: { show: false },
    axisTick: { show: false },
    splitLine: { lineStyle: { color: t.grid } },
  },
  series: [
    {
      name: "Close",
      type: "line",
      data: close,
      symbol: "none",
      lineStyle: { width: 3.5, color: t.palette[0] },
      itemStyle: { color: t.palette[0] },
      z: 3,
    },
    {
      name: `EMA (${SHORT_PERIOD})`,
      type: "line",
      data: emaShort,
      symbol: "none",
      lineStyle: { width: 1.75, color: t.palette[2] },
      itemStyle: { color: t.palette[2] },
      z: 2,
    },
    {
      name: `EMA (${LONG_PERIOD})`,
      type: "line",
      data: emaLong,
      symbol: "none",
      lineStyle: { width: 1.75, color: t.palette[3] },
      itemStyle: { color: t.palette[3] },
      z: 2,
    },
    {
      name: "Golden cross",
      type: "scatter",
      data: goldenCrosses,
      symbol: "triangle",
      symbolSize: 22,
      itemStyle: { color: t.palette[7], opacity: 1 },
      z: 4,
    },
    {
      name: "Death cross",
      type: "scatter",
      data: deathCrosses,
      symbol: "triangle",
      symbolRotate: 180,
      symbolSize: 22,
      itemStyle: { color: t.palette[4], opacity: 1 },
      z: 4,
    },
  ],
});
