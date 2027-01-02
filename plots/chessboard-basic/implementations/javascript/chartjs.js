// anyplot.ai
// chessboard-basic: Chess Board Grid Visualization
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const FILE = "File";  // role: columns
const RANK = "Rank";  // role: rows

// Data
// Standard 8x8 board: one row per square, files a-h and ranks 1-8.
const data = [];
for (const rank of ["1", "2", "3", "4", "5", "6", "7", "8"]) {
  for (const file of ["a", "b", "c", "d", "e", "f", "g", "h"]) {
    data.push({ [FILE]: file, [RANK]: rank });
  }
}

// Plot
const FILES = [...new Set(data.map((d) => d[FILE]))];
const RANKS = [...new Set(data.map((d) => d[RANK]))];
// Light squares fall on h1 and a8 (file-index + rank-index is odd).
const squares = data.map((d) => {
  const c = FILES.indexOf(d[FILE]);
  const r = RANKS.indexOf(d[RANK]);
  return { x: c, y: r, file: d[FILE], rank: d[RANK], isLight: (c + r) % 2 === 1 };
});

// Semantic exception (default-style-guide.md): a chess board is a real-world
// object with a strong cream/wood color expectation, so dark squares use the
// Imprint ochre hue (earth/wood) instead of the canonical position-2 lavender,
// and light squares use one cream tone in both themes: a real board does not
// change its colors with the page, so h1 and a8 stay light on the dark page too.
const LIGHT_SQUARE = "#EFD9B4";
const DARK_SQUARE = t.palette[3]; // #BD8233 ochre — wood association

// --- Square-aspect layout plugin --------------------------------------------
// The title block eats vertical space the axis labels don't eat horizontally,
// so the raw chart area isn't square. Shrink it to the largest centered
// square before the scatter points (and their pixel-derived radius) are laid
// out, then draw a crisp outer frame so the board reads as one solid block
// even where a corner square's fill is close in value to the page background.
const squareBoard = {
  id: "squareBoard",
  afterLayout(chart) {
    const { x, y } = chart.scales;
    if (!x || !y) return;
    const width = x.right - x.left;
    const height = y.bottom - y.top;
    const side = Math.min(width, height);
    x.left += (width - side) / 2;
    x.right = x.left + side;
    y.top += (height - side) / 2;
    y.bottom = y.top + side;
    chart.chartArea.left = x.left;
    chart.chartArea.right = x.right;
    chart.chartArea.top = y.top;
    chart.chartArea.bottom = y.bottom;
    // LinearScale caches _startPixel/_length in configure() during layout —
    // it must re-run for the shrunk box to affect pixel conversion.
    x.configure();
    y.configure();
  },
  afterDatasetsDraw(chart) {
    const { ctx, chartArea: area } = chart;
    ctx.save();
    ctx.strokeStyle = t.inkSoft;
    ctx.lineWidth = 2.5;
    ctx.strokeRect(area.left, area.top, area.right - area.left, area.bottom - area.top);
    ctx.restore();
  },
};

// --- Mount -------------------------------------------------------------------
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// --- Chart -------------------------------------------------------------------
new Chart(canvas, {
  type: "scatter",
  plugins: [squareBoard],
  data: {
    datasets: [
      {
        data: squares,
        showLine: false,
        pointStyle: "rect",
        pointBackgroundColor: (ctx) => (ctx.raw.isLight ? LIGHT_SQUARE : DARK_SQUARE),
        pointBorderColor: t.grid,
        pointBorderWidth: 1.5,
        pointRadius: (ctx) => {
          const { x, y } = ctx.chart.scales;
          if (!x || !y) return 8;
          const pxPerCol = Math.abs(x.getPixelForValue(1) - x.getPixelForValue(0));
          const pxPerRow = Math.abs(y.getPixelForValue(1) - y.getPixelForValue(0));
          // A "rect" point is drawn with a side of radius * sqrt(2); +0.5 px hides seams
          return Math.min(pxPerCol, pxPerRow) / Math.SQRT2 + 0.5;
        },
        pointHoverBackgroundColor: (ctx) => (ctx.raw.isLight ? LIGHT_SQUARE : DARK_SQUARE),
        pointHoverBorderColor: t.ink,
        pointHoverBorderWidth: 2,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    interaction: { mode: "nearest", intersect: false },
    layout: { padding: { top: 8, right: 24, bottom: 8, left: 8 } },
    plugins: {
      title: {
        display: true,
        text: "chessboard-basic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 26, weight: "500" },
        padding: { bottom: 20 },
      },
      legend: { display: false },
      tooltip: {
        callbacks: {
          title: (items) => `${items[0].raw.file}${items[0].raw.rank}`,
          label: (item) => (item.raw.isLight ? "Light square" : "Dark square"),
        },
      },
    },
    scales: {
      x: {
        type: "linear",
        min: -0.5,
        max: FILES.length - 0.5,
        afterBuildTicks: (axis) => {
          axis.ticks = FILES.map((_, i) => ({ value: i }));
        },
        ticks: { callback: (v) => FILES[v] ?? "", color: t.inkSoft, font: { size: 16 } },
        grid: { display: false },
        border: { display: false },
      },
      y: {
        type: "linear",
        min: -0.5,
        max: RANKS.length - 0.5,
        afterBuildTicks: (axis) => {
          axis.ticks = RANKS.map((_, i) => ({ value: i }));
        },
        ticks: { callback: (v) => RANKS[v] ?? "", color: t.inkSoft, font: { size: 16 } },
        grid: { display: false },
        border: { display: false },
      },
    },
  },
});
