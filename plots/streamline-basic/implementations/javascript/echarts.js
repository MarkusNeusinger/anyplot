// anyplot.ai
// streamline-basic: Basic Streamline Plot
// Library: echarts 6.1.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-09

//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const X = "x"; // role: x
const Y = "y"; // role: y
const U = "u"; // role: u
const V = "v"; // role: v

// Data: replace this block with your own records, one object per row.
// Taylor-Green cellular flow sampled on a 41 x 41 grid over [-pi, pi]^2, a
// divergence-free field (stream function sin(x) sin(y)):
// u = sin(x)cos(y), v = -cos(x)sin(y).
const GRID_N = 41;
const data = Array.from({ length: GRID_N * GRID_N }, (_, k) => {
  const gx = -Math.PI + (2 * Math.PI * Math.floor(k / GRID_N)) / (GRID_N - 1);
  const gy = -Math.PI + (2 * Math.PI * (k % GRID_N)) / (GRID_N - 1);
  return {
    [X]: gx,
    [Y]: gy,
    [U]: Math.sin(gx) * Math.cos(gy),
    [V]: -Math.cos(gx) * Math.sin(gy),
  };
});

// Plot: reads only data and the constants above
const xs = [...new Set(data.map((d) => d[X]))].sort((a, b) => a - b);
const ys = [...new Set(data.map((d) => d[Y]))].sort((a, b) => a - b);
const xMin = xs[0];
const xMax = xs[xs.length - 1];
const yMin = ys[0];
const yMax = ys[ys.length - 1];
const xHalf = (xMax - xMin) / 2;
const yHalf = (yMax - yMin) / 2;
const xMid = (xMax + xMin) / 2;
const yMid = (yMax + yMin) / 2;

// Row lookup so the field can be interpolated between grid nodes
const rowAt = new Map(data.map((d) => [`${d[X]}|${d[Y]}`, d]));
const nodeValue = (xi, yi, key) => {
  const val = rowAt.get(`${xs[xi]}|${ys[yi]}`)?.[key];
  return val == null ? 0 : val;
};

// Index of the grid cell holding p along a sorted axis
const cellIndex = (axis, p) => {
  let lo = 0;
  let hi = axis.length - 2;
  while (lo < hi) {
    const mid = Math.ceil((lo + hi) / 2);
    if (axis[mid] <= p) lo = mid;
    else hi = mid - 1;
  }
  return lo;
};

// Bilinear interpolation of the velocity components at (x, y)
const velocity = (x, y) => {
  if (xs.length < 2 || ys.length < 2) return [0, 0];
  const i = cellIndex(xs, x);
  const j = cellIndex(ys, y);
  const fx = (x - xs[i]) / (xs[i + 1] - xs[i]);
  const fy = (y - ys[j]) / (ys[j + 1] - ys[j]);
  return [U, V].map((key) => {
    const bottom = nodeValue(i, j, key) * (1 - fx) + nodeValue(i + 1, j, key) * fx;
    const top = nodeValue(i, j + 1, key) * (1 - fx) + nodeValue(i + 1, j + 1, key) * fx;
    return bottom * (1 - fy) + top * fy;
  });
};

const speedAt = (x, y) => Math.hypot(...velocity(x, y));
const maxSpeed = Math.max(...data.map((d) => Math.hypot(d[U] ?? 0, d[V] ?? 0)), 1e-9);

// Integrate one streamline via RK4 from a seed point
const traceStreamline = (x0, y0, steps, dt) => {
  let x = x0;
  let y = y0;
  const path = [[x, y]];
  for (let n = 0; n < steps; n += 1) {
    const [k1u, k1v] = velocity(x, y);
    const [k2u, k2v] = velocity(x + (k1u * dt) / 2, y + (k1v * dt) / 2);
    const [k3u, k3v] = velocity(x + (k2u * dt) / 2, y + (k2v * dt) / 2);
    const [k4u, k4v] = velocity(x + k3u * dt, y + k3v * dt);
    x += (dt / 6) * (k1u + 2 * k2u + 2 * k3u + k4u);
    y += (dt / 6) * (k1v + 2 * k2v + 2 * k3v + k4v);
    if (x < xMin || x > xMax || y < yMin || y > yMax) break;
    path.push([x, y]);
  }
  return path;
};

// Seeds: one radial family per vortex cell, offset along x from each cell's
// elliptic center (the quarter points of the domain)
const cellCenters = [
  [xMid + xHalf / 2, yMid + yHalf / 2],
  [xMid - xHalf / 2, yMid + yHalf / 2],
  [xMid - xHalf / 2, yMid - yHalf / 2],
  [xMid + xHalf / 2, yMid - yHalf / 2],
];
const radii = [0.3, 0.6, 0.9, 1.2, 1.45].map((r) => (r * xHalf) / Math.PI);
const seeds = cellCenters.flatMap(([cx, cy]) => radii.map((r) => [cx + r, cy]));

// Continuous Imprint ramp (marks stops), sampled at v in [0, 1]
const rampAt = (stops, v) => {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return (
    "#" +
    [0, 1, 2]
      .map((k) =>
        Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f)
          .toString(16)
          .padStart(2, "0"),
      )
      .join("")
  );
};

// Directional arrowhead: a short segment at each path's midpoint, oriented
// along the local flow direction
const arrowAt = (path) => {
  const midIdx = Math.floor(path.length / 2);
  const aheadIdx = Math.min(midIdx + 5, path.length - 1);
  const [mx, my] = path[midIdx];
  const [ax, ay] = path[aheadIdx];
  const dist = Math.hypot(ax - mx, ay - my) || 1;
  const halfLen = (0.11 * xHalf) / Math.PI;
  const ux = (ax - mx) / dist;
  const uy = (ay - my) / dist;
  return [
    [mx - ux * halfLen, my - uy * halfLen],
    [mx + ux * halfLen, my + uy * halfLen],
  ];
};

// Color and width by mean speed along each streamline
const streamlines = [];
const arrows = [];
seeds.forEach(([sx, sy]) => {
  const path = traceStreamline(sx, sy, 650, 0.025 * (xHalf / Math.PI));
  if (path.length < 2) return;
  const meanSpeed = path.reduce((sum, [px, py]) => sum + speedAt(px, py), 0) / path.length;
  const f = Math.max(0, Math.min(1, meanSpeed / maxSpeed));
  const color = rampAt(t.seqMarks, f);
  const width = 1.6 + (4 - 1.6) * f;
  streamlines.push({ coords: path, lineStyle: { color, width, opacity: 1 } });
  arrows.push({ coords: arrowAt(path), lineStyle: { color, width, opacity: 1 } });
});

const pad = (lo, hi) => (hi - lo) * 0.02;
const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: "streamline-basic · javascript · echarts · anyplot.ai",
    left: "center",
    top: 24,
    textStyle: { color: t.ink, fontSize: 22 },
  },
  grid: { left: 90, right: 60, top: 110, bottom: 150 },
  visualMap: {
    // display-only color bar: the lines carry their own colors from the same ramp
    type: "continuous",
    seriesIndex: [],
    min: 0,
    max: maxSpeed,
    precision: 1,
    calculable: false,
    orient: "horizontal",
    left: "center",
    bottom: 20,
    itemWidth: 24,
    itemHeight: 400,
    text: ["fast", "slow"],
    inRange: { color: Array.from({ length: 64 }, (_, k) => rampAt(t.seqMarks, k / 63)) },
    textStyle: { color: t.inkSoft, fontSize: 16 },
  },
  xAxis: {
    type: "value",
    min: xMin - pad(xMin, xMax),
    max: xMax + pad(xMin, xMax),
    name: X,
    nameLocation: "middle",
    nameGap: 40,
    nameTextStyle: { color: t.inkSoft, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14, showMinLabel: false, showMaxLabel: false },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { lineStyle: { color: t.grid } },
  },
  yAxis: {
    type: "value",
    min: yMin - pad(yMin, yMax),
    max: yMax + pad(yMin, yMax),
    name: Y,
    nameLocation: "middle",
    nameGap: 50,
    nameTextStyle: { color: t.inkSoft, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14, showMinLabel: false, showMaxLabel: false },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { lineStyle: { color: t.grid } },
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
      type: "lines",
      coordinateSystem: "cartesian2d",
      symbol: ["none", "arrow"],
      symbolSize: 14,
      data: arrows,
    },
  ],
});
