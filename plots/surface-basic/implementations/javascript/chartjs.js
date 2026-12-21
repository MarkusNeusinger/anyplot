// anyplot.ai
// surface-basic: Basic 3D Surface Plot
// Library: chartjs 4.6.1 | JavaScript 22.24.0
// Quality: 86/100 | Created: 2026-12-21
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;
const INK = t.ink;
const INK_SOFT = t.inkSoft;
const FONT = "-apple-system, Segoe UI, Roboto, sans-serif";

// Columns: set these to your data's column names
const EASTING = "Easting (km)"; // role: x
const NORTHING = "Northing (km)"; // role: y
const ELEVATION = "Elevation (m)"; // role: z

// Data: replace this block with your own records, one object per grid point
// Synthetic mountain terrain on a 40 x 40 grid: a main summit, a lower
// shoulder peak, a valley basin and a gentle tilt toward the south-west
const GRID_N = 40;
const hill = (x, y, cx, cy, s, h) => h * Math.exp(-((x - cx) ** 2 + (y - cy) ** 2) / (2 * s * s));
const steps = Array.from({ length: GRID_N }, (_, i) => (12 * i) / (GRID_N - 1));
const data = steps.flatMap((y) =>
  steps.map((x) => ({
    [EASTING]: +x.toFixed(4),
    [NORTHING]: +y.toFixed(4),
    [ELEVATION]: Math.round(
      620 + 18 * x + 12 * y +
        hill(x, y, 7.6, 7.2, 1.9, 980) +
        hill(x, y, 3.4, 8.8, 1.5, 560) -
        hill(x, y, 4.2, 3.4, 2.1, 430) +
        60 * Math.sin(x * 0.9) * Math.cos(y * 0.7)
    ),
  }))
);

// Plot: reads only data and the constants above
const valid = data.filter((d) => [EASTING, NORTHING, ELEVATION].every((k) => Number.isFinite(d[k])));
const sortedUnique = (key) => [...new Set(valid.map((d) => d[key]))].sort((p, q) => p - q);
const xs = sortedUnique(EASTING);
const ys = sortedUnique(NORTHING);
const zAt = new Map(valid.map((d) => [`${d[EASTING]}|${d[NORTHING]}`, d[ELEVATION]]));
const zs = valid.map((d) => d[ELEVATION]);
const zMin = Math.min(...zs);
const zMax = Math.max(...zs);
const zSpan = zMax - zMin || 1;
const xLo = xs[0], xHi = xs[xs.length - 1], yLo = ys[0], yHi = ys[ys.length - 1];

// Normalise into a box: x and y to [-1, 1], height to [0, Z_SCALE]
const Z_SCALE = 0.95;
const norm = (x, y, z) => [
  ((x - xLo) / (xHi - xLo || 1)) * 2 - 1,
  ((y - yLo) / (yHi - yLo || 1)) * 2 - 1,
  ((z - zMin) / zSpan) * Z_SCALE,
];

// Camera: elevation / azimuth view with a mild perspective
const ELEV = (27 * Math.PI) / 180;
const AZIM = (-58 * Math.PI) / 180;
const camDir = [Math.cos(ELEV) * Math.cos(AZIM), Math.cos(ELEV) * Math.sin(AZIM), Math.sin(ELEV)];
const right = [-Math.sin(AZIM), Math.cos(AZIM), 0];
const camUp = [
  camDir[1] * right[2] - camDir[2] * right[1],
  camDir[2] * right[0] - camDir[0] * right[2],
  camDir[0] * right[1] - camDir[1] * right[0],
];
const CAM_DIST = 6;
const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const projectNorm = (p) => {
  const q = [p[0], p[1], p[2] - Z_SCALE / 2];
  const depth = CAM_DIST - dot(q, camDir);
  const s = CAM_DIST / depth;
  return { x: dot(q, right) * s, y: dot(q, camUp) * s, depth };
};
const project = (x, y, z) => projectNorm(norm(x, y, z));

// Imprint sequential ramp, fields stops: the surface is a field of touching facets
const rampAt = (stops, v) => {
  if (!Number.isFinite(v)) return "transparent";
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};

// Facets: one quad per grid cell, colored by its mean height, farthest drawn first
const facets = [];
for (let j = 0; j < ys.length - 1; j++) {
  for (let i = 0; i < xs.length - 1; i++) {
    const corners = [[i, j], [i + 1, j], [i + 1, j + 1], [i, j + 1]].map(([a, b]) => [xs[a], ys[b], zAt.get(`${xs[a]}|${ys[b]}`)]);
    if (!corners.every((c) => Number.isFinite(c[2]))) continue;
    const pts = corners.map((c) => project(...c));
    const zMean = corners.reduce((s, c) => s + c[2], 0) / 4;
    facets.push({
      pts,
      depth: pts.reduce((s, p) => s + p.depth, 0) / 4,
      color: rampAt(t.seqFields, (zMean - zMin) / zSpan),
    });
  }
}
// Chart.js paints the last dataset first, so the nearest facet goes first
facets.sort((a, b) => a.depth - b.depth);

// Axis box: X and Y along the bottom edges nearest the viewer, Z up the left corner
const boxCorners = [];
for (const sx of [-1, 1]) for (const sy of [-1, 1]) boxCorners.push({ sx, sy, p: projectNorm([sx, sy, 0]) });
const frontCorner = boxCorners.reduce((a, b) => (b.p.depth < a.p.depth ? b : a));
const leftCorner = boxCorners.reduce((a, b) => (b.p.x < a.p.x ? b : a));
const xEdgeY = frontCorner.sy > 0 ? yHi : yLo;
const yEdgeX = frontCorner.sx > 0 ? xHi : xLo;
const zEdgeX = leftCorner.sx > 0 ? xHi : xLo;
const zEdgeY = leftCorner.sy > 0 ? yHi : yLo;

const niceTicks = (lo, hi, n) => {
  const raw = (hi - lo) / n;
  const mag = 10 ** Math.floor(Math.log10(raw || 1));
  const step = [1, 2, 2.5, 5, 10].map((m) => m * mag).find((s) => s >= raw) || raw;
  const out = [];
  for (let v = Math.ceil(lo / step) * step; v <= hi + step * 1e-9; v += step) out.push(+v.toFixed(10));
  return out;
};
const fmt = (v) => (Math.abs(v) >= 100 ? v.toLocaleString("en-US", { maximumFractionDigits: 0 }) : `${+v.toFixed(2)}`);
const axisEdges = [
  { from: [xLo, xEdgeY, zMin], to: [xHi, xEdgeY, zMin], lo: xLo, hi: xHi, ticks: niceTicks(xLo, xHi, 6), label: EASTING },
  { from: [yEdgeX, yLo, zMin], to: [yEdgeX, yHi, zMin], lo: yLo, hi: yHi, ticks: niceTicks(yLo, yHi, 6), label: NORTHING },
  { from: [zEdgeX, zEdgeY, zMin], to: [zEdgeX, zEdgeY, zMax], lo: zMin, hi: zMax, ticks: niceTicks(zMin, zMax, 5), label: ELEVATION, vertical: true },
];

// Fit the hidden chart scales to the projected surface and its box
let minX = Infinity, maxX = -Infinity, minY = Infinity, maxY = -Infinity;
const consider = (p) => {
  minX = Math.min(minX, p.x); maxX = Math.max(maxX, p.x);
  minY = Math.min(minY, p.y); maxY = Math.max(maxY, p.y);
};
facets.forEach((f) => f.pts.forEach(consider));
axisEdges.forEach((e) => { consider(project(...e.from)); consider(project(...e.to)); });

// Mount
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// Plugin: axis box with ticks and titles, and the elevation color bar
const BAR_W = 34;
const surfaceAxes = {
  id: "surfaceAxes",
  afterDatasetsDraw(chart) {
    const { ctx, scales: { x, y } } = chart;
    const toPx = (p) => [x.getPixelForValue(p.x), y.getPixelForValue(p.y)];
    const centre = toPx(projectNorm([0, 0, 0]));
    ctx.save();
    ctx.strokeStyle = INK_SOFT;
    ctx.fillStyle = INK_SOFT;
    ctx.textBaseline = "middle";
    for (const edge of axisEdges) {
      const [ax, ay] = toPx(project(...edge.from));
      const [bx, by] = toPx(project(...edge.to));
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.moveTo(ax, ay);
      ctx.lineTo(bx, by);
      ctx.stroke();
      const len = Math.hypot(bx - ax, by - ay) || 1;
      let nx = -(by - ay) / len, ny = (bx - ax) / len;
      if (nx * ((ax + bx) / 2 - centre[0]) + ny * ((ay + by) / 2 - centre[1]) < 0) { nx = -nx; ny = -ny; }
      if (edge.vertical) { nx = -1; ny = 0; }
      ctx.font = `500 17px ${FONT}`;
      ctx.textAlign = edge.vertical ? "right" : "center";
      for (const v of edge.ticks) {
        const f = (v - edge.lo) / (edge.hi - edge.lo || 1);
        const p3 = edge.from.map((c, k) => c + (edge.to[k] - c) * f);
        const [tx, ty] = toPx(project(...p3));
        ctx.lineWidth = 1.5;
        ctx.beginPath();
        ctx.moveTo(tx, ty);
        ctx.lineTo(tx + nx * 9, ty + ny * 9);
        ctx.stroke();
        ctx.fillText(fmt(v), tx + nx * (edge.vertical ? 14 : 30), ty + ny * (edge.vertical ? 14 : 30));
      }
      ctx.save();
      ctx.font = `600 21px ${FONT}`;
      ctx.fillStyle = INK;
      if (edge.vertical) {
        ctx.translate(ax - 92, (ay + by) / 2);
        ctx.rotate(-Math.PI / 2);
        ctx.textAlign = "center";
        ctx.fillText(edge.label, 0, 0);
      } else {
        const angle = Math.atan2(by - ay, bx - ax);
        ctx.translate((ax + bx) / 2 + nx * 72, (ay + by) / 2 + ny * 72);
        ctx.rotate(Math.abs(angle) > Math.PI / 2 ? angle + Math.PI : angle);
        ctx.textAlign = "center";
        ctx.fillText(edge.label, 0, 0);
      }
      ctx.restore();
    }
    ctx.restore();
  },
  afterDraw(chart) {
    const { ctx, chartArea } = chart;
    const barH = (chartArea.bottom - chartArea.top) * 0.62;
    const barX = chartArea.right + 70;
    const barY = chartArea.top + (chartArea.bottom - chartArea.top - barH) / 2;
    ctx.save();
    const grad = ctx.createLinearGradient(0, barY + barH, 0, barY);
    t.seqFields.forEach(([p, c]) => grad.addColorStop(p, c));
    ctx.fillStyle = grad;
    ctx.fillRect(barX, barY, BAR_W, barH);
    ctx.strokeStyle = INK_SOFT;
    ctx.lineWidth = 1;
    ctx.strokeRect(barX, barY, BAR_W, barH);
    ctx.fillStyle = INK_SOFT;
    ctx.font = `500 17px ${FONT}`;
    ctx.textAlign = "left";
    ctx.textBaseline = "middle";
    for (const v of niceTicks(zMin, zMax, 6)) {
      const py = barY + barH - ((v - zMin) / zSpan) * barH;
      ctx.beginPath();
      ctx.moveTo(barX + BAR_W, py);
      ctx.lineTo(barX + BAR_W + 7, py);
      ctx.stroke();
      ctx.fillText(fmt(v), barX + BAR_W + 12, py);
    }
    ctx.fillStyle = INK;
    ctx.font = `600 19px ${FONT}`;
    ctx.textAlign = "center";
    ctx.textBaseline = "bottom";
    ctx.fillText(ELEVATION, barX + BAR_W / 2 + 20, barY - 18);
    ctx.restore();
  },
};

// Same units per pixel on both hidden axes, so the projection is not stretched
const PAD = { left: 150, right: 230, top: 10, bottom: 70 };
const areaAspect = (window.ANYPLOT_SIZE.width - PAD.left - PAD.right) / (window.ANYPLOT_SIZE.height - PAD.top - PAD.bottom - 60);
let halfX = ((maxX - minX) / 2) * 1.03;
let halfY = ((maxY - minY) / 2) * 1.04;
if (halfX / halfY < areaAspect) halfX = halfY * areaAspect; else halfY = halfX / areaAspect;
const midX = (minX + maxX) / 2, midY = (minY + maxY) / 2;

// Chart: every facet is a closed scatter line that Chart.js fills inside its own shape
new Chart(canvas, {
  type: "scatter",
  data: {
    datasets: facets.map((f) => ({
      data: [...f.pts, f.pts[0]].map((p) => ({ x: p.x, y: p.y })),
      showLine: true,
      fill: "shape",
      backgroundColor: f.color,
      borderColor: f.color,
      borderWidth: 1.2,
      borderJoinStyle: "round",
      pointRadius: 0,
      pointHoverRadius: 0,
      tension: 0,
    })),
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: PAD },
    plugins: {
      title: {
        display: true,
        text: "Mountain Terrain · surface-basic · javascript · chartjs · anyplot.ai",
        color: INK,
        font: { size: 26, weight: "600" },
        padding: { top: 8, bottom: 8 },
      },
      legend: { display: false },
      tooltip: { enabled: false },
    },
    scales: {
      x: { type: "linear", min: midX - halfX, max: midX + halfX, display: false },
      y: { type: "linear", min: midY - halfY, max: midY + halfY, display: false },
    },
  },
  plugins: [surfaceAxes],
});
