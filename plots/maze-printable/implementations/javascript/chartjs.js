// anyplot.ai
// maze-printable: Printable Maze Puzzle
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;

// Columns: the maze parameters
const WIDTH = "width"; // role: width
const HEIGHT = "height"; // role: height
const SEED = "seed"; // role: seed

// Sides of a cell
const [NORTH, SOUTH, WEST, EAST] = ["N", "S", "W", "E"];

// Tiny fixed-seed LCG — the browser has no seeded RNG.
function makeRng(seed) {
  let state = seed >>> 0;
  return function () {
    state = (Math.imul(state, 1103515245) + 12345) >>> 0;
    return state / 4294967296;
  };
}

// Data: one record, the maze to generate
const data = [{ [WIDTH]: 20, [HEIGHT]: 20, [SEED]: 42 }];

// Plot: recursive-backtracker DFS on the grid graph. A spanning tree over the
// cell graph gives exactly one route between any two cells (a perfect maze).
const cols = data[0][WIDTH];
const rows = data[0][HEIGHT];
const rng = makeRng(data[0][SEED]);
const passages = Array.from({ length: cols * rows }, () => new Set());
const visited = new Array(cols * rows).fill(false);
const stack = [[0, 0]];
visited[0] = true;
while (stack.length > 0) {
  const [c, r] = stack[stack.length - 1];
  const options = [
    [c, r - 1, NORTH, SOUTH],
    [c, r + 1, SOUTH, NORTH],
    [c - 1, r, WEST, EAST],
    [c + 1, r, EAST, WEST],
  ].filter(([nc, nr]) => nc >= 0 && nc < cols && nr >= 0 && nr < rows && !visited[nr * cols + nc]);
  if (options.length === 0) {
    stack.pop();
    continue;
  }
  const [nc, nr, dir, back] = options[Math.floor(rng() * options.length)];
  passages[r * cols + c].add(dir);
  passages[nr * cols + nc].add(back);
  visited[nr * cols + nc] = true;
  stack.push([nc, nr]);
}

// Wall segments as points, with a null point between segments so the line
// breaks. Row 0 is drawn at the top.
const wallPoints = [];
const addWall = (x1, y1, x2, y2) => wallPoints.push({ x: x1, y: y1 }, { x: x2, y: y2 }, { x: null, y: null });
for (let r = 0; r < rows; r++) {
  for (let c = 0; c < cols; c++) {
    const open = passages[r * cols + c];
    const y = rows - r;
    if (!open.has(NORTH)) addWall(c, y, c + 1, y);
    if (!open.has(WEST)) addWall(c, y - 1, c, y);
    if (r === rows - 1 && !open.has(SOUTH)) addWall(c, y - 1, c + 1, y - 1);
    if (c === cols - 1 && !open.has(EAST)) addWall(c + 1, y - 1, c + 1, y);
  }
}

// Start (top-left cell) and goal (bottom-right cell) at cell centers.
const startPoint = [{ x: 0.5, y: rows - 0.5 }];
const goalPoint = [{ x: cols - 0.5, y: 0.5 }];

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

const title = "maze-printable · javascript · chartjs · anyplot.ai";

new Chart(canvas, {
  type: "line",
  data: {
    datasets: [
      {
        label: "Walls",
        data: wallPoints,
        spanGaps: false,
        clip: false, // the outer boundary sits on the chart-area edge; clipping would halve it
        pointRadius: 0,
        pointHitRadius: 0,
        borderWidth: 9,
        borderColor: t.ink,
        borderCapStyle: "square",
        borderJoinStyle: "miter",
        tension: 0,
      },
      {
        label: "Start",
        data: startPoint,
        showLine: false,
        pointStyle: "triangle",
        pointRadius: 16,
        pointHoverRadius: 16,
        pointBorderWidth: 0,
        pointHoverBorderWidth: 0,
        backgroundColor: t.palette[0],
        borderColor: t.palette[0],
      },
      {
        label: "Goal",
        data: goalPoint,
        showLine: false,
        pointStyle: "rectRot",
        pointRadius: 16,
        pointHoverRadius: 16,
        pointBorderWidth: 0,
        pointHoverBorderWidth: 0,
        backgroundColor: t.palette[1],
        borderColor: t.palette[1],
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: 24 },
    plugins: {
      tooltip: {
        filter: (item) => item.dataset.label !== "Walls",
        displayColors: false,
        callbacks: { title: () => "", label: (item) => item.dataset.label },
      },
      title: { display: true, text: title, color: t.ink, font: { size: 22 } },
      legend: {
        display: true,
        position: "bottom",
        labels: {
          color: t.ink,
          font: { size: 16 },
          usePointStyle: true,
          filter: (item) => item.text !== "Walls",
        },
      },
    },
    scales: {
      x: { type: "linear", min: 0, max: cols, display: false },
      y: { type: "linear", min: 0, max: rows, display: false },
    },
  },
});
