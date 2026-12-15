// anyplot.ai
// pyramid-basic: Basic Pyramid Chart
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-09-05

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const AGE_GROUP = "Age Group"; // role: category
const MALE = "Male"; // role: value_left
const FEMALE = "Female"; // role: value_right
const VALUE_TITLE = "Population"; // thousands, shown as a "k" tick suffix

// Data: replace this block with your own records, one object per row
const data = [
  { [AGE_GROUP]: "0-9", [MALE]: 2450, [FEMALE]: 2340 },
  { [AGE_GROUP]: "10-19", [MALE]: 2510, [FEMALE]: 2400 },
  { [AGE_GROUP]: "20-29", [MALE]: 2680, [FEMALE]: 2550 },
  { [AGE_GROUP]: "30-39", [MALE]: 2920, [FEMALE]: 2810 },
  { [AGE_GROUP]: "40-49", [MALE]: 3050, [FEMALE]: 2990 },
  { [AGE_GROUP]: "50-59", [MALE]: 3280, [FEMALE]: 3210 },
  { [AGE_GROUP]: "60-69", [MALE]: 2870, [FEMALE]: 2950 },
  { [AGE_GROUP]: "70-79", [MALE]: 1950, [FEMALE]: 2180 },
  { [AGE_GROUP]: "80+", [MALE]: 980, [FEMALE]: 1420 },
];

// Plot: reads only data and the constants above
const ageGroups = data.map((d) => d[AGE_GROUP]);
const maxValue = Math.max(
  ...data.flatMap((d) => [d[MALE], d[FEMALE]]).filter((v) => v != null),
);
const limit = Math.ceil(maxValue / 1000) * 1000; // one symmetric scale

Highcharts.chart("container", {
  chart: {
    type: "bar",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "pyramid-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  xAxis: [
    {
      categories: ageGroups,
      reversed: false,
      lineColor: t.inkSoft,
      tickColor: t.inkSoft,
      labels: { style: { color: t.inkSoft, fontSize: "14px" } },
      title: {
        text: AGE_GROUP,
        style: { color: t.inkSoft, fontSize: "16px" },
      },
    },
    {
      categories: ageGroups,
      opposite: true,
      reversed: false,
      linkedTo: 0,
      lineColor: t.inkSoft,
      tickColor: t.inkSoft,
      labels: { style: { color: t.inkSoft, fontSize: "14px" } },
      title: { text: null },
    },
  ],
  yAxis: {
    min: -limit,
    max: limit,
    tickInterval: limit / 4,
    gridLineColor: t.grid,
    title: {
      text: VALUE_TITLE,
      style: { color: t.inkSoft, fontSize: "16px" },
    },
    labels: {
      style: { color: t.inkSoft, fontSize: "14px" },
      formatter() {
        return Math.abs(this.value) + "k";
      },
    },
  },
  legend: {
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  tooltip: {
    formatter() {
      return `${this.series.name}, ${this.point.category}: ${Math.abs(this.point.y)}k`;
    },
  },
  plotOptions: {
    series: {
      animation: false,
      stacking: "normal",
      borderWidth: 0,
      pointPadding: 0.1,
      groupPadding: 0,
    },
  },
  series: [
    { name: MALE, data: data.map((d) => (d[MALE] == null ? null : -d[MALE])) },
    { name: FEMALE, data: data.map((d) => d[FEMALE]) },
  ],
});
