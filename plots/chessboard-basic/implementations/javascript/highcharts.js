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

// Standard coloring puts light squares on h1 and a8, so a square is dark when
// its file index + rank index is even. Both colors are drawn as points so the
// board keeps its orientation and its edge against the page in both themes.
const squares = data.map((d) => ({
  x: files.indexOf(d[FILE]),
  y: ranks.indexOf(d[RANK]),
  name: d[FILE] + d[RANK],
}));
const isDark = (p) => (p.x + p.y) % 2 === 0;

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "scatter",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    // Equal margins left/right and top/bottom leave a square plot area, so
    // every cell is a true square.
    marginTop: 90,
    marginBottom: 70,
    marginLeft: 80,
    marginRight: 80,
    events: {
      load: function () {
        // Square markers are sized in pixels: one cell is the plot size over
        // axis units, with a hair of overlap to hide seams.
        this.xAxis[0].setExtremes(-0.5, files.length - 0.5, false);
        this.yAxis[0].setExtremes(-0.5, ranks.length - 0.5, false);
        this.redraw(false);
        const cell = Math.min(this.xAxis[0].transA, this.yAxis[0].transA);
        this.series.forEach((s) => s.update({ marker: { radius: cell / 2 + 0.5 } }, false));
        this.redraw();
      },
    },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "chessboard-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  xAxis: {
    categories: files,
    min: -0.5,
    max: files.length - 0.5,
    startOnTick: false,
    endOnTick: false,
    minPadding: 0,
    maxPadding: 0,
    tickPositions: [0, 1, 2, 3, 4, 5, 6, 7],
    lineWidth: 0,
    tickLength: 0,
    gridLineWidth: 0,
    labels: { style: { color: t.inkSoft, fontSize: "18px" } },
  },
  yAxis: {
    categories: ranks,
    min: -0.5,
    max: ranks.length - 0.5,
    startOnTick: false,
    endOnTick: false,
    minPadding: 0,
    maxPadding: 0,
    tickPositions: [0, 1, 2, 3, 4, 5, 6, 7],
    lineWidth: 0,
    tickLength: 0,
    gridLineWidth: 0,
    title: { text: null },
    labels: { style: { color: t.inkSoft, fontSize: "18px" } },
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
      name: "Light squares",
      data: squares.filter((p) => !isDark(p)),
      // Cream stays lighter than the ochre on both page colors.
      color: "#E8D6A9",
      marker: { symbol: "square", radius: 40, lineWidth: 0 },
    },
    {
      name: "Dark squares",
      data: squares.filter(isDark),
      // Semantic exception (default-style-guide.md): wood -> ochre.
      color: t.palette[3],
      marker: { symbol: "square", radius: 40, lineWidth: 0 },
    },
  ],
});
