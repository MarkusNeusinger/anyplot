// anyplot.ai
// gantt-basic: Basic Gantt Chart
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const TASK = "Task"; // role: task
const CATEGORY = "Phase"; // role: category
const START = "Start"; // role: start
const END = "End"; // role: end

// Constants
const TODAY = "2026-05-14";
const TITLE_PREFIX = "Short Film";

// Data: replace this block with your own records, one object per row
const data = [
  { [TASK]: "Script Outline", [CATEGORY]: "Writing", [START]: "2026-03-02", [END]: "2026-03-13" },
  { [TASK]: "First Draft", [CATEGORY]: "Writing", [START]: "2026-03-09", [END]: "2026-04-04" },
  { [TASK]: "Script Revision", [CATEGORY]: "Writing", [START]: "2026-03-30", [END]: "2026-04-10" },
  { [TASK]: "Casting", [CATEGORY]: "Pre-production", [START]: "2026-04-06", [END]: "2026-04-24" },
  { [TASK]: "Location Scouting", [CATEGORY]: "Pre-production", [START]: "2026-04-13", [END]: "2026-04-29" },
  { [TASK]: "Rehearsals", [CATEGORY]: "Pre-production", [START]: "2026-04-27", [END]: "2026-05-02" },
  { [TASK]: "Principal Photography", [CATEGORY]: "Filming", [START]: "2026-05-04", [END]: "2026-05-29" },
  { [TASK]: "Second Unit Shoot", [CATEGORY]: "Filming", [START]: "2026-05-18", [END]: "2026-05-26" },
  { [TASK]: "Picture Edit", [CATEGORY]: "Post-production", [START]: "2026-05-25", [END]: "2026-06-12" },
  { [TASK]: "Sound Design", [CATEGORY]: "Post-production", [START]: "2026-06-01", [END]: "2026-06-19" },
  { [TASK]: "Colour Grading", [CATEGORY]: "Post-production", [START]: "2026-06-08", [END]: "2026-06-18" },
  { [TASK]: "Score Recording", [CATEGORY]: "Post-production", [START]: "2026-06-08", [END]: "2026-06-16" },
  { [TASK]: "Final Mix", [CATEGORY]: "Post-production", [START]: "2026-06-22", [END]: "2026-06-27" },
];

// Plot: reads only data and the constants above
const DAY_MS = 86400000;
const categories = [...new Set(data.map((d) => d[CATEGORY]))];
const taskNames = data.map((d) => d[TASK]);
const today = new Date(TODAY).getTime();
const starts = data.map((d) => new Date(d[START]).getTime());
const ends = data.map((d) => new Date(d[END]).getTime());
const axisMin = Math.min(...starts);
const axisMax = Math.max(...ends) + 2 * DAY_MS;

// Two-week steps, wider for a longer plan
const spanDays = (axisMax - axisMin) / DAY_MS;
const stepDays = spanDays <= 150 ? 14 : spanDays <= 300 ? 28 : 56;
const formatDay = (ms) => new Date(ms).toLocaleDateString("en-US", { month: "short", day: "numeric", timeZone: "UTC" });
const year = new Date(axisMin).getUTCFullYear();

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
}));

// The current-date line sits on its own series, outside the legend, so hiding a phase never hides it
series.push({
  name: "Today",
  type: "line",
  data: [],
  silent: true,
  markLine: {
    silent: true,
    symbol: "none",
    lineStyle: { color: t.ink, type: "dashed", width: 2 },
    label: { formatter: `Today, ${formatDay(today)}`, color: t.ink, fontSize: 16, position: "start", rotate: 0 },
    data: [{ xAxis: today }],
  },
});

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  useUTC: true,
  backgroundColor: "transparent",
  title: {
    text: `${TITLE_PREFIX} · gantt-basic · javascript · echarts · anyplot.ai`,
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
  grid: { left: 270, right: 70, top: 140, bottom: 90 },
  xAxis: {
    type: "value",
    min: axisMin,
    max: axisMax,
    interval: stepDays * DAY_MS,
    name: `Date (${year})`,
    nameLocation: "middle",
    nameGap: 44,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14, formatter: (v) => formatDay(v), showMaxLabel: false },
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
