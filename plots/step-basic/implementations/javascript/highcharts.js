// anyplot.ai
// step-basic: Basic Step Plot
// Library: highcharts 12.6.0 | JavaScript 22.23.1
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const HOUR = "Hour of Day"; // role: x
const INSTANCES = "Active Instances"; // role: y

// Data: hourly instance count of an auto-scaling web service. Capacity only
// changes at scaling events and holds until the next one, so each value
// applies from its hour until the next ("post" style).
const instances = [
  2, 2, 2, 2, 2, 3, 3, 4, 6, 8, 8, 10, 10, 10, 9, 9, 8, 8, 7, 6, 4, 3, 2, 2,
];
const data = instances.map((n, h) => ({ [HOUR]: h, [INSTANCES]: n }));

// Plot: reads only data and the constants above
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
    text: "step-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  xAxis: {
    title: { text: HOUR, style: { color: t.inkSoft, fontSize: "16px" } },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    tickInterval: 2,
    gridLineColor: t.grid,
    gridLineWidth: 1,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  yAxis: {
    title: { text: INSTANCES, style: { color: t.inkSoft, fontSize: "16px" } },
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    min: 0,
  },
  legend: { enabled: false },
  plotOptions: {
    series: { animation: false },
    line: {
      step: "left", // value holds from its point to the next one ("post")
      lineWidth: 3,
      marker: { enabled: true, radius: 5 },
    },
  },
  series: [
    {
      name: INSTANCES,
      data: data.map((d) => [d[HOUR], d[INSTANCES]]),
    },
  ],
});
