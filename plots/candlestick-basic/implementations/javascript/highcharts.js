// anyplot.ai
// candlestick-basic: Basic Candlestick Chart
// Library: Highcharts | Node
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-08-24

// The core bundle (no highcharts-more / modules/stock) has no "candlestick"
// series — that type ships in modules/stock.js, which isn't loaded. Each
// candle is built from core series types: an invisible "Floor" column stacked
// under a colorByPoint "Body" column for the open→close range, with
// per-direction "line" series (null-separated, one pair per candle) for the
// high→low wicks drawn *before* the body so the body covers the wick's middle.
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const DATE = "Trading Date"; // role: date
const OPEN = "Open"; // role: open
const HIGH = "High"; // role: high
const LOW = "Low"; // role: low
const CLOSE = "Close"; // role: close

// Data: replace this block with your own records, one object per row
let seed = 42;
const lcg = () => {
  seed = (seed * 1103515245 + 12345) & 0x7fffffff;
  return seed / 0x7fffffff;
};
const dayMs = 24 * 3600 * 1000;
const dates = [];
let cursor = Date.UTC(2024, 0, 2); // Tue 2 Jan 2024
while (dates.length < 30) {
  const weekday = new Date(cursor).getUTCDay();
  if (weekday !== 0 && weekday !== 6) dates.push(new Date(cursor).toISOString().slice(0, 10));
  cursor += dayMs;
}
let price = 128;
const data = dates.map((day) => {
  const open = price;
  const close = Math.max(5, open + (lcg() - 0.48) * 4.2);
  const high = Math.max(open, close) + lcg() * 2.4;
  const low = Math.max(1, Math.min(open, close) - lcg() * 2.4);
  price = close;
  return { [DATE]: day, [OPEN]: +open.toFixed(2), [HIGH]: +high.toFixed(2), [LOW]: +low.toFixed(2), [CLOSE]: +close.toFixed(2) };
});

// Plot: reads only data and the constants above
const upColor = t.palette[0]; // #009E73 brand green — bullish
const downColor = t.palette[4]; // #AE3030 matte red — bearish (finance semantic anchor)

const candles = data
  .filter((d) => d[DATE] != null && [OPEN, HIGH, LOW, CLOSE].every((k) => d[k] != null))
  .map((d) => ({
    time: new Date(d[DATE]).getTime(),
    open: d[OPEN],
    high: d[HIGH],
    low: d[LOW],
    close: d[CLOSE],
    bullish: d[CLOSE] >= d[OPEN],
  }));

const floorData = candles.map((c) => ({ x: c.time, y: Math.min(c.open, c.close) }));
const bodyData = candles.map((c) => ({
  x: c.time,
  y: Math.abs(c.close - c.open),
  color: c.bullish ? upColor : downColor,
  custom: c,
}));
const wickData = (bullish) =>
  candles
    .filter((c) => c.bullish === bullish)
    .flatMap((c) => [{ x: c.time, y: c.low }, { x: c.time, y: c.high }, { x: c.time, y: null }]);

const pad = (Math.max(...candles.map((c) => c.high)) - Math.min(...candles.map((c) => c.low))) * 0.08;
const yMin = Math.floor(Math.min(...candles.map((c) => c.low)) - pad);
const yMax = Math.ceil(Math.max(...candles.map((c) => c.high)) + pad);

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
    text: "candlestick-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  xAxis: {
    type: "datetime",
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    title: { text: DATE, style: { color: t.inkSoft, fontSize: "16px" } },
  },
  yAxis: {
    min: yMin,
    max: yMax,
    reversedStacks: false, // keep series[0] (invisible floor) at the bottom of the stack
    title: { text: "Share Price (USD)", style: { color: t.inkSoft, fontSize: "16px" } },
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  legend: {
    enabled: true,
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
    symbolRadius: 6,
    itemDistance: 24,
    padding: 12,
  },
  tooltip: {
    outside: false,
    formatter: function () {
      const c = this.point.custom;
      if (!c) return false;
      return (
        `<b>${Highcharts.dateFormat("%b %e, %Y", c.time)}</b><br/>` +
        `Open: ${c.open.toFixed(2)}<br/>High: ${c.high.toFixed(2)}<br/>` +
        `Low: ${c.low.toFixed(2)}<br/>Close: ${c.close.toFixed(2)}`
      );
    },
  },
  plotOptions: {
    column: {
      stacking: "normal",
      pointWidth: 12,
      borderRadius: 0,
      animation: false,
    },
    series: { animation: false },
  },
  series: [
    {
      name: "Floor",
      data: floorData,
      color: "transparent",
      borderWidth: 0,
      enableMouseTracking: false,
      showInLegend: false,
    },
    {
      type: "line",
      name: "Wicks (up)",
      data: wickData(true),
      color: upColor,
      lineWidth: 1.5,
      marker: { enabled: false },
      enableMouseTracking: false,
      showInLegend: false,
    },
    {
      type: "line",
      name: "Wicks (down)",
      data: wickData(false),
      color: downColor,
      lineWidth: 1.5,
      marker: { enabled: false },
      enableMouseTracking: false,
      showInLegend: false,
    },
    {
      name: "Body",
      data: bodyData,
      borderColor: t.pageBg,
      borderWidth: 1,
      showInLegend: false,
    },
    {
      name: "Bullish (Close ≥ Open)",
      type: "column",
      data: [],
      color: upColor,
      showInLegend: true,
    },
    {
      name: "Bearish (Close < Open)",
      type: "column",
      data: [],
      color: downColor,
      showInLegend: true,
    },
  ],
});
