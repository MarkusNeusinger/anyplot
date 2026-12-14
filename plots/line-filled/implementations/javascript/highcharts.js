// anyplot.ai
// line-filled: Filled Line Plot
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-09-05

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const DAY = "Day"; // role: x
const LEVEL = "Water Level (m)"; // role: y

// Seeded generator so the sample is the same on every render
function lcg(seed) {
  let state = seed;
  return () => {
    state = (state * 1664525 + 1013904223) % 4294967296;
    return state / 4294967296;
  };
}

// Data: replace this block with your own records, one object per row
const rand = lcg(42);
let level = 42;
const data = Array.from({ length: 30 }, (_, i) => {
  level = Math.max(20, level + (rand() - 0.42) * 4);
  return { [DAY]: i, [LEVEL]: Math.round(level * 10) / 10 };
});

// Plot: reads only data and the constants above
Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "area",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "Reservoir Water Level · line-filled · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  xAxis: {
    title: { text: DAY, style: { color: t.inkSoft, fontSize: "16px" } },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    categories: data.map((d) => String(d[DAY])),
    tickInterval: 5,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  yAxis: {
    title: { text: LEVEL, style: { color: t.inkSoft, fontSize: "16px" } },
    min: 0,
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  legend: { enabled: false },
  tooltip: {
    backgroundColor: t.elevatedBg,
    borderColor: t.grid,
    style: { color: t.ink, fontSize: "13px" },
    headerFormat: DAY + " {point.key}<br/>",
    pointFormat: LEVEL + ": <b>{point.y}</b>",
  },
  plotOptions: {
    series: { animation: false },
    area: {
      lineWidth: 2.5,
      color: t.palette[0],
      fillColor: {
        linearGradient: { x1: 0, y1: 0, x2: 0, y2: 1 },
        stops: [
          [0, t.palette[0] + "78"],
          [1, t.palette[0] + "21"],
        ],
      },
      marker: { enabled: true, radius: 4.5, fillColor: t.palette[0], lineColor: t.pageBg, lineWidth: 1.5 },
      threshold: 0,
    },
  },
  series: [{ name: LEVEL, data: data.map((d) => d[LEVEL]) }],
});
