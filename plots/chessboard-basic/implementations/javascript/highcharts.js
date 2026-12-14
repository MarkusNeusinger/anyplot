// anyplot.ai
// chessboard-basic: Chess Board Grid Visualization
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-09-01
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

// Only the dark squares are drawn as points; the light squares are the page
// background showing through. Standard coloring puts light squares on h1 and
// a8, so a square is dark when its file index + rank index is even.
const darkSquares = data
  .map((d) => ({
    x: files.indexOf(d[FILE]),
    y: ranks.indexOf(d[RANK]),
    name: d[FILE] + d[RANK],
  }))
  .filter((p) => (p.x + p.y) % 2 === 0);

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "scatter",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    events: {
      load: function () {
        // Square markers are sized in pixels, so the tile size is known only
        // once the plot area is laid out. A category axis reserves 0.5 units
        // of padding on each side, so each cell spans plotSize / (n + 1)
        // pixels; size the marker to that so squares tile edge to edge.
        const cell =
          Math.min(this.plotSizeX / (files.length + 1), this.plotSizeY / (ranks.length + 1));
        this.series[0].points.forEach((point) => {
          point.update({ marker: { radius: cell / 2 } }, false);
        });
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
    lineWidth: 0,
    tickLength: 0,
    gridLineWidth: 0,
    labels: { style: { color: t.inkSoft, fontSize: "18px" } },
  },
  yAxis: {
    categories: ranks,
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
      name: "Dark squares",
      data: darkSquares,
      // Semantic exception (default-style-guide.md): wood -> ochre.
      color: t.palette[3],
      marker: { symbol: "square", radius: 40, lineWidth: 0 },
    },
  ],
});
