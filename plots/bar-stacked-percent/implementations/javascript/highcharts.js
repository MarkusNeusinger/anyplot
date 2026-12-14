// anyplot.ai
// bar-stacked-percent: 100% Stacked Bar Chart
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-08-18

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Constants
// Segments below this share (%) skip their data label to avoid crowding.
const MIN_LABEL_SHARE = 13;

// Columns: set these to your data's column names
const YEAR = "Year"; // role: category
const PROVIDER = "Provider"; // role: component
const SHARE = "Market Share (%)"; // role: value

// Data: replace this block with your own records, one object per row.
// Cloud infrastructure market share by provider, 2019-2024 (illustrative).
const data = [
  { [YEAR]: "2019", [PROVIDER]: "AWS", [SHARE]: 47 },
  { [YEAR]: "2020", [PROVIDER]: "AWS", [SHARE]: 45 },
  { [YEAR]: "2021", [PROVIDER]: "AWS", [SHARE]: 40 },
  { [YEAR]: "2022", [PROVIDER]: "AWS", [SHARE]: 34 },
  { [YEAR]: "2023", [PROVIDER]: "AWS", [SHARE]: 32 },
  { [YEAR]: "2024", [PROVIDER]: "AWS", [SHARE]: 31 },
  { [YEAR]: "2019", [PROVIDER]: "Microsoft Azure", [SHARE]: 22 },
  { [YEAR]: "2020", [PROVIDER]: "Microsoft Azure", [SHARE]: 24 },
  { [YEAR]: "2021", [PROVIDER]: "Microsoft Azure", [SHARE]: 27 },
  { [YEAR]: "2022", [PROVIDER]: "Microsoft Azure", [SHARE]: 26 },
  { [YEAR]: "2023", [PROVIDER]: "Microsoft Azure", [SHARE]: 25 },
  { [YEAR]: "2024", [PROVIDER]: "Microsoft Azure", [SHARE]: 24 },
  { [YEAR]: "2019", [PROVIDER]: "Google Cloud", [SHARE]: 8 },
  { [YEAR]: "2020", [PROVIDER]: "Google Cloud", [SHARE]: 9 },
  { [YEAR]: "2021", [PROVIDER]: "Google Cloud", [SHARE]: 10 },
  { [YEAR]: "2022", [PROVIDER]: "Google Cloud", [SHARE]: 11 },
  { [YEAR]: "2023", [PROVIDER]: "Google Cloud", [SHARE]: 11 },
  { [YEAR]: "2024", [PROVIDER]: "Google Cloud", [SHARE]: 12 },
  { [YEAR]: "2019", [PROVIDER]: "Other Providers", [SHARE]: 23 },
  { [YEAR]: "2020", [PROVIDER]: "Other Providers", [SHARE]: 22 },
  { [YEAR]: "2021", [PROVIDER]: "Other Providers", [SHARE]: 23 },
  { [YEAR]: "2022", [PROVIDER]: "Other Providers", [SHARE]: 29 },
  { [YEAR]: "2023", [PROVIDER]: "Other Providers", [SHARE]: 32 },
  { [YEAR]: "2024", [PROVIDER]: "Other Providers", [SHARE]: 33 },
];

// Plot: reads only data and the constants above
const years = [...new Set(data.map((d) => d[YEAR]))];
const providers = [...new Set(data.map((d) => d[PROVIDER]))];
const title = "bar-stacked-percent · javascript · highcharts · anyplot.ai";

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
    text: title,
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  xAxis: {
    categories: years,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    title: { text: YEAR, style: { color: t.inkSoft, fontSize: "16px" } },
  },
  yAxis: {
    min: 0,
    max: 100,
    tickInterval: 20,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    title: { text: SHARE, style: { color: t.inkSoft, fontSize: "16px" } },
    gridLineColor: t.grid,
    labels: {
      format: "{value}%",
      style: { color: t.inkSoft, fontSize: "14px" },
    },
  },
  legend: {
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  tooltip: {
    enabled: true,
    shared: true,
    backgroundColor: t.elevatedBg,
    borderColor: t.inkSoft,
    style: { color: t.ink, fontSize: "13px" },
    headerFormat: '<span style="font-weight:600">{point.key}</span><br/>',
    pointFormat:
      '<span style="color:{point.color}">●</span> {series.name}: <b>{point.percentage:.0f}%</b> ({point.y})<br/>',
  },
  plotOptions: {
    series: { animation: false },
    column: {
      stacking: "percent",
      borderWidth: 2,
      borderColor: t.pageBg,
      borderRadius: 3,
      pointPadding: 0.08,
      groupPadding: 0.12,
      dataLabels: {
        enabled: true,
        formatter: function () {
          return this.percentage >= MIN_LABEL_SHARE ? Math.round(this.percentage) + "%" : null;
        },
        style: {
          color: "#FFFFFF",
          fontSize: "13px",
          fontWeight: "600",
          textOutline: "1px rgba(26, 26, 23, 0.55)",
        },
      },
    },
  },
  series: providers.map((provider) => ({
    name: provider,
    data: years.map(
      (year) => data.find((d) => d[YEAR] === year && d[PROVIDER] === provider)?.[SHARE] ?? null,
    ),
  })),
});
