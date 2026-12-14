// anyplot.ai
// bar-pareto: Pareto Chart with Cumulative Line
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Constants
const THRESHOLD = 80; // the 80/20 reference line of the Pareto principle, in percent

// Columns: set these to your data's column names
const DEFECT = "Defect type"; // role: category
const COUNT = "Defect Count"; // role: count

// Data: replace this block with your own records, one object per row
const data = [
  { [DEFECT]: "Scratches", [COUNT]: 120 },
  { [DEFECT]: "Dents", [COUNT]: 80 },
  { [DEFECT]: "Cracks", [COUNT]: 55 },
  { [DEFECT]: "Misalignment", [COUNT]: 40 },
  { [DEFECT]: "Discoloration", [COUNT]: 30 },
  { [DEFECT]: "Blistering", [COUNT]: 18 },
  { [DEFECT]: "Warping", [COUNT]: 12 },
  { [DEFECT]: "Contamination", [COUNT]: 8 },
];

// Plot: reads only data and the constants above
const rows = [...data].sort((a, b) => b[COUNT] - a[COUNT]);
const categories = rows.map((d) => d[DEFECT]);
const counts = rows.map((d) => d[COUNT]);
const total = counts.reduce((a, b) => a + b, 0);

// Cumulative percentages (one decimal place)
let cumSum = 0;
const cumulativePct = counts.map((c) => {
  cumSum += c;
  return Math.round((cumSum / total) * 1000) / 10;
});

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: "transparent",
    animation: false,
    alignTicks: false,
    style: { fontFamily: "inherit" },
    marginRight: 80,
    plotBorderWidth: 0,
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "bar-pareto · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
    margin: 24,
  },
  xAxis: {
    categories,
    lineColor: t.inkSoft,
    lineWidth: 1,
    tickColor: t.inkSoft,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  yAxis: [
    {
      // Primary axis — raw defect counts (left)
      title: {
        text: COUNT,
        style: { color: t.inkSoft, fontSize: "16px" },
      },
      min: 0,
      gridLineColor: t.grid,
      lineColor: t.inkSoft,
      lineWidth: 1,
      tickColor: t.inkSoft,
      labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    },
    {
      // Secondary axis — cumulative percentage (right)
      title: {
        text: "Cumulative Percentage (%)",
        style: { color: t.inkSoft, fontSize: "16px" },
      },
      min: 0,
      max: 100,
      tickInterval: 20,
      opposite: true,
      gridLineColor: "transparent",
      lineWidth: 0,
      tickColor: t.inkSoft,
      labels: {
        format: "{value}%",
        style: { color: t.inkSoft, fontSize: "14px" },
      },
      plotLines: [
        {
          value: THRESHOLD,
          color: t.inkSoft,
          dashStyle: "ShortDash",
          width: 2,
          zIndex: 5,
          label: {
            text: `${THRESHOLD}% threshold`,
            align: "right",
            x: -4,
            style: { color: t.inkSoft, fontSize: "14px", fontWeight: "600" },
          },
        },
      ],
    },
  ],
  legend: {
    enabled: true,
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  plotOptions: {
    series: { animation: false },
    column: {
      borderWidth: 0,
      groupPadding: 0.05,
      pointPadding: 0.05,
    },
    line: {
      lineWidth: 2.5,
      marker: { enabled: true, radius: 5, symbol: "circle" },
    },
  },
  series: [
    {
      type: "column",
      name: COUNT,
      data: counts,
      color: t.palette[0],
      yAxis: 0,
    },
    {
      type: "line",
      name: "Cumulative %",
      data: cumulativePct,
      color: t.palette[1],
      yAxis: 1,
      marker: { enabled: true, radius: 5, symbol: "circle" },
    },
  ],
});
