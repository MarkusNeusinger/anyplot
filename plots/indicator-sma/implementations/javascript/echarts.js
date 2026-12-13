// anyplot.ai
// indicator-sma: Simple Moving Average (SMA) Indicator Chart
// Library: echarts 6.1.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-02

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const DATE = "Date"; // role: date
const CLOSE = "Close"; // role: close
const SMA_SHORT = "SMA 20"; // role: sma_short
const SMA_MEDIUM = "SMA 50"; // role: sma_medium
const SMA_LONG = "SMA 200"; // role: sma_long

// Seeded generator and moving average, used by the Data block
function lcg(seed) {
  let state = seed;
  return () => {
    state = (state * 1664525 + 1013904223) % 4294967296;
    return state / 4294967296;
  };
}
function sma(values, window) {
  return values.map((_, i) => {
    if (i < window - 1) return null;
    let sum = 0;
    for (let j = i - window + 1; j <= i; j++) sum += values[j];
    return Number((sum / window).toFixed(2));
  });
}

// Data: replace this block with your own records, one object per row
const data = (() => {
  const rand = lcg(42);
  const days = [];
  const cursor = new Date("2023-01-02T00:00:00Z");
  while (days.length < 460) {
    const wd = cursor.getUTCDay();
    if (wd !== 0 && wd !== 6) days.push(cursor.toISOString().slice(0, 10));
    cursor.setUTCDate(cursor.getUTCDate() + 1);
  }
  // Three regimes so the SMAs cross: climb, slide, recovery rally
  let price = 140;
  const close = days.map((_, i) => {
    const drift = i < 220 ? 0.32 : i < 340 ? -0.34 : 0.4;
    price = Math.max(30, price + drift + (rand() - 0.5) * 3.6);
    return Number(price.toFixed(2));
  });
  const s20 = sma(close, 20);
  const s50 = sma(close, 50);
  const s200 = sma(close, 200);
  return days.map((day, i) => ({
    [DATE]: day,
    [CLOSE]: close[i],
    [SMA_SHORT]: s20[i],
    [SMA_MEDIUM]: s50[i],
    [SMA_LONG]: s200[i],
  }));
})();

// Plot: reads only data and the constants above
const toSeries = (col) => data.map((d) => [new Date(d[DATE]).getTime(), d[col]]);

// Golden cross: 50-period SMA rises above the 200-period SMA; death cross: the reverse
const crossovers = [];
for (let i = 1; i < data.length; i++) {
  const [a0, b0, a1, b1] = [data[i - 1][SMA_MEDIUM], data[i - 1][SMA_LONG], data[i][SMA_MEDIUM], data[i][SMA_LONG]];
  if ([a0, b0, a1, b1].some((v) => v == null)) continue;
  const time = new Date(data[i][DATE]).getTime();
  if (a0 - b0 <= 0 && a1 - b1 > 0) crossovers.push({ name: "Golden Cross", xAxis: time });
  else if (a0 - b0 >= 0 && a1 - b1 < 0) crossovers.push({ name: "Death Cross", xAxis: time });
}

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  useUTC: true,
  backgroundColor: "transparent",
  color: t.palette,
  title: {
    text: "indicator-sma · javascript · echarts · anyplot.ai",
    left: "center",
    textStyle: { color: t.ink, fontSize: 22, fontWeight: 500 },
  },
  legend: {
    data: [CLOSE, SMA_SHORT, SMA_MEDIUM, SMA_LONG],
    top: 56,
    textStyle: { color: t.inkSoft, fontSize: 14 },
  },
  tooltip: { trigger: "axis" },
  grid: { left: 90, right: 50, top: 120, bottom: 70 },
  xAxis: {
    type: "time",
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: false },
  },
  yAxis: {
    type: "value",
    scale: true,
    name: "Price (USD)",
    nameLocation: "middle",
    nameGap: 60,
    nameTextStyle: { color: t.inkSoft, fontSize: 14 },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { show: false },
    axisTick: { show: false },
    splitLine: { lineStyle: { color: t.grid } },
  },
  series: [
    {
      name: CLOSE,
      type: "line",
      data: toSeries(CLOSE),
      showSymbol: false,
      lineStyle: { color: t.ink, width: 1.75, opacity: 0.75 },
      itemStyle: { color: t.ink, opacity: 0.75 },
      z: 1,
    },
    {
      name: SMA_SHORT,
      type: "line",
      data: toSeries(SMA_SHORT),
      showSymbol: false,
      connectNulls: false,
      lineStyle: { color: t.palette[0], width: 3 },
      itemStyle: { color: t.palette[0] },
      z: 3,
    },
    {
      name: SMA_MEDIUM,
      type: "line",
      data: toSeries(SMA_MEDIUM),
      showSymbol: false,
      connectNulls: false,
      lineStyle: { color: t.palette[1], width: 2.5 },
      itemStyle: { color: t.palette[1] },
      z: 2,
      markLine: {
        symbol: "none",
        animation: false,
        label: { color: t.inkSoft, fontSize: 12, formatter: "{b}" },
        lineStyle: { color: t.inkSoft, type: "dashed", width: 1.5 },
        data: crossovers,
      },
    },
    {
      name: SMA_LONG,
      type: "line",
      data: toSeries(SMA_LONG),
      showSymbol: false,
      connectNulls: false,
      lineStyle: { color: t.palette[2], width: 2.5 },
      itemStyle: { color: t.palette[2] },
      z: 2,
    },
  ],
});
