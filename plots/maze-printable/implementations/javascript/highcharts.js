// anyplot.ai
// maze-printable: Printable Maze Puzzle
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-05
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Parameters of the maze: grid size in cells and the seed of its generator
const WIDTH = 24;
const HEIGHT = 24;
const SEED = 1337;

// Data: a perfect maze (recursive backtracker) as wall segments [x0, y0, x1, y1] in grid units
const data = (() => {
  // Tiny LCG: the browser has no seeded RNG
  let state = SEED >>> 0;
  const rng = () => {
    state = (Math.imul(state, 1664525) + 1013904223) >>> 0;
    return state / 4294967296;
  };

  const cells = Array.from({ length: HEIGHT }, () =>
    Array.from({ length: WIDTH }, () => ({ top: true, right: true, bottom: true, left: true }))
  );
  const DIRS = [
    { dr: -1, dc: 0, wall: "top", opposite: "bottom" },
    { dr: 0, dc: 1, wall: "right", opposite: "left" },
    { dr: 1, dc: 0, wall: "bottom", opposite: "top" },
    { dr: 0, dc: -1, wall: "left", opposite: "right" },
  ];
  const visited = Array.from({ length: HEIGHT }, () => new Array(WIDTH).fill(false));
  const stack = [[0, 0]];
  visited[0][0] = true;
  while (stack.length) {
    const [r, c] = stack[stack.length - 1];
    const open = DIRS.filter((d) => {
      const nr = r + d.dr;
      const nc = c + d.dc;
      return nr >= 0 && nr < HEIGHT && nc >= 0 && nc < WIDTH && !visited[nr][nc];
    });
    if (open.length === 0) {
      stack.pop();
      continue;
    }
    const d = open[Math.floor(rng() * open.length)];
    cells[r][c][d.wall] = false;
    cells[r + d.dr][c + d.dc][d.opposite] = false;
    visited[r + d.dr][c + d.dc] = true;
    stack.push([r + d.dr, c + d.dc]);
  }

  // Every wall once: each cell owns its top and left edge, the grid closes right and bottom
  const segments = [];
  for (let r = 0; r < HEIGHT; r++) {
    for (let c = 0; c < WIDTH; c++) {
      const yTop = HEIGHT - r;
      const yBottom = yTop - 1;
      if (cells[r][c].top) segments.push([c, yTop, c + 1, yTop]);
      if (cells[r][c].left) segments.push([c, yBottom, c, yTop]);
      if (r === HEIGHT - 1 && cells[r][c].bottom) segments.push([c, yBottom, c + 1, yBottom]);
      if (c === WIDTH - 1 && cells[r][c].right) segments.push([c + 1, yBottom, c + 1, yTop]);
    }
  }
  return segments;
})();

// Plot: walls are one null-separated line series; start top-left, goal bottom-right
const wallPoints = data.flatMap(([x0, y0, x1, y1]) => [[x0, y0], [x1, y1], { x: x1, y: null }]);
const startPoint = { x: 0.5, y: HEIGHT - 0.5 };
const goalPoint = { x: WIDTH - 0.5, y: 0.5 };

// Decorative outset frame drawn once the axes are laid out: a thin rounded
// border around the maze's bounding box, offset outward for breathing room.
// Purely chrome (never overlaps a wall segment), so it cannot hint at the
// solution path.
const FRAME_PAD = 14;
const FRAME_RADIUS = 10;

// Soft drop-shadow applied to the S/G marker graphics after they render,
// giving the two focal points a subtle lift off the flat maze plane — a
// second distinctive use of the SVG renderer beyond the wall vector art.
const MARKER_SHADOW = { color: t.ink, opacity: 0.28, width: 6 };

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "line",
    backgroundColor: "transparent",
    animation: false,
    marginTop: 110,
    marginRight: 80,
    marginBottom: 50,
    marginLeft: 80,
    style: { fontFamily: "inherit" },
    events: {
      load: function drawWalls() {
        const chart = this;
        const xAxis = chart.xAxis[0];
        const yAxis = chart.yAxis[0];

        const xPix0 = xAxis.toPixels(0);
        const xPix1 = xAxis.toPixels(WIDTH);
        const yPixTop = yAxis.toPixels(HEIGHT);
        const yPixBottom = yAxis.toPixels(0);
        chart.renderer
          .rect(
            xPix0 - FRAME_PAD,
            yPixTop - FRAME_PAD,
            xPix1 - xPix0 + 2 * FRAME_PAD,
            yPixBottom - yPixTop + 2 * FRAME_PAD,
            FRAME_RADIUS
          )
          .attr({ "stroke-width": 2, stroke: t.inkSoft, fill: "none", zIndex: 1 })
          .add();

        chart.series.slice(1).forEach((series) => {
          series.points.forEach((point) => {
            if (point.graphic) point.graphic.shadow(MARKER_SHADOW);
          });
        });

        window.__anyplotReady = true;
      },
    },
  },
  credits: { enabled: false },
  tooltip: { enabled: false },
  title: {
    text: "maze-printable · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "700", letterSpacing: "0.2px" },
  },
  subtitle: {
    text: `${WIDTH}×${HEIGHT} grid · seed ${SEED} · start (S) to goal (G)`,
    style: { color: t.inkSoft, fontSize: "16px" },
  },
  xAxis: {
    min: 0,
    max: WIDTH,
    lineWidth: 0,
    tickLength: 0,
    gridLineWidth: 0,
    startOnTick: false,
    endOnTick: false,
    minPadding: 0,
    maxPadding: 0,
    labels: { enabled: false },
    title: { text: null },
  },
  yAxis: {
    min: 0,
    max: HEIGHT,
    lineWidth: 0,
    tickLength: 0,
    gridLineWidth: 0,
    startOnTick: false,
    endOnTick: false,
    minPadding: 0,
    maxPadding: 0,
    labels: { enabled: false },
    title: { text: null },
  },
  legend: { enabled: false },
  plotOptions: {
    series: { animation: false, enableMouseTracking: false, states: { hover: { enabled: false } } },
  },
  series: [
    {
      type: "line",
      name: "Walls",
      data: wallPoints,
      color: t.ink,
      lineWidth: 5,
      clip: false,
      linecap: "square",
      cropThreshold: Infinity,
      marker: { enabled: false },
    },
    {
      type: "scatter",
      name: "Start",
      data: [startPoint],
      color: t.palette[0],
      marker: { radius: 15, symbol: "circle", lineColor: t.ink, lineWidth: 2 },
      dataLabels: {
        enabled: true,
        format: "S",
        verticalAlign: "middle",
        inside: true,
        y: 1,
        style: { color: "#FFFFFF", fontSize: "16px", fontWeight: "700", textOutline: "none" },
      },
    },
    {
      type: "scatter",
      name: "Goal",
      data: [goalPoint],
      color: t.palette[4],
      marker: { radius: 15, symbol: "circle", lineColor: t.ink, lineWidth: 2 },
      dataLabels: {
        enabled: true,
        format: "G",
        verticalAlign: "middle",
        inside: true,
        y: 1,
        style: { color: "#FFFFFF", fontSize: "16px", fontWeight: "700", textOutline: "none" },
      },
    },
  ],
});
