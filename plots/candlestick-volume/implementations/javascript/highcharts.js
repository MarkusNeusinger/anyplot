// anyplot.ai
// candlestick-volume: Stock Candlestick Chart with Volume
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14
//# anyplot-orientation: landscape

// The core bundle (no highcharts-more / modules/stock) has no "candlestick"
// series — that type ships in modules/stock.js, which isn't loaded. Each
// candle is built from an invisible "Floor" column stacked under a
// colorByPoint "Body" column for the open-close range, with per-direction
// "line" series (null-separated, one pair per candle) for the high-low wicks
// — pure core series types, no add-on module. The volume pane is a second
// yAxis (top/height split of the same plot area) sharing the chart's single
// xAxis, so the built-in crosshair and vertical gridlines span both panes
// automatically — no cross-pane sync code needed.
const t = window.ANYPLOT_TOKENS;

// Seeded generator so the sample data is the same on every render
function mulberry32(seed) {
  return function () {
    seed |= 0;
    seed = (seed + 0x6d2b79f5) | 0;
    let z = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    z = (z + Math.imul(z ^ (z >>> 7), 61 | z)) ^ z;
    return ((z ^ (z >>> 14)) >>> 0) / 4294967296;
  };
}

// Columns: set these to your data's column names
const DATE = "Trading Date"; // role: date
const OPEN = "Open"; // role: open
const HIGH = "High"; // role: high
const LOW = "Low"; // role: low
const CLOSE = "Close"; // role: close
const VOLUME = "Volume"; // role: volume

// Data: replace this block with your own records, one object per row
const rand = mulberry32(20240601);
let price = 3200; // ETH-style token price in USD
const data = Array.from({ length: 45 }, (_, i) => {
  const open = price;
  const close = Math.max(50, open + (rand() - 0.5) * 90);
  const swing = Math.abs(close - open) + rand() * 40 + 12;
  const high = Math.max(open, close) + rand() * swing * 0.4;
  const low = Math.max(10, Math.min(open, close) - rand() * swing * 0.4);
  const volume = Math.round(420000 + Math.abs(close - open) * 9000 + rand() * 160000);
  price = close;
  return {
    [DATE]: new Date(Date.UTC(2024, 5, 1 + i)).toISOString(),
    [OPEN]: +open.toFixed(2),
    [HIGH]: +high.toFixed(2),
    [LOW]: +low.toFixed(2),
    [CLOSE]: +close.toFixed(2),
    [VOLUME]: volume,
  };
});

// Plot: reads only data and the constants above
const upColor = t.palette[0]; // #009E73 brand green — bullish (profit/up)
const downColor = t.palette[4]; // #AE3030 matte red — bearish (loss/down), finance semantic anchor

const rows = data
  .filter((d) => d[DATE] != null)
  .map((d) => ({ ...d, time: new Date(d[DATE]).getTime(), bullish: d[CLOSE] >= d[OPEN] }));
// 9 px for 45 candles; never thinner than 6 px so a body stays clearly wider than its 1.5 px wick
const candleWidth = Math.max(6, Math.floor(405 / rows.length));

const floorData = rows.map((d) => ({ x: d.time, y: Math.min(d[OPEN], d[CLOSE]) }));
const bodyData = rows.map((d) => ({
  x: d.time,
  y: Math.abs(d[CLOSE] - d[OPEN]),
  color: d.bullish ? upColor : downColor,
  custom: d,
}));
const wicks = (bullish) =>
  rows
    .filter((d) => d.bullish === bullish)
    .flatMap((d) => [{ x: d.time, y: d[LOW] }, { x: d.time, y: d[HIGH] }, { x: d.time, y: null }]);
const volumeData = rows.map((d) => ({ x: d.time, y: d[VOLUME], color: d.bullish ? upColor : downColor }));

const allLows = rows.map((d) => d[LOW]);
const allHighs = rows.map((d) => d[HIGH]);
const pricePad = (Math.max(...allHighs) - Math.min(...allLows)) * 0.08;
const priceMin = Math.floor(Math.min(...allLows) - pricePad);
const priceMax = Math.ceil(Math.max(...allHighs) + pricePad);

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
    text: "candlestick-volume · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  xAxis: {
    type: "datetime",
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    gridLineWidth: 1,
    crosshair: { color: t.inkSoft, dashStyle: "Dash", width: 1 },
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    title: { text: DATE, style: { color: t.inkSoft, fontSize: "16px" } },
  },
  yAxis: [
    {
      // Price pane — top 70% of the plot area
      top: "0%",
      height: "70%",
      min: priceMin,
      max: priceMax,
      reversedStacks: false, // keep the invisible "Floor" series at the bottom of the stack
      title: { text: "Price (USD)", style: { color: t.inkSoft, fontSize: "16px" } },
      gridLineColor: t.grid,
      lineColor: t.inkSoft,
      labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    },
    {
      // Volume pane — bottom 25%, a 5% gap separates it from the price pane
      top: "75%",
      height: "25%",
      offset: 0,
      min: 0,
      title: { text: VOLUME, style: { color: t.inkSoft, fontSize: "16px" } },
      gridLineColor: t.grid,
      lineColor: t.inkSoft,
      labels: {
        style: { color: t.inkSoft, fontSize: "14px" },
        formatter() {
          return this.value >= 1000000
            ? Highcharts.numberFormat(this.value / 1000000, 1).replace(/\.0$/, "") + "M"
            : Highcharts.numberFormat(this.value / 1000, 0) + "k";
        },
      },
    },
  ],
  legend: {
    enabled: true,
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
    symbolRadius: 6,
    itemDistance: 24,
    padding: 12,
  },
  tooltip: {
    shared: true,
    outside: false,
    formatter: function () {
      const bodyPoint = this.points && this.points.find((p) => p.series.name === "Body");
      if (!bodyPoint) return false;
      const c = bodyPoint.point.custom;
      const volumePoint = this.points.find((p) => p.series.name === VOLUME);
      let html =
        `<b>${Highcharts.dateFormat("%b %e, %Y", c.time)}</b><br/>` +
        `${OPEN}: ${c[OPEN].toFixed(2)}<br/>${HIGH}: ${c[HIGH].toFixed(2)}<br/>` +
        `${LOW}: ${c[LOW].toFixed(2)}<br/>${CLOSE}: ${c[CLOSE].toFixed(2)}`;
      if (volumePoint) html += `<br/>${VOLUME}: ${Highcharts.numberFormat(volumePoint.y, 0)}`;
      return html;
    },
  },
  plotOptions: {
    series: { animation: false },
    column: { borderRadius: 0, animation: false, grouping: false }, // centre every bar on its date so wicks run through the bodies
  },
  series: [
    {
      name: "Floor",
      data: floorData,
      yAxis: 0,
      stacking: "normal",
      stack: "price",
      pointWidth: candleWidth,
      color: "transparent",
      borderWidth: 0,
      enableMouseTracking: false,
      showInLegend: false,
    },
    {
      type: "line",
      name: "Wicks (up)",
      data: wicks(true),
      yAxis: 0,
      color: upColor,
      lineWidth: 1.5,
      marker: { enabled: false },
      states: { inactive: { opacity: 1 } }, // wicks keep full strength while a day is hovered
      enableMouseTracking: false,
      showInLegend: false,
    },
    {
      type: "line",
      name: "Wicks (down)",
      data: wicks(false),
      yAxis: 0,
      color: downColor,
      lineWidth: 1.5,
      marker: { enabled: false },
      states: { inactive: { opacity: 1 } },
      enableMouseTracking: false,
      showInLegend: false,
    },
    {
      name: "Body",
      data: bodyData,
      yAxis: 0,
      stacking: "normal",
      stack: "price",
      pointWidth: candleWidth,
      borderColor: t.pageBg,
      borderWidth: 1,
      showInLegend: false,
    },
    {
      name: VOLUME,
      data: volumeData,
      yAxis: 1,
      pointWidth: candleWidth,
      borderWidth: 0,
      showInLegend: false,
    },
    {
      name: "Bullish (Close ≥ Open)",
      data: [],
      color: upColor,
      showInLegend: true,
    },
    {
      name: "Bearish (Close < Open)",
      data: [],
      color: downColor,
      showInLegend: true,
    },
  ],
});
