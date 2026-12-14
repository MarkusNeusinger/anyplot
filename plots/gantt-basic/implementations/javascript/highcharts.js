// anyplot.ai
// gantt-basic: Basic Gantt Chart
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-09-05

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const TASK = "Task"; // role: task
const START = "Start"; // role: start
const END = "End"; // role: end
const CATEGORY = "Category"; // role: category
const TIMELINE_TITLE = "Project Timeline (2026)";

// Reference date of the current-date line (ISO, UTC)
const STATUS_CHECK = "2026-02-15";

// Data: replace this block with your own records, one object per row.
// Software launch project, ordered by start date.
const data = [
  { [TASK]: "Market Research", [START]: "2026-01-05", [END]: "2026-01-12", [CATEGORY]: "Planning" },
  { [TASK]: "Requirements Gathering", [START]: "2026-01-10", [END]: "2026-01-19", [CATEGORY]: "Planning" },
  { [TASK]: "Wireframing", [START]: "2026-01-19", [END]: "2026-01-28", [CATEGORY]: "Design" },
  { [TASK]: "UI Design", [START]: "2026-01-26", [END]: "2026-02-06", [CATEGORY]: "Design" },
  { [TASK]: "Database Setup", [START]: "2026-02-02", [END]: "2026-02-13", [CATEGORY]: "Development" },
  { [TASK]: "Backend API", [START]: "2026-02-02", [END]: "2026-02-27", [CATEGORY]: "Development" },
  { [TASK]: "Frontend Build", [START]: "2026-02-09", [END]: "2026-03-06", [CATEGORY]: "Development" },
  { [TASK]: "Integration Testing", [START]: "2026-03-02", [END]: "2026-03-13", [CATEGORY]: "Testing" },
  { [TASK]: "Marketing Prep", [START]: "2026-03-06", [END]: "2026-03-18", [CATEGORY]: "Launch" },
  { [TASK]: "User Acceptance Testing", [START]: "2026-03-09", [END]: "2026-03-18", [CATEGORY]: "Testing" },
  { [TASK]: "Product Launch", [START]: "2026-03-18", [END]: "2026-03-20", [CATEGORY]: "Launch" },
];

// Plot: reads only data and the constants above.
// Only the core Highcharts bundle is loaded (no xrange / gantt module), so the
// timeline is a stacked horizontal bar chart: an invisible "offset" series
// pushes each bar to its start date and one visible series per category
// supplies the duration segment on top of it.
const ms = (iso) => new Date(iso).getTime();
const dayMs = 24 * 3600 * 1000;
const categories = [...new Set(data.map((d) => d[CATEGORY]))];
const projectStart = Math.min(...data.map((d) => ms(d[START])));
const projectEnd = Math.max(...data.map((d) => ms(d[END])));
const statusCheck = ms(STATUS_CHECK);

// One series per category (sparse, null elsewhere) so the legend doubles as
// the category key while sharing a single stack with the offset series.
// Tasks finished before the status check render at reduced opacity.
const categorySeries = categories.map((cat) => ({
  name: cat,
  color: t.palette[categories.indexOf(cat) % t.palette.length],
  stack: "gantt",
  data: data.map((d) =>
    d[CATEGORY] === cat
      ? { y: ms(d[END]) - ms(d[START]), opacity: ms(d[END]) <= statusCheck ? 0.55 : 1 }
      : null
  ),
}));

// --- Chart -------------------------------------------------------------------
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
    text: "gantt-basic · javascript · highcharts · anyplot.ai",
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
    min: projectStart - 3 * dayMs,
    max: projectEnd + 3 * dayMs,
    startOnTick: false,
    endOnTick: false,
    // Highcharts stacks series bottom-to-top in *reverse* array order by
    // default (reversedStacks: true) — that would put the invisible "offset"
    // series on top and the visible duration segment at the zero baseline
    // (off-screen). Keep array order so offset stacks first, at the bottom.
    reversedStacks: false,
    title: { text: TIMELINE_TITLE, style: { color: t.inkSoft, fontSize: "16px" } },
    gridLineColor: t.grid,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    labels: {
      style: { color: t.inkSoft, fontSize: "14px" },
      format: "{value:%b %e}",
    },
    plotLines: [
      {
        value: statusCheck,
        color: t.ink,
        width: 2,
        dashStyle: "ShortDash",
        zIndex: 5,
        label: {
          text: "Status check",
          rotation: 90,
          align: "center",
          verticalAlign: "top",
          style: { color: t.ink, fontSize: "12px", fontWeight: "600" },
          y: 48,
          x: 10,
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
        Highcharts.dateFormat(fmt, ms(d[START])) + " – " + Highcharts.dateFormat(fmt, ms(d[END]))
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
      data: data.map((d) => ms(d[START])),
      stack: "gantt",
      color: "transparent",
      enableMouseTracking: false,
      showInLegend: false,
    },
    ...categorySeries,
  ],
});
