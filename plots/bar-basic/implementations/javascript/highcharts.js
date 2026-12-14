// anyplot.ai
// bar-basic: Basic Bar Chart
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-08-20
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const DEPARTMENT = "Department"; // role: category
const HEADCOUNT = "Headcount"; // role: value

// Data: replace this block with your own records, one object per row
const data = [
  { [DEPARTMENT]: "Engineering", [HEADCOUNT]: 186 },
  { [DEPARTMENT]: "Sales", [HEADCOUNT]: 142 },
  { [DEPARTMENT]: "Support", [HEADCOUNT]: 97 },
  { [DEPARTMENT]: "Marketing", [HEADCOUNT]: 68 },
  { [DEPARTMENT]: "Operations", [HEADCOUNT]: 54 },
  { [DEPARTMENT]: "Finance", [HEADCOUNT]: 31 },
];

// Plot: reads only data and the constants above
// Accent on the largest bar: a brightened shade of the brand green, identical in both themes
const maxValue = Math.max(...data.map((d) => d[HEADCOUNT]).filter((v) => v != null));
const accent = Highcharts.color(t.palette[0]).brighten(0.25).get();
const points = data.map((d) => ({
  y: d[HEADCOUNT],
  color: d[HEADCOUNT] === maxValue ? accent : t.palette[0],
}));

Highcharts.chart("container", {
  chart: {
    type: "column",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "bar-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  xAxis: {
    categories: data.map((d) => d[DEPARTMENT]),
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    title: { text: null },
    maxPadding: 0.01,
  },
  yAxis: {
    title: {
      text: HEADCOUNT,
      style: { color: t.inkSoft, fontSize: "16px" },
    },
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    min: 0,
  },
  legend: { enabled: false },
  tooltip: {
    enabled: true,
    backgroundColor: t.elevatedBg,
    borderColor: t.grid,
    borderRadius: 6,
    shadow: false,
    style: { color: t.ink, fontSize: "14px" },
    headerFormat: "",
    pointFormat: "<b>{point.category}</b><br/>{series.name}: <b>{point.y}</b>",
  },
  plotOptions: {
    series: { animation: false },
    column: {
      borderWidth: 0,
      borderRadius: 2,
      pointPadding: 0.12,
      groupPadding: 0.08,
      dataLabels: {
        enabled: true,
        style: {
          color: t.inkSoft,
          fontSize: "14px",
          fontWeight: "500",
          textOutline: "none",
        },
      },
    },
  },
  series: [{ name: HEADCOUNT, data: points }],
});
