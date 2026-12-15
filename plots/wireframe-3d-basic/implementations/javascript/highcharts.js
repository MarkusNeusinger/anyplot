// anyplot.ai
// wireframe-3d-basic: Basic 3D Wireframe Plot
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const X = "x"; // role: x
const Y = "y"; // role: y
const Z = "z"; // role: z

// Data: ripple surface z = sin(sqrt(x^2 + y^2)) on a 27x27 grid, one row per vertex
const GRID_N = 27;
const RANGE = 6;
const data = Array.from({ length: GRID_N * GRID_N }, (_, i) => {
  const x = -RANGE + (2 * RANGE * (i % GRID_N)) / (GRID_N - 1);
  const y = -RANGE + (2 * RANGE * Math.floor(i / GRID_N)) / (GRID_N - 1);
  return { [X]: x, [Y]: y, [Z]: Math.sin(Math.sqrt(x * x + y * y)) };
});

// Plot: reads only data and the constants above
const xs = [...new Set(data.map((d) => d[X]))].sort((a, b) => a - b);
const ys = [...new Set(data.map((d) => d[Y]))].sort((a, b) => a - b);
const zAt = new Map(data.map((d) => [`${d[X]}|${d[Y]}`, d[Z]]));
const zGrid = ys.map((y) => xs.map((x) => zAt.get(`${x}|${y}`)));
const zVals = data.map((d) => d[Z]).filter((v) => v != null);
const zMin = Math.min(...zVals);
const zMax = Math.max(...zVals);
const xLo = xs[0];
const xHi = xs[xs.length - 1];
const yLo = ys[0];
const yHi = ys[ys.length - 1];

// Highcharts core has no highcharts-3d module, so the mesh is projected by
// hand (elevation 28°, azimuth 40°) into plain (x, y) coordinates and drawn
// as ordinary line series.
const ELEV = (28 * Math.PI) / 180;
const AZIM = (40 * Math.PI) / 180;
const cosAz = Math.cos(AZIM);
const sinAz = Math.sin(AZIM);
const cosEl = Math.cos(ELEV);
const sinEl = Math.sin(ELEV);

const project = (x, y, z) => {
  const xr = x * cosAz + y * sinAz;
  const yr = -x * sinAz + y * cosAz;
  return [xr, yr * sinEl + z * cosEl];
};

// Height color: interpolate the Imprint marks ramp (t.seqMarks stops)
const hexToRgb = (hex) => {
  const n = parseInt(hex.slice(1), 16);
  return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
};
const rampColor = (f) => {
  const hi = t.seqMarks.findIndex(([pos]) => pos >= f);
  const [p1, c1] = t.seqMarks[Math.max(hi, 1)];
  const [p0, c0] = t.seqMarks[Math.max(hi, 1) - 1];
  const k = Math.min(1, Math.max(0, (f - p0) / (p1 - p0)));
  const a = hexToRgb(c0);
  const b = hexToRgb(c1);
  return `rgb(${a.map((v, i) => Math.round(v + (b[i] - v) * k)).join(", ")})`;
};

// Mesh: every grid segment is colored by the mean z of its two vertices.
// Segments fall into color bins; one line series per bin, null-separated.
const projected = ys.map((y, iy) => xs.map((x, ix) => project(x, y, zGrid[iy][ix])));
const BINS = 28;
const binOf = (z) => Math.min(BINS - 1, Math.floor(((z - zMin) / (zMax - zMin)) * BINS));
const binned = Array.from({ length: BINS }, () => []);
const addSegment = (iy0, ix0, iy1, ix1) => {
  const z0 = zGrid[iy0][ix0];
  const z1 = zGrid[iy1][ix1];
  if (z0 == null || z1 == null) return; // a missing vertex leaves its segments out
  const bin = binOf((z0 + z1) / 2);
  binned[bin].push(projected[iy0][ix0], projected[iy1][ix1], null);
};
ys.forEach((_, iy) => xs.slice(1).forEach((_, ix) => addSegment(iy, ix, iy, ix + 1)));
xs.forEach((_, ix) => ys.slice(1).forEach((_, iy) => addSegment(iy, ix, iy + 1, ix)));
// scatter keeps the points in data order (a line series would sort them by x)
const lineSeries = (points, color) => ({
  type: "scatter",
  data: points,
  color,
  lineWidth: 1.3,
  turboThreshold: 0,
  marker: { enabled: false },
  enableMouseTracking: false,
  showInLegend: false,
});
const meshSeries = binned.map((pts, i) => lineSeries(pts, rampColor((i + 0.5) / BINS)));

// Color bar: a vertical strip of thick segments to the right of the mesh
const meshX = projected.flat().map((p) => p[0]);
const meshY = projected.flat().map((p) => p[1]);
const barSpanY = (Math.max(...meshY) - Math.min(...meshY)) * 0.5;
const barMidY = (Math.max(...meshY) + Math.min(...meshY)) / 2;
const barX = Math.max(...meshX) + (Math.max(...meshX) - Math.min(...meshX)) * 0.07;
const barY = (f) => barMidY - barSpanY / 2 + barSpanY * f;
const colorBarSeries = Array.from({ length: BINS }, (_, i) => ({
  ...lineSeries([[barX, barY(i / BINS)], [barX, barY((i + 1) / BINS)]], rampColor((i + 0.5) / BINS)),
  lineWidth: 24,
  linecap: "butt",
}));
const barTicks = [zMin, 0, zMax].map((v) => ({ x: barX, y: barY((v - zMin) / (zMax - zMin)), name: v.toFixed(1), dataLabels: { x: 30, y: 0, align: "left" } }));
const barTitle = [{ x: barX, y: barY(1) + (barSpanY / BINS) * 3, name: "Height" }];

// Axis frame: an L-shaped X/Y/Z reference resting below the surface
const floorZ = zMin - (zMax - zMin) * 0.35;
const topZ = zMax + (zMax - zMin) * 0.2;
const corner = project(xLo, yLo, floorZ);
const xEnd = project(xHi, yLo, floorZ);
const yCorner = project(xHi, yLo, floorZ);
const yEnd = project(xHi, yHi, floorZ);
const zEnd = project(xLo, yLo, topZ);
const axisFrameSeries = [[corner, xEnd], [yCorner, yEnd], [corner, zEnd]].map(([from, to]) => ({
  ...lineSeries([from, to], t.inkSoft),
  lineWidth: 2,
}));

// Axis ticks and titles as labeled points (core dataLabels). X runs along the
// front-left floor edge, Y along the front-right edge, Z up the left corner,
// so every label sits outside the mesh.
const pt = ([x, y]) => ({ x, y });
const xMid = (xLo + xHi) / 2;
const yMid = (yLo + yHi) / 2;
const tickPoints = [
  ...[xLo, xMid, xHi].map((v) => ({ ...pt(project(v, yLo, floorZ)), name: String(v), dataLabels: { x: -8, y: 20 } })),
  ...[yMid, yHi].map((v) => ({ ...pt(project(xHi, v, floorZ)), name: String(v), dataLabels: { x: 14, y: 20 } })),
  ...[zMin, 0, zMax].map((v) => ({ ...pt(project(xLo, yLo, v)), name: v.toFixed(1), dataLabels: { x: -26, y: 0 } })),
  ...barTicks,
];
const titlePoints = [
  { ...pt(project(xLo + (xHi - xLo) * 0.5, yLo - (yHi - yLo) * 0.12, floorZ)), name: X.toUpperCase() },
  { ...pt(project(xHi, yMid + (yHi - yLo) * 0.3, floorZ)), name: Y.toUpperCase() },
  { ...pt(project(xLo, yLo, topZ + (zMax - zMin) * 0.2)), name: Z.toUpperCase() },
];
const labelSeries = (points, style) => ({
  type: "scatter",
  data: points,
  marker: { enabled: false },
  enableMouseTracking: false,
  showInLegend: false,
  dataLabels: { enabled: true, format: "{point.name}", allowOverlap: true, style: { textOutline: "none", ...style } },
});

// Axis bounds: fit every projected coordinate with padding
const allPts = [...projected.flat(), corner, xEnd, yCorner, yEnd, zEnd, ...tickPoints.map((p) => [p.x, p.y]), ...titlePoints.map((p) => [p.x, p.y]), ...barTitle.map((p) => [p.x, p.y]), [barX + 150 * 0, barY(0)]];
const allX = allPts.map((p) => p[0]);
const allY = allPts.map((p) => p[1]);
const padX = (Math.max(...allX) - Math.min(...allX)) * 0.08;
const padY = (Math.max(...allY) - Math.min(...allY)) * 0.08;

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: { type: "line", backgroundColor: "transparent", animation: false, style: { fontFamily: "inherit" } },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "wireframe-3d-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: "z = sin(&#8730;(x&sup2; + y&sup2;)) ripple surface",
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: { visible: false, min: Math.min(...allX) - padX, max: Math.max(...allX) + padX, startOnTick: false, endOnTick: false },
  yAxis: { visible: false, min: Math.min(...allY) - padY, max: Math.max(...allY) + padY, startOnTick: false, endOnTick: false, title: { text: null } },
  legend: { enabled: false },
  tooltip: { enabled: false },
  plotOptions: { series: { animation: false } },
  series: [
    ...meshSeries,
    ...axisFrameSeries,
    ...colorBarSeries,
    labelSeries(tickPoints, { color: t.inkSoft, fontSize: "14px" }),
    labelSeries(barTitle, { color: t.ink, fontSize: "16px", fontWeight: "600" }),
    labelSeries(titlePoints, { color: t.ink, fontSize: "16px", fontWeight: "600" }),
  ],
});
