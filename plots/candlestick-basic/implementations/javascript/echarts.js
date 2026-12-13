// anyplot.ai
// candlestick-basic: Basic Candlestick Chart
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;
const UP = t.palette[0]; // #009E73 — bullish (price up)
const DOWN = "#AE3030"; // matte red — bearish (price down), semantic finance exception

// Columns: set these to your data's column names
const DATE = "Date"; // role: date
const OPEN = "Open"; // role: open
const HIGH = "High"; // role: high
const LOW = "Low"; // role: low
const CLOSE = "Close"; // role: close

// Data: replace this block with your own records, one object per row
// Small fixed-seed LCG stands in for a seeded RNG (browser has none).
let seed = 42;
function rand() {
  seed = (seed * 1103515245 + 12345) & 0x7fffffff;
  return seed / 0x7fffffff;
}

const N = 30;
const days = [];
const cursor = new Date(Date.UTC(2024, 0, 2));
while (days.length < N) {
  const weekday = cursor.getUTCDay();
  if (weekday !== 0 && weekday !== 6) days.push(cursor.toISOString().slice(0, 10));
  cursor.setUTCDate(cursor.getUTCDate() + 1);
}

let price = 148;
const data = days.map((day) => {
  const open = price;
  const drift = (rand() - 0.47) * 6;
  const close = Math.max(20, open + drift);
  const high = Math.max(open, close) + rand() * 2.5;
  const low = Math.min(open, close) - rand() * 2.5;
  price = close;
  return {
    [DATE]: day,
    [OPEN]: Number(open.toFixed(2)),
    [HIGH]: Number(high.toFixed(2)),
    [LOW]: Number(low.toFixed(2)),
    [CLOSE]: Number(close.toFixed(2)),
  };
});

// Plot: reads only data and the constants above
const labelOf = (iso) => {
  const d = new Date(iso);
  return `${d.getUTCMonth() + 1}/${d.getUTCDate()}`;
};
const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: "candlestick-basic · javascript · echarts · anyplot.ai",
    left: "center",
    textStyle: { color: t.ink, fontSize: 22 },
  },
  grid: { left: 90, right: 60, top: 100, bottom: 95 },
  tooltip: { trigger: "axis" },
  xAxis: {
    type: "category",
    data: data.map((d) => labelOf(d[DATE])),
    boundaryGap: true,
    name: `Trading day (${new Date(data[0][DATE]).getUTCFullYear()})`,
    nameLocation: "middle",
    nameGap: 40,
    nameTextStyle: { color: t.inkSoft, fontSize: 14 },
    axisLabel: { color: t.inkSoft, fontSize: 14, interval: 2 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { show: false },
  },
  yAxis: {
    type: "value",
    scale: true,
    name: "ACME Corp. share price (USD)",
    nameTextStyle: { color: t.inkSoft, fontSize: 14, align: "left" },
    axisLabel: { color: t.inkSoft, fontSize: 14, formatter: "${value}" },
    axisLine: { show: false },
    splitLine: { lineStyle: { color: t.grid } },
  },
  series: [
    {
      type: "candlestick",
      name: "OHLC",
      // ECharts candlestick order: open, close, low, high
      data: data.map((d) => [d[OPEN], d[CLOSE], d[LOW], d[HIGH]]),
      itemStyle: {
        color: UP,
        color0: DOWN,
        borderColor: UP,
        borderColor0: DOWN,
      },
    },
  ],
});
