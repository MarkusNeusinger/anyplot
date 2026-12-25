// anyplot.ai
// gantt-basic: Basic Gantt Chart
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-16

const t = window.ANYPLOT_TOKENS;

// Constants
const TODAY = "2026-10-15"; // assumed current date inside the schedule
const TITLE_PREFIX = "Flu Vaccination Campaign";
const DAY_MS = 24 * 3600 * 1000;

// Columns: set these to your data's column names
const TASK = "Task"; // role: task
const START = "Start"; // role: start
const END = "End"; // role: end
const CATEGORY = "Phase"; // role: category

// Data: invented flu vaccination campaign, ordered by start date (all starts are Mondays)
const data = [
  { [TASK]: "Define Campaign Goals", [START]: "2026-08-03", [END]: "2026-08-17", [CATEGORY]: "Planning" },
  { [TASK]: "Budget and Staffing Plan", [START]: "2026-08-10", [END]: "2026-08-31", [CATEGORY]: "Planning" },
  { [TASK]: "Select Vaccine Suppliers", [START]: "2026-08-24", [END]: "2026-09-21", [CATEGORY]: "Preparation" },
  { [TASK]: "Book Clinic Venues", [START]: "2026-08-31", [END]: "2026-10-05", [CATEGORY]: "Preparation" },
  { [TASK]: "Design Posters and Flyers", [START]: "2026-09-07", [END]: "2026-09-28", [CATEGORY]: "Information" },
  { [TASK]: "Train Clinic Staff", [START]: "2026-09-14", [END]: "2026-10-05", [CATEGORY]: "Preparation" },
  { [TASK]: "Deliver First Doses", [START]: "2026-09-28", [END]: "2026-10-12", [CATEGORY]: "Preparation" },
  { [TASK]: "Public Information Drive", [START]: "2026-10-05", [END]: "2026-11-02", [CATEGORY]: "Information" },
  { [TASK]: "Workplace Clinics", [START]: "2026-10-19", [END]: "2026-12-05", [CATEGORY]: "Vaccination" },
  { [TASK]: "Community Clinics", [START]: "2026-10-26", [END]: "2026-12-05", [CATEGORY]: "Vaccination" },
  { [TASK]: "Mobile Vaccination Teams", [START]: "2026-11-02", [END]: "2026-12-07", [CATEGORY]: "Vaccination" },
  { [TASK]: "Collect Feedback Surveys", [START]: "2026-11-16", [END]: "2026-12-07", [CATEGORY]: "Review" },
  { [TASK]: "Write Final Report", [START]: "2026-11-30", [END]: "2026-12-12", [CATEGORY]: "Review" },
];

// Plot: only the core Highcharts bundle is loaded (no xrange / gantt module),
// so the timeline is a stacked horizontal bar chart: a transparent "offset"
// series pushes each bar to its start date and one series per category
// supplies the duration segment on top of it.
const categories = [...new Set(data.map((d) => d[CATEGORY]))];
const starts = data.map((d) => new Date(d[START]).getTime());
const ends = data.map((d) => new Date(d[END]).getTime());
const today = new Date(TODAY).getTime();
const firstStart = Math.min(...starts);
const lastEnd = Math.max(...ends);

// Tick step in days: the narrowest of 1, 2, 4, 8 ... weeks that keeps the axis to 12 labels or fewer
const spanDays = (lastEnd - firstStart) / DAY_MS;
let stepWeeks = 1;
while (spanDays / (7 * stepWeeks) > 12) stepWeeks *= 2;
if (stepWeeks === 1) stepWeeks = 2; // two-week rhythm even on a short plan
const tickPositions = [];
for (let x = firstStart; x <= lastEnd; x += stepWeeks * 7 * DAY_MS) tickPositions.push(x);

const categorySeries = categories.map((cat) => ({
  name: cat,
  stack: "gantt",
  data: data.map((d, i) => (d[CATEGORY] === cat ? ends[i] - starts[i] : null)),
}));

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "bar",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: TITLE_PREFIX + " · gantt-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  xAxis: {
    categories: data.map((d) => d[TASK]),
    reversed: true,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  yAxis: {
    type: "datetime",
    min: firstStart - 3 * DAY_MS,
    max: lastEnd + 3 * DAY_MS,
    startOnTick: false,
    endOnTick: false,
    tickPositions,
    // Keep array order so the offset series stacks first, at the bottom.
    reversedStacks: false,
    title: { text: "Campaign Timeline (2026)", style: { color: t.inkSoft, fontSize: "16px" } },
    gridLineColor: t.grid,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    labels: {
      rotation: 0,
      style: { color: t.inkSoft, fontSize: "14px" },
      format: "{value:%b %e}",
    },
    plotLines: [
      {
        value: today,
        color: t.ink,
        width: 2,
        dashStyle: "ShortDash",
        zIndex: 5,
        // Rotated so it fits the four days between the line and the next gridline, above the bars.
        label: {
          text: "Today, " + Highcharts.dateFormat("%b %e", today),
          rotation: 90,
          textAlign: "left",
          align: "left",
          verticalAlign: "top",
          x: 6,
          y: 8,
          style: { color: t.ink, fontSize: "14px", fontWeight: "700" },
        },
      },
    ],
  },
  legend: {
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  tooltip: {
    backgroundColor: t.elevatedBg,
    borderColor: t.inkSoft,
    style: { color: t.ink, fontSize: "13px" },
    formatter: function () {
      const d = data[this.point.index];
      const fmt = "%b %e, %Y";
      return (
        "<b>" + d[TASK] + "</b><br/>" +
        d[CATEGORY] + "<br/>" +
        Highcharts.dateFormat(fmt, new Date(d[START]).getTime()) + " – " +
        Highcharts.dateFormat(fmt, new Date(d[END]).getTime())
      );
    },
  },
  plotOptions: {
    series: { animation: false, stacking: "normal" },
    bar: { groupPadding: 0.1, pointPadding: 0.02, borderWidth: 0, pointWidth: 24 },
  },
  series: [
    {
      name: "offset",
      data: starts,
      stack: "gantt",
      color: "transparent",
      enableMouseTracking: false,
      showInLegend: false,
    },
    ...categorySeries,
  ],
});
