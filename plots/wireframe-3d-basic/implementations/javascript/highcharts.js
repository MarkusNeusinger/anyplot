// anyplot.ai
// wireframe-3d-basic: Basic 3D Wireframe Plot
// Library: highcharts 12.6.0 | JavaScript 22.23.1
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-08-04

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
const heightColor = (z) => {
  const f = (z - zMin) / (zMax - zMin);
  const hi = t.seqMarks.findIndex(([pos]) => pos >= f);
  const [p1, c1] = t.seqMarks[Math.max(hi, 1)];
  const [p0, c0] = t.seqMarks[Math.max(hi, 1) - 1];
  const k = Math.min(1, Math.max(0, (f - p0) / (p1 - p0)));
  const a = hexToRgb(c0);
  const b = hexToRgb(c1);
  return `rgb(${a.map((v, i) => Math.round(v + (b[i] - v) * k)).join(", ")})`;
};
const mean = (arr) => arr.reduce((a, b) => a + b, 0) / arr.length;

// Mesh: one line series per grid row and per grid column
const projected = ys.map((y, iy) => xs.map((x, ix) => project(x, y, zGrid[iy][ix])));
const lineSeries = (points, color) => ({
  type: "line",
  data: points,
  color,
  lineWidth: 1.3,
  marker: { enabled: false },
  enableMouseTracking: false,
  showInLegend: false,
});
const meshSeries = [
  ...ys.map((_, iy) => lineSeries(projected[iy], heightColor(mean(zGrid[iy])))),
  ...xs.map((_, ix) => lineSeries(ys.map((_, iy) => projected[iy][ix]), heightColor(mean(zGrid.map((row) => row[ix]))))),
];

// Axis frame: an L-shaped X/Y/Z reference resting below the surface
const floorZ = zMin - (zMax - zMin) * 0.35;
const topZ = zMax + (zMax - zMin) * 0.2;
const corner = project(xLo, yLo, floorZ);
const xEnd = project(xHi, yLo, floorZ);
const yEnd = project(xLo, yHi, floorZ);
const zEnd = project(xLo, yLo, topZ);
const axisFrameSeries = [xEnd, yEnd, zEnd].map((end) => ({
  ...lineSeries([corner, end], t.inkSoft),
  lineWidth: 2,
}));

// Axis ticks and titles as labeled points (core dataLabels). The three axes
// share one corner, so each axis puts its labels on its own side of it: X
// below, Y to the lower left, Z to the left, with the Y corner label set
// left of the corner, clear of the X label below it.
const pt = ([x, y]) => ({ x, y });
const xMid = (xLo + xHi) / 2;
const yMid = (yLo + yHi) / 2;
const tickPoints = [
  ...[xLo, xMid, xHi].map((v) => ({ ...pt(project(v, yLo, floorZ)), name: String(v), dataLabels: { x: 0, y: 18 } })),
  ...[yLo, yMid, yHi].map((v) => ({ ...pt(project(xLo, v, floorZ)), name: String(v), dataLabels: v === yLo ? { x: -30, y: 6 } : { x: -22, y: 0 } })),
  ...[zMin, 0, zMax].map((v) => ({ ...pt(project(xLo, yLo, v)), name: v.toFixed(1), dataLabels: { x: -26, y: 0 } })),
];
const titlePoints = [
  { ...pt(project(xHi + (xHi - xLo) * 0.09, yLo, floorZ)), name: X.toUpperCase() },
  { ...pt(project(xLo, yHi + (yHi - yLo) * 0.09, floorZ)), name: Y.toUpperCase() },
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
const allPts = [...projected.flat(), corner, xEnd, yEnd, zEnd, ...tickPoints.map((p) => [p.x, p.y]), ...titlePoints.map((p) => [p.x, p.y])];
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
    labelSeries(tickPoints, { color: t.inkSoft, fontSize: "14px" }),
    labelSeries(titlePoints, { color: t.ink, fontSize: "16px", fontWeight: "600" }),
  ],
});
