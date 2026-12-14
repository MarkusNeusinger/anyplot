// anyplot.ai
// bar-stacked: Stacked Bar Chart
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-09-02

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const YEAR = "Year"; // role: category
const SOURCE = "Source"; // role: component
const GENERATION = "Generation (TWh)"; // role: value

// Data: national electricity generation mix by source, 2019-2024 (TWh)
const mix = {
  Solar: [18, 24, 33, 46, 62, 81],
  Wind: [61, 68, 74, 79, 86, 93],
  Hydro: [92, 90, 88, 91, 89, 87],
  "Natural Gas": [145, 138, 130, 118, 104, 92],
  Coal: [96, 78, 62, 47, 33, 21],
};
const data = Object.entries(mix).flatMap(([source, values]) =>
  values.map((value, i) => ({
    [YEAR]: String(2019 + i),
    [SOURCE]: source,
    [GENERATION]: value,
  })),
);

// Plot: reads only data and the constants above
const years = [...new Set(data.map((d) => d[YEAR]))];
const sources = [...new Set(data.map((d) => d[SOURCE]))];
const title = "bar-stacked · javascript · highcharts · anyplot.ai";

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
  subtitle: {
    text: "Electricity generation mix by source (TWh)",
    style: { color: t.inkSoft, fontSize: "14px" },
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
    title: {
      text: GENERATION,
      style: { color: t.inkSoft, fontSize: "16px" },
    },
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    stackLabels: {
      enabled: true,
      style: {
        color: t.inkSoft,
        fontSize: "14px",
        fontWeight: "normal",
        textOutline: "none",
      },
    },
  },
  legend: {
    align: "center",
    verticalAlign: "bottom",
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  plotOptions: {
    series: { animation: false },
    column: {
      stacking: "normal",
      borderWidth: 0,
      borderRadius: 2,
    },
  },
  series: sources.map((source) => ({
    name: source,
    data: years.map(
      (year) =>
        data.find((d) => d[YEAR] === year && d[SOURCE] === source)?.[
          GENERATION
        ] ?? null,
    ),
  })),
});
