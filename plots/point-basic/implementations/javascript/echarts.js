// anyplot.ai
// point-basic: Point Estimate Plot
// Library: echarts 6.1.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-05

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const PROGRAM = "Program";  // role: category
const ESTIMATE = "Score improvement (points)";  // role: estimate
const LOWER = "Lower 95% bound";  // role: lower_bound
const UPPER = "Upper 95% bound";  // role: upper_bound

// Data: average test-score improvement attributed to eight tutoring programs,
// each with a 95% confidence interval from a randomized evaluation
const data = [
  { [PROGRAM]: "Test Prep Course", [ESTIMATE]: 6.0, [LOWER]: 4.8, [UPPER]: 7.2 },
  { [PROGRAM]: "Group Workshops", [ESTIMATE]: 3.1, [LOWER]: 1.2, [UPPER]: 5.0 },
  { [PROGRAM]: "Homework Support", [ESTIMATE]: 2.4, [LOWER]: 0.6, [UPPER]: 4.2 },
  { [PROGRAM]: "Online Modules", [ESTIMATE]: 1.5, [LOWER]: -0.3, [UPPER]: 3.3 },
  { [PROGRAM]: "Peer Tutoring", [ESTIMATE]: 4.2, [LOWER]: 2.8, [UPPER]: 5.6 },
  { [PROGRAM]: "After-School Program", [ESTIMATE]: 5.8, [LOWER]: 4.5, [UPPER]: 7.1 },
  { [PROGRAM]: "Summer Intensive", [ESTIMATE]: 7.2, [LOWER]: 5.9, [UPPER]: 8.5 },
  { [PROGRAM]: "1-on-1 Coaching", [ESTIMATE]: 8.6, [LOWER]: 7.1, [UPPER]: 10.1 },
];

// Plot: reads only data and the constants above
// Rank by estimate (descending) so the strongest program reads first from the top.
const ranked = [...data].sort((a, b) => b[ESTIMATE] - a[ESTIMATE]);
const programs = ranked.map((d) => d[PROGRAM]);
const rows = ranked.map((d, i) => [i, d[LOWER], d[UPPER]]);
const points = ranked.map((d, i) => [d[ESTIMATE], i]);

// --- Custom renderer: error bar with caps -----------------------------------
function renderErrorBar(params, api) {
  const categoryIndex = api.value(0);
  const lowPt = api.coord([api.value(1), categoryIndex]);
  const highPt = api.coord([api.value(2), categoryIndex]);
  const capHalf = 10;
  const style = { stroke: t.inkSoft, lineWidth: 2.5 };
  return {
    type: "group",
    children: [
      { type: "line", shape: { x1: lowPt[0], y1: lowPt[1], x2: highPt[0], y2: highPt[1] }, style },
      { type: "line", shape: { x1: lowPt[0], y1: lowPt[1] - capHalf, x2: lowPt[0], y2: lowPt[1] + capHalf }, style },
      { type: "line", shape: { x1: highPt[0], y1: highPt[1] - capHalf, x2: highPt[0], y2: highPt[1] + capHalf }, style },
    ],
  };
}

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: "point-basic · javascript · echarts · anyplot.ai",
    left: "center",
    textStyle: { color: t.ink, fontSize: 22 },
  },
  grid: { left: 260, right: 80, top: 110, bottom: 90 },
  xAxis: {
    type: "value",
    name: ESTIMATE,
    nameLocation: "middle",
    nameGap: 44,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { lineStyle: { color: t.grid } },
  },
  yAxis: {
    type: "category",
    data: programs,
    inverse: true,
    axisLabel: {
      color: t.inkSoft,
      fontSize: 14,
    },
    axisLine: { show: false },
    axisTick: { show: false },
    splitLine: { show: false },
  },
  series: [
    {
      type: "custom",
      renderItem: renderErrorBar,
      encode: { x: [1, 2], y: 0 },
      data: rows,
      clip: true,
      z: 2,
    },
    {
      type: "scatter",
      data: points,
      symbolSize: 18,
      itemStyle: { color: t.palette[0] },
      z: 3,
      markLine: {
        silent: true,
        symbol: "none",
        lineStyle: { color: t.inkSoft, type: "dashed", width: 1.5 },
        label: { show: false },
        data: [{ xAxis: 0 }],
      },
    },
  ],
});
