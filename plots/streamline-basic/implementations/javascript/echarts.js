// anyplot.ai
// streamline-basic: Basic Streamline Plot
// Library: echarts 6.1.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-09

//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const X = "x position"; // role: x
const Y = "y position"; // role: y
const U = "u"; // role: u
const V = "v"; // role: v

// Data: replace this block with your own records, one object per grid point.
// Taylor-Green cellular flow, u = sin(x)cos(y), v = -cos(x)sin(y), on a 33x33 grid
const GRID_N = 33;
const axisPoints = Array.from({ length: GRID_N }, (_, k) => -Math.PI + (2 * Math.PI * k) / (GRID_N - 1));
const data = axisPoints.flatMap((y) =>
  axisPoints.map((x) => ({
    [X]: x,
    [Y]: y,
    [U]: Math.sin(x) * Math.cos(y),
    [V]: -Math.cos(x) * Math.sin(y),
  })),
);

// Plot: reads only data and the constants above
const rampAt = (stops, v) => {
  if (!Number.isFinite(v)) return "transparent";
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};

const xs = [...new Set(data.map((d) => d[X]))].sort((a, b) => a - b);
const ys = [...new Set(data.map((d) => d[Y]))].sort((a, b) => a - b);
const xMin = xs[0];
const xMax = xs[xs.length - 1];
const yMin = ys[0];
const yMax = ys[ys.length - 1];
const xIndex = new Map(xs.map((v, k) => [v, k]));
const yIndex = new Map(ys.map((v, k) => [v, k]));
const uGrid = ys.map(() => xs.map(() => 0));
const vGrid = ys.map(() => xs.map(() => 0));
data.forEach((d) => {
  uGrid[yIndex.get(d[Y])][xIndex.get(d[X])] = d[U] ?? 0;
  vGrid[yIndex.get(d[Y])][xIndex.get(d[X])] = d[V] ?? 0;
});
const speedGrid = uGrid.map((row, j) => row.map((u, i) => Math.hypot(u, vGrid[j][i])));
const maxSpeed = Math.max(...speedGrid.flat());

// Bilinear interpolation of the gridded field
const cellOf = (axis, p) => {
  const k = axis.findIndex((a) => a > p);
  const hi = k === -1 ? axis.length - 1 : Math.max(k, 1);
  return [hi - 1, (p - axis[hi - 1]) / (axis[hi] - axis[hi - 1])];
};
const velocity = (x, y) => {
  const [i, fx] = cellOf(xs, x);
  const [j, fy] = cellOf(ys, y);
  const mix = (g) => (g[j][i] * (1 - fx) + g[j][i + 1] * fx) * (1 - fy) + (g[j + 1][i] * (1 - fx) + g[j + 1][i + 1] * fx) * fy;
  return [mix(uGrid), mix(vGrid)];
};

// Trace one streamline with RK4 in arclength steps; stop at the domain edge or once the loop closes
const ds = 0.02 * ((xMax - xMin) / (2 * Math.PI));
const traceStreamline = (x0, y0) => {
  const unit = (x, y) => {
    const [u, v] = velocity(x, y);
    const s = Math.hypot(u, v) || Infinity;
    return [u / s, v / s];
  };
  let x = x0;
  let y = y0;
  const path = [[x, y]];
  for (let n = 0; n < 3000; n += 1) {
    const [k1u, k1v] = unit(x, y);
    const [k2u, k2v] = unit(x + (k1u * ds) / 2, y + (k1v * ds) / 2);
    const [k3u, k3v] = unit(x + (k2u * ds) / 2, y + (k2v * ds) / 2);
    const [k4u, k4v] = unit(x + k3u * ds, y + k3v * ds);
    x += (ds / 6) * (k1u + 2 * k2u + 2 * k3u + k4u);
    y += (ds / 6) * (k1v + 2 * k2v + 2 * k3v + k4v);
    if (x < xMin || x > xMax || y < yMin || y > yMax) break;
    path.push([x, y]);
    if (n > 20 && Math.hypot(x - x0, y - y0) < ds) {
      path.push([x0, y0]);
      break;
    }
  }
  return path;
};

// Vortex centers: interior grid points where the speed is a local minimum and
// the velocity gradient has a positive determinant (a saddle has a negative one)
const centers = [];
for (let j = 1; j < ys.length - 1; j += 1) {
  for (let i = 1; i < xs.length - 1; i += 1) {
    const s = speedGrid[j][i];
    const isLowest = [-1, 0, 1].every((dj) => [-1, 0, 1].every((di) => (di === 0 && dj === 0) || speedGrid[j + dj][i + di] > s));
    const dx = xs[i + 1] - xs[i - 1];
    const dy = ys[j + 1] - ys[j - 1];
    const ux = (uGrid[j][i + 1] - uGrid[j][i - 1]) / dx;
    const uy = (uGrid[j + 1][i] - uGrid[j - 1][i]) / dy;
    const vx = (vGrid[j][i + 1] - vGrid[j][i - 1]) / dx;
    const vy = (vGrid[j + 1][i] - vGrid[j - 1][i]) / dy;
    if (isLowest && s < 0.15 * maxSpeed && ux * vy - uy * vx > 0) centers.push([xs[i], ys[j]]);
  }
}
if (centers.length === 0) centers.push([(xMin + xMax) / 2, (yMin + yMax) / 2]);

// Seeds run from each center out to the cell boundary; the last one hugs the separatrix
const cellSize = (xMax - xMin) / 4;
const radiusShare = [0.2, 0.4, 0.6, 0.8, 0.93, 0.985];
const seeds = centers.flatMap(([cx, cy]) => radiusShare.map((r) => [cx + r * cellSize, cy]));

const lineWidth = (f) => 1.6 + 2.4 * f;
const streamlines = [];
const arrows = [];
seeds.forEach(([sx, sy]) => {
  const path = traceStreamline(sx, sy);
  const meanSpeed = path.reduce((sum, [px, py]) => sum + Math.hypot(...velocity(px, py)), 0) / path.length;
  const f = maxSpeed > 0 ? Math.min(1, meanSpeed / maxSpeed) : 0;
  const lineStyle = { color: rampAt(t.seqMarks, f), width: lineWidth(f), opacity: 1 };
  const mid = Math.floor(path.length / 2);
  streamlines.push({ coords: path, lineStyle });
  // the arrow shaft is two points of the path itself, so it never leaves the curve
  arrows.push({ coords: [path[Math.max(0, mid - 3)], path[Math.min(path.length - 1, mid + 3)]], lineStyle });
});

const roundTo = (v, step, fn) => fn(v / step) * step;
const xLimit = [roundTo(xMin, 0.2, Math.floor), roundTo(xMax, 0.2, Math.ceil)];
const yLimit = [roundTo(yMin, 0.2, Math.floor), roundTo(yMax, 0.2, Math.ceil)];
const SPEED_LABEL = "Mean speed (dimensionless)";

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
  grid: { left: 90, right: 60, top: 100, bottom: 170 },
  xAxis: {
    type: "value",
    min: Number(xLimit[0].toFixed(1)),
    max: Number(xLimit[1].toFixed(1)),
    name: X,
    nameLocation: "middle",
    nameGap: 40,
    nameTextStyle: { color: t.inkSoft, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { lineStyle: { color: t.grid } },
  },
  yAxis: {
    type: "value",
    min: Number(yLimit[0].toFixed(1)),
    max: Number(yLimit[1].toFixed(1)),
    name: Y,
    nameLocation: "middle",
    nameGap: 50,
    nameTextStyle: { color: t.inkSoft, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { lineStyle: { color: t.grid } },
  },
  // The lines carry their own colors from the same ramp; the color bar only explains them
  visualMap: {
    type: "continuous",
    seriesIndex: [],
    min: 0,
    max: Number(maxSpeed.toFixed(2)),
    range: [0, Number(maxSpeed.toFixed(2))],
    calculable: false,
    orient: "horizontal",
    left: "center",
    bottom: 24,
    itemWidth: 22,
    itemHeight: 360,
    precision: 1,
    inRange: { color: Array.from({ length: 256 }, (_, k) => rampAt(t.seqMarks, k / 255)) },
    textStyle: { color: t.inkSoft, fontSize: 16 },
  },
  graphic: [
    // numeric ends of the color bar (centered bar, 360 px wide)
    {
      type: "text",
      left: window.ANYPLOT_SIZE.width / 2 - 210,
      bottom: 28,
      style: { text: "0.0", fill: t.inkSoft, font: "16px sans-serif", textAlign: "right" },
    },
    {
      type: "text",
      left: window.ANYPLOT_SIZE.width / 2 + 194,
      bottom: 28,
      style: { text: maxSpeed.toFixed(1), fill: t.inkSoft, font: "16px sans-serif", textAlign: "left" },
    },
    {
      type: "text",
      left: "center",
      bottom: 62,
      style: { text: SPEED_LABEL, fill: t.ink, font: "16px sans-serif", textAlign: "center" },
    },
  ],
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
