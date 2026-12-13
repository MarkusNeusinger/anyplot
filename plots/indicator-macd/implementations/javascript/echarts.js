// anyplot.ai
// indicator-macd: MACD Technical Indicator Chart
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Constants
const FAST_PERIOD = 12;
const SLOW_PERIOD = 26;
const SIGNAL_PERIOD = 9;

// Columns: set these to your data's column names
const DATE = "Date"; // role: date
const MACD = "MACD"; // role: macd
const SIGNAL = "Signal"; // role: signal
const HISTOGRAM = "Histogram"; // role: histogram

// Data: replace this block with your own records, one object per row
const N_DAYS = 120;
let seed = 42;
const nextRandom = () => {
  seed = (seed * 1103515245 + 12345) & 0x7fffffff;
  return seed / 0x7fffffff;
};
const ema = (values, period) => {
  const k = 2 / (period + 1);
  const out = [values[0]];
  for (let i = 1; i < values.length; i++) out.push(values[i] * k + out[i - 1] * (1 - k));
  return out;
};
const tradingDays = [];
for (let cursor = new Date(Date.UTC(2024, 0, 2)); tradingDays.length < N_DAYS; cursor.setUTCDate(cursor.getUTCDate() + 1)) {
  if (cursor.getUTCDay() !== 0 && cursor.getUTCDay() !== 6) tradingDays.push(cursor.toISOString().slice(0, 10));
}
let price = 182;
const closes = tradingDays.map((_, i) => {
  price = Math.max(60, price + Math.sin(i / 14) * 0.6 + (nextRandom() - 0.5) * 4.2);
  return price;
});
const emaFast = ema(closes, FAST_PERIOD);
const emaSlow = ema(closes, SLOW_PERIOD);
const macdValues = emaFast.map((v, i) => v - emaSlow[i]);
const signalValues = ema(macdValues, SIGNAL_PERIOD);
const data = tradingDays.map((day, i) => ({
  [DATE]: day,
  [MACD]: Number(macdValues[i].toFixed(4)),
  [SIGNAL]: Number(signalValues[i].toFixed(4)),
  [HISTOGRAM]: Number((macdValues[i] - signalValues[i]).toFixed(4)),
}));

// Plot: reads only data and the constants above
const dates = data.map((d) => d[DATE]);

// Bullish/bearish crossover points (histogram sign flips) for markPoint annotations.
const crossovers = [];
for (let i = 1; i < data.length; i++) {
  const prev = data[i - 1][HISTOGRAM];
  const cur = data[i][HISTOGRAM];
  if (prev < 0 && cur >= 0) {
    crossovers.push({
      name: "Bullish crossover",
      coord: [dates[i], data[i][MACD]],
      symbol: "triangle",
      symbolSize: 14,
      itemStyle: { color: t.palette[0] },
      label: { show: false },
    });
  } else if (prev > 0 && cur <= 0) {
    crossovers.push({
      name: "Bearish crossover",
      coord: [dates[i], data[i][MACD]],
      symbol: "triangle",
      symbolRotate: 180,
      symbolSize: 14,
      itemStyle: { color: t.palette[4] },
      label: { show: false },
    });
  }
}

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  color: [t.palette[2], t.palette[3], t.palette[0]],
  backgroundColor: "transparent",
  title: {
    text: "indicator-macd · javascript · echarts · anyplot.ai",
    subtext: `${FAST_PERIOD}-day EMA − ${SLOW_PERIOD}-day EMA, ${SIGNAL_PERIOD}-day signal · simulated daily close · ▲ bullish / ▼ bearish crossover`,
    left: "center",
    textStyle: { color: t.ink, fontSize: 22 },
    subtextStyle: { color: t.inkSoft, fontSize: 15 },
  },
  legend: {
    data: [
      { name: MACD, itemStyle: { color: t.palette[2] } },
      { name: SIGNAL, itemStyle: { color: t.palette[3] } },
      { name: HISTOGRAM, itemStyle: { color: t.palette[0] } },
    ],
    top: 84,
    textStyle: { color: t.ink, fontSize: 16 },
  },
  tooltip: {
    trigger: "axis",
    axisPointer: { type: "cross", label: { color: t.ink, backgroundColor: t.inkSoft } },
    backgroundColor: t.elevatedBg,
    borderColor: t.grid,
    textStyle: { color: t.ink },
    valueFormatter: (v) => Number(v).toFixed(2),
  },
  grid: { left: 90, right: 60, top: 150, bottom: 110 },
  xAxis: {
    type: "category",
    data: dates,
    boundaryGap: true,
    axisLabel: { color: t.inkSoft, fontSize: 13, rotate: 45, interval: Math.max(0, Math.ceil(data.length / 12) - 1) },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: false },
  },
  yAxis: {
    type: "value",
    name: "MACD value",
    nameTextStyle: { color: t.inkSoft, fontSize: 14 },
    min: (v) => Math.floor(v.min),
    max: (v) => Math.ceil(v.max),
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { show: false },
    splitLine: { lineStyle: { color: t.grid } },
  },
  series: [
    {
      name: HISTOGRAM,
      type: "bar",
      data: data.map((d) => d[HISTOGRAM]),
      itemStyle: {
        color: (params) => (params.value >= 0 ? t.palette[0] : t.palette[4]),
      },
      markLine: {
        silent: true,
        symbol: "none",
        label: { show: false },
        lineStyle: { color: t.inkSoft, type: "dashed", width: 1.5 },
        data: [{ yAxis: 0 }],
      },
      z: 1,
    },
    {
      name: MACD,
      type: "line",
      data: data.map((d) => d[MACD]),
      showSymbol: false,
      lineStyle: { width: 3, color: t.palette[2] },
      emphasis: { focus: "series" },
      markPoint: {
        symbolSize: 14,
        data: crossovers,
      },
      z: 2,
    },
    {
      name: SIGNAL,
      type: "line",
      data: data.map((d) => d[SIGNAL]),
      showSymbol: false,
      lineStyle: { width: 3, color: t.palette[3] },
      emphasis: { focus: "series" },
      z: 2,
    },
  ],
});
