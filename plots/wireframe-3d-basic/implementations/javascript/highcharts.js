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

// Mesh: one Imprint green for every line in both directions (palette position 1)
const MESH_COLOR = t.palette[0];
// One line series per grid row and per grid column
const projected = ys.map((y, iy) => xs.map((x, ix) => project(x, y, zGrid[iy][ix])));
// A mesh vertex keeps its data values for the tooltip
const meshPoint = (iy, ix) => ({
  x: projected[iy][ix][0],
  y: projected[iy][ix][1],
  custom: { vx: xs[ix], vy: ys[iy], vz: zGrid[iy][ix] },
});
const lineSeries =(points, color) => ({
  type: "line",
  data: points,
  color,
  lineWidth: 1.3,
  marker: { enabled: false },
  enableMouseTracking: false,
  showInLegend: false,
});
const meshSeries = [
  ...ys.map((_, iy) => lineSeries(xs.map((_, ix) => meshPoint(iy, ix)), MESH_COLOR)),
  ...xs.map((_, ix) => lineSeries(ys.map((_, iy) => meshPoint(iy, ix)), MESH_COLOR)),
].map((s) => ({ ...s, enableMouseTracking: true, states: { hover: { lineWidthPlus: 0 }, inactive: { opacity: 1 } } }));

// Axis frame: an L-shaped X/Y/Z reference resting below the surface
const floorZ = zMin - (zMax - zMin) * 0.35;
const topZ = zMax + (zMax - zMin) * 0.2;
const corner = project(xLo, yLo, floorZ); // left corner: X and Z axes start here
const xEnd = project(xHi, yLo, floorZ); // front corner: X axis ends, Y axis starts
const yEnd = project(xHi, yHi, floorZ); // right corner: Y axis ends
const zEnd = project(xLo, yLo, topZ);
const axisFrameSeries = [
  [corner, xEnd],
  [xEnd, yEnd],
  [corner, zEnd],
].map((ends) => ({ ...lineSeries(ends, t.inkSoft), lineWidth: 2 }));

// Axis ticks and titles as labeled points (core dataLabels). X runs along the
// lower left edge of the box with its labels below left, Y along the lower
// right edge with its labels below right, Z up the left corner with its
// labels to the left.
const pt = ([x, y]) => ({ x, y });
const xMid = (xLo + xHi) / 2;
const yMid = (yLo + yHi) / 2;
const tickPoints = [
  ...[xLo, xMid, xHi].map((v) => ({ ...pt(project(v, yLo, floorZ)), name: String(v), dataLabels: { x: -16, y: 18 } })),
  ...[yLo, yMid, yHi].map((v) => ({ ...pt(project(xHi, v, floorZ)), name: String(v), dataLabels: { x: 16, y: 18 } })),
  ...[zMin, 0, zMax].map((v) => ({ ...pt(project(xLo, yLo, v)), name: v.toFixed(1), dataLabels: { x: -26, y: 0 } })),
];
const titlePoints = [
  { ...pt(project(xMid, yLo, floorZ)), name: X.toUpperCase(), dataLabels: { x: -44, y: 46 } },
  { ...pt(project(xHi, yMid, floorZ)), name: Y.toUpperCase(), dataLabels: { x: 44, y: 46 } },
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
  tooltip: {
    useHTML: true,
    followPointer: true,
    format: "x = {point.custom.vx:.2f}<br>y = {point.custom.vy:.2f}<br>z = {point.custom.vz:.3f}",
  },
  plotOptions: { series: { animation: false } },
  series: [
    ...meshSeries,
    ...axisFrameSeries,
    labelSeries(tickPoints, { color: t.inkSoft, fontSize: "14px" }),
    labelSeries(titlePoints, { color: t.ink, fontSize: "16px", fontWeight: "600" }),
  ],
});
