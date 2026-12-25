// anyplot.ai
// gantt-basic: Basic Gantt Chart
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-25

const t = window.ANYPLOT_TOKENS;

// Constants
const TODAY = "2026-10-15"; // assumed current date inside the schedule
const DAY_MS = 24 * 3600 * 1000;

// Columns: set these to your data's column names
const TASK = "Task"; // role: task
const START = "Start"; // role: start
const END = "End"; // role: end
const CATEGORY = "Phase"; // role: category

// Data: invented flu vaccination campaign, every task starts on a Monday
const data = [
  { [TASK]: "Set Campaign Goals", [START]: "2026-08-03", [END]: "2026-08-15", [CATEGORY]: "Planning" },
  { [TASK]: "Budget and Staffing Plan", [START]: "2026-08-10", [END]: "2026-08-29", [CATEGORY]: "Planning" },
  { [TASK]: "Order Vaccine Supply", [START]: "2026-08-24", [END]: "2026-09-19", [CATEGORY]: "Preparation" },
  { [TASK]: "Book Clinic Venues", [START]: "2026-08-31", [END]: "2026-10-03", [CATEGORY]: "Preparation" },
  { [TASK]: "Print Posters and Leaflets", [START]: "2026-09-07", [END]: "2026-10-10", [CATEGORY]: "Information" },
  { [TASK]: "Train Vaccination Staff", [START]: "2026-09-14", [END]: "2026-10-03", [CATEGORY]: "Preparation" },
  { [TASK]: "Receive First Doses", [START]: "2026-09-21", [END]: "2026-10-10", [CATEGORY]: "Preparation" },
  { [TASK]: "Public Information Campaign", [START]: "2026-09-28", [END]: "2026-11-14", [CATEGORY]: "Information" },
  { [TASK]: "Mass Vaccination Clinics", [START]: "2026-10-12", [END]: "2026-11-28", [CATEGORY]: "Vaccination" },
  { [TASK]: "Workplace Vaccination Visits", [START]: "2026-10-19", [END]: "2026-11-21", [CATEGORY]: "Vaccination" },
  { [TASK]: "Care Home Vaccinations", [START]: "2026-11-02", [END]: "2026-11-28", [CATEGORY]: "Vaccination" },
  { [TASK]: "Collect Coverage Data", [START]: "2026-11-16", [END]: "2026-12-05", [CATEGORY]: "Review" },
  { [TASK]: "Write Final Report", [START]: "2026-11-23", [END]: "2026-12-12", [CATEGORY]: "Review" },
];

// Plot: only the core Highcharts bundle is loaded (no xrange / gantt module),
// so the timeline is a stacked horizontal bar chart: a transparent "offset"
// series pushes each bar to its start date and one series per category
// supplies the duration segment on top of it.
const categories = [...new Set(data.map((d) => d[CATEGORY]))];
const starts = data.map((d) => new Date(d[START]).getTime());
const ends = data.map((d) => new Date(d[END]).getTime());
const today = new Date(TODAY).getTime();
const axisMin = Math.min(...starts);
const axisMax = Math.max(...ends);
// A date tick every two weeks from the first start, every four weeks on a plan longer than 180 days
const stepMs = ((axisMax - axisMin) / DAY_MS > 180 ? 28 : 14) * DAY_MS;
const tickPositions = [];
for (let v = axisMin; v <= axisMax; v += stepMs) tickPositions.push(v);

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
    text: "Flu Vaccination Campaign · gantt-basic · javascript · highcharts · anyplot.ai",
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
    min: axisMin,
    max: axisMax,
    tickPositions,
    startOnTick: false,
    endOnTick: false,
    // Keep array order so the offset series stacks first, at the bottom.
    reversedStacks: false,
    title: { text: "Campaign Timeline (2026)", style: { color: t.inkSoft, fontSize: "16px" } },
    gridLineColor: t.grid,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    labels: {
      style: { color: t.inkSoft, fontSize: "14px" },
      format: "{value:%b %e}",
      rotation: 0,
    },
    plotLines: [
      {
        value: today,
        color: t.ink,
        width: 2,
        dashStyle: "ShortDash",
        zIndex: 5,
        label: {
          text: "Today, " + Highcharts.dateFormat("%b %e", today),
          rotation: 0,
          align: "left",
          verticalAlign: "top",
          x: 6,
          y: 22,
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
