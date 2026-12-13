// anyplot.ai
// contour-3d: 3D Contour Plot
// Library: echarts 6.1.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-10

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
const LABEL_FRAC = 0.48;
const TOP_MARGIN = 65;
const BOTTOM_MARGIN = 35;
const LEFT_MARGIN = 90;
const RIGHT_MARGIN = 220; // room for the piecewise elevation legend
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

// --- Marching squares: extract isolines at a given elevation level ---------
// Operates entirely in data space (x, y, z) — independent of the camera, so
// it only needs to run once regardless of how the scene is later rotated.
function marchingSquares(level) {
  const segments = [];
  for (let i = 0; i < GRID_X - 1; i += 1) {
    for (let j = 0; j < GRID_Y - 1; j += 1) {
      const x0 = xs[i];
      const x1 = xs[i + 1];
      const y0 = ys[j];
      const y1 = ys[j + 1];
      const zBL = zGrid[i][j];
      const zBR = zGrid[i + 1][j];
      const zTR = zGrid[i + 1][j + 1];
      const zTL = zGrid[i][j + 1];
      if (![zBL, zBR, zTR, zTL].every(Number.isFinite)) continue;
      let caseIndex = 0;
      if (zBL > level) caseIndex |= 1;
      if (zBR > level) caseIndex |= 2;
      if (zTR > level) caseIndex |= 4;
      if (zTL > level) caseIndex |= 8;
      if (caseIndex === 0 || caseIndex === 15) continue;

      const lerp = (xa, ya, za, xb, yb, zb) => {
        const frac = (level - za) / (zb - za);
        return [xa + frac * (xb - xa), ya + frac * (yb - ya)];
      };
      const bottom = () => lerp(x0, y0, zBL, x1, y0, zBR);
      const right = () => lerp(x1, y0, zBR, x1, y1, zTR);
      const top = () => lerp(x1, y1, zTR, x0, y1, zTL);
      const left = () => lerp(x0, y1, zTL, x0, y0, zBL);

      // Standard marching-squares edge table; cases 5 and 10 are the
      // ambiguous saddle configurations, resolved with a fixed pairing.
      const edgeTable = {
        1: [[left, bottom]],
        2: [[bottom, right]],
        3: [[left, right]],
        4: [[right, top]],
        5: [
          [left, bottom],
          [right, top],
        ],
        6: [[bottom, top]],
        7: [[left, top]],
        8: [[top, left]],
        9: [[top, bottom]],
        10: [
          [bottom, left],
          [top, right],
        ],
        11: [[top, right]],
        12: [[right, left]],
        13: [[right, bottom]],
        14: [[bottom, left]],
      };
      edgeTable[caseIndex].forEach(([edgeA, edgeB]) => {
        const [px1, py1] = edgeA();
        const [px2, py2] = edgeB();
        segments.push({ i, j, x1: px1, y1: py1, x2: px2, y2: py2 });
      });
    }
  }
  return segments;
}
const contoursByLevel = levels.map((level) => ({
  level,
  segments: marchingSquares(level),
}));

// --- Draw items: terrain quads (visualMap-colored) + surface contour lines -
// Each grid cell is split into SUB x SUB sub-quads on its bilinear surface,
// each colored by its own mean height. The band edges then follow the
// isolines closely instead of stepping a whole cell at a time. Both kinds
// share one z2 stacking order (back to front along i + j); each isoline
// segment is keyed to the sub-quad it crosses and drawn just above it.
const SUB = 3;
const drawItems = [];
for (let i = 0; i < GRID_X - 1; i += 1) {
  for (let j = 0; j < GRID_Y - 1; j += 1) {
    const zBL = zGrid[i][j];
    const zBR = zGrid[i + 1][j];
    const zTR = zGrid[i + 1][j + 1];
    const zTL = zGrid[i][j + 1];
    if (![zBL, zBR, zTR, zTL].every(Number.isFinite)) continue;
    const corner = (u, v) => [
      xs[i] + u * (xs[i + 1] - xs[i]),
      ys[j] + v * (ys[j + 1] - ys[j]),
      (1 - u) * (1 - v) * zBL + u * (1 - v) * zBR + u * v * zTR + (1 - u) * v * zTL,
    ];
    for (let si = 0; si < SUB; si += 1) {
      for (let sj = 0; sj < SUB; sj += 1) {
        const pts = [
          corner(si / SUB, sj / SUB),
          corner((si + 1) / SUB, sj / SUB),
          corner((si + 1) / SUB, (sj + 1) / SUB),
          corner(si / SUB, (sj + 1) / SUB),
        ];
        drawItems.push({
          kind: "quad",
          pts,
          order: (i + j) * SUB + si + sj,
          value: pts.reduce((sum, p) => sum + p[2], 0) / 4,
        });
      }
    }
  }
}
contoursByLevel.forEach(({ level, segments }) => {
  segments.forEach((seg) => {
    const u = ((seg.x1 + seg.x2) / 2 - xs[seg.i]) / (xs[seg.i + 1] - xs[seg.i]);
    const v = ((seg.y1 + seg.y2) / 2 - ys[seg.j]) / (ys[seg.j + 1] - ys[seg.j]);
    const si = Math.min(SUB - 1, Math.floor(u * SUB));
    const sj = Math.min(SUB - 1, Math.floor(v * SUB));
    drawItems.push({
      kind: "line",
      level,
      value: level,
      order: (seg.i + seg.j) * SUB + si + sj + 0.5,
      ...seg,
    });
  });
});

function renderItem(params, api) {
  const item = drawItems[params.dataIndex];
  if (item.kind === "quad") {
    const color = api.visual("color");
    return {
      type: "polygon",
      z2: 1000 + item.order,
      shape: { points: item.pts.map(([x, y, z]) => toPixel(x, y, z)) },
      // Stroking each quad with its own fill color blends the antialiasing
      // seam between adjacent same-color quads into a smooth surface.
      style: { fill: color, stroke: color, lineWidth: 1 },
    };
  }
  const p1 = toPixel(item.x1, item.y1, item.level);
  const p2 = toPixel(item.x2, item.y2, item.level);
  return {
    type: "line",
    z2: 1000 + item.order,
    shape: { x1: p1[0], y1: p1[1], x2: p2[0], y2: p2[1] },
    style: { stroke: t.ink, lineWidth: 1.6, opacity: 0.55 },
    silent: true,
  };
}

// --- Floor plane: the same isolines projected down, for orientation -------
function buildFloorElements() {
  const floorElements = [
    {
      type: "polygon",
      shape: {
        points: [
          toPixel(xMin, yMin, FLOOR_Z),
          toPixel(xMax, yMin, FLOOR_Z),
          toPixel(xMax, yMax, FLOOR_Z),
          toPixel(xMin, yMax, FLOOR_Z),
        ],
      },
      style: { fill: t.elevatedBg, stroke: t.grid, lineWidth: 1.5 },
      silent: true,
    },
  ];
  contoursByLevel.forEach(({ segments }) => {
    segments.forEach((seg) => {
      const p1 = toPixel(seg.x1, seg.y1, FLOOR_Z);
      const p2 = toPixel(seg.x2, seg.y2, FLOOR_Z);
      floorElements.push({
        type: "line",
        shape: { x1: p1[0], y1: p1[1], x2: p2[0], y2: p2[1] },
        style: {
          stroke: t.inkSoft,
          lineWidth: 1.2,
          opacity: 0.55,
          lineDash: [4, 4],
        },
        silent: true,
      });
    });
  });
  return floorElements;
}

// --- Axis frame: ground (X, Y) + elevation (Z) edges, ticks + labels -------
// X/Y ticks sit on the far-bottom corner (xMax, yMax) so they trail behind the
// terrain instead of crossing it; Z sits on (xMax, yMin), which the azimuth
// collapses to a single vertical screen line clear of the hills. Four drawing
// primitives (line/tick/label/title) feed one `drawAxis` composer, so the
// three axis frames are declarative config objects.
const TICK_X = xHalf * 0.07;
const TICK_Y = yHalf * 0.07;
const tickRange = (lo, hi) =>
  Array.from({ length: 5 }, (_, k) => lo + ((hi - lo) * k) / 4);
const kmText = (v) => String(Math.round(v * 10) / 10);

function axisLine(out, p1, p2) {
  const points = [p1, p2].map(([x, y, z]) => toPixel(x, y, z));
  out.push({
    type: "polyline",
    shape: { points },
    style: { stroke: t.inkSoft, lineWidth: 2, fill: "none" },
    silent: true,
  });
}
function tickLabel(out, pos, text) {
  const [px, py] = toPixel(...pos);
  out.push({
    type: "text",
    style: {
      text,
      x: px,
      y: py,
      fill: t.inkSoft,
      fontSize: 15,
      align: "center",
      verticalAlign: "middle",
    },
    silent: true,
  });
}
function axisTitle(out, pos, text, offset) {
  const [px, py] = toPixel(...pos);
  out.push({
    type: "text",
    style: {
      text,
      x: px + offset[0],
      y: py + offset[1],
      fill: t.ink,
      fontSize: 18,
      fontWeight: "bold",
      align: "center",
      verticalAlign: "middle",
    },
    silent: true,
  });
}
function drawAxis(out, cfg) {
  axisLine(out, cfg.line[0], cfg.line[1]);
  cfg.ticks.forEach((v) => {
    const { from, to } = cfg.tickPos(v);
    axisLine(out, from, to);
    tickLabel(out, cfg.labelPos(v), cfg.tickText(v));
  });
  axisTitle(out, cfg.titlePos, cfg.title, cfg.titleOffset);
}

const zTicks = [zMin, zMid, zMax].map((v) => Math.round(v / 10) * 10);

function buildAxisElements() {
  const out = [];
  // Titles sit at the axis midpoint but farther out than the tick labels, so
  // they never collide with the middle tick label.
  drawAxis(out, {
    line: [
      [xMin, yMax, FLOOR_Z],
      [xMax, yMax, FLOOR_Z],
    ],
    ticks: tickRange(xMin, xMax),
    tickPos: (v) => ({
      from: [v, yMax, FLOOR_Z],
      to: [v, yMax + TICK_Y, FLOOR_Z],
    }),
    labelPos: (v) => [v, yMax + TICK_Y * 2.4, FLOOR_Z],
    tickText: kmText,
    title: EASTING,
    titlePos: [xMid, yMax + TICK_Y * 4.8, FLOOR_Z],
    titleOffset: [0, 0],
  });

  drawAxis(out, {
    line: [
      [xMax, yMin, FLOOR_Z],
      [xMax, yMax, FLOOR_Z],
    ],
    ticks: tickRange(yMin, yMax),
    tickPos: (v) => ({
      from: [xMax, v, FLOOR_Z],
      to: [xMax + TICK_X, v, FLOOR_Z],
    }),
    labelPos: (v) => [xMax + TICK_X * 2.4, v, FLOOR_Z],
    tickText: kmText,
    title: NORTHING,
    titlePos: [xMax + TICK_X * 4.8, yMid, FLOOR_Z],
    titleOffset: [0, 0],
  });

  drawAxis(out, {
    line: [
      [xMax, yMin, FLOOR_Z],
      [xMax, yMin, zMax],
    ],
    ticks: zTicks,
    tickPos: (v) => ({
      from: [xMax, yMin, v],
      to: [xMax, yMin - TICK_Y, v],
    }),
    labelPos: (v) => [xMax, yMin - TICK_Y * 2.4, v],
    tickText: (v) => String(Math.round(v)),
    title: ELEVATION_M,
    titlePos: [xMax, yMin, zMax],
    titleOffset: [0, -40],
  });

  return out;
}

// --- Init + option -----------------------------------------------------------
const chart = echarts.init(document.getElementById("container"));
chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: "Terrain Elevation · contour-3d · javascript · echarts · anyplot.ai",
    left: "center",
    top: 24,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: 500 },
  },
  tooltip: {
    trigger: "item",
    formatter: (params) => {
      const item = drawItems[params.dataIndex];
      return item.kind === "quad"
        ? `${ELEVATION_M}: <b>${Math.round(item.value)}</b>`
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
    top: TOP_MARGIN + 20,
    itemWidth: 26,
    itemHeight: 26,
    itemGap: 8,
    textStyle: { color: t.inkSoft, fontSize: 14 },
  },
  graphic: { elements: [...buildFloorElements(), ...buildAxisElements()] },
  series: [
    {
      type: "custom",
      coordinateSystem: null,
      progressive: 0, // chunked rendering would break the z2 painter order
      renderItem,
      data: drawItems.map((item) => ({ value: [item.value] })),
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
  chart.setOption({
    graphic: { elements: [...buildFloorElements(), ...buildAxisElements()] },
    series: [{ data: drawItems.map((item) => ({ value: [item.value] })) }],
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
