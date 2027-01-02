// anyplot.ai
// chessboard-basic: Chess Board Grid Visualization
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const FILE = "File"; // role: columns
const RANK = "Rank"; // role: rows

// Data: replace this block with your own records, one row per square
const data = [];
for (const file of ["a", "b", "c", "d", "e", "f", "g", "h"]) {
  for (const rank of ["1", "2", "3", "4", "5", "6", "7", "8"]) {
    data.push({ [FILE]: file, [RANK]: rank });
  }
}

// Plot: reads only data and the constants above
const files = [...new Set(data.map((d) => d[FILE]))];
const ranks = [...new Set(data.map((d) => d[RANK]))];

// Both square colors are drawn as points, so the board keeps its orientation on
// either page. Standard coloring puts light squares on h1 and a8, so a square
// is dark when its file index + rank index is even.
const DARK = t.palette[3]; // semantic exception (default-style-guide.md): wood -> ochre
const LIGHT = "#EFD9B4"; // cream, lighter than the ochre in both themes
const squares = data.map((d) => {
  const x = files.indexOf(d[FILE]);
  const y = ranks.indexOf(d[RANK]);
  return { x, y, name: d[FILE] + d[RANK], color: (x + y) % 2 === 0 ? DARK : LIGHT };
});

// Fixed margins make the plot area an exact square whose side is a whole
// multiple of the cell count, so each square marker is a whole-pixel cell.
const MOUNT = window.ANYPLOT_SIZE.width;
const MARGIN = 100;
const SIDE = MOUNT - 2 * MARGIN - ((MOUNT - 2 * MARGIN) % files.length);
const CELL = SIDE / files.length;

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "scatter",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    marginTop: MARGIN,
    marginLeft: MARGIN,
    marginRight: MOUNT - MARGIN - SIDE,
    marginBottom: window.ANYPLOT_SIZE.height - MARGIN - SIDE,
    plotBorderWidth: 2,
    plotBorderColor: t.inkSoft,
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "chessboard-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  xAxis: {
    min: -0.5,
    max: files.length - 0.5,
    tickPositions: files.map((_, i) => i),
    minPadding: 0,
    maxPadding: 0,
    startOnTick: false,
    endOnTick: false,
    lineWidth: 0,
    tickLength: 0,
    gridLineWidth: 0,
    labels: {
      formatter: function () {
        return files[this.value];
      },
      style: { color: t.inkSoft, fontSize: "18px" },
    },
  },
  yAxis: {
    min: -0.5,
    max: ranks.length - 0.5,
    tickPositions: ranks.map((_, i) => i),
    minPadding: 0,
    maxPadding: 0,
    startOnTick: false,
    endOnTick: false,
    lineWidth: 0,
    tickLength: 0,
    gridLineWidth: 0,
    title: { text: null },
    labels: {
      formatter: function () {
        return ranks[this.value];
      },
      style: { color: t.inkSoft, fontSize: "18px" },
    },
  },
  legend: { enabled: false },
  tooltip: {
    backgroundColor: t.elevatedBg,
    style: { color: t.ink, fontSize: "14px" },
    formatter: function () {
      return "Square " + this.point.name;
    },
  },
  plotOptions: {
    series: { animation: false, states: { hover: { enabled: false } } },
  },
  series: [
    {
      name: "Squares",
      data: squares,
      color: DARK,
      marker: { symbol: "square", radius: CELL / 2, lineWidth: 0 },
    },
  ],
});
