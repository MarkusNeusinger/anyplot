// anyplot.ai
// waffle-basic: Basic Waffle Chart
// Library: Highcharts | Node
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-09-09
//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const DEPARTMENT = "Department"; // role: category
const SHARE = "Budget share (%)"; // role: value

// Data: replace this block with your own records, one object per row
const data = [
  { [DEPARTMENT]: "Engineering", [SHARE]: 34 },
  { [DEPARTMENT]: "Marketing", [SHARE]: 22 },
  { [DEPARTMENT]: "Operations", [SHARE]: 18 },
  { [DEPARTMENT]: "Sales", [SHARE]: 15 },
  { [DEPARTMENT]: "Support", [SHARE]: 11 },
];

// Plot: reads only data and the constants above
// One square per percent, filled row by row in the data's order.
const total = data.reduce((sum, d) => sum + d[SHARE], 0);
const gridSize = Math.ceil(Math.sqrt(total));
let cellIndex = 0;
const series = data.map((d) => {
  const points = [];
  for (let n = 0; n < d[SHARE]; n += 1) {
    const point = { x: cellIndex % gridSize, y: Math.floor(cellIndex / gridSize) };
    if (n === 0) {
      // Stamp the share on the leading square: a cue that does not rest on hue.
      point.dataLabels = {
        enabled: true,
        format: `${d[SHARE]}%`,
        verticalAlign: "middle",
        y: 1,
        style: {
          color: "#FFFFFF",
          textOutline: "1.5px rgba(0, 0, 0, 0.55)",
          fontSize: "12px",
          fontWeight: "700",
        },
      };
    }
    points.push(point);
    cellIndex += 1;
  }
  return { name: `${d[DEPARTMENT]} — ${d[SHARE]}%`, data: points };
});

// Rounded-square marker symbol: a tile-like cell instead of a plain square.
Highcharts.SVGRenderer.prototype.symbols.squareRounded = function (x, y, w, h) {
  const r = Math.round(Math.min(w, h) * 0.22);
  return [
    "M", x + r, y,
    "L", x + w - r, y,
    "Q", x + w, y, x + w, y + r,
    "L", x + w, y + h - r,
    "Q", x + w, y + h, x + w - r, y + h,
    "L", x + r, y + h,
    "Q", x, y + h, x, y + h - r,
    "L", x, y + r,
    "Q", x, y, x + r, y,
    "Z",
  ];
};

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "scatter",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    marginTop: 100,
    marginBottom: 110,
    marginLeft: 105,
    marginRight: 105,
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "waffle-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: "Annual budget allocation by department — each square = 1%",
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: {
    min: -0.5,
    max: gridSize - 0.5,
    tickInterval: 1,
    gridLineWidth: 0,
    lineWidth: 0,
    tickWidth: 0,
    labels: { enabled: false },
    title: { text: null },
  },
  yAxis: {
    min: -0.5,
    max: gridSize - 0.5,
    tickInterval: 1,
    reversed: true,
    gridLineWidth: 0,
    lineWidth: 0,
    tickWidth: 0,
    labels: { enabled: false },
    title: { text: null },
  },
  legend: {
    layout: "horizontal",
    align: "center",
    verticalAlign: "bottom",
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
    symbolHeight: 14,
    symbolWidth: 14,
    symbolRadius: 3,
  },
  tooltip: {
    headerFormat: "",
    pointFormat: "<b>{series.name}</b>",
  },
  plotOptions: {
    series: { animation: false, dataLabels: { enabled: false } },
    scatter: {
      marker: {
        symbol: "squareRounded",
        radius: 410 / gridSize,
        lineWidth: 2,
        lineColor: t.pageBg,
      },
      states: { hover: { halo: { size: 0 } } },
    },
  },
  series,
});
