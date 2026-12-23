// anyplot.ai
// bar-stacked-grouped: Grouped Stacked Bar Chart (Clustered Stacked Bars)
// Library: Highcharts | Node
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-12-23
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const YEAR = "Year";  // role: category
const SCENARIO = "Emissions scenario";  // role: group
const SOURCE = "Contributor";  // role: component
const RISE = "Sea-level rise since 2020 (cm)";  // role: value

// Data: replace this block with your own records, one object per row
const sources = ["Thermal expansion", "Mountain glaciers", "Greenland ice sheet", "Antarctic ice sheet", "Land water storage"];
const scenarios = ["Low", "Intermediate", "High"];
const projections = {
  2040: [[6, 7, 8], [3, 3, 4], [1, 2, 2], [1, 1, 2], [0, 1, 1]],
  2060: [[10, 13, 16], [5, 6, 7], [3, 4, 6], [2, 3, 5], [1, 1, 2]],
  2080: [[13, 19, 26], [7, 9, 11], [4, 7, 11], [3, 5, 9], [1, 2, 2]],
  2100: [[15, 24, 36], [8, 11, 14], [5, 9, 17], [4, 7, 15], [2, 2, 3]],
};
const data = Object.entries(projections).flatMap(([year, rows]) =>
  rows.flatMap((values, s) =>
    values.map((cm, g) => ({ [YEAR]: year, [SCENARIO]: scenarios[g], [SOURCE]: sources[s], [RISE]: cm })),
  ),
);

// Plot: reads only data and the constants above
const years = [...new Set(data.map((d) => d[YEAR]))];
const groups = [...new Set(data.map((d) => d[SCENARIO]))];
const components = [...new Set(data.map((d) => d[SOURCE]))];
const slot = groups.length + 1; // one empty stack width between clusters
const stackX = (yi, gi) => yi * slot + gi;
const stackPositions = years.flatMap((_, yi) => groups.map((_, gi) => stackX(yi, gi)));
const clusterCenters = years.map((_, yi) => stackX(yi, (groups.length - 1) / 2));

const axisLabelStyle = { color: t.inkSoft, fontSize: "14px" };

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "column",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    spacing: [24, 32, 24, 24],
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "bar-stacked-grouped · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: `${RISE} by ${SOURCE.toLowerCase()} · one stack per ${SCENARIO.toLowerCase()}, one cluster per ${YEAR.toLowerCase()}`,
    style: { color: t.inkSoft, fontSize: "15px" },
  },
  xAxis: [
    {
      min: -0.6,
      max: stackPositions[stackPositions.length - 1] + 0.6,
      tickPositions: stackPositions,
      tickLength: 0,
      lineColor: t.inkSoft,
      labels: {
        formatter: function () {
          return groups[Math.round(this.value) % slot];
        },
        style: axisLabelStyle,
      },
    },
    {
      linkedTo: 0,
      tickPositions: clusterCenters,
      tickLength: 0,
      lineWidth: 0,
      offset: 28,
      labels: {
        formatter: function () {
          return years[Math.floor(this.value / slot)];
        },
        style: { color: t.ink, fontSize: "18px", fontWeight: "600" },
      },
      title: { text: `${YEAR} (clusters) · ${SCENARIO} (stacks)`, style: { color: t.inkSoft, fontSize: "16px" } },
    },
  ],
  yAxis: {
    min: 0,
    title: { text: RISE, style: { color: t.inkSoft, fontSize: "16px" } },
    gridLineColor: t.grid,
    labels: { style: axisLabelStyle },
    reversedStacks: false,
    stackLabels: {
      enabled: true,
      format: "{total}",
      style: { color: t.ink, fontSize: "14px", fontWeight: "600", textOutline: "none" },
    },
  },
  legend: {
    title: { text: SOURCE, style: { color: t.ink, fontSize: "15px", fontWeight: "600" } },
    align: "right",
    verticalAlign: "top",
    layout: "vertical",
    x: 0,
    y: 60,
    itemMarginBottom: 6,
    symbolHeight: 14,
    symbolWidth: 22,
    symbolRadius: 2,
    itemStyle: { color: t.inkSoft, fontSize: "14px", fontWeight: "normal" },
    itemHoverStyle: { color: t.ink },
  },
  tooltip: {
    headerFormat: "",
    pointFormat: "{series.name}: <b>{point.y}</b>",
  },
  plotOptions: {
    series: { animation: false },
    column: {
      stacking: "normal",
      pointRange: 1,
      pointPadding: 0.04,
      groupPadding: 0,
      borderWidth: 1,
      borderColor: t.pageBg,
      borderRadius: 0,
    },
  },
  series: components.map((component) => ({
    name: component,
    data: data
      .filter((d) => d[SOURCE] === component && d[RISE] != null && d[RISE] > 0)
      .map((d) => [stackX(years.indexOf(d[YEAR]), groups.indexOf(d[SCENARIO])), d[RISE]]),
  })),
});
