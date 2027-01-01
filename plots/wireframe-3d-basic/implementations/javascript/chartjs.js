// anyplot.ai
// wireframe-3d-basic: Basic 3D Wireframe Plot
// Library: chartjs 4.6.1 | JavaScript 22.24.0
// Quality: pending | Updated: 2027-01-01
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;
const INK = t.ink;
const INK_SOFT = t.inkSoft;

// Columns: set these to your data's column names
const X = "X";  // role: x
const Y = "Y";  // role: y
const Z = "Z";  // role: z

// Data: two-hill / one-valley terrain z = f(x, y) on an evenly spaced grid
// (a sum of Gaussian bumps with a meaningful z = 0 baseline), one row per grid point
const GRID_N = 28; // grid points per axis (spec recommends 20x20 - 50x50)
const bump = (x, y, cx, cy, sx, sy, amp) =>
  amp * Math.exp(-(((x - cx) ** 2) / (2 * sx * sx) + ((y - cy) ** 2) / (2 * sy * sy)));
const axisValues = Array.from({ length: GRID_N }, (_, i) => -4 + (8 * i) / (GRID_N - 1));
const data = axisValues.flatMap((y) =>
  axisValues.map((x) => ({
    [X]: x,
    [Y]: y,
    [Z]:
      bump(x, y, -1.7, 1.3, 1.05, 1.05, 2.1) +
      bump(x, y, 1.9, 1.6, 1.15, 1.15, 1.6) -
      bump(x, y, 0.1, -2.1, 1.3, 1.3, 1.9),
  }))
);

// Plot: reads only data and the constants above
const sortedUnique = (key) => [...new Set(data.map((d) => d[key]))].sort((p, q) => p - q);
const xs = sortedUnique(X);
const ys = sortedUnique(Y);
const zAt = new Map(data.map((d) => [`${d[X]}|${d[Y]}`, d[Z]]));
const zGrid = ys.map((y) => xs.map((x) => zAt.get(`${x}|${y}`)));
const X_MIN = xs[0], X_MAX = xs[xs.length - 1], Y_MIN = ys[0], Y_MAX = ys[ys.length - 1];
const zAbsMax = Math.max(...data.map((d) => Math.abs(d[Z])));

// --- Normalize data into a symmetric cube for a stable projection -----------
const xHalf = (X_MAX - X_MIN) / 2, xMid = (X_MAX + X_MIN) / 2;
const yHalf = (Y_MAX - Y_MIN) / 2, yMid = (Y_MAX + Y_MIN) / 2;
const Z_SCALE = 0.78; // vertical exaggeration relative to the xy half-extent
const norm = (x, y, z) => [(x - xMid) / xHalf, (y - yMid) / yHalf, (z / zAbsMax) * Z_SCALE];

// --- Camera: elevation/azimuth view + true perspective projection -----------
// Standard axonometric-camera technique: build a right/up/forward basis from
// elevation + azimuth, then divide by depth-along-view for perspective.
const ELEV_DEG = 28, AZIM_DEG = -66; // close to the spec's suggested viewing angle
const elev = (ELEV_DEG * Math.PI) / 180;
const azim = (AZIM_DEG * Math.PI) / 180;
const camDir = [Math.cos(elev) * Math.cos(azim), Math.cos(elev) * Math.sin(azim), Math.sin(elev)];
const worldUp = [0, 0, 1];
const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const normalize = (a) => { const l = Math.hypot(a[0], a[1], a[2]); return [a[0] / l, a[1] / l, a[2] / l]; };
const right = normalize(cross(worldUp, camDir)); // right-handed: x, y, z turn counter-clockwise seen from above
const camUp = cross(camDir, right);

const CAM_DIST = 5.0, FOCAL = 5.0;
const projectNorm = (nx, ny, nz) => {
  const px = nx * right[0] + ny * right[1] + nz * right[2];
  const py = nx * camUp[0] + ny * camUp[1] + nz * camUp[2];
  const pd = nx * camDir[0] + ny * camDir[1] + nz * camDir[2];
  const depth = CAM_DIST - pd;
  const scale = FOCAL / depth;
  return { x: px * scale, y: py * scale, depth, scale };
};
const project = (x, y, z) => projectNorm(...norm(x, y, z));

// --- Height -> Imprint diverging colour (marks stops, midpoint at z = 0) ---
const rampAt = (stops, v) => {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};
const clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v));
const heightColor = (z) => rampAt(t.divMarks, (z / zAbsMax + 1) / 2);

// --- Build wireframe segments (row lines + column lines), depth-sortable ----
const BASE_LINE_W = 2.6;
const segments = [];
const addSegment = (x1, y1, z1, x2, y2, z2) => {
  const p1 = project(x1, y1, z1), p2 = project(x2, y2, z2);
  segments.push({
    x1: p1.x, y1: p1.y, x2: p2.x, y2: p2.y,
    v1: [x1, y1, z1], v2: [x2, y2, z2],
    depth: (p1.depth + p2.depth) / 2,
    color: heightColor((z1 + z2) / 2),
    width: BASE_LINE_W * clamp((p1.scale + p2.scale) / 2, 0.82, 1.4),
  });
};
for (let j = 0; j < ys.length; j++) {
  for (let i = 0; i < xs.length - 1; i++) addSegment(xs[i], ys[j], zGrid[j][i], xs[i + 1], ys[j], zGrid[j][i + 1]);
}
for (let i = 0; i < xs.length; i++) {
  for (let j = 0; j < ys.length - 1; j++) addSegment(xs[i], ys[j], zGrid[j][i], xs[i], ys[j + 1], zGrid[j + 1][i]);
}
segments.sort((a, b) => b.depth - a.depth); // painter's algorithm: farthest first

// --- Axis box: X and Y edges on the nearest bottom corner, Z on the leftmost
// vertical edge, so every tick label falls outside the mesh's footprint ------
const corners = [];
for (const sx of [-1, 1]) for (const sy of [-1, 1]) corners.push({ sx, sy, p: projectNorm(sx, sy, -Z_SCALE) });
const front = corners.reduce((a, b) => (b.p.depth < a.p.depth ? b : a));
const left = corners.reduce((a, b) => (b.p.x < a.p.x ? b : a));
const yFront = front.sy > 0 ? Y_MAX : Y_MIN;
const xFront = front.sx > 0 ? X_MAX : X_MIN;
const xLeft = left.sx > 0 ? X_MAX : X_MIN;
const yLeft = left.sy > 0 ? Y_MAX : Y_MIN;

const spread = (lo, hi) => Array.from({ length: 5 }, (_, k) => lo + ((hi - lo) * k) / 4);
const roundTicks = (lo, hi) => Array.from({ length: Math.floor(hi) - Math.ceil(lo) + 1 }, (_, k) => Math.ceil(lo) + k);
const axisEdges = [
  { from: [X_MIN, yFront, -zAbsMax], to: [X_MAX, yFront, -zAbsMax], lo: X_MIN, hi: X_MAX, ticks: spread(X_MIN, X_MAX), label: X, fmt: (v) => `${+v.toFixed(1)}` },
  { from: [xFront, Y_MIN, -zAbsMax], to: [xFront, Y_MAX, -zAbsMax], lo: Y_MIN, hi: Y_MAX, ticks: spread(Y_MIN, Y_MAX), label: Y, fmt: (v) => `${+v.toFixed(1)}` },
  { from: [xLeft, yLeft, -zAbsMax], to: [xLeft, yLeft, zAbsMax], lo: -zAbsMax, hi: zAbsMax, ticks: roundTicks(-zAbsMax, zAbsMax), label: Z, fmt: (v) => `${v}`, horizontal: true },
];

// --- Fit chart scales to the projected content (no clipping, no guessing) ---
let minX = Infinity, maxX = -Infinity, minY = Infinity, maxY = -Infinity;
const consider = (p) => { if (p.x < minX) minX = p.x; if (p.x > maxX) maxX = p.x; if (p.y < minY) minY = p.y; if (p.y > maxY) maxY = p.y; };
segments.forEach((s) => { consider({ x: s.x1, y: s.y1 }); consider({ x: s.x2, y: s.y2 }); });
axisEdges.forEach((e) => { consider(project(...e.from)); consider(project(...e.to)); });

const MARGIN = 0.12; // room for tick labels + axis titles outside the box
const MARGIN_TOP = 0.03; // nothing hangs above the peaks, so the top needs little room
let halfX = ((maxX - minX) / 2) * (1 + MARGIN);
const spanY = (maxY - minY) * (1 + MARGIN + MARGIN_TOP);
let halfY = spanY / 2;
const midX = (minX + maxX) / 2;
let midY = (minY + maxY) / 2 + ((maxY - minY) * (MARGIN_TOP - MARGIN)) / 2; // window shifted up: more room below
// Square mount (1200x1200 CSS) — this camera angle projects the cube into a
// roughly square bounding box, so a square canvas (vs. the 16:9 default)
// keeps x/y data units undistorted while letting the wireframe actually fill
// the frame instead of leaving huge empty bands on a landscape canvas.
const TARGET_ASPECT = 1.0;
if (halfX / halfY < TARGET_ASPECT) halfX = halfY * TARGET_ASPECT; else halfY = halfX / TARGET_ASPECT;

// --- Mount --------------------------------------------------------------
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// --- Plugin: depth-sorted wireframe, axis box + ticks, colour key ----
const wireframePlugin = {
  id: "wireframe3d",
  afterDatasetsDraw(chart) {
    const { ctx, scales: { x, y } } = chart;
    const toPx = (X, Y) => [x.getPixelForValue(X), y.getPixelForValue(Y)];

    // Axis box edges + ticks + labels (the mesh itself is the dataset).
    ctx.save();
    ctx.strokeStyle = INK_SOFT;
    ctx.fillStyle = INK_SOFT;
    ctx.font = "600 16px -apple-system, Segoe UI, Roboto, sans-serif";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    const originPx = toPx(0, 0); // data origin always projects to screen (0,0)

    for (const edge of axisEdges) {
      const pA = project(...edge.from), pB = project(...edge.to);
      const [ax, ay] = toPx(pA.x, pA.y);
      const [bx, by] = toPx(pB.x, pB.y);
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.moveTo(ax, ay);
      ctx.lineTo(bx, by);
      ctx.stroke();

      // Constant tangent direction along the (straight) projected edge.
      const dx = bx - ax, dy = by - ay;
      const len = Math.hypot(dx, dy) || 1;
      let perpX = -dy / len, perpY = dx / len;
      const midx = (ax + bx) / 2, midy = (ay + by) / 2;
      if (perpX * (midx - originPx[0]) + perpY * (midy - originPx[1]) < 0) { perpX = -perpX; perpY = -perpY; }
      // The Z edge's labels sit horizontally to its left, clear of the mesh.
      if (edge.horizontal) { perpX = -1; perpY = 0; }

      // Real-space tick positions interpolated along the edge's dominant axis.
      const tickSpan = edge.hi - edge.lo;
      for (let k = 0; k < edge.ticks.length; k++) {
        const f = (edge.ticks[k] - edge.lo) / tickSpan;
        const px3 = edge.from[0] + (edge.to[0] - edge.from[0]) * f;
        const py3 = edge.from[1] + (edge.to[1] - edge.from[1]) * f;
        const pz3 = edge.from[2] + (edge.to[2] - edge.from[2]) * f;
        const pt = project(px3, py3, pz3);
        const [tx, ty] = toPx(pt.x, pt.y);
        ctx.lineWidth = 1.4;
        ctx.beginPath();
        ctx.moveTo(tx, ty);
        ctx.lineTo(tx + perpX * 9, ty + perpY * 9);
        ctx.stroke();
        // at the corner shared by the X and Y edges the X label also slides along its own edge, away from the Y label
        const slide = edge.label === X && edge.ticks[k] === xFront ? 40 : 0;
        ctx.fillText(edge.fmt(edge.ticks[k]), tx + perpX * 28 + (dx / len) * slide, ty + perpY * 28 + (dy / len) * slide);
      }

      // Axis title outside the middle of its own edge (the Z title stays at the top end).
      const [mx, my] = edge.horizontal ? [bx, by] : [(ax + bx) / 2, (ay + by) / 2];
      ctx.save();
      ctx.font = "700 22px -apple-system, Segoe UI, Roboto, sans-serif";
      ctx.fillStyle = INK;
      const titleOffset = edge.horizontal ? 62 : 72;
      ctx.fillText(edge.label, mx + perpX * titleOffset, my + perpY * titleOffset);
      ctx.restore();
    }
    ctx.restore();
  },

  afterDraw(chart) {
    const { ctx, chartArea } = chart;

    // Elevation colour key (bottom-left), fixed to the chart area in pixels.
    ctx.save();
    const keyX = chartArea.left + 24;
    const keyY = chartArea.bottom - 40;
    const keyW = 240, keyH = 18;
    const grad = ctx.createLinearGradient(keyX, 0, keyX + keyW, 0);
    t.divMarks.forEach(([p, c]) => grad.addColorStop(p, c));
    ctx.fillStyle = grad;
    ctx.fillRect(keyX, keyY, keyW, keyH);
    ctx.strokeStyle = INK_SOFT;
    ctx.lineWidth = 1;
    ctx.strokeRect(keyX, keyY, keyW, keyH);

    ctx.font = "600 16px -apple-system, Segoe UI, Roboto, sans-serif";
    ctx.fillStyle = INK_SOFT;
    ctx.textBaseline = "bottom";
    ctx.textAlign = "left";
    ctx.fillText("Elevation (Z)", keyX, keyY - 6);
    ctx.textAlign = "left";
    ctx.textBaseline = "top";
    ctx.fillText(`${(-zAbsMax).toFixed(1)}`, keyX, keyY + keyH + 4);
    ctx.textAlign = "center";
    ctx.fillText("0", keyX + keyW / 2, keyY + keyH + 4);
    ctx.textAlign = "right";
    ctx.fillText(`+${zAbsMax.toFixed(1)}`, keyX + keyW, keyY + keyH + 4);
    ctx.restore();
  },
};

// --- Chart --------------------------------------------------------------
new Chart(canvas, {
  type: "scatter",
  data: {
    datasets: [{
      // one polyline piece per mesh segment, farthest first; NaN rows break the line between pieces
      data: segments.flatMap((s) => [{ x: s.x1, y: s.y1, v: s.v1 }, { x: s.x2, y: s.y2, v: s.v2 }, { x: NaN, y: NaN }]),
      pointHitRadius: 12,
      showLine: true,
      pointRadius: 0,
      borderCapStyle: "round",
      borderColor: t.divMarks[0][1],
      segment: {
        borderColor: (c) => segments[Math.floor(c.p0DataIndex / 3)].color,
        borderWidth: (c) => segments[Math.floor(c.p0DataIndex / 3)].width,
      },
    }],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: 16 },
    plugins: {
      title: {
        display: true,
        text: "wireframe-3d-basic · javascript · chartjs · anyplot.ai",
        color: INK,
        font: { size: 22, weight: "600" },
        padding: { top: 4, bottom: 14 },
      },
      legend: { display: false },
      tooltip: {
        callbacks: {
          title: () => "",
          label: (c) => {
            const [vx, vy, vz] = c.raw.v;
            return `${X} ${vx.toFixed(2)}, ${Y} ${vy.toFixed(2)}, ${Z} ${vz.toFixed(2)}`;
          },
        },
      },
    },
    scales: {
      x: { type: "linear", min: midX - halfX, max: midX + halfX, display: false },
      y: { type: "linear", min: midY - halfY, max: midY + halfY, display: false },
    },
  },
  plugins: [wireframePlugin],
});
