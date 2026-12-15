// anyplot.ai
// crossword-basic: Crossword Puzzle Grid
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;

// Columns: the fields of each cell record
const ROW = "row";  // role: grid
const COL = "col";  // role: grid
const BLOCKED = "isBlocked";  // role: grid
const NUMBER = "number";  // role: numbers

// Data: replace this block with your own grid, one record per cell
// Standard 15x15 grid with 180-degree rotational symmetry: only the "primary"
// half is listed below, and each entry's rotational partner
// (SIZE-1-row, SIZE-1-col) is added automatically. Row 0 is the top row.
const SIZE = 15;
const PRIMARY_BLOCKS = [
  [0, 3], [0, 11],
  [1, 7],
  [2, 3], [2, 11],
  [3, 0], [3, 7], [3, 14],
  [4, 4], [4, 10],
  [5, 2], [5, 7], [5, 12],
  [6, 5], [6, 9],
  [7, 0], [7, 3], [7, 11], [7, 14],
];
const blocked = new Set();
PRIMARY_BLOCKS.forEach(([r, c]) => {
  blocked.add(`${r},${c}`);
  blocked.add(`${SIZE - 1 - r},${SIZE - 1 - c}`);
});
const isBlocked = (r, c) => blocked.has(`${r},${c}`);

// Standard numbering: a cell gets a number if it starts an across entry
// (leftmost column or left neighbor blocked, plus a run of 2+ cells) or a
// down entry (topmost row or top neighbor blocked, plus a run of 2+ cells).
const numbering = new Map();
let clueCount = 1;
for (let r = 0; r < SIZE; r++) {
  for (let c = 0; c < SIZE; c++) {
    if (isBlocked(r, c)) continue;
    const startsAcross = (c === 0 || isBlocked(r, c - 1)) && c < SIZE - 1 && !isBlocked(r, c + 1);
    const startsDown = (r === 0 || isBlocked(r - 1, c)) && r < SIZE - 1 && !isBlocked(r + 1, c);
    if (startsAcross || startsDown) {
      numbering.set(`${r},${c}`, clueCount);
      clueCount += 1;
    }
  }
}

const data = [];
for (let r = 0; r < SIZE; r++) {
  for (let c = 0; c < SIZE; c++) {
    data.push({
      [ROW]: r,
      [COL]: c,
      [BLOCKED]: isBlocked(r, c),
      [NUMBER]: numbering.get(`${r},${c}`) ?? null,
    });
  }
}

// Plot: reads only data and the tokens above
const gridSize = Math.max(...data.map((d) => d[ROW])) + 1;
// y runs upward in Chart.js, so row 0 maps to the top of the chart
const cells = data.map((d) => ({ x: d[COL], y: gridSize - 1 - d[ROW], ...d }));

// Monochrome board: entry cells in the light page tone, blocking cells in the
// dark page tone, so the board reads as printed paper in both themes. The
// ink-colored outer frame keeps the board edge visible on the dark page,
// where the blocking cells share the page color.
const PAPER_ENTRY = "#FAF8F1";
const PAPER_BLOCK = "#1A1A17";
const PAPER_GRID = "rgba(26, 26, 23, 0.22)";

// Chart area is made a true square; the plugin only adds the clue numbers and
// the frame. Cells are the dataset's own rect points.
const crosswordGrid = {
  id: "crosswordGrid",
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
    // LinearScale caches _startPixel/_length in configure() during layout
    x.configure();
    y.configure();
  },
  afterDatasetsDraw(chart) {
    const { ctx, chartArea: area, scales } = chart;
    const { x, y } = scales;
    const cellSize = x.getPixelForValue(0.5) - x.getPixelForValue(-0.5);

    ctx.save();
    ctx.fillStyle = PAPER_BLOCK;
    ctx.font = `600 ${Math.round(cellSize * 0.24)}px sans-serif`;
    ctx.textAlign = "left";
    ctx.textBaseline = "top";
    const pad = cellSize * 0.08;
    cells.forEach((cell) => {
      if (cell[NUMBER] === null) return;
      ctx.fillText(String(cell[NUMBER]), x.getPixelForValue(cell.x - 0.5) + pad, y.getPixelForValue(cell.y + 0.5) + pad);
    });
    ctx.restore();

    ctx.save();
    ctx.strokeStyle = t.ink;
    ctx.lineWidth = 4;
    ctx.strokeRect(area.left, area.top, area.right - area.left, area.bottom - area.top);
    ctx.restore();
  },
};

const cellRadius = (c) => {
  const { x, y } = c.chart.scales;
  if (!x || !y) return 8;
  const px = Math.min(Math.abs(x.getPixelForValue(1) - x.getPixelForValue(0)), Math.abs(y.getPixelForValue(1) - y.getPixelForValue(0)));
  return px / Math.SQRT2; // a rect point of radius r is a square of side r*sqrt(2)
};

// --- Mount -------------------------------------------------------------------
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// --- Chart -------------------------------------------------------------------
new Chart(canvas, {
  type: "scatter",
  plugins: [crosswordGrid],
  data: {
    datasets: [
      {
        data: cells,
        showLine: false,
        pointStyle: "rect",
        // A rect point of radius r is a square of side r*sqrt(2): size it to one cell
        pointRadius: cellRadius,
        pointHoverRadius: cellRadius,
        backgroundColor: cells.map((d) => (d[BLOCKED] ? PAPER_BLOCK : PAPER_ENTRY)),
        pointHoverBackgroundColor: cells.map((d) => (d[BLOCKED] ? PAPER_BLOCK : PAPER_ENTRY)),
        borderColor: PAPER_GRID,
        borderWidth: 1.5,
        pointHoverBorderColor: t.palette[0],
        pointHoverBorderWidth: 3,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 8, right: 24, bottom: 8, left: 8 } },
    plugins: {
      title: {
        display: true,
        text: "crossword-basic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 26, weight: "500" },
        padding: { bottom: 20 },
      },
      legend: { display: false },
      tooltip: {
        callbacks: {
          title: (items) => `Row ${items[0].raw[ROW] + 1}, Col ${items[0].raw[COL] + 1}`,
          label: (item) => {
            if (item.raw[BLOCKED]) return "Blocked cell";
            return item.raw[NUMBER] ? `Entry cell · clue ${item.raw[NUMBER]}` : "Entry cell";
          },
        },
      },
    },
    scales: {
      x: {
        type: "linear",
        min: -0.5,
        max: gridSize - 0.5,
        ticks: { display: false },
        grid: { display: false },
        border: { display: false },
      },
      y: {
        type: "linear",
        min: -0.5,
        max: gridSize - 0.5,
        ticks: { display: false },
        grid: { display: false },
        border: { display: false },
      },
    },
  },
});
