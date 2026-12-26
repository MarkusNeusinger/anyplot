// anyplot.ai
// contour-3d: 3D Contour Plot
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;
const size = window.ANYPLOT_SIZE;

// Columns: set these to your data's column names
const EASTING = "Easting (km)"; // role: x
const NORTHING = "Northing (km)"; // role: y
const ELEVATION_M = "Elevation (m)"; // role: z

// Data: replace this block with your own grid, one row per (x, y) point
// (synthetic terrain: three overlapping Gaussian hills on a 36 x 36 grid)
const data = (() => {
  const rows = [];
  const GRID_N = 36;
  const RANGE = 5; // km, both x and y span [-RANGE, RANGE]
  const hills = [
    { cx: -2.2, cy: 1.6, height: 560, spread: 2.4 },
    { cx: 2.0, cy: -1.8, height: 430, spread: 1.8 },
    { cx: -1.0, cy: -2.9, height: 300, spread: 2.2 },
  ];
  const baseElevation = 140;
  const coord = (k) => -RANGE + (k * 2 * RANGE) / (GRID_N - 1);
  for (let i = 0; i < GRID_N; i += 1) {
    for (let j = 0; j < GRID_N; j += 1) {
      const x = coord(i);
      const y = coord(j);
      const z = hills.reduce((sum, h) => {
        const d2 = (x - h.cx) ** 2 + (y - h.cy) ** 2;
        return sum + h.height * Math.exp(-d2 / (2 * h.spread * h.spread));
      }, baseElevation);
      rows.push({ [EASTING]: x, [NORTHING]: y, [ELEVATION_M]: z });
    }
  }
  return rows;
})();

// Plot: reads only data and the constants above
const uniqueSorted = (key) =>
  [...new Set(data.map((d) => d[key]))].sort((a, b) => a - b);
const xs = uniqueSorted(EASTING);
const ys = uniqueSorted(NORTHING);
const xIndex = new Map(xs.map((v, k) => [v, k]));
const yIndex = new Map(ys.map((v, k) => [v, k]));
const zGrid = xs.map(() => ys.map(() => NaN));
data.forEach((d) => {
  zGrid[xIndex.get(d[EASTING])][yIndex.get(d[NORTHING])] =
    d[ELEVATION_M] ?? NaN;
});
const GRID_X = xs.length;
const GRID_Y = ys.length;
const zFinite = zGrid.flat().filter(Number.isFinite);
const zMin = Math.min(...zFinite);
const zMax = Math.max(...zFinite);
const zSpan = zMax - zMin;
const zMid = (zMin + zMax) / 2;
const xMin = xs[0];
const xMax = xs[GRID_X - 1];
const yMin = ys[0];
const yMax = ys[GRID_Y - 1];
const xMid = (xMin + xMax) / 2;
const yMid = (yMin + yMax) / 2;
const xHalf = (xMax - xMin) / 2;
const yHalf = (yMax - yMin) / 2;

// --- Contour levels: 5 interior thresholds -> 6 filled elevation bands -----
const N_LEVELS = 5;
const N_BANDS = N_LEVELS + 1;
const levels = Array.from(
  { length: N_LEVELS },
  (_, k) => zMin + (zSpan * (k + 1)) / (N_LEVELS + 1),
);
const bandBoundaries = [zMin, ...levels, zMax];

// Imprint sequential ramp (fields stops: the colored bands fill the plot),
// sampled at each band's midpoint so the bands read as discrete steps.
const rampAt = (stops, v) => {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(
    1,
    stops.findIndex(([p]) => p >= x),
  );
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
const bandColors = Array.from({ length: N_BANDS }, (_, b) =>
  rampAt(t.seqFields, (b + 0.5) / N_BANDS),
);
const pieces = bandColors.map((color, b) => ({
  min: bandBoundaries[b],
  max: bandBoundaries[b + 1],
  color,
  label: `${Math.round(bandBoundaries[b])}–${Math.round(bandBoundaries[b + 1])} m`,
}));

// --- Camera: orthographic axonometric projection (elevation + azimuth) -----
// A flatter elevation (24 deg, vs. a more common 30) keeps the projected
// footprint closer to the mount's own 16:9 proportions. ELEVATION/AZIMUTH are
// mutable: dragging the mount re-orbits the camera, which is the spec's
// "enable rotation for interactive libraries" applied to a custom
// (non-echarts-gl) projection.
let ELEVATION = (24 * Math.PI) / 180;
let AZIMUTH = (45 * Math.PI) / 180;
let sinAz, cosAz, sinEl, cosEl;
function updateTrig() {
  sinAz = Math.sin(AZIMUTH);
  cosAz = Math.cos(AZIMUTH);
  sinEl = Math.sin(ELEVATION);
  cosEl = Math.cos(ELEVATION);
}
updateTrig();
const ZSCALE = 0.6; // compresses height relative to the x/y footprint
// The base plane sits below the lowest terrain point so its projected
// footprint never overlaps the terrain's screen area, regardless of paint
// order — a "floor" the contour lines can be projected onto for reference.
const FLOOR_Z = zMin - zSpan * 0.08;

function projectRaw(x, y, zData) {
  const xn = (x - xMid) / xHalf;
  const yn = (y - yMid) / yHalf;
  const zn = ((zData - zMid) / zSpan) * 2 * ZSCALE;
  const screenX = -xn * sinAz + yn * cosAz;
  const screenY = -xn * cosAz * sinEl - yn * sinAz * sinEl + zn * cosEl;
  return { screenX, screenY };
}

// --- Fit the projected bounding box (terrain + floor plane) into the mount -
// LABEL_FRAC extends the fitted box beyond the data cube so the axis titles
// (anchored past the last tick) still land inside the canvas. Re-run after
// every camera change since rotating shifts the projected bounding box.
const LABEL_FRAC = 0.44;
const TOP_MARGIN = 65;
const BOTTOM_MARGIN = 35;
const LEFT_MARGIN = 50;
const RIGHT_MARGIN = 230; // room for the piecewise elevation legend
const drawW = size.width - LEFT_MARGIN - RIGHT_MARGIN;
const drawH = size.height - TOP_MARGIN - BOTTOM_MARGIN;
const PAD = 1.05;

let scale, originX, originY;
function fitProjection() {
  const corners = [];
  for (const x of [xMid - xHalf * (1 + LABEL_FRAC), xMid + xHalf * (1 + LABEL_FRAC)]) {
    for (const y of [yMid - yHalf * (1 + LABEL_FRAC), yMid + yHalf * (1 + LABEL_FRAC)]) {
      for (const z of [FLOOR_Z, zMax]) corners.push(projectRaw(x, y, z));
    }
  }
  const sxs = corners.map((c) => c.screenX);
  const sys = corners.map((c) => c.screenY);
  const boxW = Math.max(...sxs) - Math.min(...sxs);
  const boxH = Math.max(...sys) - Math.min(...sys);
  const boxCx = (Math.max(...sxs) + Math.min(...sxs)) / 2;
  const boxCy = (Math.max(...sys) + Math.min(...sys)) / 2;
  scale = Math.min(drawW / (boxW * PAD), drawH / (boxH * PAD));
  originX = LEFT_MARGIN + drawW / 2 - boxCx * scale;
  originY = TOP_MARGIN + drawH / 2 + boxCy * scale;
}
fitProjection();

function toPixel(x, y, zData) {
  const { screenX, screenY } = projectRaw(x, y, zData);
  return [originX + screenX * scale, originY - screenY * scale];
}

// --- Draw items --------------------------------------------------------------
// Everything in the scene (floor, terrain bands, isolines, axes) is one list of
// 3D items drawn by renderItem, so a camera change re-projects it all at once.
// z2 gives the painter order: floor, terrain back to front along i + j, axes.
const drawItems = [];
const NO_VALUE = NaN; // items outside the piecewise visualMap get no band colour
const Z_FLOOR = 0;
const Z_TERRAIN = 1000;
const Z_AXES = 100000;

// Floor plane with the isolines projected straight down onto it.
drawItems.push({
  kind: "poly",
  z2: Z_FLOOR,
  pts: [
    [xMin, yMin, FLOOR_Z],
    [xMax, yMin, FLOOR_Z],
    [xMax, yMax, FLOOR_Z],
    [xMin, yMax, FLOOR_Z],
  ],
  style: { fill: t.elevatedBg, stroke: t.grid, lineWidth: 1.5 },
});

// Terrain: each grid cell is two triangles. Each triangle is clipped exactly
// at the contour levels, so a band fills only its own part of the triangle and
// the isoline is the shared edge between two bands.
const clipHalf = (poly, bound, sign) => {
  // keeps the part of the polygon where sign * (z - bound) >= 0
  const out = [];
  poly.forEach((a, k) => {
    const b = poly[(k + 1) % poly.length];
    const da = sign * (a[2] - bound);
    const db = sign * (b[2] - bound);
    if (da >= 0) out.push(a);
    if (da >= 0 !== db >= 0) {
      const f = da / (da - db);
      out.push(a.map((v, m) => v + f * (b[m] - v)));
    }
  });
  return out;
};
for (let i = 0; i < GRID_X - 1; i += 1) {
  for (let j = 0; j < GRID_Y - 1; j += 1) {
    const c00 = [xs[i], ys[j], zGrid[i][j]];
    const c10 = [xs[i + 1], ys[j], zGrid[i + 1][j]];
    const c11 = [xs[i + 1], ys[j + 1], zGrid[i + 1][j + 1]];
    const c01 = [xs[i], ys[j + 1], zGrid[i][j + 1]];
    if (![c00, c10, c11, c01].every((c) => Number.isFinite(c[2]))) continue;
    const z2 = Z_TERRAIN + (i + j) * 2;
    [
      [c00, c10, c11],
      [c00, c11, c01],
    ].forEach((tri) => {
      bandBoundaries.slice(0, N_BANDS).forEach((lo, b) => {
        const hi = bandBoundaries[b + 1];
        const pts = clipHalf(clipHalf(tri, lo, 1), hi, -1);
        if (pts.length < 3) return;
        drawItems.push({
          kind: "quad",
          pts,
          z2,
          cell: [i, j],
          lift: 0,
          value: (lo + hi) / 2,
          elevation: pts.reduce((sum, p) => sum + p[2], 0) / pts.length,
        });
      });
      levels.forEach((level) => {
        const crossings = [];
        tri.forEach((a, k) => {
          const b = tri[(k + 1) % 3];
          if ((a[2] - level) * (b[2] - level) < 0) {
            const f = (level - a[2]) / (b[2] - a[2]);
            crossings.push([a[0] + f * (b[0] - a[0]), a[1] + f * (b[1] - a[1])]);
          }
        });
        if (crossings.length !== 2) return;
        const [[x1, y1], [x2, y2]] = crossings;
        drawItems.push({
          kind: "seg",
          z2: z2 + 1,
          cell: [i, j],
          lift: 1,
          p1: [x1, y1, level],
          p2: [x2, y2, level],
          style: { stroke: t.ink, lineWidth: 1.6, opacity: 0.55 },
        });
        drawItems.push({
          kind: "seg",
          z2: Z_FLOOR + 1,
          p1: [x1, y1, FLOOR_Z],
          p2: [x2, y2, FLOOR_Z],
          style: { stroke: t.inkSoft, lineWidth: 1.2, opacity: 0.55, lineDash: [4, 4] },
        });
      });
    });
  }
}

// Axis frames, rebuilt after every camera change: the Easting and Northing
// axes run along the two base edges nearest the viewer, the Elevation axis
// stands on the leftmost base corner, and ticks, numerals and names sit
// outside the base so none of them lies on the terrain. Titles sit farther out
// than the tick labels.
const TICK_X = xHalf * 0.07;
const TICK_Y = yHalf * 0.07;
const tickRange = (lo, hi) =>
  Array.from({ length: 5 }, (_, k) => lo + ((hi - lo) * k) / 4);
const kmText = (v) => String(Math.round(v * 10) / 10);
const zTicks = [zMin, zMid, zMax].map((v) => Math.round(v / 10) * 10);
const axisStyle = { stroke: t.inkSoft, lineWidth: 2 };
function buildAxes() {
  // Nearest base corner: the side of each axis that faces the viewer.
  const sx = cosAz >= 0 ? 1 : -1;
  const sy = sinAz >= 0 ? 1 : -1;
  const xEdge = sx > 0 ? xMax : xMin;
  const yEdge = sy > 0 ? yMax : yMin;
  // Leftmost base corner on screen, and the outward direction (along x or y)
  // that leads farthest to the left of the picture.
  let left = null;
  for (const cx of [-1, 1]) {
    for (const cy of [-1, 1]) {
      const v = -cx * sinAz + cy * cosAz;
      if (!left || v < left.v - 1e-9) left = { cx, cy, v };
    }
  }
  const outY = left.cy * cosAz <= -left.cx * sinAz + 1e-9;
  const leftward = -Math.min(left.cy * cosAz, -left.cx * sinAz);
  const zShift = -Math.max(0, 0.7 - leftward) * 80; // px, keeps labels off the axis when it turns edge-on
  const zx = left.cx > 0 ? xMax : xMin;
  const zy = left.cy > 0 ? yMax : yMin;
  const zOut = (k) =>
    outY ? [zx, zy + left.cy * TICK_Y * k] : [zx + left.cx * TICK_X * k, zy];
  const axes = [
    {
      line: [[xMin, yEdge, FLOOR_Z], [xMax, yEdge, FLOOR_Z]],
      ticks: tickRange(xMin, xMax).map((v) => ({
        from: [v, yEdge, FLOOR_Z],
        to: [v, yEdge + sy * TICK_Y, FLOOR_Z],
        at: [v, yEdge + sy * TICK_Y * 2.4, FLOOR_Z],
        text: kmText(v),
        offset: [0, 0],
      })),
      title: EASTING,
      titleAt: [xMid, yEdge + sy * TICK_Y * 6.2, FLOOR_Z],
      titleOffset: [0, 0],
    },
    {
      line: [[xEdge, yMin, FLOOR_Z], [xEdge, yMax, FLOOR_Z]],
      ticks: tickRange(yMin, yMax).map((v) => ({
        from: [xEdge, v, FLOOR_Z],
        to: [xEdge + sx * TICK_X, v, FLOOR_Z],
        at: [xEdge + sx * TICK_X * 2.4, v, FLOOR_Z],
        text: kmText(v),
        offset: [0, 0],
      })),
      title: NORTHING,
      titleAt: [xEdge + sx * TICK_X * 6.2, yMid, FLOOR_Z],
      titleOffset: [0, 0],
    },
    {
      line: [[zx, zy, FLOOR_Z], [zx, zy, zMax]],
      ticks: zTicks.map((v) => ({
        from: [zx, zy, v],
        to: [...zOut(1), v],
        at: [...zOut(2.4), v],
        text: String(v),
        offset: [zShift, 0],
      })),
      title: ELEVATION_M,
      titleAt: [zx, zy, zMax],
      titleOffset: [zShift * 1.8 - Math.max(0, leftward - 0.72) * 220, -40],
    },
  ];
  const items = [];
  axes.forEach((axis) => {
    items.push({ kind: "seg", z2: Z_AXES, p1: axis.line[0], p2: axis.line[1], style: axisStyle });
    axis.ticks.forEach((tick) => {
      items.push({ kind: "seg", z2: Z_AXES, p1: tick.from, p2: tick.to, style: axisStyle });
      items.push({
        kind: "text",
        z2: Z_AXES,
        at: tick.at,
        offset: tick.offset,
        style: { text: tick.text, fill: t.inkSoft, fontSize: 16 },
      });
    });
    items.push({
      kind: "text",
      z2: Z_AXES,
      at: axis.titleAt,
      offset: axis.titleOffset,
      style: { text: axis.title, fill: t.ink, fontSize: 20, fontWeight: "bold" },
    });
  });
  return items;
}
const axesStart = drawItems.length;
drawItems.push(...buildAxes());

// Painter order of the terrain follows the camera: cells nearer the viewer are
// drawn later, so a near slope always covers the far slopes and their contour
// lines. The key is the cell's distance along the viewing direction.
function applyDepthOrder() {
  drawItems.forEach((item) => {
    if (!item.cell) return;
    const key = (item.cell[0] * cosAz + item.cell[1] * sinAz) * Math.SQRT2;
    item.z2 = Z_TERRAIN + Math.round(key * 1e6) / 1e6 * 2 + item.lift;
  });
}
applyDepthOrder();

function renderItem(params, api) {
  const item = drawItems[params.dataIndex];
  if (item.kind === "quad") {
    const color = api.visual("color");
    return {
      type: "polygon",
      z2: item.z2,
      shape: { points: item.pts.map(([x, y, z]) => toPixel(x, y, z)) },
      // Stroking each piece with its own fill color blends the antialiasing
      // seam between adjacent same-color pieces into a smooth surface.
      style: { fill: color, stroke: color, lineWidth: 1 },
    };
  }
  if (item.kind === "poly") {
    return {
      type: "polygon",
      z2: item.z2,
      shape: { points: item.pts.map(([x, y, z]) => toPixel(x, y, z)) },
      style: item.style,
      silent: true,
    };
  }
  if (item.kind === "seg") {
    const p1 = toPixel(...item.p1);
    const p2 = toPixel(...item.p2);
    return {
      type: "line",
      z2: item.z2,
      shape: { x1: p1[0], y1: p1[1], x2: p2[0], y2: p2[1] },
      style: item.style,
      silent: true,
    };
  }
  const [px, py] = toPixel(...item.at);
  return {
    type: "text",
    z2: item.z2,
    style: {
      ...item.style,
      x: px + item.offset[0],
      y: py + item.offset[1],
      align: "center",
      verticalAlign: "middle",
    },
    silent: true,
  };
}
const seriesData = () =>
  drawItems.map((item) => ({ value: [item.kind === "quad" ? item.value : NO_VALUE] }));

// --- Init + option -----------------------------------------------------------
const chart = echarts.init(document.getElementById("container"));
chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: [
    {
      text: "Terrain Elevation · contour-3d · javascript · echarts · anyplot.ai",
      left: "center",
      top: 24,
      textStyle: { color: t.ink, fontSize: 22, fontWeight: 500 },
    },
    {
      text: ELEVATION_M,
      right: 60,
      top: TOP_MARGIN + 15,
      textStyle: { color: t.ink, fontSize: 18, fontWeight: "bold" },
    },
  ],
  tooltip: {
    trigger: "item",
    formatter: (params) => {
      const item = drawItems[params.dataIndex];
      return item.kind === "quad"
        ? `${ELEVATION_M}: <b>${Math.round(item.elevation)}</b>`
        : null;
    },
  },
  visualMap: {
    type: "piecewise",
    dimension: 0,
    seriesIndex: 0,
    pieces,
    orient: "vertical",
    right: 60,
    top: TOP_MARGIN + 55,
    itemWidth: 26,
    itemHeight: 26,
    itemGap: 8,
    textStyle: { color: t.inkSoft, fontSize: 16 },
  },
  series: [
    {
      type: "custom",
      coordinateSystem: null,
      progressive: 0, // chunked rendering would break the z2 painter order
      renderItem,
      data: seriesData(),
    },
  ],
});

// --- Drag-to-rotate: the spec asks interactive libraries to enable rotation
// of the 3D structure. echarts-gl (true grid3D) isn't installed, so this
// custom-canvas projection re-orbits the camera by hand: a drag updates
// AZIMUTH/ELEVATION, re-fits the projection, and re-projects every element.
// Inert for the static PNG capture, live in the shipped interactive HTML page.
const zr = chart.getZr();
zr.setCursorStyle("grab");
let dragging = false;
let lastX = 0;
let lastY = 0;
const MIN_ELEVATION = (4 * Math.PI) / 180;
const MAX_ELEVATION = (80 * Math.PI) / 180;

function rerender() {
  updateTrig();
  fitProjection();
  drawItems.splice(axesStart, drawItems.length - axesStart, ...buildAxes());
  applyDepthOrder();
  chart.setOption({
    series: [{ data: seriesData() }],
  });
}

zr.on("mousedown", (e) => {
  dragging = true;
  lastX = e.offsetX;
  lastY = e.offsetY;
  zr.setCursorStyle("grabbing");
});
zr.on("mousemove", (e) => {
  if (!dragging) return;
  AZIMUTH += (e.offsetX - lastX) * 0.006;
  ELEVATION = Math.min(
    MAX_ELEVATION,
    Math.max(MIN_ELEVATION, ELEVATION - (e.offsetY - lastY) * 0.006),
  );
  lastX = e.offsetX;
  lastY = e.offsetY;
  rerender();
});
zr.on("mouseup", () => {
  dragging = false;
  zr.setCursorStyle("grab");
});
zr.on("globalout", () => {
  dragging = false;
  zr.setCursorStyle("grab");
});
