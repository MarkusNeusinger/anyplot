// anyplot.ai
// contour-3d: 3D Contour Plot
// Library: chartjs 4.6.1 | JavaScript 22.24.0
// Quality: pending | Updated: 2026-12-26
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;
const INK = t.ink;
const INK_SOFT = t.inkSoft;

// Columns: set these to your data's column names
const X = "X"; // role: x
const Y = "Y"; // role: y
const Z = "Z"; // role: z

// Data: replace this block with your own records, one object per grid point
// (optimization landscape — two local maxima joined by a saddle ridge, so both the
// overall shape and specific level curves matter, spec application #1)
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
// Right-handed view: the camera looks at the cube from the +x/-y side with z up, so
// the turn from X to Y runs counter-clockwise seen from above.
const xHalf = (X_MAX - X_MIN) / 2, xMid = (X_MAX + X_MIN) / 2;
const yHalf = (Y_MAX - Y_MIN) / 2, yMid = (Y_MAX + Y_MIN) / 2;
const zHalf = (zMax - zMin) / 2, zMid = (zMax + zMin) / 2;
const Z_SCALE = 0.85; // vertical exaggeration relative to the xy half-extent
const norm = (x, y, z) => [(x - xMid) / xHalf, (y - yMid) / yHalf, ((z - zMid) / zHalf) * Z_SCALE];

let elevDeg = 30, azimDeg = -52; // the starting view; dragging the chart changes them
const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const normalize = (a) => { const l = Math.hypot(a[0], a[1], a[2]); return [a[0] / l, a[1] / l, a[2] / l]; };
let camDir, right, camUp, camPos;
const setCamera = () => {
  const elev = (elevDeg * Math.PI) / 180, azim = (azimDeg * Math.PI) / 180;
  camDir = [Math.cos(elev) * Math.cos(azim), Math.cos(elev) * Math.sin(azim), Math.sin(elev)];
  right = normalize(cross([0, 0, 1], camDir));
  camUp = cross(camDir, right);
  camPos = camDir.map((v) => v * CAM_DIST);
};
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

// --- Height -> Imprint sequential colour (fields ramp), one colour per level band --
const rampAt = (stops, v) => {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f));
};
const rgb = (c) => `rgb(${c[0]},${c[1]},${c[2]})`;
const lerp = (a, b, f) => a + (b - a) * f;
const clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v));
const share = (z) => (z - zMin) / (zMax - zMin);

// Level curves at regular, round heights; bands between them share one colour.
const rawStep = (zMax - zMin) / 9; // about nine levels, snapped to the nearest 1/2/2.5/5 x 10^k
const decade = 10 ** Math.floor(Math.log10(rawStep));
const LEVEL_STEP = decade * [1, 2, 2.5, 5, 10].reduce((m, c) => (Math.abs(Math.log(c * decade / rawStep)) < Math.abs(Math.log(m * decade / rawStep)) ? c : m));
const isoThresholds = [];
for (let h = Math.ceil(zMin / LEVEL_STEP) * LEVEL_STEP; h < zMax; h += LEVEL_STEP) {
  if (h > zMin) isoThresholds.push(+h.toFixed(6));
}
const NUM_BANDS = isoThresholds.length + 1;
const bandIndex = (z) => isoThresholds.filter((h) => z >= h).length;
const bandColor = (z) => rgb(rampAt(t.seqFields, (bandIndex(z) + 0.5) / NUM_BANDS));
// each curve takes the page-or-ink colour that contrasts with the band it lies on
const lum = (c) => (0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]) / 255;
const curveColor = (h) => (lum(rampAt(t.seqFields, share(h))) > 0.5 ? "#1A1A17" : "#FAF8F1");

// --- Marching squares (same edge/segment convention as anyplot's 2D contour entries) --
// For each 4-bit corner code (BL=bit0, BR=bit1, TR=bit2, TL=bit3, 1=above threshold),
// which pairs of edge indices to connect as a line segment.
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

// --- Visibility of a surface point: does the heightfield block the ray to the camera? --
const surfaceZ = (x, y) => {
  const fi = clamp(((x - X_MIN) / (X_MAX - X_MIN)) * (xs.length - 1), 0, xs.length - 1.000001);
  const fj = clamp(((y - Y_MIN) / (Y_MAX - Y_MIN)) * (ys.length - 1), 0, ys.length - 1.000001);
  const i = Math.floor(fi), j = Math.floor(fj), u = fi - i, v = fj - j;
  return lerp(lerp(grid[j][i], grid[j][i + 1], u), lerp(grid[j + 1][i], grid[j + 1][i + 1], u), v);
};
const RAY_STEP = 0.03, RAY_EPS = 0.008;
const nzOf = (z) => ((z - zMid) / zHalf) * Z_SCALE;
const isVisible = (x, y, z) => {
  const [px, py, pz] = norm(x, y, z);
  const dx = camPos[0] - px, dy = camPos[1] - py, dz = camPos[2] - pz;
  const len = Math.hypot(dx, dy, dz);
  const ux = dx / len, uy = dy / len, uz = dz / len;
  const nzMax = nzOf(zMax);
  for (let s = 0.04; s < len; s += RAY_STEP) {
    const qx = px + ux * s, qy = py + uy * s, qz = pz + uz * s;
    if (Math.abs(qx) > 1 || Math.abs(qy) > 1 || qz > nzMax) break; // left the surface's box
    if (nzOf(surfaceZ(xMid + qx * xHalf, yMid + qy * yHalf)) > qz + RAY_EPS) return false;
  }
  return true;
};

// --- One pass over the cells: surface quads, floor quads, floor + on-surface curves --
const SUB = clamp(Math.round(240 / xs.length), 1, 6); // colour sub-cells per cell side: band edges follow the curves, cost stays bounded on denser grids
const PIECES = 8; // each curve segment is tested in this many pieces, so a curve ends where the relief hides it
let drawQuads, floorQuads, floorLines, curvePieces; // surface cells (farthest first), floor map, visible level curves
// Re-projects the whole scene for the current camera; the drag handler calls it again.
const buildScene = () => {
setCamera();
drawQuads = []; // surface cells, painter's algorithm (farthest first)
floorQuads = [];
floorLines = [];
curvePieces = []; // { p1, p2, color } visible parts of the level curves
for (let j = 0; j < ys.length - 1; j++) {
  for (let i = 0; i < xs.length - 1; i++) {
    const z00 = grid[j][i], z10 = grid[j][i + 1], z11 = grid[j + 1][i + 1], z01 = grid[j + 1][i];
    if ([z00, z10, z11, z01].some(Number.isNaN)) continue; // a missing value leaves its cells blank
    const cell = [[xs[i], ys[j], z00], [xs[i + 1], ys[j], z10], [xs[i + 1], ys[j + 1], z11], [xs[i], ys[j + 1], z01]];
    // sub-cells share the cell's bilinear surface, so band edges follow the curves closely
    for (let b = 0; b < SUB; b++) {
      for (let a = 0; a < SUB; a++) {
        const corner = ([u, v]) => {
          const x = lerp(xs[i], xs[i + 1], u / SUB), y = lerp(ys[j], ys[j + 1], v / SUB);
          return [x, y, lerp(lerp(z00, z10, u / SUB), lerp(z01, z11, u / SUB), v / SUB)];
        };
        const sub = [[a, b], [a + 1, b], [a + 1, b + 1], [a, b + 1]].map(corner);
        const pts = sub.map(([x, y, z]) => project(x, y, z));
        const color = bandColor(sub.reduce((s, c) => s + c[2], 0) / 4);
        drawQuads.push({ pts, color, depth: pts.reduce((s, p) => s + p.depth, 0) / 4 });
        floorQuads.push({ pts: sub.map(([x, y]) => project(x, y, zMin)), color });
      }
    }

    for (const thresh of isoThresholds) {
      const code =
        (z00 >= thresh ? 1 : 0) | (z10 >= thresh ? 2 : 0) |
        (z11 >= thresh ? 4 : 0) | (z01 >= thresh ? 8 : 0);
      for (const [e0, e1] of SEG[code]) {
        const [x1, y1] = edgeXY(e0, i, j, z00, z10, z11, z01, thresh);
        const [x2, y2] = edgeXY(e1, i, j, z00, z10, z11, z01, thresh);
        floorLines.push({ p1: project(x1, y1, zMin), p2: project(x2, y2, zMin) });
        for (let k = 0; k < PIECES; k++) {
          const f0 = k / PIECES, f1 = (k + 1) / PIECES, fm = (f0 + f1) / 2;
          if (!isVisible(lerp(x1, x2, fm), lerp(y1, y2, fm), thresh)) continue;
          curvePieces.push({
            p1: project(lerp(x1, x2, f0), lerp(y1, y2, f0), thresh),
            p2: project(lerp(x1, x2, f1), lerp(y1, y2, f1), thresh),
            color: curveColor(thresh),
          });
        }
      }
    }
  }
}
drawQuads.sort((a, b) => b.depth - a.depth);
};

// --- Axes along the base plane's two front edges (X left, Y right) and the left corner (Z) --
// The camera sits on the +x / -y side, so the nearest corner is (X_MAX, Y_MIN).
const ROUND_TICKS = [-2, 0, 2];
const zTicks = isoThresholds.filter((_, k) => k % 2 === 1); // every second level carries a numeral
const axisEdges = [
  { from: [X_MIN, Y_MIN, zMin], to: [X_MAX, Y_MIN, zMin], at: (v) => [v, Y_MIN, zMin], ticks: ROUND_TICKS, label: X },
  { from: [X_MAX, Y_MIN, zMin], to: [X_MAX, Y_MAX, zMin], at: (v) => [X_MAX, v, zMin], ticks: ROUND_TICKS, label: Y },
  { from: [X_MIN, Y_MIN, zMin], to: [X_MIN, Y_MIN, zMax], at: (v) => [X_MIN, Y_MIN, v], ticks: zTicks, label: "f(x, y)", vertical: true },
];

// --- Fit chart scales to the projected content (no clipping, no guessing) -------
const MARGIN = 0.14; // room for tick labels + axis letters outside the box
const fitScales = () => {
  let minX = Infinity, maxX = -Infinity, minY = Infinity, maxY = -Infinity;
  const consider = (p) => { if (p.x < minX) minX = p.x; if (p.x > maxX) maxX = p.x; if (p.y < minY) minY = p.y; if (p.y > maxY) maxY = p.y; };
  drawQuads.forEach((q) => q.pts.forEach(consider));
  floorQuads.forEach((q) => q.pts.forEach(consider));
  axisEdges.forEach((e) => { consider(project(...e.from)); consider(project(...e.to)); });
  // a square canvas keeps the surface undistorted: both half-extents take the larger one
  const half = Math.max(maxX - minX, maxY - minY) / 2 * (1 + MARGIN);
  return { minX: (minX + maxX) / 2 - half, maxX: (minX + maxX) / 2 + half, minY: (minY + maxY) / 2 - half, maxY: (minY + maxY) / 2 + half };
};

// Level curves as Chart.js line datasets (one per colour), segments split by null gaps
const curveDatasets = () =>
  ["#1A1A17", "#FAF8F1"].map((color) => ({
    type: "line",
    data: curvePieces.filter((s) => s.color === color).flatMap((s) => [{ x: s.p1.x, y: s.p1.y }, { x: s.p2.x, y: s.p2.y }, { x: null, y: null }]),
    borderColor: color,
    borderWidth: 1.7,
    pointRadius: 0,
    spanGaps: false,
    tension: 0,
  }));

buildScene();
const fit = fitScales();

// --- Mount --------------------------------------------------------------
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// --- Plugin: floor contour map, depth-sorted surface (the level curves are Chart.js datasets), axes, colorbar --
const contour3dPlugin = {
  id: "contour3d",
  beforeDatasetsDraw(chart) {
    const { ctx, scales: { x, y } } = chart;
    const toPx = (X, Y) => [x.getPixelForValue(X), y.getPixelForValue(Y)];
    const fillQuad = (pts, color, alpha, seal) => {
      ctx.globalAlpha = alpha;
      ctx.fillStyle = color;
      ctx.beginPath();
      pts.forEach((p, k) => { const [px, py] = toPx(p.x, p.y); k === 0 ? ctx.moveTo(px, py) : ctx.lineTo(px, py); });
      ctx.closePath();
      ctx.fill();
      if (seal) { ctx.strokeStyle = color; ctx.lineWidth = 0.8; ctx.stroke(); } // closes antialiasing seams
    };

    // Floor: flattened contour-band map, muted, as a spatial reference (spec note).
    ctx.save();
    floorQuads.forEach((q) => fillQuad(q.pts, q.color, 0.45, false));
    ctx.globalAlpha = 0.4;
    ctx.strokeStyle = INK;
    ctx.lineWidth = 1;
    floorLines.forEach((s) => {
      const [ax, ay] = toPx(s.p1.x, s.p1.y), [bx, by] = toPx(s.p2.x, s.p2.y);
      ctx.beginPath(); ctx.moveTo(ax, ay); ctx.lineTo(bx, by); ctx.stroke();
    });
    ctx.restore();

    // Surface: depth-sorted contour bands, back-to-front.
    ctx.save();
    ctx.lineJoin = "round";
    drawQuads.forEach((q) => fillQuad(q.pts, q.color, 1, true));
    ctx.restore();

    // Axes: lines on the front edges, short ticks, numerals and letters outside the box.
    ctx.save();
    ctx.strokeStyle = INK_SOFT;
    ctx.fillStyle = INK_SOFT;
    ctx.font = "600 13px -apple-system, Segoe UI, Roboto, sans-serif";
    ctx.textBaseline = "middle";
    const baseCenter = project(xMid, yMid, zMin);
    const centerPx = toPx(baseCenter.x, baseCenter.y);

    for (const edge of axisEdges) {
      const pA = project(...edge.from), pB = project(...edge.to);
      const [ax, ay] = toPx(pA.x, pA.y), [bx, by] = toPx(pB.x, pB.y);
      ctx.lineWidth = 2;
      ctx.beginPath(); ctx.moveTo(ax, ay); ctx.lineTo(bx, by); ctx.stroke();

      const len = Math.hypot(bx - ax, by - ay) || 1;
      let perpX = -(by - ay) / len, perpY = (bx - ax) / len;
      const midx = (ax + bx) / 2, midy = (ay + by) / 2;
      if (perpX * (midx - centerPx[0]) + perpY * (midy - centerPx[1]) < 0) { perpX = -perpX; perpY = -perpY; }
      if (edge.vertical) { perpX = -1; perpY = 0; } // Z axis: numerals to its left

      for (const v of edge.ticks) {
        const pt = project(...edge.at(v));
        const [tx, ty] = toPx(pt.x, pt.y);
        ctx.lineWidth = 1.4;
        ctx.beginPath(); ctx.moveTo(tx, ty); ctx.lineTo(tx + perpX * 9, ty + perpY * 9); ctx.stroke();
        ctx.textAlign = edge.vertical ? "right" : "center";
        const off = edge.vertical ? 14 : 28;
        ctx.fillText(edge.vertical ? v.toFixed(1) : `${v}`, tx + perpX * off, ty + perpY * off);
      }

      ctx.save();
      ctx.font = "700 16px -apple-system, Segoe UI, Roboto, sans-serif";
      ctx.fillStyle = INK;
      ctx.textAlign = "center";
      if (edge.vertical) ctx.fillText(edge.label, bx, by - 20);
      else ctx.fillText(edge.label, midx + perpX * 64, midy + perpY * 64);
      ctx.restore();
    }
    ctx.restore();
  },

  afterDatasetsDraw(chart) {
    const { ctx, chartArea } = chart;
    ctx.save();
    const keyX = chartArea.left + 24;
    const keyY = chartArea.top + 52;
    const keyW = 190, keyH = 14;
    const grad = ctx.createLinearGradient(keyX, 0, keyX + keyW, 0);
    t.seqFields.forEach(([p, c]) => grad.addColorStop(p, c));
    ctx.fillStyle = grad;
    ctx.fillRect(keyX, keyY, keyW, keyH);
    ctx.strokeStyle = INK_SOFT;
    ctx.lineWidth = 1;
    ctx.strokeRect(keyX, keyY, keyW, keyH);

    ctx.font = "600 13px -apple-system, Segoe UI, Roboto, sans-serif";
    ctx.fillStyle = INK_SOFT;
    ctx.textBaseline = "bottom";
    ctx.textAlign = "left";
    ctx.fillText("f(x, y)", keyX, keyY - 6);
    ctx.textBaseline = "top";
    ctx.textAlign = "center";
    for (const v of zTicks) {
      const px = keyX + keyW * share(v);
      ctx.beginPath(); ctx.moveTo(px, keyY + keyH); ctx.lineTo(px, keyY + keyH + 4); ctx.stroke();
      ctx.fillText(v.toFixed(1), px, keyY + keyH + 6);
    }
    ctx.restore();
  },
};

// --- Chart --------------------------------------------------------------
const chart = new Chart(canvas, {
  type: "scatter",
  data: { datasets: curveDatasets() },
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
        padding: { top: 4, bottom: 14 },
      },
      legend: { display: false },
      tooltip: { enabled: false },
    },
    scales: {
      x: { type: "linear", min: fit.minX, max: fit.maxX, display: false },
      y: { type: "linear", min: fit.minY, max: fit.maxY, display: false },
    },
  },
  plugins: [contour3dPlugin],
});

// --- Rotation (interactive HTML): dragging re-projects the scene from a new camera --
let dragFrom = null, redrawQueued = false;
canvas.style.cursor = "grab";
canvas.addEventListener("pointerdown", (e) => { dragFrom = [e.clientX, e.clientY, azimDeg, elevDeg]; canvas.setPointerCapture(e.pointerId); });
canvas.addEventListener("pointerup", () => { dragFrom = null; });
canvas.addEventListener("pointermove", (e) => {
  if (!dragFrom || redrawQueued) return;
  // the nearest corner stays (X_MAX, Y_MIN), which the axes assume
  azimDeg = clamp(dragFrom[2] + (e.clientX - dragFrom[0]) * 0.4, -85, -5);
  elevDeg = clamp(dragFrom[3] + (e.clientY - dragFrom[1]) * 0.3, 12, 70);
  redrawQueued = true;
  requestAnimationFrame(() => {
    redrawQueued = false;
    buildScene();
    const f = fitScales();
    chart.options.scales.x.min = f.minX; chart.options.scales.x.max = f.maxX;
    chart.options.scales.y.min = f.minY; chart.options.scales.y.max = f.maxY;
    chart.data.datasets = curveDatasets();
    chart.update("none");
  });
});
