// anyplot.ai
// dumbbell-basic: Basic Dumbbell Chart
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-01

//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Constants
const LABELLED_ROWS = 3; // rows with the largest gain get a plain difference label

// Columns: set these to your data's column names
const DEPARTMENT = "Department"; // role: category
const BEFORE = "Before"; // role: start_value
const AFTER = "After"; // role: end_value
const SCORE_AXIS = "Satisfaction score (0–10)"; // role: extra

// Data: replace this block with your own records, one object per row
// Employee satisfaction scores (0–10) before/after a workplace wellness initiative
const data = [
  { [DEPARTMENT]: "Engineering", [BEFORE]: 6.2, [AFTER]: 7.7 },
  { [DEPARTMENT]: "Marketing", [BEFORE]: 5.8, [AFTER]: 7.4 },
  { [DEPARTMENT]: "Sales", [BEFORE]: 6.5, [AFTER]: 8.0 },
  { [DEPARTMENT]: "HR", [BEFORE]: 7.1, [AFTER]: 8.3 },
  { [DEPARTMENT]: "Finance", [BEFORE]: 5.4, [AFTER]: 7.0 },
  { [DEPARTMENT]: "Operations", [BEFORE]: 6.8, [AFTER]: 8.2 },
  { [DEPARTMENT]: "Legal", [BEFORE]: 6.0, [AFTER]: 7.3 },
  { [DEPARTMENT]: "Product", [BEFORE]: 6.9, [AFTER]: 8.4 },
];

// Plot: reads only data and the constants above
// Ascending by gain, so the largest gain lands on the top row
const rows = data
  .filter((d) => d[BEFORE] != null && d[AFTER] != null)
  .sort((a, b) => (a[AFTER] - a[BEFORE]) - (b[AFTER] - b[BEFORE]));
const n = rows.length;
const labels = rows.map((d) => d[DEPARTMENT]);
const allScores = rows.flatMap((d) => [d[BEFORE], d[AFTER]]);
const axisMin = Math.floor(Math.min(...allScores)) - 0.5;
const axisMax = Math.ceil(Math.max(...allScores)) + 0.5;

// [score, row index] pairs: x = score, y = row
const afterData = rows.map((d, i) => [d[AFTER], i]);
const beforeData = rows.map((d, i) => [d[BEFORE], i]);

const chart = Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "scatter",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    marginLeft: 160,
    marginRight: 50,
    marginTop: 90,
    marginBottom: 70,
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "dumbbell-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: "Employee satisfaction before/after workplace wellness initiative",
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: {
    title: {
      text: SCORE_AXIS,
      style: { color: t.inkSoft, fontSize: "16px" },
    },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    gridLineWidth: 1,
    min: axisMin,
    max: axisMax,
    tickInterval: 1,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  yAxis: {
    title: { text: null },
    min: -0.5,
    max: n - 0.5,
    startOnTick: false,
    endOnTick: false,
    minPadding: 0,
    maxPadding: 0,
    tickPositions: labels.map((_, i) => i),
    labels: {
      formatter() { return labels[this.value] || ""; },
      style: { color: t.inkSoft, fontSize: "14px" },
    },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: "transparent",
  },
  legend: {
    verticalAlign: "top",
    align: "right",
    layout: "vertical",
    borderWidth: 0,
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  plotOptions: {
    series: { animation: false },
    scatter: {
      marker: { radius: 9, lineWidth: 0 },
    },
  },
  series: [
    {
      name: AFTER,
      data: afterData,
      color: t.palette[0],
      marker: { symbol: "circle" },
      zIndex: 5,
    },
    {
      name: BEFORE,
      data: beforeData,
      color: t.palette[1],
      marker: { symbol: "circle" },
      zIndex: 5,
    },
  ],
});

// Draw connecting lines between Before and After dots via the SVG renderer
const renderer = chart.renderer;
const plotLeft = chart.plotLeft;
const plotTop = chart.plotTop;

chart.series[0].data.forEach((afterPt) => {
  const beforePt = chart.series[1].data[afterPt.index];
  renderer
    .path(["M", plotLeft + beforePt.plotX, plotTop + beforePt.plotY, "L", plotLeft + afterPt.plotX, plotTop + afterPt.plotY])
    .attr({ stroke: t.inkSoft, "stroke-width": 2.5, "stroke-opacity": 0.35 })
    .add();

  // Plain difference label above the connectors of the largest gains
  if (afterPt.index >= n - LABELLED_ROWS) {
    const gain = (rows[afterPt.index][AFTER] - rows[afterPt.index][BEFORE]).toFixed(1);
    renderer
      .text(`+${gain}`, plotLeft + (beforePt.plotX + afterPt.plotX) / 2, plotTop + afterPt.plotY - 14)
      .attr({ align: "center", zIndex: 6, fill: t.inkSoft })
      .css({ fontSize: "13px", fontWeight: "700" })
      .add();
  }
});
