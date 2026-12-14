// anyplot.ai
// bar-horizontal: Horizontal Bar Chart
// Library: highcharts 12.6.0 | JavaScript 22.23.1
// Quality: pending | Created: 2026-08-05

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const COUNTRY = "Country"; // role: category
const POPULATION = "Population (millions)"; // role: value

// Data: most populous countries, smallest first (the first row draws at the top)
const data = [
  { [COUNTRY]: "Mexico", [POPULATION]: 130 },
  { [COUNTRY]: "Russia", [POPULATION]: 144 },
  { [COUNTRY]: "Bangladesh", [POPULATION]: 173 },
  { [COUNTRY]: "Brazil", [POPULATION]: 216 },
  { [COUNTRY]: "Nigeria", [POPULATION]: 227 },
  { [COUNTRY]: "Pakistan", [POPULATION]: 241 },
  { [COUNTRY]: "Indonesia", [POPULATION]: 280 },
  { [COUNTRY]: "United States", [POPULATION]: 342 },
  { [COUNTRY]: "China", [POPULATION]: 1425 },
  { [COUNTRY]: "India", [POPULATION]: 1441 },
];

// Plot: reads only data and the constants above
// The largest value takes the full brand green; the rest share a lower-opacity
// tint of the same hue so the top-ranked bar is the focal point.
const values = data.map((d) => d[POPULATION]);
const topIndex = values.indexOf(Math.max(...values));
const mutedGreen = Highcharts.color(t.palette[0]).setOpacity(0.5).get();
const seriesData = values.map((value, i) => ({
  y: value,
  color: i === topIndex ? t.palette[0] : mutedGreen,
  dataLabels: i === topIndex ? { style: { fontWeight: "700" } } : undefined,
}));
const tickStep = 300;
const axisMax = Math.ceil(Math.max(...values) / tickStep) * tickStep;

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
    text: "bar-horizontal · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  xAxis: {
    categories: data.map((d) => d[COUNTRY]),
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: "transparent",
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  yAxis: {
    title: {
      text: POPULATION,
      style: { color: t.inkSoft, fontSize: "16px" },
    },
    min: 0,
    max: axisMax,
    tickInterval: tickStep,
    endOnTick: false,
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  legend: { enabled: false },
  plotOptions: {
    series: { animation: false },
    bar: {
      borderWidth: 0,
      pointPadding: 0.15,
      groupPadding: 0.1,
      dataLabels: {
        enabled: true,
        format: "{y:,.0f}",
        style: {
          color: t.ink,
          fontSize: "14px",
          fontWeight: "500",
          textOutline: "none",
        },
      },
    },
  },
  tooltip: { enabled: false },
  series: [
    {
      name: POPULATION,
      data: seriesData,
    },
  ],
});
