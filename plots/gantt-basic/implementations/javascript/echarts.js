// anyplot.ai
// gantt-basic: Basic Gantt Chart
// Library: echarts 6.1.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-05

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const TASK = "Task"; // role: task
const CATEGORY = "Phase"; // role: category
const START = "Start"; // role: start
const END = "End"; // role: end

// Constants
const TODAY = "2026-09-05";

// Data: replace this block with your own records, one object per row
const data = [
  { [TASK]: "Requirements Gathering", [CATEGORY]: "Design", [START]: "2026-08-03", [END]: "2026-08-11" },
  { [TASK]: "UX Wireframes", [CATEGORY]: "Design", [START]: "2026-08-10", [END]: "2026-08-21" },
  { [TASK]: "Visual Design", [CATEGORY]: "Design", [START]: "2026-08-17", [END]: "2026-08-28" },
  { [TASK]: "Backend API", [CATEGORY]: "Development", [START]: "2026-08-24", [END]: "2026-09-25" },
  { [TASK]: "Database Migration", [CATEGORY]: "Development", [START]: "2026-08-31", [END]: "2026-09-11" },
  { [TASK]: "Frontend Build", [CATEGORY]: "Development", [START]: "2026-09-07", [END]: "2026-10-02" },
  { [TASK]: "Third-Party Integration", [CATEGORY]: "Development", [START]: "2026-09-14", [END]: "2026-09-30" },
  { [TASK]: "Unit Testing", [CATEGORY]: "Testing", [START]: "2026-09-21", [END]: "2026-10-09" },
  { [TASK]: "QA Regression", [CATEGORY]: "Testing", [START]: "2026-10-05", [END]: "2026-10-21" },
  { [TASK]: "User Acceptance Testing", [CATEGORY]: "Testing", [START]: "2026-10-19", [END]: "2026-10-30" },
  { [TASK]: "Staging Deployment", [CATEGORY]: "Deployment", [START]: "2026-10-26", [END]: "2026-11-02" },
  { [TASK]: "Production Launch", [CATEGORY]: "Deployment", [START]: "2026-11-02", [END]: "2026-11-06" },
];

// Plot: reads only data and the constants above
const categories = [...new Set(data.map((d) => d[CATEGORY]))];
const taskNames = data.map((d) => d[TASK]);
const today = new Date(TODAY).getTime();

// One rectangle per task, spanning [start, end] on the time axis
function renderTaskBar(params, api) {
  const rowIndex = api.value(0);
  const start = api.coord([api.value(1), rowIndex]);
  const end = api.coord([api.value(2), rowIndex]);
  const barHeight = api.size([0, 1])[1] * 0.6;
  const rectShape = echarts.graphic.clipRectByRect(
    { x: start[0], y: start[1] - barHeight / 2, width: end[0] - start[0], height: barHeight },
    { x: params.coordSys.x, y: params.coordSys.y, width: params.coordSys.width, height: params.coordSys.height },
  );
  return rectShape && { type: "rect", shape: rectShape, style: api.style() };
}

// One series per category gives the legend a color-coded swatch per group
const series = categories.map((category, categoryPos) => ({
  name: category,
  type: "custom",
  renderItem: renderTaskBar,
  itemStyle: { color: t.palette[categoryPos] },
  encode: { x: [1, 2], y: 0 },
  data: data
    .map((d, rowIndex) => [rowIndex, new Date(d[START]).getTime(), new Date(d[END]).getTime(), d[CATEGORY]])
    .filter((row) => row[3] === category),
  markLine:
    categoryPos === categories.length - 1
      ? {
          silent: true,
          symbol: "none",
          lineStyle: { color: t.amber, type: "dashed", width: 2 },
          label: { formatter: "Today", color: t.inkSoft, fontSize: 13, position: "insideEndTop" },
          data: [{ xAxis: today }],
        }
      : undefined,
}));

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  useUTC: true,
  backgroundColor: "transparent",
  title: {
    text: "gantt-basic · javascript · echarts · anyplot.ai",
    left: "center",
    textStyle: { color: t.ink, fontSize: 22, fontWeight: 500 },
  },
  legend: {
    data: categories,
    top: 56,
    textStyle: { color: t.inkSoft, fontSize: 14 },
    itemWidth: 16,
    itemHeight: 10,
  },
  grid: { left: 270, right: 70, top: 130, bottom: 90 },
  xAxis: {
    type: "time",
    name: "Date",
    nameLocation: "middle",
    nameGap: 44,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 13 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { show: true, lineStyle: { color: t.grid } },
  },
  yAxis: {
    type: "category",
    data: taskNames,
    inverse: true,
    name: TASK,
    nameLocation: "start",
    nameGap: 16,
    nameTextStyle: { color: t.ink, fontSize: 16, align: "right" },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { show: false },
  },
  series,
});
