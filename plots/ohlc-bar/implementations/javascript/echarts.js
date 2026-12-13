// anyplot.ai
// ohlc-bar: OHLC Bar Chart
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;
const UP_COLOR = t.palette[0]; // #009E73 Imprint position 1 — profit/up semantic
const DOWN_COLOR = t.palette[4]; // #AE3030 matte red — loss/down semantic

// Columns: set these to your data's column names
const DATE = "Date"; // role: date
const OPEN = "Open"; // role: open
const HIGH = "High"; // role: high
const LOW = "Low"; // role: low
const CLOSE = "Close"; // role: close

// Data: replace this block with your own records, one object per row
// (for example 45 trading days of a fictional stock, dates as ISO strings)
const data = (() => {
  let s = 42;
  const rand = () => {
    s = (s * 1103515245 + 12345) & 0x7fffffff;
    return s / 0x7fffffff;
  };
  const rows = [];
  const day = new Date(Date.UTC(2024, 0, 2)); // Tue Jan 2 2024
  let lastClose = 182;
  while (rows.length < 45) {
    const weekday = day.getUTCDay();
    if (weekday !== 0 && weekday !== 6) {
      const open = lastClose + (rand() - 0.5) * 3;
      const close = open + (rand() - 0.47) * 6; // slight upward drift
      const high = Math.max(open, close) + rand() * 2.6;
      const low = Math.min(open, close) - rand() * 2.6;
      rows.push({
        [DATE]: day.toISOString().slice(0, 10),
        [OPEN]: +open.toFixed(2),
        [HIGH]: +high.toFixed(2),
        [LOW]: +low.toFixed(2),
        [CLOSE]: +close.toFixed(2),
      });
      lastClose = close;
    }
    day.setUTCDate(day.getUTCDate() + 1);
  }
  return rows;
})();

// Plot: reads only data and the constants above
const dateLabels = data.map((d) =>
  new Date(d[DATE]).toLocaleDateString("en-US", { month: "short", day: "numeric", timeZone: "UTC" }),
);
const ohlcRows = data.map((d, i) => [i, d[OPEN], d[HIGH], d[LOW], d[CLOSE]]);

// Steepest single-day move for the storytelling callout
let extremeIndex = 0;
let extremeMove = 0;
data.forEach((d, i) => {
  const move = d[CLOSE] - d[OPEN];
  if (Math.abs(move) > Math.abs(extremeMove)) {
    extremeMove = move;
    extremeIndex = i;
  }
});

// --- Custom render: I-beam OHLC bars ----------------------------------------
// Bearish bars use a dashed stroke in addition to red, so the up/down signal
// survives for red-green color-vision-deficient viewers, not just via hue.
function renderOhlcBar(params, api) {
  const xIndex = api.value(0);
  const openPoint = api.coord([xIndex, api.value(1)]);
  const highPoint = api.coord([xIndex, api.value(2)]);
  const lowPoint = api.coord([xIndex, api.value(3)]);
  const closePoint = api.coord([xIndex, api.value(4)]);
  const tickLength = api.size([1, 0])[0] * 0.32;
  const isUp = api.value(4) >= api.value(1);
  // Ticks stay solid (they are short); only the high-low line carries the dash
  const tickStyle = { stroke: isUp ? UP_COLOR : DOWN_COLOR, lineWidth: 2.6 };
  const lineStyle = isUp ? tickStyle : { ...tickStyle, lineDash: [6, 3] };

  return {
    type: "group",
    children: [
      {
        type: "line",
        shape: { x1: highPoint[0], y1: highPoint[1], x2: lowPoint[0], y2: lowPoint[1] },
        style: lineStyle,
      },
      {
        type: "line",
        shape: { x1: openPoint[0] - tickLength, y1: openPoint[1], x2: openPoint[0], y2: openPoint[1] },
        style: tickStyle,
      },
      {
        type: "line",
        shape: { x1: closePoint[0], y1: closePoint[1], x2: closePoint[0] + tickLength, y2: closePoint[1] },
        style: tickStyle,
      },
    ],
  };
}

// --- Init + option -----------------------------------------------------------
const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: "Aurora Robotics · ohlc-bar · javascript · echarts · anyplot.ai",
    left: "center",
    top: 24,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: 500 },
  },
  legend: {
    data: ["Bullish (close > open)", "Bearish (close < open)"],
    top: 78,
    textStyle: { color: t.inkSoft, fontSize: 16 },
    itemWidth: 26,
    itemHeight: 3,
  },
  grid: { left: 130, right: 60, top: 150, bottom: 110 },
  xAxis: {
    type: "category",
    data: dateLabels,
    boundaryGap: true,
    axisLabel: { color: t.inkSoft, fontSize: 14, interval: 3 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: false },
  },
  yAxis: {
    type: "value",
    scale: true,
    name: "Price (USD)",
    nameLocation: "middle",
    nameGap: 44,
    nameRotate: 90,
    nameTextStyle: { color: t.inkSoft, fontSize: 14 },
    axisLabel: { color: t.inkSoft, fontSize: 14, formatter: (v) => `$${v}` },
    axisLine: { show: false },
    splitLine: { lineStyle: { color: t.grid } },
  },
  series: [
    {
      name: "Bullish (close > open)",
      type: "line",
      data: [],
      symbol: "none",
      itemStyle: { color: UP_COLOR },
      lineStyle: { color: UP_COLOR, width: 2.6 },
    },
    {
      name: "Bearish (close < open)",
      type: "line",
      data: [],
      symbol: "none",
      itemStyle: { color: DOWN_COLOR },
      lineStyle: { color: DOWN_COLOR, width: 2.6, type: "dashed" },
    },
    {
      name: "OHLC",
      type: "custom",
      renderItem: renderOhlcBar,
      encode: { x: 0, y: [1, 2, 3, 4] },
      data: ohlcRows,
    },
  ],
});

// --- Storytelling callout: annotate the steepest single-day move -----------
const extremeRow = ohlcRows[extremeIndex];
const anchorPrice = extremeMove >= 0 ? extremeRow[2] : extremeRow[3]; // high : low
const anchorPixel = chart.convertToPixel({ xAxisIndex: 0, yAxisIndex: 0 }, [
  dateLabels[extremeIndex],
  anchorPrice,
]);
const calloutLabel =
  extremeMove >= 0
    ? `Steepest rally: +$${extremeMove.toFixed(2)}`
    : `Steepest drawdown: -$${Math.abs(extremeMove).toFixed(2)}`;
const labelOffset = extremeMove >= 0 ? -72 : 72;
const labelY = anchorPixel[1] + labelOffset;

chart.setOption({
  graphic: {
    elements: [
      {
        type: "group",
        children: [
          {
            type: "line",
            shape: {
              x1: anchorPixel[0],
              y1: anchorPixel[1],
              x2: anchorPixel[0],
              y2: labelY + (extremeMove >= 0 ? 14 : -14),
            },
            style: { stroke: t.inkSoft, lineWidth: 1 },
          },
          {
            type: "text",
            x: anchorPixel[0],
            y: labelY,
            style: {
              text: calloutLabel,
              fill: t.ink,
              font: "600 13px sans-serif",
              textAlign: "center",
              textVerticalAlign: extremeMove >= 0 ? "bottom" : "top",
            },
          },
        ],
      },
    ],
  },
});
