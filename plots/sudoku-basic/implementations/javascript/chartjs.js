// anyplot.ai
// sudoku-basic: Basic Sudoku Grid
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const GRID = "grid"; // role: grid

// Data: replace this block with your own 9×9 grid, one record per row (0 = empty cell)
const data = [
  [5, 3, 0, 0, 7, 0, 0, 0, 0],
  [6, 0, 0, 1, 9, 5, 0, 0, 0],
  [0, 9, 8, 0, 0, 0, 0, 6, 0],
  [8, 0, 0, 0, 6, 0, 0, 0, 3],
  [4, 0, 0, 8, 0, 3, 0, 0, 1],
  [7, 0, 0, 0, 2, 0, 0, 0, 6],
  [0, 6, 0, 0, 0, 0, 2, 8, 0],
  [0, 0, 0, 4, 1, 9, 0, 0, 5],
  [0, 0, 0, 0, 8, 0, 0, 7, 9],
].map((cells) => ({ [GRID]: cells }));

// Plot: reads only data and the tokens above
const SIZE = data.length;
const BOX = Math.sqrt(SIZE);
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// One digit glyph per value, drawn once and used as the point style of its givens
const glyphPx = 160;
const glyphs = {};
for (const v of new Set(data.flatMap((d) => d[GRID]).filter((v) => v))) {
  const g = document.createElement("canvas");
  g.width = g.height = glyphPx;
  const gc = g.getContext("2d");
  gc.font = `bold ${Math.round(glyphPx * 0.6)}px Arial, sans-serif`;
  gc.fillStyle = t.ink;
  gc.textAlign = "center";
  gc.textBaseline = "middle";
  gc.fillText(String(v), glyphPx / 2, glyphPx / 2 + glyphPx * 0.04);
  glyphs[v] = g;
}

// Givens as scatter points at the cell centers (row 0 on top)
const givens = data.flatMap((row, r) =>
  row[GRID].map((v, c) => ({ x: c + 0.5, y: r + 0.5, v })).filter((p) => p.v),
);

// The axes draw the grid: thin line per cell, thick line on every box boundary
const gridAxis = {
  min: 0,
  max: SIZE,
  border: { display: false },
  ticks: { display: false, stepSize: 1 },
  grid: {
    color: (c) => (c.tick.value % BOX === 0 ? t.ink : t.inkSoft),
    lineWidth: (c) => (c.tick.value % BOX === 0 ? 4 : 1),
    drawTicks: false,
  },
};

new Chart(canvas, {
  type: "scatter",
  data: {
    datasets: [
      {
        data: givens,
        pointStyle: givens.map((p) => glyphs[p.v]),
        pointRadius: 17,
        pointHoverRadius: 17,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 0, right: 56, bottom: 56, left: 56 } },
    plugins: {
      title: {
        display: true,
        text: "sudoku-basic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 28, weight: "normal" },
        padding: { top: 12, bottom: 16 },
      },
      legend: { display: false },
      tooltip: {
        displayColors: false,
        callbacks: {
          title: () => "",
          label: (c) =>
            `Row ${Math.floor(c.raw.y) + 1}, column ${Math.floor(c.raw.x) + 1}: ${c.raw.v}`,
        },
      },
    },
    scales: {
      x: { ...gridAxis },
      y: { ...gridAxis, reverse: true },
    },
  },
});
