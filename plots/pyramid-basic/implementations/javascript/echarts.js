// anyplot.ai
// pyramid-basic: Basic Pyramid Chart
// Library: echarts 6.1.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-05

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const AGE_GROUP = "Age group"; // role: category
const MALE = "Male"; // role: value_left
const FEMALE = "Female"; // role: value_right

// Data: population by age group, thousands of residents
const data = [
  { [AGE_GROUP]: "0-9", [MALE]: 42, [FEMALE]: 40 },
  { [AGE_GROUP]: "10-19", [MALE]: 45, [FEMALE]: 43 },
  { [AGE_GROUP]: "20-29", [MALE]: 47, [FEMALE]: 45 },
  { [AGE_GROUP]: "30-39", [MALE]: 44, [FEMALE]: 43 },
  { [AGE_GROUP]: "40-49", [MALE]: 39, [FEMALE]: 40 },
  { [AGE_GROUP]: "50-59", [MALE]: 33, [FEMALE]: 36 },
  { [AGE_GROUP]: "60-69", [MALE]: 24, [FEMALE]: 29 },
  { [AGE_GROUP]: "70+", [MALE]: 15, [FEMALE]: 22 },
];

// Plot: reads only data and the constants above
const ageGroups = data.map((d) => d[AGE_GROUP]);
const values = data.flatMap((d) => [d[MALE], d[FEMALE]]).filter((v) => v != null);
// One symmetric scale for both sides, rounded up to the next 10
const axisMax = Math.ceil(Math.max(...values) / 10) * 10;

// The label column is 8% of the mount wide; labels are centered in it
const gutterWidth = window.ANYPLOT_SIZE.width * 0.08;

const chart = echarts.init(document.getElementById("container"));

// Three-grid layout: left bars (male) + centered label column (age groups) +
// right bars (female), so the shared category axis sits on the pyramid's
// central spine instead of on one outer edge.
const valueAxis = (gridIndex, inverse) => ({
  type: "value",
  gridIndex,
  inverse,
  min: 0,
  max: axisMax,
  name: "Population (thousands)",
  nameLocation: "middle",
  nameGap: 40,
  nameTextStyle: { color: t.inkSoft, fontSize: 13 },
  axisLabel: { color: t.inkSoft, fontSize: 14 },
  axisLine: { lineStyle: { color: t.grid, width: 1 } },
  splitLine: { lineStyle: { color: t.grid } },
});

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "pyramid-basic · javascript · echarts · anyplot.ai",
    left: "center",
    top: 30,
    textStyle: { color: t.ink, fontSize: 22 },
  },
  legend: {
    data: [MALE, FEMALE],
    top: 78,
    textStyle: { color: t.inkSoft, fontSize: 14 },
  },
  tooltip: {
    trigger: "axis",
    axisPointer: { type: "shadow" },
  },
  grid: [
    { left: "4%", width: "42%", top: 150, bottom: 120 },
    { left: "46%", width: "8%", top: 150, bottom: 120 },
    { left: "54%", width: "42%", top: 150, bottom: 120 },
  ],
  xAxis: [
    valueAxis(0, true),
    { type: "value", gridIndex: 1, min: 0, max: 1, show: false },
    valueAxis(2, false),
  ],
  yAxis: [
    { type: "category", gridIndex: 0, data: ageGroups, show: false },
    {
      type: "category",
      gridIndex: 1,
      data: ageGroups,
      position: "left",
      axisLine: { show: false },
      axisTick: { show: false },
      axisLabel: { color: t.ink, fontSize: 14, align: "center", margin: -gutterWidth / 2 },
    },
    { type: "category", gridIndex: 2, data: ageGroups, show: false },
  ],
  series: [
    {
      name: MALE,
      type: "bar",
      xAxisIndex: 0,
      yAxisIndex: 0,
      data: data.map((d) => d[MALE]),
      barWidth: "65%",
      itemStyle: { color: t.palette[0] },
    },
    {
      name: FEMALE,
      type: "bar",
      xAxisIndex: 2,
      yAxisIndex: 2,
      data: data.map((d) => d[FEMALE]),
      barWidth: "65%",
      itemStyle: { color: t.palette[1] },
    },
  ],
});
