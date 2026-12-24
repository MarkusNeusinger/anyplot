// anyplot.ai
// line-zoomed-inset: Line Plot with a Zoomed Inset of a Marked Region
// Library: echarts 6.1.0 | JavaScript 22.24.0
// Quality: 88/100 | Created: 2026-12-24
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;
const FRAME_TONE = t.theme === "light" ? "#6B6A63" : "#A8A79F"; // Imprint "muted" anchor

// Constants: the magnified window, its start and end on x and on y
const X_START = 20.6;
const X_END = 22.4;
const Y_START = -1.1;
const Y_END = -0.75;

// Columns: set these to your data's column names
const HOURS = "Time since start of record (h)"; // role: x
const LEVEL = "Water level above mean sea level (m)"; // role: y
const SOURCE = "Series"; // role: series

// Data: replace this block with your own records, one object per row
const data = (() => {
  let seed = 42;
  const rand = () => {
    seed = (seed * 1664525 + 1013904223) >>> 0;
    return seed / 4294967296;
  };
  const jumpAt = 20.9; // a pressure jump starts a harbor seiche at low tide
  const rows = [];
  const observed = [];
  for (let minute = 0; minute <= 1800; minute++) {
    const h = minute / 60;
    const tide = 0.95 * Math.cos((2 * Math.PI * (h - 3.2)) / 12.42) + 0.22 * Math.cos((2 * Math.PI * (h - 1.0)) / 12.0);
    const dt = h - jumpAt;
    const seiche = dt > 0 ? 0.13 * Math.exp(-dt / 0.9) * Math.sin((2 * Math.PI * dt) / (21 / 60)) : 0;
    const level = tide + 0.04 + seiche + (rand() - 0.5) * 0.016;
    rows.push({ [HOURS]: +h.toFixed(4), [LEVEL]: +tide.toFixed(4), [SOURCE]: "Predicted tide" });
    observed.push({ [HOURS]: +h.toFixed(4), [LEVEL]: +level.toFixed(4), [SOURCE]: "Observed" });
  }
  return [...observed, ...rows];
})();

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[HOURS] != null && d[LEVEL] != null && d[SOURCE] != null);
const groups = [...new Set(rows.map((d) => d[SOURCE]))];
const xs = rows.map((d) => d[HOURS]);
const ys = rows.map((d) => d[LEVEL]);
const xLo = Math.min(...xs, X_START);
const xHi = Math.max(...xs, X_END);
const xPad = 0.01 * (xHi - xLo);
const xMin = X_START <= Math.min(...xs) ? xLo - xPad : xLo;
const xMax = X_END >= Math.max(...xs) ? xHi + xPad : xHi;
const dataBottom = Math.min(...ys, Y_START);
const dataTop = Math.max(...ys, Y_END);
const yMin = dataBottom - 0.04 * (dataTop - dataBottom);
// the data keeps the lower 52 % of the plot; the room above holds the inset
const yMax = yMin + (dataTop - yMin) / 0.52;

const chart = echarts.init(document.getElementById("container"));
const W = chart.getWidth();
const H = chart.getHeight();
const main = { left: 110, right: 50, top: 100, bottom: 80 };
const plotW = W - main.left - main.right;
const plotH = H - main.top - main.bottom;
const inset = { width: 0.44 * plotW, height: 0.36 * plotH, top: main.top + 40 };
const frameCenter = main.left + (((X_START + X_END) / 2 - xMin) / (xMax - xMin)) * plotW;
inset.left = Math.min(Math.max(frameCenter - inset.width / 2, main.left + 70), W - main.right - inset.width - 20);

const lineStyles = ["solid", "dashed", "dotted", [12, 6, 2, 6]];
const seriesFor = (axis) =>
  groups.map((g, i) => ({
    type: "line",
    name: g,
    xAxisIndex: axis,
    yAxisIndex: axis,
    data: rows.filter((d) => d[SOURCE] === g).map((d) => [d[HOURS], d[LEVEL]]),
    symbol: "none",
    clip: true,
    z: axis === 0 ? 2 : 6,
    lineStyle: { width: 2.5, color: t.palette[i], type: lineStyles[i % lineStyles.length] },
    itemStyle: { color: t.palette[i] },
  }));

const axisCommon = {
  type: "value",
  axisLabel: { color: t.inkSoft, fontSize: 14 },
  axisLine: { show: true, onZero: false, lineStyle: { color: t.inkSoft } },
  axisTick: { show: false },
};

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "Harbor Seiche · line-zoomed-inset · javascript · echarts · anyplot.ai",
    left: "center",
    top: 18,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: "normal" },
  },
  legend: {
    data: groups,
    top: 56,
    right: main.right,
    itemWidth: 34,
    itemStyle: { opacity: 0 },
    textStyle: { color: t.ink, fontSize: 16 },
  },
  grid: [
    { ...main, show: false },
    {
      left: inset.left,
      top: inset.top,
      width: inset.width,
      height: inset.height,
      show: true,
      backgroundColor: t.pageBg,
      borderColor: FRAME_TONE,
      borderWidth: 1.5,
      z: 4,
    },
  ],
  xAxis: [
    {
      ...axisCommon,
      gridIndex: 0,
      min: xMin,
      max: xMax,
      name: HOURS,
      nameLocation: "middle",
      nameGap: 40,
      nameTextStyle: { color: t.ink, fontSize: 16 },
      splitLine: { show: false },
    },
    {
      ...axisCommon,
      gridIndex: 1,
      min: X_START,
      max: X_END,
      position: "top",
      z: 5,
      axisLine: { show: false },
      axisLabel: { color: t.inkSoft, fontSize: 14, showMinLabel: false, showMaxLabel: false },
      splitLine: { show: false },
    },
  ],
  yAxis: [
    {
      ...axisCommon,
      gridIndex: 0,
      min: yMin,
      max: yMax,
      name: LEVEL,
      nameLocation: "middle",
      nameGap: 70,
      nameTextStyle: { color: t.ink, fontSize: 16 },
      splitNumber: 10,
      axisLabel: {
        color: t.inkSoft,
        fontSize: 14,
        showMinLabel: false,
        formatter: (v) => (v > dataTop ? "" : v.toFixed(1)),
      },
      splitLine: { lineStyle: { color: t.grid } },
    },
    {
      ...axisCommon,
      gridIndex: 1,
      min: Y_START,
      max: Y_END,
      z: 5,
      axisLine: { show: false },
      axisLabel: {
        color: t.inkSoft,
        fontSize: 14,
        showMinLabel: false,
        showMaxLabel: false,
        formatter: (v) => v.toFixed(2),
      },
      splitLine: { lineStyle: { color: t.grid } },
    },
  ],
  series: [
    ...seriesFor(0),
    ...seriesFor(1),
    {
      type: "line",
      name: "Zoom window",
      xAxisIndex: 0,
      yAxisIndex: 0,
      data: [
        [X_START, Y_START],
        [X_END, Y_START],
        [X_END, Y_END],
        [X_START, Y_END],
        [X_START, Y_START],
      ],
      showSymbol: false,
      silent: true,
      z: 3,
      lineStyle: { width: 1.5, color: FRAME_TONE },
    },
  ],
});

// Connectors: from the frame's lower corners to the inset's matching lower corners
const [frameLeft, frameBottom] = chart.convertToPixel({ xAxisIndex: 0, yAxisIndex: 0 }, [X_START, Y_START]);
const [frameRight] = chart.convertToPixel({ xAxisIndex: 0, yAxisIndex: 0 }, [X_END, Y_START]);
const insetBottom = inset.top + inset.height;
chart.setOption({
  graphic: [
    [frameLeft, inset.left],
    [frameRight, inset.left + inset.width],
  ].map(([fx, ix]) => ({
    type: "line",
    silent: true,
    z: 3,
    shape: { x1: fx, y1: frameBottom, x2: ix, y2: insetBottom },
    style: { stroke: FRAME_TONE, lineWidth: 1.2 },
  })),
});
