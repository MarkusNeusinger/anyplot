// anyplot.ai
// streamline-basic: Basic Streamline Plot
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-16

//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;

// Columns: one per spec Data role
const X = "x";  // role: x
const Y = "y";  // role: y
const U = "u";  // role: u
const V = "v";  // role: v

// Data: Taylor-Green cellular flow, a divergence-free field with stream
// function psi = sin(x) sin(y): u = sin(x)cos(y), v = -cos(x)sin(y), sampled on
// a 61 x 61 grid over [-pi, pi]^2. Replace with your own grid, one row per node.
const gridAt = (k) => -Math.PI + (k * 2 * Math.PI) / 60;
const data = Array.from({ length: 61 * 61 }, (_, n) => {
  const gx = gridAt(n % 61);
  const gy = gridAt(Math.floor(n / 61));
  return { [X]: gx, [Y]: gy, [U]: Math.sin(gx) * Math.cos(gy), [V]: -Math.cos(gx) * Math.sin(gy) };
});

// Plot: reads only data and the constants above
// Axis bounds are the grid half-width rounded up to 0.1, so ECharts' boundary
// tick labels don't render at full float precision.
const HALF = Math.max(...data.map((d) => Math.abs(d[X])), ...data.map((d) => Math.abs(d[Y])));
const AXIS_LIMIT = Math.ceil(HALF * 10) / 10;
const GRID = { left: 90, right: 150, top: 110, bottom: 90 };

// Field lookup: bilinear interpolation of the gridded u, v
const xs = [...new Set(data.map((d) => d[X]))].sort((p, q) => p - q);
const ys = [...new Set(data.map((d) => d[Y]))].sort((p, q) => p - q);
const uGrid = ys.map(() => new Array(xs.length).fill(0));
const vGrid = ys.map(() => new Array(xs.length).fill(0));
data.forEach((d) => {
  const i = xs.indexOf(d[X]);
  const j = ys.indexOf(d[Y]);
  if (i >= 0 && j >= 0 && Number.isFinite(d[U]) && Number.isFinite(d[V])) {
    uGrid[j][i] = d[U];
    vGrid[j][i] = d[V];
  }
});
const bilinear = (g, i, j, a, b) =>
  (1 - b) * ((1 - a) * g[j][i] + a * g[j][i + 1]) + b * ((1 - a) * g[j + 1][i] + a * g[j + 1][i + 1]);
const velocity = (x, y) => {
  const nx = xs.length - 1;
  const ny = ys.length - 1;
  const fx = Math.min(nx - 0.001, Math.max(0, ((x - xs[0]) / (xs[nx] - xs[0])) * nx));
  const fy = Math.min(ny - 0.001, Math.max(0, ((y - ys[0]) / (ys[ny] - ys[0])) * ny));
  const i = Math.floor(fx);
  const j = Math.floor(fy);
  return [bilinear(uGrid, i, j, fx - i, fy - j), bilinear(vGrid, i, j, fx - i, fy - j)];
};

const MAX_SPEED = Math.max(1e-9, ...data.map((d) => Math.hypot(d[U], d[V]) || 0));
const speedAt = (x, y) => {
  const [u, v] = velocity(x, y);
  return Math.sqrt(u * u + v * v);
};

// Imprint ramp as [position, hex] stops, sampled at v in 0..1
const rampAt = (stops, v) => {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};

// --- Integrate one streamline via RK4 from a seed point ------------------
// Stops at the domain edge or when the loop closes on its seed.
const traceStreamline = (x0, y0, steps, dt) => {
  let x = x0;
  let y = y0;
  let away = false;
  const path = [[x, y]];
  for (let i = 0; i < steps; i += 1) {
    const [k1u, k1v] = velocity(x, y);
    const [k2u, k2v] = velocity(x + (k1u * dt) / 2, y + (k1v * dt) / 2);
    const [k3u, k3v] = velocity(x + (k2u * dt) / 2, y + (k2v * dt) / 2);
    const [k4u, k4v] = velocity(x + k3u * dt, y + k3v * dt);
    x += (dt / 6) * (k1u + 2 * k2u + 2 * k3u + k4u);
    y += (dt / 6) * (k1v + 2 * k2v + 2 * k3v + k4v);
    if (!(Math.abs(x) <= HALF && Math.abs(y) <= HALF)) break;
    const gap = Math.hypot(x - x0, y - y0);
    if (gap > 0.5) away = true;
    if (away && gap < 0.03) {
      path.push([x0, y0]);
      break;
    }
    path.push([x, y]);
  }
  return path;
};

// Seeds: one radial family per vortex cell, offset along x from each cell's
// elliptic center toward the cell boundary (the separatrix), so the loops
// sweep the whole cell and leave no blank cross along x=0 and y=0.
const cellCenters = [
  [HALF / 2, HALF / 2],
  [-HALF / 2, HALF / 2],
  [-HALF / 2, -HALF / 2],
  [HALF / 2, -HALF / 2],
];
const radii = [0.19, 0.38, 0.57, 0.76, 0.89, 0.97].map((f) => f * (HALF / 2));
const seeds = [];
cellCenters.forEach(([cx, cy]) => {
  radii.forEach((r) => {
    seeds.push([cx + r, cy]);
  });
});

// Pixel size of one data unit, so arrow rotation follows the drawn direction
const plotW = window.ANYPLOT_SIZE.width - GRID.left - GRID.right;
const plotH = window.ANYPLOT_SIZE.height - GRID.top - GRID.bottom;
const pxX = plotW / (2 * AXIS_LIMIT);
const pxY = plotH / (2 * AXIS_LIMIT);

// --- Color + width by local speed, piece by piece ------------------------
// Each loop is cut into short pieces of about PIECE_LEN data units. Neighbouring
// pieces share their end point, so the curve stays smooth and closed; each piece
// takes the color and width of the speed at its middle.
const PIECE_LEN = 0.08;
const streamlines = [];
const arrows = [];
seeds.forEach(([sx, sy], n) => {
  const path = traceStreamline(sx, sy, 4000, 0.02 / MAX_SPEED);
  const pieces = [];
  let start = 0;
  let run = 0;
  for (let i = 1; i < path.length; i += 1) {
    run += Math.hypot(path[i][0] - path[i - 1][0], path[i][1] - path[i - 1][1]);
    if (run >= PIECE_LEN || i === path.length - 1) {
      pieces.push(path.slice(start, i + 1));
      start = i;
      run = 0;
    }
  }
  const pieceSpeeds = pieces.map((p) => {
    const mid = p[Math.floor(p.length / 2)];
    return Math.min(1, speedAt(mid[0], mid[1]) / MAX_SPEED);
  });
  pieces.forEach((coords, m) => {
    const f = pieceSpeeds[m];
    streamlines.push({
      coords,
      speed: f,
      lineStyle: { color: rampAt(t.seqMarks, f), width: 1.6 + (4 - 1.6) * f, opacity: 1, cap: "round", join: "round" },
    });
  });

  // One arrowhead per loop, staggered along the loop so neighbours never stack.
  // It sits at the middle of a piece and takes that piece's speed, so its color
  // is the color of the line under it.
  const k = n % radii.length;
  const cell = Math.floor(n / radii.length);
  const m = Math.floor(pieces.length * ((0.15 + 0.12 * k + 0.06 * cell) % 0.97));
  const mid = pieces[m][Math.floor(pieces[m].length / 2)];
  const [u, v] = velocity(mid[0], mid[1]);
  const angle = (Math.atan2(v * pxY, u * pxX) * 180) / Math.PI;
  arrows.push({ value: [mid[0], mid[1], pieceSpeeds[m]], symbolRotate: angle - 90 });
});

// --- Init ------------------------------------------------------------------
const chart = echarts.init(document.getElementById("container"));

// --- Option ------------------------------------------------------------------
chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: "streamline-basic · javascript · echarts · anyplot.ai",
    left: "center",
    top: 24,
    textStyle: { color: t.ink, fontSize: 22 },
  },
  grid: GRID,
  tooltip: {
    trigger: "item",
    formatter: (p) => `Speed: ${(p.seriesType === "lines" ? p.data.speed : p.value[2]).toFixed(2)}`,
  },
  xAxis: {
    type: "value",
    min: -AXIS_LIMIT,
    max: AXIS_LIMIT,
    name: "x position",
    nameLocation: "middle",
    nameGap: 40,
    nameTextStyle: { color: t.inkSoft, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14, showMinLabel: false, showMaxLabel: false },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { lineStyle: { color: t.grid } },
  },
  yAxis: {
    type: "value",
    min: -AXIS_LIMIT,
    max: AXIS_LIMIT,
    name: "y position",
    nameLocation: "middle",
    nameGap: 50,
    nameTextStyle: { color: t.inkSoft, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14, showMinLabel: false, showMaxLabel: false },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { lineStyle: { color: t.grid } },
  },
  visualMap: {
    type: "continuous",
    seriesIndex: 1,
    dimension: 2,
    min: 0,
    max: 1,
    calculable: false,
    right: 20,
    top: "middle",
    itemWidth: 22,
    itemHeight: 320,
    text: ["Speed\n1.0", "0.0"],
    textGap: 14,
    textStyle: { color: t.ink, fontSize: 16 },
    inRange: { color: Array.from({ length: 256 }, (_, k) => rampAt(t.seqMarks, k / 255)) },
  },
  series: [
    {
      type: "lines",
      coordinateSystem: "cartesian2d",
      polyline: true,
      symbol: ["none", "none"],
      data: streamlines,
    },
    {
      type: "scatter",
      symbol: "arrow",
      symbolSize: 22,
      itemStyle: { opacity: 1 },
      data: arrows,
    },
  ],
});
