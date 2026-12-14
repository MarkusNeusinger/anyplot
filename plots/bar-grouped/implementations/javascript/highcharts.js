// anyplot.ai
// bar-grouped: Grouped Bar Chart
// Library: highcharts 12.6.0 | JavaScript 22.23.1
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-08-05

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const REGION = "Region"; // role: category
const PRODUCT_LINE = "Product line"; // role: group
const REVENUE = "Revenue ($M)"; // role: value

// Data: quarterly revenue by product line across sales regions, regions ordered by total
const data = [
  { [REGION]: "North America", [PRODUCT_LINE]: "Software", [REVENUE]: 42.5 },
  { [REGION]: "North America", [PRODUCT_LINE]: "Hardware", [REVENUE]: 28.1 },
  { [REGION]: "North America", [PRODUCT_LINE]: "Services", [REVENUE]: 19.7 },
  { [REGION]: "Europe", [PRODUCT_LINE]: "Software", [REVENUE]: 31.2 },
  { [REGION]: "Europe", [PRODUCT_LINE]: "Hardware", [REVENUE]: 24.6 },
  { [REGION]: "Europe", [PRODUCT_LINE]: "Services", [REVENUE]: 22.3 },
  { [REGION]: "Asia Pacific", [PRODUCT_LINE]: "Software", [REVENUE]: 27.8 },
  { [REGION]: "Asia Pacific", [PRODUCT_LINE]: "Hardware", [REVENUE]: 33.5 },
  { [REGION]: "Asia Pacific", [PRODUCT_LINE]: "Services", [REVENUE]: 15.9 },
  { [REGION]: "Latin America", [PRODUCT_LINE]: "Software", [REVENUE]: 12.4 },
  { [REGION]: "Latin America", [PRODUCT_LINE]: "Hardware", [REVENUE]: 9.8 },
  { [REGION]: "Latin America", [PRODUCT_LINE]: "Services", [REVENUE]: 7.1 },
  { [REGION]: "Middle East & Africa", [PRODUCT_LINE]: "Software", [REVENUE]: 9.6 },
  { [REGION]: "Middle East & Africa", [PRODUCT_LINE]: "Hardware", [REVENUE]: 7.2 },
  { [REGION]: "Middle East & Africa", [PRODUCT_LINE]: "Services", [REVENUE]: 5.8 },
  { [REGION]: "Rest of World", [PRODUCT_LINE]: "Software", [REVENUE]: 5.3 },
  { [REGION]: "Rest of World", [PRODUCT_LINE]: "Hardware", [REVENUE]: 4.1 },
  { [REGION]: "Rest of World", [PRODUCT_LINE]: "Services", [REVENUE]: 3.2 },
];

// Plot: reads only data and the constants above
const regions = [...new Set(data.map((d) => d[REGION]))];
const productLines = [...new Set(data.map((d) => d[PRODUCT_LINE]))];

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
    text: "bar-grouped · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  xAxis: {
    categories: regions,
    title: { text: REGION, style: { color: t.inkSoft, fontSize: "16px" } },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  yAxis: {
    title: { text: REVENUE, style: { color: t.inkSoft, fontSize: "16px" } },
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  legend: {
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  plotOptions: {
    series: { animation: false, groupPadding: 0.06, pointPadding: 0.03 },
    column: {
      borderWidth: 0,
      borderRadius: 3,
      dataLabels: {
        enabled: true,
        format: "{y:.0f}",
        style: {
          color: t.inkSoft,
          fontSize: "13px",
          fontWeight: "500",
          textOutline: "none",
        },
      },
    },
  },
  series: productLines.map((line) => ({
    name: line,
    data: regions.map(
      (r) => data.find((d) => d[REGION] === r && d[PRODUCT_LINE] === line)?.[REVENUE] ?? null,
    ),
  })),
});
