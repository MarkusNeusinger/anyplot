// anyplot.ai
// errorbar-asymmetric: Asymmetric Error Bars Plot
// Library: echarts 6.1.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-05

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const QUARTER = "Forecast quarter";  // role: x
const GROWTH = "Revenue growth (%)";  // role: y
const ERR_LOWER = "Downside error (pp)";  // role: error_lower
const ERR_UPPER = "Upside error (pp)";  // role: error_upper

// Data: replace this block with your own records, one object per row.
// Quarterly revenue-growth forecast. Upside potential grows every quarter
// (planned product launches expand the ceiling), while downside risk spikes
// in Q3 (a flagged supply-chain risk) before easing back, so the total
// interval widens unevenly and Q3's low bound dips below 0%.
const data = [
  { [QUARTER]: "Q1", [GROWTH]: 3.2, [ERR_LOWER]: 1.5, [ERR_UPPER]: 0.8 },
  { [QUARTER]: "Q2", [GROWTH]: 4.1, [ERR_LOWER]: 2.0, [ERR_UPPER]: 1.0 },
  { [QUARTER]: "Q3", [GROWTH]: 2.8, [ERR_LOWER]: 3.2, [ERR_UPPER]: 1.2 },
  { [QUARTER]: "Q4", [GROWTH]: 5.5, [ERR_LOWER]: 1.8, [ERR_UPPER]: 2.5 },
  { [QUARTER]: "Q5", [GROWTH]: 4.7, [ERR_LOWER]: 2.5, [ERR_UPPER]: 3.5 },
  { [QUARTER]: "Q6", [GROWTH]: 6.0, [ERR_LOWER]: 3.0, [ERR_UPPER]: 4.0 },
];

// Plot: reads only data and the constants above
const quarters = data.map((d) => d[QUARTER]);
const forecast = data.map((d) => d[GROWTH]);
const rangeData = data.map((d, i) => [i, d[GROWTH] - d[ERR_LOWER], d[GROWTH] + d[ERR_UPPER]]);

// Total interval width per quarter drives the error bar's stroke weight, a
// redundant encoding so the widening-uncertainty trend reads at a glance.
const totalWidth = data.map((d) => d[ERR_LOWER] + d[ERR_UPPER]);
const minWidth = Math.min(...totalWidth);
const maxWidth = Math.max(...totalWidth);
const lineWidthFor = (i) =>
  2 + ((totalWidth[i] - minWidth) / (maxWidth - minWidth || 1)) * 2.5;

const brand = t.palette[0];

// --- Init -------------------------------------------------------------------
const chart = echarts.init(document.getElementById("container"));

// --- Render item for the asymmetric whisker (vertical line + end caps) -----
function renderErrorBar(params, api) {
  const xValue = api.value(0);
  const lowPoint = api.coord([xValue, api.value(1)]);
  const highPoint = api.coord([xValue, api.value(2)]);
  const halfWidth = api.size([1, 0])[0] * 0.15;
  const style = {
    stroke: brand,
    lineWidth: lineWidthFor(params.dataIndex),
    lineCap: "round",
  };

  return {
    type: "group",
    children: [
      {
        type: "line",
        shape: { x1: lowPoint[0], y1: lowPoint[1], x2: highPoint[0], y2: highPoint[1] },
        style,
      },
      {
        type: "line",
        shape: {
          x1: lowPoint[0] - halfWidth,
          y1: lowPoint[1],
          x2: lowPoint[0] + halfWidth,
          y2: lowPoint[1],
        },
        style,
      },
      {
        type: "line",
        shape: {
          x1: highPoint[0] - halfWidth,
          y1: highPoint[1],
          x2: highPoint[0] + halfWidth,
          y2: highPoint[1],
        },
        style,
      },
    ],
  };
}

// --- Option -----------------------------------------------------------------
chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: "errorbar-asymmetric · javascript · echarts · anyplot.ai",
    subtext: "Bars mark the 10th-90th percentile forecast range per quarter",
    left: "center",
    top: 24,
    textStyle: { color: t.ink, fontSize: 27, fontWeight: "bold" },
    subtextStyle: { color: t.inkSoft, fontSize: 15 },
  },
  legend: {
    icon: "roundRect",
    top: 112,
    data: ["10th-90th percentile range", "Point forecast"],
    textStyle: { color: t.inkSoft, fontSize: 16 },
  },
  grid: { left: 90, right: 60, top: 190, bottom: 80 },
  xAxis: {
    type: "category",
    data: quarters,
    name: QUARTER,
    nameLocation: "middle",
    nameGap: 40,
    nameTextStyle: { color: t.inkSoft, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { show: false },
  },
  yAxis: {
    type: "value",
    name: GROWTH,
    nameLocation: "middle",
    nameGap: 60,
    nameTextStyle: { color: t.inkSoft, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14, formatter: "{value}%" },
    axisLine: { show: false },
    splitLine: { lineStyle: { color: t.grid } },
  },
  series: [
    {
      name: "10th-90th percentile range",
      type: "custom",
      renderItem: renderErrorBar,
      itemStyle: { color: brand },
      encode: { x: 0, y: [1, 2] },
      data: rangeData,
      z: 2,
    },
    {
      name: "Point forecast",
      type: "scatter",
      data: forecast,
      symbolSize: 20,
      itemStyle: { color: brand, borderColor: t.pageBg, borderWidth: 3 },
      z: 3,
    },
  ],
});
