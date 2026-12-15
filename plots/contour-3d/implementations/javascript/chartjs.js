// anyplot.ai
// contour-3d: 3D Contour Plot
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;
const INK = t.ink;
const INK_SOFT = t.inkSoft;

// Columns: set these to your data's column names
const X = "Learning rate"; // role: x
const Y = "Regularization strength"; // role: y
const Z = "Validation loss"; // role: z

// Data: replace this block with your own records, one object per grid point
// (optimization landscape — two local minima of a loss joined by a saddle ridge, so both
// the overall shape and specific level curves matter, spec application #1)
const gridN = 42; // grid points per axis (spec recommends 30x30 - 50x50)
const bump = (x, y, cx, cy, sx, sy, amp) =>
  amp * Math.exp(-(((x - cx) ** 2) / (2 * sx * sx) + ((y - cy) ** 2) / (2 * sy * sy)));
const heightFn = (x, y) =>
  bump(x, y, 1.6, 1.5, 1.3, 1.3, 2.4) +
  bump(x, y, -1.8, -1.6, 1.5, 1.5, 1.9) +
  bump(x, y, 0, 0, 2.6, 2.6, 0.55) +
  0.12;
const data = Array.from({ length: gridN * gridN }, (_, k) => {
  const x = -4 + (8 * (k % gridN)) / (gridN - 1);
  const y = -4 + (8 * Math.floor(k / gridN)) / (gridN - 1);
  return { [X]: x, [Y]: y, [Z]: heightFn(x, y) };
});

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[X] != null && d[Y] != null && d[Z] != null);
const xs = [...new Set(rows.map((d) => d[X]))].sort((a, b) => a - b);
const ys = [...new Set(rows.map((d) => d[Y]))].sort((a, b) => a - b);
const X_MIN = xs[0], X_MAX = xs[xs.length - 1], Y_MIN = ys[0], Y_MAX = ys[ys.length - 1];
const xIndex = new Map(xs.map((v, i) => [v, i]));
const yIndex = new Map(ys.map((v, j) => [v, j]));
const grid = ys.map(() => xs.map(() => NaN));
for (const d of rows) grid[yIndex.get(d[Y])][xIndex.get(d[X])] = d[Z];

let zMin = Infinity, zMax = -Infinity;
for (const row of grid) for (const v of row) { if (v < zMin) zMin = v; if (v > zMax) zMax = v; }

// --- Normalize into a stable cube + camera (elevation/azimuth, true perspective) --
const xHalf = (X_MAX - X_MIN) / 2, xMid = (X_MAX + X_MIN) / 2;
const yHalf = (Y_MAX - Y_MIN) / 2, yMid = (Y_MAX + Y_MIN) / 2;
const zHalf = (zMax - zMin) / 2, zMid = (zMax + zMin) / 2;
const Z_SCALE = 0.7; // vertical exaggeration relative to the xy half-extent
const norm = (x, y, z) => [(x - xMid) / xHalf, (y - yMid) / yHalf, ((z - zMid) / zHalf) * Z_SCALE];

const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const normalize = (a) => { const l = Math.hypot(a[0], a[1], a[2]); return [a[0] / l, a[1] / l, a[2] / l]; };
const clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v));
const lerp = (a, b, f) => a + (b - a) * f;

// Camera state: pointer drags change azimuth/elevation, the basis is rebuilt from them.
const cam = { elev: 30, azim: -52 };
const CAM_DIST = 5.0, FOCAL = 5.0;
let camDir, right, camUp;
const setCamera = () => {
  const e = (cam.elev * Math.PI) / 180, a = (cam.azim * Math.PI) / 180;
  camDir = [Math.cos(e) * Math.cos(a), Math.cos(e) * Math.sin(a), Math.sin(e)];
  right = normalize(cross(camDir, [0, 0, 1]));
  camUp = cross(right, camDir);
};
setCamera();
const projectNorm = (nx, ny, nz) => {
  const px = nx * right[0] + ny * right[1] + nz * right[2];
  const py = nx * camUp[0] + ny * camUp[1] + nz * camUp[2];
  const pd = nx * camDir[0] + ny * camDir[1] + nz * camDir[2];
  const depth = CAM_DIST - pd;
  const scale = FOCAL / depth;
  return { x: px * scale, y: py * scale, depth, scale };
};
const project = (x, y, z) => projectNorm(...norm(x, y, z));

// --- Height -> Imprint sequential colour (fields stops), quantized into bands ----
const rampAt = (stops, v) => {
  const x = clamp(v, 0, 1);
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(lerp(ch(c0, k), ch(c1, k), f)).toString(16).padStart(2, "0")).join("");
};
const NUM_BANDS = 12;
const bandColor = (z) => {
  const b = clamp(Math.floor(((z - zMin) / (zMax - zMin)) * NUM_BANDS), 0, NUM_BANDS - 1);
  return rampAt(t.seqFields, (b + 0.5) / NUM_BANDS);
};
const isoThresholds = [];
for (let k = 1; k < NUM_BANDS; k++) isoThresholds.push(zMin + ((zMax - zMin) * k) / NUM_BANDS);

// --- Marching squares: which pairs of cell edges one level curve connects --------
// Corner code: BL=bit0, BR=bit1, TR=bit2, TL=bit3 (1 = above the level).
// Edges: 0=bottom (BL-BR), 1=right (BR-TR), 2=top (TL-TR), 3=left (BL-TL)
const SEG = [
  [], [[0, 3]], [[0, 1]], [[3, 1]], [[1, 2]], [[0, 3], [1, 2]], [[0, 2]], [[3, 2]],
  [[3, 2]], [[0, 2]], [[0, 1], [2, 3]], [[1, 2]], [[3, 1]], [[0, 1]], [[0, 3]], [],
];
const edgeXY = (e, i, j, z00, z10, z11, z01, thresh) => {
  switch (e) {
    case 0: return [lerp(xs[i], xs[i + 1], (thresh - z00) / (z10 - z00)), ys[j]];
    case 1: return [xs[i + 1], lerp(ys[j], ys[j + 1], (thresh - z10) / (z11 - z10))];
    case 2: return [lerp(xs[i], xs[i + 1], (thresh - z01) / (z11 - z01)), ys[j + 1]];
    case 3: return [xs[i], lerp(ys[j], ys[j + 1], (thresh - z00) / (z01 - z00))];
  }
};

// --- Surface quads and level-curve segments in data space (projected per frame) --
const quads = []; // { corners: [[x, y, z] x4], color }
const segs = []; // { a: [x, y], b: [x, y], z }
for (let j = 0; j < ys.length - 1; j++) {
  for (let i = 0; i < xs.length - 1; i++) {
    const z00 = grid[j][i], z10 = grid[j][i + 1], z11 = grid[j + 1][i + 1], z01 = grid[j + 1][i];
    if ([z00, z10, z11, z01].some(Number.isNaN)) continue; // a missing value leaves its cells blank
    quads.push({
      corners: [[xs[i], ys[j], z00], [xs[i + 1], ys[j], z10], [xs[i + 1], ys[j + 1], z11], [xs[i], ys[j + 1], z01]],
      color: bandColor((z00 + z10 + z11 + z01) / 4),
    });
    for (const thresh of isoThresholds) {
      const code =
        (z00 >= thresh ? 1 : 0) | (z10 >= thresh ? 2 : 0) |
        (z11 >= thresh ? 4 : 0) | (z01 >= thresh ? 8 : 0);
      for (const [e0, e1] of SEG[code]) {
        segs.push({
          a: edgeXY(e0, i, j, z00, z10, z11, z01, thresh),
          b: edgeXY(e1, i, j, z00, z10, z11, z01, thresh),
          z: thresh,
        });
      }
    }
  }
}

// --- Round tick values inside a range (axes and colorbar) -----------------------
const roundTicks = (lo, hi, step) => {
  const out = [];
  for (let v = Math.ceil(lo / step - 1e-9) * step; v <= hi + 1e-9; v += step) out.push(+v.toFixed(6));
  return out;
};
const xTicks = roundTicks(X_MIN, X_MAX, 2), yTicks = roundTicks(Y_MIN, Y_MAX, 2);
const zTicks = roundTicks(zMin, zMax, 0.5);

// --- Fit the chart scales to the box at the starting view ------------------------
let minX = Infinity, maxX = -Infinity, minY = Infinity, maxY = -Infinity;
for (const sx of [-1, 1]) for (const sy of [-1, 1]) for (const sz of [-1, 1]) {
  const p = projectNorm(sx, sy, sz * Z_SCALE);
  minX = Math.min(minX, p.x); maxX = Math.max(maxX, p.x);
  minY = Math.min(minY, p.y); maxY = Math.max(maxY, p.y);
}
const MARGIN = 0.2; // room for tick labels + axis titles outside the box
let halfX = ((maxX - minX) / 2) * (1 + MARGIN);
let halfY = ((maxY - minY) / 2) * (1 + MARGIN);
const midX = (minX + maxX) / 2, midY = (minY + maxY) / 2 - halfY * 0.1;
if (halfX < halfY) halfX = halfY; else halfY = halfX; // square canvas: keep the surface undistorted

// --- Mount --------------------------------------------------------------
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);
canvas.style.touchAction = "none";
canvas.style.cursor = "grab";

// --- Plugin: axis box, floor contour map, depth-sorted surface + isolines, colorbar --
const contour3dPlugin = {
  id: "contour3d",
  beforeDatasetsDraw(chart) {
    const { ctx, scales: { x, y } } = chart;
    const toPx = (p) => [x.getPixelForValue(p.x), y.getPixelForValue(p.y)];
    const path = (pts) => {
      ctx.beginPath();
      pts.forEach((p, k) => { const [px, py] = toPx(p); k === 0 ? ctx.moveTo(px, py) : ctx.lineTo(px, py); });
    };
    const line = (p1, p2) => { path([p1, p2]); ctx.stroke(); };

    // Z axis on the farthest corner, drawn first so the relief covers it; the x and y axes
    // run along the nearest floor edges and are drawn last, outside the surface's outline.
    const cornerBy = (sign) => {
      let best = null, bestD = -Infinity * sign;
      for (const sx of [-1, 1]) for (const sy of [-1, 1]) {
        const d = projectNorm(sx, sy, -Z_SCALE).depth;
        if (d * sign > bestD * sign) { bestD = d; best = [sx, sy]; }
      }
      return best;
    };
    const [fx, fy] = cornerBy(1), [nx, ny] = cornerBy(-1);
    const farX = fx > 0 ? X_MAX : X_MIN, farY = fy > 0 ? Y_MAX : Y_MIN;
    const nearX = nx > 0 ? X_MAX : X_MIN, nearY = ny > 0 ? Y_MAX : Y_MIN;
    const zEdge = { from: [farX, farY, zMin], to: [farX, farY, zMax], axis: 2, ticks: zTicks, label: Z };
    const baseEdges = [
      { from: [X_MIN, nearY, zMin], to: [X_MAX, nearY, zMin], axis: 0, ticks: xTicks, label: X },
      { from: [nearX, Y_MIN, zMin], to: [nearX, Y_MAX, zMin], axis: 1, ticks: yTicks, label: Y },
    ];
    const origin = toPx(project(xMid, yMid, zMid));
    const drawAxes = (edges) => {
      ctx.save();
      ctx.strokeStyle = INK_SOFT;
      ctx.fillStyle = INK_SOFT;
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      for (const edge of edges) {
        const pA = project(...edge.from), pB = project(...edge.to);
        const [ax, ay] = toPx(pA), [bx, by] = toPx(pB);
        ctx.lineWidth = 2;
        line(pA, pB);
        const len = Math.hypot(bx - ax, by - ay) || 1;
        let perpX = -(by - ay) / len, perpY = (bx - ax) / len;
        if (perpX * ((ax + bx) / 2 - origin[0]) + perpY * ((ay + by) / 2 - origin[1]) < 0) { perpX = -perpX; perpY = -perpY; }
        ctx.font = "600 14px -apple-system, Segoe UI, Roboto, sans-serif";
        for (const v of edge.ticks) {
          const f = (v - edge.from[edge.axis]) / (edge.to[edge.axis] - edge.from[edge.axis]);
          const [tx, ty] = toPx(project(...edge.from.map((c, k) => lerp(c, edge.to[k], f))));
          ctx.lineWidth = 1.4;
          ctx.beginPath(); ctx.moveTo(tx, ty); ctx.lineTo(tx + perpX * 9, ty + perpY * 9); ctx.stroke();
          ctx.fillText(String(v), tx + perpX * 26, ty + perpY * 26);
        }
        ctx.font = "700 17px -apple-system, Segoe UI, Roboto, sans-serif";
        ctx.fillStyle = INK;
        if (edge.axis === 2) { ctx.textAlign = "left"; ctx.fillText(edge.label, bx + 12, by - 4); ctx.textAlign = "center"; }
        else ctx.fillText(edge.label, (ax + bx) / 2 + perpX * 100, (ay + by) / 2 + perpY * 100);
        ctx.fillStyle = INK_SOFT;
      }
      ctx.restore();
    };
    drawAxes([zEdge]);

    // Floor: the same bands and level curves flattened onto the base plane, muted.
    ctx.save();
    ctx.lineJoin = "round";
    for (const q of quads) {
      path(q.corners.map(([cx, cy]) => project(cx, cy, zMin)));
      ctx.globalAlpha = 0.45;
      ctx.fillStyle = q.color;
      ctx.fill();
    }
    ctx.globalAlpha = 0.4;
    ctx.strokeStyle = INK;
    ctx.lineWidth = 1;
    for (const s of segs) line(project(...s.a, zMin), project(...s.b, zMin));
    ctx.restore();

    // Surface: bands and level curves at their z heights, farthest first.
    const items = [];
    for (const q of quads) {
      const pts = q.corners.map(([cx, cy, cz]) => project(cx, cy, cz));
      items.push({ pts, color: q.color, depth: pts.reduce((sum, p) => sum + p.depth, 0) / 4 });
    }
    for (const s of segs) {
      const p1 = project(...s.a, s.z), p2 = project(...s.b, s.z);
      items.push({ pts: [p1, p2], width: 1.6 * clamp((p1.scale + p2.scale) / 2, 0.85, 1.3), depth: (p1.depth + p2.depth) / 2 - 0.004 });
    }
    items.sort((a, b) => b.depth - a.depth);
    ctx.save();
    ctx.lineCap = "round";
    ctx.lineJoin = "round";
    for (const it of items) {
      if (it.color) {
        path(it.pts);
        ctx.globalAlpha = 1;
        ctx.fillStyle = it.color;
        ctx.strokeStyle = it.color; // same-colour hairline closes the antialiasing seams between quads
        ctx.lineWidth = 1;
        ctx.fill();
        ctx.stroke();
      } else {
        ctx.globalAlpha = 0.55;
        ctx.strokeStyle = INK;
        ctx.lineWidth = it.width;
        line(it.pts[0], it.pts[1]);
      }
    }
    ctx.restore();
    drawAxes(baseEdges);
  },

  afterDatasetsDraw(chart) {
    const { ctx, chartArea } = chart;
    ctx.save();
    const keyW = 420, keyH = 18;
    const keyX = (chartArea.left + chartArea.right - keyW) / 2;
    const keyY = chartArea.bottom - 56;
    const grad = ctx.createLinearGradient(keyX, 0, keyX + keyW, 0);
    t.seqFields.forEach(([p, c]) => grad.addColorStop(p, c));
    ctx.fillStyle = grad;
    ctx.fillRect(keyX, keyY, keyW, keyH);
    ctx.strokeStyle = INK_SOFT;
    ctx.lineWidth = 1;
    ctx.strokeRect(keyX, keyY, keyW, keyH);
    ctx.font = "600 14px -apple-system, Segoe UI, Roboto, sans-serif";
    ctx.fillStyle = INK_SOFT;
    ctx.textAlign = "center";
    ctx.textBaseline = "top";
    for (const v of zTicks) {
      const tx = keyX + ((v - zMin) / (zMax - zMin)) * keyW;
      ctx.beginPath(); ctx.moveTo(tx, keyY + keyH); ctx.lineTo(tx, keyY + keyH + 5); ctx.stroke();
      ctx.fillText(v.toFixed(1), tx, keyY + keyH + 7);
    }
    ctx.font = "700 16px -apple-system, Segoe UI, Roboto, sans-serif";
    ctx.fillStyle = INK;
    ctx.textBaseline = "bottom";
    ctx.fillText(Z, keyX + keyW / 2, keyY - 6);
    ctx.restore();
  },
};

// --- Chart --------------------------------------------------------------
const chart = new Chart(canvas, {
  type: "scatter",
  data: { datasets: [{ data: [], showLine: false, pointRadius: 0 }] },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: 16 },
    plugins: {
      title: {
        display: true,
        text: "contour-3d · javascript · chartjs · anyplot.ai",
        color: INK,
        font: { size: 22, weight: "600" },
        padding: { top: 4, bottom: 8 },
      },
      legend: { display: false },
      tooltip: { enabled: false },
    },
    scales: {
      x: { type: "linear", min: midX - halfX, max: midX + halfX, display: false },
      y: { type: "linear", min: midY - halfY, max: midY + halfY, display: false },
    },
  },
  plugins: [contour3dPlugin],
});

// --- Rotate: drag to change azimuth and elevation, the plugin redraws the scene --
let dragFrom = null;
canvas.addEventListener("pointerdown", (e) => { dragFrom = [e.clientX, e.clientY]; canvas.setPointerCapture(e.pointerId); canvas.style.cursor = "grabbing"; });
canvas.addEventListener("pointermove", (e) => {
  if (!dragFrom) return;
  cam.azim -= (e.clientX - dragFrom[0]) * 0.4;
  cam.elev = clamp(cam.elev + (e.clientY - dragFrom[1]) * 0.3, 8, 85);
  dragFrom = [e.clientX, e.clientY];
  setCamera();
  chart.draw();
});
canvas.addEventListener("pointerup", () => { dragFrom = null; canvas.style.cursor = "grab"; });
