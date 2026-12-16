// anyplot.ai
// subplot-grid: Subplot Grid Layout
// Library: echarts 6.1.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-09

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const DAY = "Trading day"; // role: x
const CLOSE = "Closing price ($)"; // role: y
const VOLUME = "Volume (shares)"; // role: y
const RETURN = "Daily return (%)"; // role: y

// Mulberry32 PRNG: the browser has no seeded Math.random(), so a tiny
// fixed-seed generator keeps the 60 trading days deterministic.
function mulberry32(seed) {
  return () => {
    seed = (seed + 0x6d2b79f5) | 0;
    let x = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    x = (x + Math.imul(x ^ (x >>> 7), 61 | x)) ^ x;
    return ((x ^ (x >>> 14)) >>> 0) / 4294967296;
  };
}
const rand = mulberry32(42);
let price = 150;

// Data: replace this block with your own records, one object per row
const data = Array.from({ length: 60 }, (_, i) => {
  const changePct = (rand() - 0.5) * 4; // daily move in [-2%, +2%]
  price *= 1 + changePct / 100;
  const baseVolume = 500000 + rand() * 1500000;
  return {
    [DAY]: new Date(Date.UTC(2024, 0, 2 + i)).toISOString().slice(0, 10),
    [CLOSE]: Math.round(price * 100) / 100,
    [VOLUME]: Math.round(baseVolume + Math.abs(changePct) * 400000), // big moves trade heavier
    [RETURN]: Math.round(changePct * 100) / 100,
  };
});

// Plot: reads only data and the constants above
const days = data.map((d) => d[DAY]);
const utcLabel = (v) => {
  const d = new Date(v);
  return `${d.getUTCMonth() + 1}/${d.getUTCDate()}`;
};

// Histogram of daily returns: 10 equal-width bins, labelled by bin centre.
const returns = data.map((d) => d[RETURN]).filter((v) => v != null);
const BIN_COUNT = 10;
const minReturn = Math.min(...returns);
const binWidth = (Math.max(...returns) - minReturn) / BIN_COUNT || 1;
const binCenters = Array.from({ length: BIN_COUNT }, (_, i) => minReturn + (i + 0.5) * binWidth);
const binCounts = new Array(BIN_COUNT).fill(0);
returns.forEach((r) => {
  binCounts[Math.min(BIN_COUNT - 1, Math.floor((r - minReturn) / binWidth))]++;
});
const binData = binCounts.map((count, i) => ({
  value: count,
  // Semantic exception: gain -> green, loss -> red (finance convention).
  itemStyle: { color: binCenters[i] >= 0 ? t.palette[0] : t.palette[4] },
}));

// Volume-vs-return scatter points, volume in millions.
const scatterPoints = data.filter((d) => d[VOLUME] != null && d[RETURN] != null).map((d) => [d[VOLUME] / 1e6, d[RETURN]]);

const chart = echarts.init(document.getElementById("container"));

// 2x2 grid with fixed (label-free) plot areas, so every plot area lines up
// along its row and column; axis labels and names sit outside the areas.
const COL_LEFT = { left: "9%", width: "38%" };
const COL_RIGHT = { left: "58%", width: "38%" };
const ROW_TOP = { top: "15%", height: "29%" };
const ROW_BOTTOM = { top: "61%", height: "29%" };
const cellTitle = (text, col, top) => ({
  text,
  left: col.left,
  top,
  textStyle: { color: t.ink, fontSize: 18, fontWeight: "normal" },
});
const axisStyle = {
  axisLabel: { color: t.inkSoft, fontSize: 14 },
  axisLine: { lineStyle: { color: t.inkSoft } },
};
const nameStyle = { color: t.ink, fontSize: 16 };
const xName = (name, gap = 38) => ({ name, nameLocation: "middle", nameGap: gap, nameTextStyle: nameStyle });
const yName = (name, gap = 62) => ({ name, nameLocation: "middle", nameGap: gap, nameTextStyle: nameStyle });

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  textStyle: { color: t.inkSoft },
  tooltip: { trigger: "axis" },
  title: [
    {
      text: "subplot-grid · javascript · echarts · anyplot.ai",
      left: "center",
      top: "2%",
      textStyle: { color: t.ink, fontSize: 22, fontWeight: 500 },
    },
    cellTitle("Closing Price", COL_LEFT, "9%"),
    cellTitle("Daily Volume", COL_RIGHT, "9%"),
    cellTitle("Daily Returns Distribution", COL_LEFT, "55%"),
    cellTitle("Volume vs. Return", COL_RIGHT, "55%"),
  ],
  grid: [
    { ...COL_LEFT, ...ROW_TOP }, // 0: price line
    { ...COL_RIGHT, ...ROW_TOP }, // 1: volume bars
    { ...COL_LEFT, ...ROW_BOTTOM }, // 2: returns histogram
    { ...COL_RIGHT, ...ROW_BOTTOM }, // 3: volume-vs-return scatter
  ],
  xAxis: [
    {
      gridIndex: 0,
      type: "category",
      data: days,
      boundaryGap: false,
      ...axisStyle,
      axisLabel: { ...axisStyle.axisLabel, interval: 9, formatter: utcLabel },
      splitLine: { show: false },
      ...xName("Date (2024)"),
    },
    {
      gridIndex: 1,
      type: "category",
      data: days,
      ...axisStyle,
      axisLabel: { ...axisStyle.axisLabel, interval: 9, formatter: utcLabel },
      splitLine: { show: false },
      ...xName("Date (2024)"),
    },
    {
      gridIndex: 2,
      type: "category",
      data: binCenters.map((c) => c.toFixed(1)),
      ...axisStyle,
      axisTick: { alignWithLabel: true },
      splitLine: { show: false },
      ...xName(RETURN),
    },
    {
      gridIndex: 3,
      type: "value",
      scale: true,
      ...axisStyle,
      splitLine: { lineStyle: { color: t.grid } },
      ...xName("Volume (M shares)"),
    },
  ],
  yAxis: [
    {
      gridIndex: 0,
      type: "value",
      scale: true,
      ...axisStyle,
      axisLabel: { ...axisStyle.axisLabel, formatter: "${value}" },
      splitLine: { lineStyle: { color: t.grid } },
      ...yName("Close price ($)"),
    },
    {
      gridIndex: 1,
      type: "value",
      ...axisStyle,
      axisLabel: { ...axisStyle.axisLabel, formatter: (v) => `${(v / 1e6).toFixed(1)}M` },
      splitLine: { lineStyle: { color: t.grid } },
      ...yName("Volume (M shares)"),
    },
    {
      gridIndex: 2,
      type: "value",
      ...axisStyle,
      splitLine: { lineStyle: { color: t.grid } },
      ...yName("Number of days"),
    },
    {
      gridIndex: 3,
      type: "value",
      ...axisStyle,
      axisLabel: { ...axisStyle.axisLabel, formatter: "{value}%" },
      splitLine: { lineStyle: { color: t.grid } },
      ...yName(RETURN),
    },
  ],
  series: [
    {
      name: "Close price",
      type: "line",
      xAxisIndex: 0,
      yAxisIndex: 0,
      data: data.map((d) => d[CLOSE]),
      showSymbol: false,
      lineStyle: { width: 3, color: t.palette[0] },
      areaStyle: { color: t.palette[0], opacity: 0.08 },
    },
    {
      name: "Volume",
      type: "bar",
      xAxisIndex: 1,
      yAxisIndex: 1,
      data: data.map((d) => d[VOLUME]),
      itemStyle: { color: t.palette[2] },
      barMaxWidth: 10,
    },
    {
      name: "Return frequency",
      type: "bar",
      xAxisIndex: 2,
      yAxisIndex: 2,
      data: binData,
      barCategoryGap: "8%",
    },
    {
      name: "Volume vs. return",
      type: "scatter",
      xAxisIndex: 3,
      yAxisIndex: 3,
      data: scatterPoints,
      symbolSize: 12,
      itemStyle: { color: t.palette[5], opacity: 0.8 },
    },
  ],
});
