// anyplot.ai
// bar-error: Bar Chart with Error Bars
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-02

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const TREATMENT = "Treatment"; // role: category
const ACTIVITY = "Enzyme Activity (U/mg)"; // role: value
const SD = "Standard deviation (U/mg)"; // role: error

// Data: replace this block with your own records, one object per row
const data = [
  { [TREATMENT]: "Control", [ACTIVITY]: 42.3, [SD]: 4.1 },
  { [TREATMENT]: "Drug A", [ACTIVITY]: 58.1, [SD]: 6.8 },
  { [TREATMENT]: "Drug B", [ACTIVITY]: 71.4, [SD]: 5.2 },
  { [TREATMENT]: "Drug C", [ACTIVITY]: 49.8, [SD]: 7.3 },
  { [TREATMENT]: "Drug D", [ACTIVITY]: 63.2, [SD]: 4.9 },
  { [TREATMENT]: "Drug E", [ACTIVITY]: 55.6, [SD]: 6.1 },
];

// Plot: reads only data and the constants above
const categories = data.map((d) => d[TREATMENT]);
const meanActivity = data.map((d) => d[ACTIVITY]);
const peakIndex = meanActivity.indexOf(Math.max(...meanActivity));
const peakColor = Highcharts.color(t.palette[0]).brighten(0.25).get();
const columnData = data.map((d, i) => ({
  y: d[ACTIVITY],
  color: i === peakIndex ? peakColor : t.palette[0],
}));

// Only the core Highcharts bundle is loaded (no highcharts-more), so the
// errorbar series type isn't available. Error bars are composed instead from
// a plain "line" series: a vertical whisker plus top/bottom caps per category,
// each segment separated by a null-y gap point so they don't connect to each
// other. The gap points still carry an explicit `x` — a bare `null` array
// entry has no x, and Highcharts then auto-indexes it sequentially, which
// silently stretches the category axis with phantom trailing categories.
//
// Cap width is derived from the column's own geometry (point/group padding)
// rather than a hand-picked constant, so the caps stay visually proportioned
// to the bar beneath them at ~75% of the column's rendered width.
const POINT_PADDING = 0.15;
const GROUP_PADDING = 0.1;
const BAR_HALF_WIDTH = ((1 - 2 * GROUP_PADDING) * (1 - 2 * POINT_PADDING)) / 2;
const CAP_HALF_WIDTH = BAR_HALF_WIDTH * 0.75;
const errorBarData = [];
data.forEach((d, i) => {
  const low = d[ACTIVITY] - d[SD];
  const high = d[ACTIVITY] + d[SD];
  errorBarData.push(
    { x: i - CAP_HALF_WIDTH, y: high },
    { x: i + CAP_HALF_WIDTH, y: high },
    { x: i, y: null },
    { x: i, y: high },
    { x: i, y: low },
    { x: i, y: null },
    { x: i - CAP_HALF_WIDTH, y: low },
    { x: i + CAP_HALF_WIDTH, y: low },
    { x: i, y: null },
  );
});

// Chart
Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "column",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "bar-error · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: `Error bars show ±1 standard deviation · ${categories[peakIndex]} shows the highest mean activity`,
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: {
    categories,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  yAxis: {
    title: { text: ACTIVITY, style: { color: t.inkSoft, fontSize: "16px" } },
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  legend: { enabled: false },
  plotOptions: {
    series: { animation: false },
    column: {
      borderWidth: 0,
      borderRadius: 3,
      pointPadding: POINT_PADDING,
      groupPadding: GROUP_PADDING,
    },
  },
  series: [
    {
      name: ACTIVITY,
      type: "column",
      data: columnData,
      showInLegend: false,
    },
    {
      name: "±1 SD",
      type: "line",
      data: errorBarData,
      color: t.inkSoft,
      lineWidth: 2.5,
      marker: { enabled: false },
      enableMouseTracking: false,
      showInLegend: false,
    },
  ],
});
