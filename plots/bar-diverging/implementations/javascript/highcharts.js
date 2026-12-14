// anyplot.ai
// bar-diverging: Diverging Bar Chart
// Library: Highcharts | Node
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-08-18
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const CATEGORY = "Product category"; // role: category
const SCORE = "Net Satisfaction Score"; // role: value

// Data: replace this block with your own records, one object per row
const data = [
  { [CATEGORY]: "DVD Rental Service", [SCORE]: -61 },
  { [CATEGORY]: "Legacy Software Suite", [SCORE]: -52 },
  { [CATEGORY]: "Landline Phone Service", [SCORE]: -41 },
  { [CATEGORY]: "Print Newsletter Subscription", [SCORE]: -38 },
  { [CATEGORY]: "Cable TV Package", [SCORE]: -29 },
  { [CATEGORY]: "Physical Retail Store", [SCORE]: -12 },
  { [CATEGORY]: "Mobile Banking App", [SCORE]: 34 },
  { [CATEGORY]: "Streaming Video Service", [SCORE]: 47 },
  { [CATEGORY]: "Cloud Storage Plan", [SCORE]: 58 },
  { [CATEGORY]: "Wireless Earbuds", [SCORE]: 66 },
];

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[SCORE] != null).sort((a, b) => a[SCORE] - b[SCORE]);
const peak = Math.max(...rows.map((d) => Math.abs(d[SCORE])));
const limit = Math.ceil((peak * 1.15) / 20) * 20;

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
    text: "bar-diverging · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: `${SCORE} by ${CATEGORY.toLowerCase()}, sorted low to high (green = above zero, red = below zero)`,
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: {
    categories: rows.map((d) => d[CATEGORY]),
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  yAxis: {
    title: { text: SCORE, style: { color: t.inkSoft, fontSize: "16px" } },
    min: -limit,
    max: limit,
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    plotLines: [{ value: 0, color: t.inkSoft, width: 2, zIndex: 5 }],
  },
  legend: { enabled: false },
  plotOptions: {
    series: { animation: false },
    bar: {
      borderWidth: 1,
      borderColor: t.pageBg,
      pointPadding: 0.1,
      groupPadding: 0.05,
      dataLabels: {
        enabled: true,
        color: t.ink,
        style: { fontSize: "13px", fontWeight: "500", textOutline: "none" },
        formatter() {
          return (this.y > 0 ? "+" : "") + this.y;
        },
      },
    },
  },
  series: [
    {
      name: SCORE,
      data: rows.map((d) => d[SCORE]),
      color: t.palette[0],
      negativeColor: t.palette[4],
    },
  ],
});
