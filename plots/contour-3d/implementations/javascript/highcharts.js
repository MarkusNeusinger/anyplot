// anyplot.ai
// contour-3d: 3D Contour Plot
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-09-10

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const X = "X"; // role: x
const Y = "Y"; // role: y
const Z = "Elevation (m)"; // role: z

// Data: replace this block with your own records, one object per grid point
// "peaks" response surface z = f(x, y) on a 33x33 grid, read as terrain
// elevation relative to sea level (z = 0)
const GRID_N = 33;
const RANGE = 3;
const peaks = (x, y) =>
  3 * (1 - x) ** 2 * Math.exp(-(x ** 2) - (y + 1) ** 2) -
  10 * (x / 5 - x ** 3 - y ** 5) * Math.exp(-(x ** 2) - y ** 2) -
  (1 / 3) * Math.exp(-((x + 1) ** 2) - y ** 2);
const gridAt = (k) => -RANGE + (2 * RANGE * k) / (GRID_N - 1);
const data = Array.from({ length: GRID_N * GRID_N }, (_, n) => {
  const x = gridAt(n % GRID_N);
  const y = gridAt(Math.floor(n / GRID_N));
  return { [X]: x, [Y]: y, [Z]: peaks(x, y) };
});

// Plot: reads only data and the constants above
// --- Grid reshaped from the long table: sorted axis values + z lookup ------
const sortedUnique = (key) => [...new Set(data.map((d) => d[key]))].sort((a, b) => a - b);
const xs = sortedUnique(X);
const ys = sortedUnique(Y);
const zByKey = new Map(data.map((d) => [`${d[X]}|${d[Y]}`, d[Z]]));
const zGrid = ys.map((y) => xs.map((x) => zByKey.get(`${x}|${y}`) ?? null));
const finiteZ = data.map((d) => d[Z]).filter(Number.isFinite);
const zMin = Math.min(...finiteZ);
const zMax = Math.max(...finiteZ);
const xLo = xs[0];
const xHi = xs[xs.length - 1];
const yLo = ys[0];
const yHi = ys[ys.length - 1];
const xMid = (xLo + xHi) / 2;
const yMid = (yLo + yHi) / 2;
const M = Math.max(Math.abs(zMin), Math.abs(zMax));
const floorZ = zMin - (zMax - zMin) * 0.3;
const topZ = zMax + (zMax - zMin) * 0.15;
const fmt = (v) => {
  const s = v.toFixed(1);
  return s === "-0.0" ? "0.0" : s;
};
const fmtTick = (v) => String(+v.toFixed(1) || 0);

// --- 3D -> 2D orthographic projection, parameterized so the whole scene can
// be reprojected live on pointer-drag (see "Rotation" near the bottom).
// Highcharts core has no chart3d/highcharts-3d module (and no polygon/
// colorAxis — those live in highcharts-more, also unloaded), so the surface,
// its isolines, and the legend are all projected/drawn by hand as ordinary
// `line`/`scatter` series — the same math a native 3D engine applies before
// rasterizing, just computed here instead of in an unavailable add-on.
const makeProjector = (azimDeg, elevDeg) => {
  const azim = (azimDeg * Math.PI) / 180;
  const elev = (elevDeg * Math.PI) / 180;
  const cosAz = Math.cos(azim);
  const sinAz = Math.sin(azim);
  const cosEl = Math.cos(elev);
  const sinEl = Math.sin(elev);
  return (x, y, z) => {
    const xr = x * cosAz + y * sinAz;
    const yr = -x * sinAz + y * cosAz;
    const zScreen = yr * sinEl + z * cosEl;
    return [xr, zScreen];
  };
};
const AZIM0 = -50;
const ELEV0 = 30;

// --- Color: Imprint diverging marks ramp (t.divMarks), centered on sea level
// The ends and the midpoint are the Imprint diverging marks stops; the
// midpoint differs by a few RGB steps between themes, which is invisible.
const hexToRgb = (hex) => {
  const n = parseInt(hex.slice(1), 16);
  return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
};
const divLo = hexToRgb(t.divMarks[0][1]);
const divMid = hexToRgb(t.divMarks[1][1]);
const divHi = hexToRgb(t.divMarks[2][1]);
const lerpRgb = (a, b, f) => [0, 1, 2].map((i) => Math.round(a[i] + (b[i] - a[i]) * f));
const rgbaStr = ([r, g, b], a) => `rgba(${r}, ${g}, ${b}, ${a})`;
const colorAt = (z, alpha = 1) => {
  const raw = Math.min(1, Math.max(-1, z / M)); // -1..1 around sea level
  const f = Math.sign(raw) * Math.sqrt(Math.abs(raw)); // sqrt eases weak levels toward a legible tint
  return f < 0 ? rgbaStr(lerpRgb(divMid, divLo, -f), alpha) : rgbaStr(lerpRgb(divMid, divHi, f), alpha);
};

// --- Contour levels: 6 isolines spanning the elevation range, centered on 0
const N_LEVELS = 6;
const levels = Array.from({ length: N_LEVELS }, (_, i) => -M + ((i + 1) * (2 * M)) / (N_LEVELS + 1));

// --- Isolines via marching-triangles: split each grid cell into 2 -----------
// triangles, then for every triangle + level, linearly interpolate along the
// crossing edges to get a 2-point segment lying exactly on that contour.
// Segments stay in 3D space (a trailing `null` marks a break between
// segments) so they can be reprojected on every rotation frame.
const lerpPt = (a, b, level) => {
  const f = (level - a[2]) / (b[2] - a[2]);
  return [a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f, level];
};
const triangleSegment = (v0, v1, v2, level) => {
  if (![v0, v1, v2].every((v) => Number.isFinite(v[2]))) return null;
  const pts = [];
  [
    [v0, v1],
    [v1, v2],
    [v2, v0],
  ].forEach(([a, b]) => {
    if ((a[2] - level) * (b[2] - level) < 0) pts.push(lerpPt(a, b, level));
  });
  return pts.length === 2 ? pts : null;
};

const surfaceSegments3D = levels.map(() => []);
const baseSegments3D = levels.map(() => []);
for (let j = 0; j < ys.length - 1; j++) {
  for (let i = 0; i < xs.length - 1; i++) {
    const c00 = [xs[i], ys[j], zGrid[j][i]];
    const c10 = [xs[i + 1], ys[j], zGrid[j][i + 1]];
    const c01 = [xs[i], ys[j + 1], zGrid[j + 1][i]];
    const c11 = [xs[i + 1], ys[j + 1], zGrid[j + 1][i + 1]];
    [
      [c00, c10, c01],
      [c10, c11, c01],
    ].forEach((tri) => {
      levels.forEach((level, li) => {
        const seg = triangleSegment(tri[0], tri[1], tri[2], level);
        if (!seg) return;
        const [p1, p2] = seg;
        surfaceSegments3D[li].push(p1, p2, null);
        baseSegments3D[li].push([p1[0], p1[1], floorZ], [p2[0], p2[1], floorZ], null);
      });
    });
  }
}

// --- Sparse wireframe mesh: carries the surface geometry between isolines --
// Drawn in a fixed neutral (not value-coded) so it reads as structure — the
// diverging colormap is reserved for the isolines, the actual data encoding.
const MESH_STRIDE = 3;
const meshColor = rgbaStr(hexToRgb(t.inkSoft), 0.35);
const meshPoint = (i, j) => (Number.isFinite(zGrid[j][i]) ? [xs[i], ys[j], zGrid[j][i]] : null);
const meshRows3D = [];
for (let j = 0; j < ys.length; j += MESH_STRIDE) {
  meshRows3D.push(xs.map((_, i) => meshPoint(i, j)));
}
const meshCols3D = [];
for (let i = 0; i < xs.length; i += MESH_STRIDE) {
  meshCols3D.push(ys.map((_, j) => meshPoint(i, j)));
}

// --- Axis ticks + titles as labeled points (core dataLabels, no modules) ---
// Kept as 3D coordinate + label definitions so they rotate along with the
// frame; the per-point pixel offsets are tuned for the initial pose and stay
// a good-enough approximation while dragging.
const tickPointsDef = [];
[xLo, xMid, xHi].forEach((v) => {
  const cornerBoost = v === xLo ? 16 : 0;
  tickPointsDef.push({ p: [v, yLo, floorZ], name: fmtTick(v), dataLabels: { x: 0, y: 18 + cornerBoost } });
});
[yLo, yMid, yHi].forEach((v) => {
  const cornerBoost = v === yLo ? 16 : 0;
  tickPointsDef.push({ p: [xLo, v, floorZ], name: fmtTick(v), dataLabels: { x: -22 - cornerBoost, y: 0 } });
});
[zMin, 0, zMax].forEach((v) => {
  tickPointsDef.push({ p: [xLo, yLo, v], name: fmt(v), dataLabels: { x: -26, y: 0 } });
});

const titlePointsDef = [
  { p: [xLo + (xHi - xLo) * 1.1, yLo, floorZ], name: X },
  { p: [xLo, yLo + (yHi - yLo) * 1.1, floorZ], name: Y },
  { p: [xLo, yLo, topZ * 1.12], name: Z },
];

// --- Frame builder: reprojects every series + refits the axes/legend for a --
// given (azimuth, elevation) pair. Called once for the initial static pose
// and again on every pointer-drag frame (see "Rotation" below).
const buildFrame = (azimDeg, elevDeg) => {
  const proj = makeProjector(azimDeg, elevDeg);
  const reproj = (pts3D) => pts3D.map((p) => (p === null ? [null, null] : proj(...p)));

  const meshRowsData = meshRows3D.map(reproj);
  const meshColsData = meshCols3D.map(reproj);
  const isolineSurfaceData = surfaceSegments3D.map(reproj);
  const isolineBaseData = baseSegments3D.map(reproj);

  const corner = proj(xLo, yLo, floorZ);
  const xEnd = proj(xHi, yLo, floorZ);
  const yEnd = proj(xLo, yHi, floorZ);
  const zEnd = proj(xLo, yLo, topZ);
  const axisFrameData = [
    [corner, xEnd],
    [corner, yEnd],
    [corner, zEnd],
  ];

  const tickData = tickPointsDef.map(({ p, name, dataLabels }) => {
    const [sx, sy] = proj(...p);
    return { x: sx, y: sy, name, dataLabels };
  });
  const titleData = titlePointsDef.map(({ p, name }) => {
    const [sx, sy] = proj(...p);
    return { x: sx, y: sy, name };
  });

  // --- Preliminary bounds (everything except the manual colorbar legend) ---
  const prelimPts = [];
  meshRowsData.forEach((s) => s.forEach((p) => p[1] !== null && prelimPts.push(p)));
  meshColsData.forEach((s) => s.forEach((p) => p[1] !== null && prelimPts.push(p)));
  isolineSurfaceData.forEach((s) => s.forEach((p) => p[1] !== null && prelimPts.push(p)));
  [corner, xEnd, yEnd, zEnd].forEach((p) => prelimPts.push(p));
  [...tickData, ...titleData].forEach((p) => prelimPts.push([p.x, p.y]));
  const prelimX = prelimPts.map((p) => p[0]);
  const prelimY = prelimPts.map((p) => p[1]);
  const pMinX = Math.min(...prelimX);
  const pMaxX = Math.max(...prelimX);
  const pMinY = Math.min(...prelimY);
  const pMaxY = Math.max(...prelimY);

  // --- Manual colorbar: one swatch + value label per isoline level ---------
  // Highcharts core has no ColorAxis (map/heatmap-only), so the level legend
  // is built from ordinary labeled scatter points — the same technique used
  // for the axis ticks above.
  const legendX = pMaxX + (pMaxX - pMinX) * 0.12;
  const legendTop = pMaxY - (pMaxY - pMinY) * 0.08;
  const legendStep = (pMaxY - pMinY) * 0.12;
  const swatchLevels = [...levels].sort((a, b) => b - a);
  const legendSwatchData = swatchLevels.map((level, k) => ({
    x: legendX,
    y: legendTop - (k + 1) * legendStep,
    name: fmt(level),
    color: colorAt(level),
  }));
  const legendHeaderData = [{ x: legendX, y: legendTop, name: "Elevation levels" }];

  // --- Final bounds: everything, with extra right-side room for the legend -
  const allX = [...prelimX, ...legendSwatchData.map((p) => p.x + (pMaxX - pMinX) * 0.12)];
  const allY = [...prelimY, legendTop + legendStep, ...legendSwatchData.map((p) => p.y)];
  const padX = (Math.max(...allX) - Math.min(...allX)) * 0.06;
  const padY = (Math.max(...allY) - Math.min(...allY)) * 0.08;

  return {
    meshRowsData,
    meshColsData,
    isolineSurfaceData,
    isolineBaseData,
    axisFrameData,
    tickData,
    titleData,
    legendSwatchData,
    legendHeaderData,
    xMin: Math.min(...allX) - padX,
    xMax: Math.max(...allX) + padX,
    yMin: Math.min(...allY) - padY,
    yMax: Math.max(...allY) + padY,
  };
};

const frame0 = buildFrame(AZIM0, ELEV0);

// Paths are null-separated and unsorted in x, so cropping must stay off.
const lineSeries = (data, color, lineWidth, extra = {}) => ({
  type: "line",
  data,
  color,
  lineWidth,
  cropThreshold: Infinity,
  marker: { enabled: false },
  enableMouseTracking: false,
  showInLegend: false,
  ...extra,
});
const meshRowSeries = frame0.meshRowsData.map((d) => lineSeries(d, meshColor, 1));
const meshColSeries = frame0.meshColsData.map((d) => lineSeries(d, meshColor, 1));
const isolineBaseSeries = levels.map((level, li) =>
  lineSeries(frame0.isolineBaseData[li], colorAt(level, 0.55), 1.4, { dashStyle: "ShortDot" })
);
const isolineSurfaceSeries = levels.map((level, li) => lineSeries(frame0.isolineSurfaceData[li], colorAt(level), 3.2));
const axisFrameSeries = frame0.axisFrameData.map((d) => lineSeries(d, t.inkSoft, 2));
const tickSeries = {
  type: "scatter",
  data: frame0.tickData,
  marker: { enabled: false },
  enableMouseTracking: false,
  showInLegend: false,
  dataLabels: {
    enabled: true,
    format: "{point.name}",
    allowOverlap: true,
    style: { color: t.inkSoft, fontSize: "13px", textOutline: "none" },
  },
};
const titleSeries = {
  type: "scatter",
  data: frame0.titleData,
  marker: { enabled: false },
  enableMouseTracking: false,
  showInLegend: false,
  dataLabels: {
    enabled: true,
    format: "{point.name}",
    allowOverlap: true,
    style: { color: t.ink, fontSize: "16px", fontWeight: "600", textOutline: "none" },
  },
};
const legendSwatchSeries = {
  type: "scatter",
  data: frame0.legendSwatchData,
  marker: { symbol: "square", radius: 9, lineWidth: 0 },
  enableMouseTracking: false,
  showInLegend: false,
  dataLabels: {
    enabled: true,
    format: "{point.name}",
    align: "left",
    x: 18,
    allowOverlap: true,
    style: { color: t.inkSoft, fontSize: "13px", textOutline: "none" },
  },
};
const legendHeaderSeries = {
  type: "scatter",
  data: frame0.legendHeaderData,
  marker: { enabled: false },
  enableMouseTracking: false,
  showInLegend: false,
  dataLabels: {
    enabled: true,
    format: "{point.name}",
    align: "left",
    x: -9,
    allowOverlap: true,
    style: { color: t.ink, fontSize: "14px", fontWeight: "600", textOutline: "none" },
  },
};

// --- Chart -------------------------------------------------------------
const chart = Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "line",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "contour-3d · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: "Terrain elevation relative to sea level, with isolines on the surface and projected onto the base plane · drag to rotate",
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: {
    visible: false,
    min: frame0.xMin,
    max: frame0.xMax,
    startOnTick: false,
    endOnTick: false,
  },
  yAxis: {
    visible: false,
    min: frame0.yMin,
    max: frame0.yMax,
    startOnTick: false,
    endOnTick: false,
    title: { text: null },
  },
  legend: { enabled: false },
  tooltip: { enabled: false },
  plotOptions: { series: { animation: false } },
  series: [
    ...meshRowSeries,
    ...meshColSeries,
    ...isolineBaseSeries,
    ...isolineSurfaceSeries,
    ...axisFrameSeries,
    tickSeries,
    titleSeries,
    legendSwatchSeries,
    legendHeaderSeries,
  ],
});

// --- Rotation: pointer-drag recomputes azimuth/elevation and reprojects ----
// every series (plus refits the axes/legend), so the HTML export can be
// explored interactively even though Highcharts core has no native 3D/orbit
// controls. The static PNG screenshot never fires a pointer event, so the
// initial AZIM0/ELEV0 pose above is exactly what gets captured.
const applyFrame = (frame) => {
  let idx = 0;
  frame.meshRowsData.forEach((d) => chart.series[idx++].setData(d, false));
  frame.meshColsData.forEach((d) => chart.series[idx++].setData(d, false));
  frame.isolineBaseData.forEach((d) => chart.series[idx++].setData(d, false));
  frame.isolineSurfaceData.forEach((d) => chart.series[idx++].setData(d, false));
  frame.axisFrameData.forEach((d) => chart.series[idx++].setData(d, false));
  chart.series[idx++].setData(frame.tickData, false);
  chart.series[idx++].setData(frame.titleData, false);
  chart.series[idx++].setData(frame.legendSwatchData, false);
  chart.series[idx++].setData(frame.legendHeaderData, false);
  chart.xAxis[0].setExtremes(frame.xMin, frame.xMax, false);
  chart.yAxis[0].setExtremes(frame.yMin, frame.yMax, false);
  chart.redraw();
};

const ROTATE_SENSITIVITY = 0.35; // degrees per pixel dragged
const ELEV_MIN = 5;
const ELEV_MAX = 85; // stay short of 90° to avoid a gimbal flip
let azimDeg = AZIM0;
let elevDeg = ELEV0;
let dragging = false;
let lastX = 0;
let lastY = 0;

chart.container.style.cursor = "grab";
chart.container.addEventListener("pointerdown", (evt) => {
  dragging = true;
  lastX = evt.clientX;
  lastY = evt.clientY;
  chart.container.style.cursor = "grabbing";
});
window.addEventListener("pointermove", (evt) => {
  if (!dragging) return;
  const dx = evt.clientX - lastX;
  const dy = evt.clientY - lastY;
  lastX = evt.clientX;
  lastY = evt.clientY;
  azimDeg -= dx * ROTATE_SENSITIVITY;
  elevDeg = Math.min(ELEV_MAX, Math.max(ELEV_MIN, elevDeg + dy * ROTATE_SENSITIVITY));
  applyFrame(buildFrame(azimDeg, elevDeg));
});
window.addEventListener("pointerup", () => {
  dragging = false;
  chart.container.style.cursor = "grab";
});
