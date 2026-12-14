// anyplot.ai
// line-markers: Line Plot with Markers
// Library: Highcharts | Node
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-09-05

const t = window.ANYPLOT_TOKENS;

// Constants
const MIN_SPEC_HRC = 56;

// Columns: set these to your data's column names
const WEEK = "Production Week"; // role: x
const FURNACE_A = "Furnace A"; // role: y
const FURNACE_B = "Furnace B"; // role: y
const HARDNESS = "Hardness (HRC)"; // label of the y axis
const YS = [FURNACE_A, FURNACE_B];

// Data: weekly hardness readings (Rockwell HRC) from two heat-treatment furnace runs.
// Furnace B week 7 dips below the minimum spec after a refractory lining check.
const hardnessA = [58.2, 59.1, 57.8, 60.3, 59.6, 61.2, 60.8, 62.1, 61.5, 63.0];
const hardnessB = [55.4, 56.0, 57.3, 56.8, 58.1, 57.6, 52.5, 58.4, 59.8, 60.2];
const data = hardnessA.map((v, i) => ({ [WEEK]: i + 1, [FURNACE_A]: v, [FURNACE_B]: hardnessB[i] }));

// Plot: reads only data and the constants above
const rows = [...data].sort((a, b) => a[WEEK] - b[WEEK]);
const symbols = ["circle", "diamond", "square", "triangle", "triangle-down"];
const dashes = ["Solid", "ShortDash", "Dot", "DashDot", "LongDash"];

// Callouts derive from the data: the lowest reading of the last series, and the final gap
const lastCol = YS[YS.length - 1];
const lowRow = rows.reduce((m, d) => (d[lastCol] < m[lastCol] ? d : m));
const finalRow = rows[rows.length - 1];
const gap = finalRow[YS[0]] - finalRow[lastCol];

const labelStyle = { color: t.ink, fontSize: "13px", fontWeight: "600", textOutline: "none" };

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
    text: "line-markers · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  xAxis: {
    tickInterval: 1,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    labels: { format: "Week {value}", style: { color: t.inkSoft, fontSize: "14px" } },
    title: { text: WEEK, style: { color: t.inkSoft, fontSize: "16px" } },
  },
  yAxis: {
    title: { text: HARDNESS, style: { color: t.inkSoft, fontSize: "16px" } },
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
          style: { color: t.inkSoft, fontSize: "13px", fontWeight: "600" },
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
  series: YS.map((name, i) => ({
    name,
    dashStyle: dashes[i % dashes.length],
    marker: { symbol: symbols[i % symbols.length] },
    data: rows.map((d) => {
      const point = { x: d[WEEK], y: d[name] };
      if (i === YS.length - 1 && d === lowRow) {
        point.marker = { radius: 9, fillColor: t.amber, lineColor: t.ink, lineWidth: 2 };
        point.dataLabels = {
          enabled: true,
          format: "Refractory dip",
          align: "right",
          x: -12,
          y: 18,
          style: labelStyle,
        };
      }
      if (i === 0 && d === finalRow) {
        point.dataLabels = {
          enabled: true,
          format: `+${gap.toFixed(1)} HRC vs B`,
          align: "center",
          y: -18,
          style: labelStyle,
        };
      }
      return point;
    }),
  })),
});
