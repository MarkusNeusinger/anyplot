// anyplot.ai
// wireframe-3d-basic: Basic 3D Wireframe Plot
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14

const t = window.ANYPLOT_TOKENS;
const size = window.ANYPLOT_SIZE;

// Columns: set these to your data's column names
const X = "X"; // role: x
const Y = "Y"; // role: y
const Z = "Z"; // role: z

// Data: replace this block with your own records, one object per grid point
// (a regular x/y grid with the height z at each point). Example surface:
// z = sinc(r) = sin(r)/r on a 24x24 grid. RANGE lets the diagonal reach about
// one full sin() period, giving a clean central peak and one surrounding ring.
const GRID_N = 24;
const RANGE_EXAMPLE = 4.4;
const gridAxis = Array.from({ length: GRID_N }, (_, i) => -RANGE_EXAMPLE + (i * 2 * RANGE_EXAMPLE) / (GRID_N - 1));
const data = gridAxis.flatMap((x) =>
  gridAxis.map((y) => {
    const r = Math.sqrt(x * x + y * y);
    return { [X]: x, [Y]: y, [Z]: r === 0 ? 1 : Math.sin(r) / r };
  })
);

// Plot: reads only data and the constants above
const xs = [...new Set(data.map((d) => d[X]))].sort((a, b) => a - b);
const ys = [...new Set(data.map((d) => d[Y]))].sort((a, b) => a - b);
const zAt = xs.map(() => ys.map(() => 0));
data.forEach((d) => {
  zAt[xs.indexOf(d[X])][ys.indexOf(d[Y])] = d[Z];
});
const zVals = data.map((d) => d[Z]).filter((v) => v != null);
const zMin = Math.min(...zVals);
const zMax = Math.max(...zVals);
const RANGE = Math.max(Math.abs(xs[0]), Math.abs(xs[xs.length - 1]), Math.abs(ys[0]), Math.abs(ys[ys.length - 1]));

// Camera: orthographic axonometric projection (elevation + azimuth)
const ELEVATION = (30 * Math.PI) / 180;
const AZIMUTH = (45 * Math.PI) / 180;
const sinAz = Math.sin(AZIMUTH);
const cosAz = Math.cos(AZIMUTH);
const sinEl = Math.sin(ELEVATION);
const cosEl = Math.cos(ELEVATION);
const ZSCALE = 0.6; // compresses height relative to the x/y footprint

// Normalizes (x, y, z) to a unit-ish cube, then rotates onto the view plane.
// Depth (toward/away from the camera) is returned alongside the 2D screen
// offset so lines can be drawn back-to-front with a subtle depth fade.
function projectRaw(x, y, zData) {
  const xn = x / RANGE;
  const yn = y / RANGE;
  const zn = ((zData - (zMin + zMax) / 2) / (zMax - zMin)) * 2 * ZSCALE;
  const screenX = -xn * sinAz + yn * cosAz;
  const screenY = -xn * cosAz * sinEl - yn * sinAz * sinEl + zn * cosEl;
  const depth = xn * cosEl * cosAz + yn * cosEl * sinAz + zn * sinEl;
  return { screenX, screenY, depth };
}

// Axis geometry in data units. X and Y sit on the front-bottom corner of the
// data box (lowest on screen), so their ticks and labels never compete with
// the mesh. Z sits on the (+RANGE, -RANGE) corner: there x + y = 0 cancels the
// xy term of the screen-Y projection, so the column stays on the box's far-left
// screen edge, clear of the peak.
const TICK_LEN = 0.35;
const CORNER = RANGE;
const Z_CORNER_X = RANGE;
const Z_CORNER_Y = -RANGE;
const rawStep = RANGE / 2;
const mag = 10 ** Math.floor(Math.log10(rawStep));
const niceStep = [5, 2, 1].map((m) => m * mag).find((s) => s <= rawStep) ?? mag;
const nTicks = Math.floor(RANGE / niceStep + 1e-9);
const axisTicks = Array.from({ length: 2 * nTicks + 1 }, (_, k) => +((k - nTicks) * niceStep).toFixed(6));
const zTicks = [zMin, (zMin + zMax) / 2, zMax];

// Fit: bound every projected point that must stay on the canvas: the mesh
// itself and the outer anchors of the axis tick labels and titles.
const anchors = [];
xs.forEach((x, xi) => ys.forEach((y, yi) => anchors.push(projectRaw(x, y, zAt[xi][yi]))));
anchors.push(projectRaw(-RANGE, CORNER + TICK_LEN * 2.2, zMin), projectRaw(RANGE, CORNER + TICK_LEN * 2.2, zMin));
anchors.push(projectRaw(CORNER + TICK_LEN * 2.2, -RANGE, zMin), projectRaw(CORNER + TICK_LEN * 2.2, RANGE, zMin));
anchors.push(projectRaw(Z_CORNER_X, Z_CORNER_Y - TICK_LEN * 2.2, zMin), projectRaw(Z_CORNER_X, Z_CORNER_Y, zMax));
const sxs = anchors.map((c) => c.screenX);
const sys = anchors.map((c) => c.screenY);
const boxW = Math.max(...sxs) - Math.min(...sxs);
const boxH = Math.max(...sys) - Math.min(...sys);
const boxCx = (Math.max(...sxs) + Math.min(...sxs)) / 2;
const boxCy = (Math.max(...sys) + Math.min(...sys)) / 2;

const TOP_MARGIN = 100;
const BOTTOM_MARGIN = 40;
const SIDE_MARGIN = 40;
const LABEL_PAD = 70; // pixels reserved around the anchors for label text
const drawW = size.width - 2 * SIDE_MARGIN;
const drawH = size.height - TOP_MARGIN - BOTTOM_MARGIN;
const scale = Math.min((drawW - 2 * LABEL_PAD) / boxW, (drawH - 2 * LABEL_PAD) / boxH);
const originX = size.width / 2 - boxCx * scale;
const originY = TOP_MARGIN + drawH / 2 + boxCy * scale;

function toPixel(x, y, zData) {
  const { screenX, screenY, depth } = projectRaw(x, y, zData);
  return { px: originX + screenX * scale, py: originY - screenY * scale, depth };
}

// Wireframe mesh: one polyline per grid row and per grid column
const BRAND = t.palette[0];
const meshLines = [];
ys.forEach((y, yi) => {
  const pts = xs.map((x, xi) => toPixel(x, y, zAt[xi][yi]));
  meshLines.push({ points: pts.map((p) => [p.px, p.py]), depth: pts.reduce((s, p) => s + p.depth, 0) / pts.length });
});
xs.forEach((x, xi) => {
  const pts = ys.map((y, yi) => toPixel(x, y, zAt[xi][yi]));
  meshLines.push({ points: pts.map((p) => [p.px, p.py]), depth: pts.reduce((s, p) => s + p.depth, 0) / pts.length });
});
// Back-to-front draw order plus a depth-based opacity fade gives a gentle
// see-through, near-lines-brighter cue without any hidden-line removal.
meshLines.sort((a, b) => a.depth - b.depth);
const dMin = Math.min(...meshLines.map((l) => l.depth));
const dMax = Math.max(...meshLines.map((l) => l.depth));
const meshElements = meshLines.map((l) => {
  const tDepth = dMax > dMin ? (l.depth - dMin) / (dMax - dMin) : 1;
  return {
    type: "polyline",
    shape: { points: l.points },
    style: { stroke: BRAND, lineWidth: 1.6, fill: "none", opacity: 0.4 + 0.5 * tDepth },
    silent: true,
  };
});

// Axis frame: three edges of the bounding box, ticks + labels
const axisElements = [];

function line3d(p1, p2) {
  const a = toPixel(...p1);
  const b = toPixel(...p2);
  axisElements.push({
    type: "polyline",
    shape: { points: [[a.px, a.py], [b.px, b.py]] },
    style: { stroke: t.inkSoft, lineWidth: 2, fill: "none" },
    silent: true,
  });
}

function label3d(pos, text, opts) {
  const p = toPixel(...pos);
  const [dx, dy] = opts.offset || [0, 0];
  axisElements.push({
    type: "text",
    style: {
      text,
      x: p.px + dx,
      y: p.py + dy,
      fill: opts.fill,
      fontSize: opts.fontSize,
      fontWeight: opts.fontWeight || "normal",
      align: "center",
      verticalAlign: "middle",
    },
    silent: true,
  });
}

const tickLabel = { fill: t.inkSoft, fontSize: 15 };
const titleLabel = { fill: t.ink, fontSize: 20, fontWeight: "bold" };

// X axis (varies x, fixed y = CORNER) — ticks extend in +y
line3d([-RANGE, CORNER, zMin], [RANGE, CORNER, zMin]);
axisTicks.forEach((v) => {
  line3d([v, CORNER, zMin], [v, CORNER + TICK_LEN, zMin]);
  label3d([v, CORNER + TICK_LEN * 2.2, zMin], String(v), tickLabel);
});
label3d([0, CORNER + TICK_LEN * 2.2, zMin], X, { ...titleLabel, offset: [0, 36] });

// Y axis (varies y, fixed x = CORNER) — ticks extend in +x
line3d([CORNER, -RANGE, zMin], [CORNER, RANGE, zMin]);
axisTicks.forEach((v) => {
  line3d([CORNER, v, zMin], [CORNER + TICK_LEN, v, zMin]);
  label3d([CORNER + TICK_LEN * 2.2, v, zMin], String(v), tickLabel);
});
// Anchored midway between two ticks, so the title clears every tick label.
label3d([CORNER + TICK_LEN * 2.2, niceStep / 2, zMin], Y, { ...titleLabel, offset: [48, 0] });

// Z axis — ticks extend in -y
line3d([Z_CORNER_X, Z_CORNER_Y, zMin], [Z_CORNER_X, Z_CORNER_Y, zMax]);
zTicks.forEach((v) => {
  line3d([Z_CORNER_X, Z_CORNER_Y, v], [Z_CORNER_X, Z_CORNER_Y - TICK_LEN, v]);
  // Guard the near-zero midpoint: rounding can leave a tiny negative value
  // that .toFixed(1) would print as "-0.0".
  label3d([Z_CORNER_X, Z_CORNER_Y - TICK_LEN * 2.2, v], (Math.abs(v) < 1e-9 ? 0 : v).toFixed(1), tickLabel);
});
label3d([Z_CORNER_X, Z_CORNER_Y, zMax], Z, { ...titleLabel, offset: [0, -36] });

const chart = echarts.init(document.getElementById("container"));
chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: "wireframe-3d-basic · javascript · echarts · anyplot.ai",
    left: "center",
    top: 24,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: 500 },
  },
  graphic: { elements: [...meshElements, ...axisElements] },
});
chart.on("finished", () => {
  window.__anyplotReady = true;
});
