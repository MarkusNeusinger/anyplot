// anyplot.ai
// candlestick-volume: Stock Candlestick Chart with Volume
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

// Theme tokens and Imprint palette
const t = window.ANYPLOT_TOKENS;
const UP_COLOR = t.palette[0]; // "#009E73" — gain (Imprint semantic exception)
const DOWN_COLOR = t.palette[4]; // "#AE3030" — loss (Imprint semantic exception)

// Columns: set these to your data's column names
const DATE = "Date"; // role: date
const OPEN = "Open ($)"; // role: open
const HIGH = "High ($)"; // role: high
const LOW = "Low ($)"; // role: low
const CLOSE = "Close ($)"; // role: close
const VOLUME = "Volume"; // role: volume

// Data: replace this block with your own records, one object per trading day
const data = (() => {
  // Tiny fixed-seed PRNG — the browser has no seeded Math.random().
  const mulberry32 = (seed) => {
    let a = seed;
    return () => {
      a |= 0;
      a = (a + 0x6d2b79f5) | 0;
      let x = Math.imul(a ^ (a >>> 15), 1 | a);
      x = (x + Math.imul(x ^ (x >>> 7), 61 | x)) ^ x;
      return ((x ^ (x >>> 14)) >>> 0) / 4294967296;
    };
  };
  const rand = mulberry32(42);
  const rows = [];
  const cursor = new Date(Date.UTC(2024, 0, 2));
  let price = 148;
  while (rows.length < 60) {
    const weekday = cursor.getUTCDay();
    if (weekday !== 0 && weekday !== 6) {
      const open = price;
      const drift = (rand() - 0.47) * 3.2;
      const close = Math.max(60, open + drift);
      rows.push({
        [DATE]: cursor.toISOString().slice(0, 10),
        [OPEN]: open,
        [HIGH]: Math.max(open, close) + rand() * 1.8,
        [LOW]: Math.min(open, close) - rand() * 1.8,
        [CLOSE]: close,
        [VOLUME]: Math.round(700000 + Math.abs(drift) * 350000 + rand() * 450000),
      });
      price = close;
    }
    cursor.setUTCDate(cursor.getUTCDate() + 1);
  }
  return rows;
})();

// Plot: reads only data and the constants above
const dates = data.map((d) => d[DATE]);
// ECharts candlestick rows are [open, close, low, high]
const candles = data.map((d) => [d[OPEN], d[CLOSE], d[LOW], d[HIGH]]);
const volumes = data.map((d) => ({
  value: d[VOLUME],
  itemStyle: { color: d[CLOSE] >= d[OPEN] ? UP_COLOR : DOWN_COLOR },
}));
const labelStep = Math.max(1, Math.ceil(data.length / 10));

const formatVolume = (v) => (v >= 1e6 ? `${(v / 1e6).toFixed(1)}M` : `${Math.round(v / 1e3)}K`);

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: "Tech Stock 2024 · candlestick-volume · javascript · echarts · anyplot.ai",
    left: "center",
    top: 20,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: 500 },
  },
  tooltip: {
    trigger: "axis",
    axisPointer: { type: "cross" },
    formatter: (params) => {
      const d = data[params[0].dataIndex];
      const usd = (v) => `$${v.toFixed(2)}`;
      return [
        `<b>${d[DATE]}</b>`,
        `Open: ${usd(d[OPEN])}`,
        `High: ${usd(d[HIGH])}`,
        `Low: ${usd(d[LOW])}`,
        `Close: ${usd(d[CLOSE])}`,
        `Volume: ${d[VOLUME].toLocaleString("en-US")} shares`,
      ].join("<br/>");
    },
  },
  axisPointer: {
    link: [{ xAxisIndex: "all" }],
  },
  grid: [
    { left: 100, right: 60, top: 100, height: 460 },
    { left: 100, right: 60, top: 620, height: 170 },
  ],
  xAxis: [
    {
      gridIndex: 0,
      type: "category",
      data: dates,
      boundaryGap: true,
      axisLabel: { show: false },
      axisLine: { show: false },
      axisTick: { show: false },
      splitLine: { show: false },
    },
    {
      gridIndex: 1,
      type: "category",
      data: dates,
      name: DATE,
      nameLocation: "middle",
      nameGap: 62,
      nameTextStyle: { color: t.ink, fontSize: 16 },
      boundaryGap: true,
      axisLabel: { color: t.inkSoft, fontSize: 14, rotate: 45, interval: labelStep - 1 },
      axisLine: { lineStyle: { color: t.inkSoft } },
      axisTick: { show: false },
      splitLine: { show: false },
    },
  ],
  yAxis: [
    {
      gridIndex: 0,
      type: "value",
      scale: true,
      name: "Price ($)",
      nameTextStyle: { color: t.ink, fontSize: 16, align: "left" },
      axisLabel: { color: t.inkSoft, fontSize: 14, formatter: "${value}" },
      axisLine: { show: false },
      axisTick: { show: false },
      splitLine: { lineStyle: { color: t.grid } },
    },
    {
      gridIndex: 1,
      type: "value",
      name: "Volume (shares)",
      nameTextStyle: { color: t.ink, fontSize: 16, align: "left" },
      axisLabel: { color: t.inkSoft, fontSize: 14, formatter: formatVolume },
      axisLine: { show: false },
      axisTick: { show: false },
      splitLine: { lineStyle: { color: t.grid } },
    },
  ],
  series: [
    {
      type: "candlestick",
      xAxisIndex: 0,
      yAxisIndex: 0,
      data: candles,
      itemStyle: {
        color: UP_COLOR,
        color0: DOWN_COLOR,
        borderColor: UP_COLOR,
        borderColor0: DOWN_COLOR,
      },
    },
    {
      type: "bar",
      xAxisIndex: 1,
      yAxisIndex: 1,
      data: volumes,
      barWidth: "70%",
    },
  ],
});
