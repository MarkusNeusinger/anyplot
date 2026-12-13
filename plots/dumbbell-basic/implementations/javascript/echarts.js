// anyplot.ai
// dumbbell-basic: Basic Dumbbell Chart
// Library: echarts 5.5.1 | JavaScript 22.23.0
// Quality: pending | Created: 2026-06-30
//# anyplot-orientation: landscape

const tokens = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const DEPARTMENT = "Department"; // role: category
const BEFORE = "Before"; // role: start_value
const AFTER = "After"; // role: end_value

// Data: department efficiency scores (0-100) before/after digital transformation
const data = [
  { [DEPARTMENT]: "Legal", [BEFORE]: 74, [AFTER]: 71 },
  { [DEPARTMENT]: "Finance", [BEFORE]: 73, [AFTER]: 70 },
  { [DEPARTMENT]: "Operations", [BEFORE]: 70, [AFTER]: 85 },
  { [DEPARTMENT]: "HR", [BEFORE]: 61, [AFTER]: 78 },
  { [DEPARTMENT]: "Logistics", [BEFORE]: 69, [AFTER]: 86 },
  { [DEPARTMENT]: "R&D", [BEFORE]: 64, [AFTER]: 83 },
  { [DEPARTMENT]: "Marketing", [BEFORE]: 55, [AFTER]: 79 },
  { [DEPARTMENT]: "IT", [BEFORE]: 67, [AFTER]: 91 },
  { [DEPARTMENT]: "Engineering", [BEFORE]: 62, [AFTER]: 88 },
  { [DEPARTMENT]: "Sales", [BEFORE]: 58, [AFTER]: 84 },
];

// Plot: sorted ascending by change, so the largest gain lands at the top
const rows = data
  .filter((d) => d[BEFORE] != null && d[AFTER] != null)
  .sort((a, b) => a[AFTER] - a[BEFORE] - (b[AFTER] - b[BEFORE]));
const departments = rows.map((d) => d[DEPARTMENT]);
const allValues = rows.flatMap((d) => [d[BEFORE], d[AFTER]]);
const axisMin = Math.floor((Math.min(...allValues) - 5) / 10) * 10;
const axisMax = Math.ceil((Math.max(...allValues) + 8) / 10) * 10;

const titleText = "Digital Transformation · dumbbell-basic · javascript · echarts · anyplot.ai";
const titleFontSize = Math.round(22 * Math.min(1, 67 / titleText.length));

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  color: tokens.palette,
  backgroundColor: "transparent",
  title: {
    text: titleText,
    left: "center",
    top: 20,
    textStyle: { color: tokens.ink, fontSize: titleFontSize, fontWeight: "500" },
  },
  legend: {
    data: [
      { name: BEFORE, icon: "circle", itemStyle: { color: tokens.palette[0] } },
      { name: AFTER, icon: "circle", itemStyle: { color: tokens.palette[1] } },
    ],
    top: 58,
    left: "center",
    itemGap: 32,
    itemWidth: 14,
    itemHeight: 14,
    textStyle: { color: tokens.inkSoft, fontSize: 15 },
  },
  tooltip: {
    trigger: "item",
    backgroundColor: tokens.elevatedBg,
    borderColor: tokens.grid,
    textStyle: { color: tokens.ink, fontSize: 13 },
  },
  grid: { left: 130, right: 90, top: 100, bottom: 70 },
  xAxis: {
    type: "value",
    min: axisMin,
    max: axisMax,
    name: "Efficiency Score",
    nameLocation: "middle",
    nameGap: 42,
    nameTextStyle: { color: tokens.inkSoft, fontSize: 15 },
    axisLabel: { color: tokens.inkSoft, fontSize: 14 },
    axisLine: { show: false },
    axisTick: { show: false },
    splitLine: { lineStyle: { color: tokens.grid } },
  },
  yAxis: {
    type: "category",
    data: departments,
    axisLabel: { color: tokens.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: tokens.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: false },
  },
  series: [
    // Thin, subtle connector spanning exactly the gap between the two dots
    {
      type: "custom",
      name: "_connector",
      renderItem: function (params, api) {
        const s = api.coord([api.value(0), params.dataIndex]);
        const e = api.coord([api.value(1), params.dataIndex]);
        return {
          type: "line",
          shape: { x1: s[0], y1: s[1], x2: e[0], y2: e[1] },
          style: { stroke: tokens.inkSoft, lineWidth: 2, opacity: 0.55 },
        };
      },
      data: rows.map((d) => [d[BEFORE], d[AFTER]]),
      encode: { x: [0, 1] },
      z: 1,
      silent: true,
    },
    {
      type: "scatter",
      name: BEFORE,
      data: rows.map((d) => [d[BEFORE], d[DEPARTMENT]]),
      symbolSize: 20,
      itemStyle: { color: tokens.palette[0] },
      z: 2,
    },
    // Plain change labels to the right of each end dot
    {
      type: "scatter",
      name: AFTER,
      // a decline puts the end dot left of the start dot, so its label goes left, off the connector
      data: rows.map((d) => ({
        value: [d[AFTER], d[DEPARTMENT]],
        label: { position: d[AFTER] >= d[BEFORE] ? "right" : "left" },
      })),
      symbolSize: 20,
      itemStyle: { color: tokens.palette[1] },
      label: {
        show: true,
        position: "right",
        formatter: function (p) {
          const delta = rows[p.dataIndex][AFTER] - rows[p.dataIndex][BEFORE];
          return (delta >= 0 ? "+" : "−") + Math.abs(delta);
        },
        color: tokens.inkSoft,
        fontSize: 14,
      },
      z: 2,
    },
  ],
});
