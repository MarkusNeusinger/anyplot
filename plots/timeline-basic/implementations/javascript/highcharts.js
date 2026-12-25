// anyplot.ai
// timeline-basic: Event Timeline
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const DATE = "Date";  // role: date
const EVENT = "Event";  // role: event
const PHASE = "Phase";  // role: category

// Data: replace this block with your own records, one object per row
const data = [
  { [DATE]: "2024-01-15", [EVENT]: "Kickoff", [PHASE]: "Planning" },
  { [DATE]: "2024-02-10", [EVENT]: "Requirements Finalized", [PHASE]: "Planning" },
  { [DATE]: "2024-03-05", [EVENT]: "Design Review", [PHASE]: "Planning" },
  { [DATE]: "2024-03-25", [EVENT]: "Alpha Build", [PHASE]: "Development" },
  { [DATE]: "2024-04-20", [EVENT]: "Core Features Complete", [PHASE]: "Development" },
  { [DATE]: "2024-05-15", [EVENT]: "Beta Release", [PHASE]: "Development" },
  { [DATE]: "2024-06-10", [EVENT]: "User Testing Begins", [PHASE]: "Development" },
  { [DATE]: "2024-07-08", [EVENT]: "Performance Optimization", [PHASE]: "Development" },
  { [DATE]: "2024-08-01", [EVENT]: "Feature Freeze", [PHASE]: "Development" },
  { [DATE]: "2024-08-25", [EVENT]: "Release Candidate", [PHASE]: "Release" },
  { [DATE]: "2024-09-15", [EVENT]: "Marketing Launch", [PHASE]: "Release" },
  { [DATE]: "2024-10-01", [EVENT]: "General Availability", [PHASE]: "Release" },
  { [DATE]: "2024-11-05", [EVENT]: "Post-Launch Review", [PHASE]: "Release" },
  { [DATE]: "2024-12-01", [EVENT]: "Version 1.1 Planning", [PHASE]: "Planning" },
];

// Plot: reads only data and the constants above
const DAY_MS = 24 * 3600 * 1000;
const events = data
  .filter((d) => d[DATE] != null)
  .map((d) => ({ date: new Date(d[DATE]).getTime(), name: d[EVENT], phase: d[PHASE] }))
  .sort((a, b) => a.date - b.date);
const times = events.map((e) => e.date);
const axisMin = Math.min(...times) - 20 * DAY_MS;
const axisMax = Math.max(...times) + 20 * DAY_MS;
const phases = [...new Set(events.map((e) => e.phase))];

// Alternate marker/label sides in chronological order so neighbouring labels
// never compete for the same space. Markers sit off the axis line and a thin
// stem connects each to it; the marker's x stays at its date.
const ABOVE = { markerY: 1.1, labelY: -16, verticalAlign: "bottom" };
const BELOW = { markerY: -1.1, labelY: 16, verticalAlign: "top" };
events.forEach((event, index) => {
  event.side = index % 2 === 0 ? ABOVE : BELOW;
});

const stems = events.map((event) => ({
  type: "line",
  data: [
    [event.date, 0],
    [event.date, event.side.markerY],
  ],
  color: t.inkSoft,
  opacity: 0.5,
  lineWidth: 1,
  marker: { enabled: false },
  enableMouseTracking: false,
  showInLegend: false,
  dataLabels: { enabled: false },
}));

const phaseSeries = phases.map((phase) => ({
  name: phase,
  type: "scatter",
  marker: { radius: 9, lineColor: t.pageBg, lineWidth: 2 },
  data: events
    .filter((event) => event.phase === phase)
    .map((event) => ({
      x: event.date,
      y: event.side.markerY,
      name: event.name,
      dateText: new Date(event.date).toLocaleDateString("en-US", {
        timeZone: "UTC", month: "short", day: "numeric", year: "numeric",
      }),
      dataLabels: { y: event.side.labelY, verticalAlign: event.side.verticalAlign },
    })),
  dataLabels: {
    enabled: true,
    formatter() {
      return `${this.point.name}<br/><span style="font-size:14px;font-weight:400;fill:${t.inkSoft};color:${t.inkSoft}">${this.point.dateText}</span>`;
    },
    align: "center",
    style: { color: t.ink, fontSize: "15px", fontWeight: "600", textOutline: "none" },
  },
}));

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: { type: "scatter", backgroundColor: "transparent", animation: false,
           style: { fontFamily: "inherit" } },
  credits: { enabled: false },
  colors: t.palette,
  title: { text: "timeline-basic · javascript · highcharts · anyplot.ai",
           style: { color: t.ink, fontSize: "22px", fontWeight: "600" } },
  subtitle: { text: "Software Product Roadmap 2024",
              style: { color: t.inkSoft, fontSize: "14px" } },
  xAxis: {
    type: "datetime",
    min: axisMin,
    max: axisMax,
    title: { text: DATE, style: { color: t.inkSoft, fontSize: "16px" } },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineWidth: 0,
    dateTimeLabelFormats: { month: "%b" },
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  yAxis: {
    visible: false,
    min: -1.75,
    max: 1.75,
  },
  legend: {
    align: "center",
    verticalAlign: "bottom",
    title: { text: PHASE, style: { color: t.inkSoft, fontSize: "14px" } },
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  tooltip: {
    formatter() {
      return `<b>${this.point.name}</b><br>${Highcharts.dateFormat("%b %e, %Y", this.point.x)}`;
    },
  },
  plotOptions: { series: { animation: false } },
  series: [
    {
      name: "Timeline",
      type: "line",
      data: [
        [axisMin, 0],
        [axisMax, 0],
      ],
      color: t.inkSoft,
      lineWidth: 2,
      marker: { enabled: false },
      enableMouseTracking: false,
      showInLegend: false,
      dataLabels: { enabled: false },
    },
    ...stems,
    ...phaseSeries,
  ],
});
