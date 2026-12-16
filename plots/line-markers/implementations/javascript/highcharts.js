// anyplot.ai
// line-markers: Line Plot with Markers
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-05

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const WEEK = "Production Week"; // role: x
const FURNACES = ["Furnace A", "Furnace B"]; // role: y
const Y_TITLE = "Hardness (HRC)";

const MIN_SPEC_HRC = 56;

// Data: weekly Rockwell hardness readings from two heat-treatment furnace runs.
// Furnace B week 7 dips below the minimum spec after a refractory lining check.
const data = [
  { [WEEK]: 1, "Furnace A": 58.2, "Furnace B": 55.4 },
  { [WEEK]: 2, "Furnace A": 59.1, "Furnace B": 56.0 },
  { [WEEK]: 3, "Furnace A": 57.8, "Furnace B": 57.3 },
  { [WEEK]: 4, "Furnace A": 60.3, "Furnace B": 56.8 },
  { [WEEK]: 5, "Furnace A": 59.6, "Furnace B": 58.1 },
  { [WEEK]: 6, "Furnace A": 61.2, "Furnace B": 57.6 },
  { [WEEK]: 7, "Furnace A": 60.8, "Furnace B": 52.5 },
  { [WEEK]: 8, "Furnace A": 62.1, "Furnace B": 58.4 },
  { [WEEK]: 9, "Furnace A": 61.5, "Furnace B": 59.8 },
  { [WEEK]: 10, "Furnace A": 63.0, "Furnace B": 60.2 },
];

// Plot: reads only data and the constants above
const weeks = data.map((d) => d[WEEK]);
const furnaces = FURNACES;
const [valuesA, valuesB] = furnaces.map((f) => data.map((d) => d[f] ?? null));
const dipIndex = valuesB.indexOf(Math.min(...valuesB.filter((v) => v != null)));
const lastIndex = weeks.length - 1;
const endGap = valuesA[lastIndex] - valuesB[lastIndex];
const labelStyle = { color: t.ink, fontSize: "12px", fontWeight: "600", textOutline: "none" };

const title = "line-markers · javascript · highcharts · anyplot.ai";

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "line",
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
    categories: weeks.map((w) => `Week ${w}`),
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    title: {
      text: WEEK,
      style: { color: t.inkSoft, fontSize: "16px" },
    },
  },
  yAxis: {
    title: {
      text: Y_TITLE,
      style: { color: t.inkSoft, fontSize: "16px" },
    },
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    plotLines: [
      {
        value: MIN_SPEC_HRC,
        color: t.amber,
        width: 1.5,
        dashStyle: "Dash",
        zIndex: 5,
        label: {
          text: `Min spec: ${MIN_SPEC_HRC} HRC`,
          align: "left",
          x: 4,
          y: -6,
          style: { color: t.inkSoft, fontSize: "12px", fontWeight: "600" },
        },
      },
    ],
  },
  legend: {
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  tooltip: { enabled: false },
  plotOptions: {
    series: {
      animation: false,
      lineWidth: 2.5,
      marker: { radius: 6, lineWidth: 1.5, lineColor: t.pageBg },
    },
  },
  series: [
    {
      name: furnaces[0],
      data: valuesA.map((y, i) =>
        i === lastIndex
          ? {
              y,
              dataLabels: {
                enabled: true,
                format: `+${endGap.toFixed(1)} HRC vs B`,
                align: "center",
                y: -18,
                style: labelStyle,
              },
            }
          : y,
      ),
      marker: { symbol: "circle" },
    },
    {
      name: furnaces[1],
      data: valuesB.map((y, i) =>
        i === dipIndex
          ? {
              y,
              marker: { radius: 9, fillColor: t.amber, lineColor: t.ink, lineWidth: 2 },
              dataLabels: {
                enabled: true,
                format: "Refractory dip",
                align: "right",
                x: -12,
                y: 18,
                style: labelStyle,
              },
            }
          : y,
      ),
      marker: { symbol: "diamond" },
      dashStyle: "ShortDash",
    },
  ],
});
