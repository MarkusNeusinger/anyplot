// anyplot.ai
// range-interval: Range Interval Chart
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const ROLE = "Role"; // role: category
const MIN_SALARY = "Minimum base salary (US$ thousands)"; // role: min_value
const MAX_SALARY = "Maximum base salary (US$ thousands)"; // role: max_value

// Data: replace this block with your own records, one object per row
// Annual base salary range by role, sorted by seniority (low to high midpoint).
const data = [
  { [ROLE]: "Customer Support", [MIN_SALARY]: 38, [MAX_SALARY]: 52 },
  { [ROLE]: "Sales Associate", [MIN_SALARY]: 45, [MAX_SALARY]: 65 },
  { [ROLE]: "Marketing Specialist", [MIN_SALARY]: 50, [MAX_SALARY]: 72 },
  { [ROLE]: "UX Designer", [MIN_SALARY]: 62, [MAX_SALARY]: 88 },
  { [ROLE]: "Software Engineer", [MIN_SALARY]: 75, [MAX_SALARY]: 110 },
  { [ROLE]: "Data Scientist", [MIN_SALARY]: 85, [MAX_SALARY]: 125 },
  { [ROLE]: "Product Manager", [MIN_SALARY]: 90, [MAX_SALARY]: 130 },
  { [ROLE]: "Engineering Manager", [MIN_SALARY]: 110, [MAX_SALARY]: 155 },
  { [ROLE]: "Director of Engineering", [MIN_SALARY]: 140, [MAX_SALARY]: 195 },
  { [ROLE]: "VP of Engineering", [MIN_SALARY]: 170, [MAX_SALARY]: 240 },
];

// Plot: reads only data and the constants above
// Core Highcharts has no `columnrange` (that lives in the highcharts-more
// module, which isn't loaded), so the range is a stacked bar: an invisible
// "floor" series holding each minimum, topped by a visible series holding the
// span (max - min). With reversedStacks off, the first series sits at the
// bottom of the stack, so the floor is declared first.
const roles = data.map((d) => d[ROLE]);
const floorData = data.map((d) => d[MIN_SALARY]);
const spanData = data.map((d) => d[MAX_SALARY] - d[MIN_SALARY]);
// The bounds carry the values, so the axis starts just below the smallest minimum.
const axisMin = Math.floor((Math.min(...floorData) - 10) / 25) * 25;
const axisMax = Math.ceil(Math.max(...data.map((d) => d[MAX_SALARY])) / 25) * 25;

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "bar",
    backgroundColor: "transparent",
    animation: false,
    spacingRight: 24,
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "range-interval · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  xAxis: {
    categories: roles,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  yAxis: {
    min: axisMin,
    max: axisMax,
    tickInterval: 25,
    startOnTick: false,
    endOnTick: false,
    reversedStacks: false,
    title: {
      text: "Annual base salary (US$ thousands)",
      style: { color: t.inkSoft, fontSize: "16px" },
    },
    gridLineColor: t.grid,
    labels: {
      style: { color: t.inkSoft, fontSize: "14px" },
      formatter: function () {
        return "$" + this.value + "K";
      },
    },
  },
  legend: { enabled: false },
  tooltip: { enabled: false },
  plotOptions: {
    series: { animation: false, stacking: "normal" },
    bar: { borderWidth: 0, borderRadius: 3, pointPadding: 0.1, groupPadding: 0.15 },
  },
  series: [
    {
      name: "Floor",
      data: floorData,
      color: "transparent",
      enableMouseTracking: false,
      showInLegend: false,
      dataLabels: { enabled: false },
    },
    {
      name: "Base salary range",
      data: spanData,
      color: t.palette[0],
      dataLabels: {
        enabled: true,
        inside: true,
        align: "center",
        verticalAlign: "middle",
        formatter: function () {
          const d = data[this.point.index];
          return "$" + d[MIN_SALARY] + "K – $" + d[MAX_SALARY] + "K";
        },
        style: {
          color: t.pageBg,
          fontSize: "13px",
          fontWeight: "600",
          textOutline: "none",
        },
      },
    },
  ],
});
