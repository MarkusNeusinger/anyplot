// anyplot.ai
// maze-printable: Printable Maze Puzzle
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;
const size = window.ANYPLOT_SIZE;

// Columns: set these to your cells' field names
const ROW = "row"; // role: extra
const COL = "col"; // role: extra
const WALL_N = "north wall"; // role: extra
const WALL_S = "south wall"; // role: extra
const WALL_E = "east wall"; // role: extra
const WALL_W = "west wall"; // role: extra

// Data: a perfect maze generated in memory; replace this block with your own
// cells, one record per cell with its four walls (true = wall present)
const data = (() => {
  // Deterministic RNG (LCG — the browser has no seeded Math.random)
  const makeLcg = (seed) => {
    let state = seed >>> 0;
    return () => {
      state = (Math.imul(state, 1664525) + 1013904223) >>> 0;
      return state / 4294967296;
    };
  };
  const mazeCols = 26;
  const mazeRows = 26;
  const rng = makeLcg(20260905);
  const at = (r, c) => r * mazeCols + c;
  const grid = Array.from({ length: mazeRows * mazeCols }, (_, i) => ({
    [ROW]: Math.floor(i / mazeCols),
    [COL]: i % mazeCols,
    [WALL_N]: true,
    [WALL_S]: true,
    [WALL_E]: true,
    [WALL_W]: true,
  }));
  const visited = new Array(mazeRows * mazeCols).fill(false);
  const steps = [
    { key: WALL_N, opposite: WALL_S, dr: -1, dc: 0 },
    { key: WALL_S, opposite: WALL_N, dr: 1, dc: 0 },
    { key: WALL_E, opposite: WALL_W, dr: 0, dc: 1 },
    { key: WALL_W, opposite: WALL_E, dr: 0, dc: -1 },
  ];
  // Recursive backtracker: carves a perfect maze (exactly one simple path
  // between any two cells, including start -> goal)
  const stack = [[0, 0]];
  visited[at(0, 0)] = true;
  while (stack.length > 0) {
    const [r, c] = stack[stack.length - 1];
    const open = steps
      .map((d) => ({ ...d, nr: r + d.dr, nc: c + d.dc }))
      .filter((d) => d.nr >= 0 && d.nr < mazeRows && d.nc >= 0 && d.nc < mazeCols && !visited[at(d.nr, d.nc)]);
    if (open.length === 0) {
      stack.pop();
      continue;
    }
    const next = open[Math.floor(rng() * open.length)];
    grid[at(r, c)][next.key] = false;
    grid[at(next.nr, next.nc)][next.opposite] = false;
    visited[at(next.nr, next.nc)] = true;
    stack.push([next.nr, next.nc]);
  }
  return grid;
})();

// Plot: reads only data and the constants above
const rows = Math.max(...data.map((d) => d[ROW])) + 1;
const cols = Math.max(...data.map((d) => d[COL])) + 1;

// Layout: fit the square cell grid inside the mount, below the title block
const margin = { top: 150, bottom: 60, left: 60, right: 60 };
const usableWidth = size.width - margin.left - margin.right;
const usableHeight = size.height - margin.top - margin.bottom;
const cellSize = Math.min(usableWidth / cols, usableHeight / rows);
const gridWidth = cellSize * cols;
const gridHeight = cellSize * rows;
const wallWidth = Math.max(3, cellSize * 0.12);

// Start and goal are the first and last cell of the grid
const start = data.find((d) => d[ROW] === 0 && d[COL] === 0);
const goal = data.find((d) => d[ROW] === rows - 1 && d[COL] === cols - 1);
const GOAL_COLOR = "#AE3030";
const markerRadius = cellSize * 0.36;
const goalLetter = window.ANYPLOT_THEME === "dark" ? t.ink : t.pageBg;

const marker = (cell, letter, color, letterColor) => ({
  type: "scatter",
  z: 3,
  silent: true,
  symbol: "circle",
  symbolSize: markerRadius * 2,
  itemStyle: { color, opacity: 1 },
  label: {
    show: true,
    formatter: letter,
    color: letterColor,
    fontSize: Math.max(14, cellSize * 0.55),
    fontWeight: "bold",
  },
  data: [[cell[COL] + 0.5, cell[ROW] + 0.5]],
});

const halo = (cell, color) => ({
  type: "scatter",
  z: 1,
  silent: true,
  symbol: "circle",
  symbolSize: markerRadius * 3.8,
  itemStyle: {
    color: new echarts.graphic.RadialGradient(0.5, 0.5, 0.5, [
      { offset: 0, color: echarts.color.modifyAlpha(color, 0.32) },
      { offset: 1, color: echarts.color.modifyAlpha(color, 0) },
    ]),
  },
  data: [[cell[COL] + 0.5, cell[ROW] + 0.5]],
});

// Walls: a custom series, one item per cell; each item draws the cell's north
// and west walls, plus south and east on the last row and column. Walls on the
// outer boundary are drawn at double width.
const wallLine = (api, c0, r0, c1, r1, width) => {
  const [x1, y1] = api.coord([c0, r0]);
  const [x2, y2] = api.coord([c1, r1]);
  return {
    type: "line",
    shape: { x1, y1, x2, y2 },
    style: { stroke: t.ink, lineWidth: width, lineCap: "square" },
  };
};

const wallSeries = {
  type: "custom",
  z: 2,
  silent: true,
  data: data.map((d) => [d[COL], d[ROW], +d[WALL_N], +d[WALL_W], +d[WALL_S], +d[WALL_E]]),
  renderItem: (params, api) => {
    const c = api.value(0);
    const r = api.value(1);
    const children = [];
    if (api.value(2)) children.push(wallLine(api, c, r, c + 1, r, r === 0 ? wallWidth * 2 : wallWidth));
    if (api.value(3)) children.push(wallLine(api, c, r, c, r + 1, c === 0 ? wallWidth * 2 : wallWidth));
    if (r === rows - 1 && api.value(4)) children.push(wallLine(api, c, r + 1, c + 1, r + 1, wallWidth * 2));
    if (c === cols - 1 && api.value(5)) children.push(wallLine(api, c + 1, r, c + 1, r + 1, wallWidth * 2));
    return { type: "group", children };
  },
};

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: "maze-printable · javascript · echarts · anyplot.ai",
    subtext: `${cols} × ${rows} cells · one guaranteed solution path`,
    left: "center",
    top: 28,
    itemGap: 14,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: 500 },
    subtextStyle: { color: t.inkSoft, fontSize: 18 },
  },
  grid: {
    left: margin.left + (usableWidth - gridWidth) / 2,
    top: margin.top + (usableHeight - gridHeight) / 2,
    width: gridWidth,
    height: gridHeight,
  },
  xAxis: { type: "value", min: 0, max: cols, show: false },
  yAxis: { type: "value", min: 0, max: rows, inverse: true, show: false },
  series: [
    halo(start, t.palette[0]),
    halo(goal, GOAL_COLOR),
    wallSeries,
    marker(start, "S", t.palette[0], t.pageBg),
    marker(goal, "G", GOAL_COLOR, goalLetter),
  ],
});
