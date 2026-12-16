// anyplot.ai
// line-3d-trajectory: 3D Line Plot for Trajectory Visualization
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-10
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Constants: Lorenz system and integration step
const SIGMA = 10;
const RHO = 28;
const BETA = 8 / 3;
const DT = 0.0125;
const POINTS = 2000;

// Columns: set these to your data's column names
const TIME = "Time";  // role: color
const X = "x";  // role: x
const Y = "y";  // role: y
const Z = "z";  // role: z

// Data: replace this block with your own records, one object per row
const derivative = (px, py, pz) => [
  SIGMA * (py - px),
  px * (RHO - pz) - py,
  px * py - BETA * pz,
];
const data = (() => {
  let [cx, cy, cz] = [0.6, 0.6, 0.6];
  const rows = [{ [TIME]: 0, [X]: cx, [Y]: cy, [Z]: cz }];
  for (let i = 1; i < POINTS; i += 1) {
    const [k1x, k1y, k1z] = derivative(cx, cy, cz);
    const [k2x, k2y, k2z] = derivative(cx + (k1x * DT) / 2, cy + (k1y * DT) / 2, cz + (k1z * DT) / 2);
    const [k3x, k3y, k3z] = derivative(cx + (k2x * DT) / 2, cy + (k2y * DT) / 2, cz + (k2z * DT) / 2);
    const [k4x, k4y, k4z] = derivative(cx + k3x * DT, cy + k3y * DT, cz + k3z * DT);
    cx += (DT / 6) * (k1x + 2 * k2x + 2 * k3x + k4x);
    cy += (DT / 6) * (k1y + 2 * k2y + 2 * k3y + k4y);
    cz += (DT / 6) * (k1z + 2 * k2z + 2 * k3z + k4z);
    rows.push({ [TIME]: i * DT, [X]: cx, [Y]: cy, [Z]: cz });
  }
  return rows;
})();

// Plot: reads only data and the constants above
const xs = data.map((d) => d[X]);
const ys = data.map((d) => d[Y]);
const zs = data.map((d) => d[Z]);
const [xMin, xMax] = [Math.min(...xs), Math.max(...xs)];
const [yMin, yMax] = [Math.min(...ys), Math.max(...ys)];
const [zMin, zMax] = [Math.min(...zs), Math.max(...zs)];
const tMax = data[data.length - 1][TIME];

// Highcharts core has no 3D module, so the path is projected by hand
// (orthographic, elevation 22°, azimuth 55°) into plain screen coordinates.
const ELEV = (22 * Math.PI) / 180;
const AZIM = (55 * Math.PI) / 180;
const project = (px, py, pz) => [
  px * Math.cos(AZIM) + py * Math.sin(AZIM),
  (-px * Math.sin(AZIM) + py * Math.cos(AZIM)) * Math.sin(ELEV) + pz * Math.cos(ELEV),
];

const projected = data.map((d) => {
  const [sx, sy] = project(d[X], d[Y], d[Z]);
  return { x: sx, y: sy, custom: { ox: d[X], oy: d[Y], oz: d[Z], time: d[TIME] } };
});

// Time colour: the theme's imprint_seq marks stops, read at the time fraction
const stopColor = (frac) => {
  const stops = t.seqMarks;
  let i = 1;
  while (i < stops.length - 1 && frac > stops[i][0]) i += 1;
  const [p0, c0] = stops[i - 1];
  const [p1, c1] = stops[i];
  return Highcharts.color(c0).tweenTo(Highcharts.color(c1), (frac - p0) / (p1 - p0));
};

// One spline series per stretch of the path, each in its own colour: core
// Highcharts has no per-point line gradient, and splines keep the curve smooth.
const SEGMENTS = 100;
const perSegment = Math.ceil(projected.length / SEGMENTS);
const trajectorySeries = [];
for (let s = 0; s < SEGMENTS; s += 1) {
  const from = Math.max(0, s * perSegment - 1);
  const to = Math.min(projected.length, (s + 1) * perSegment);
  if (to - from < 2) continue;
  trajectorySeries.push({
    type: "spline",
    data: projected.slice(from, to),
    color: stopColor(s / (SEGMENTS - 1)),
    lineWidth: 2.2,
    marker: { enabled: false, states: { hover: { enabled: true, radius: 4, lineWidth: 1 } } },
    stickyTracking: false,
    showInLegend: false,
  });
}

// L-shaped X/Y/Z frame below the attractor, with value ticks
const xPad = (xMax - xMin) * 0.12;
const yPad = (yMax - yMin) * 0.12;
const zPad = (zMax - zMin) * 0.12;
const floorZ = zMin - zPad;
const topZ = zMax + zPad * 1.6;
const [x0, x1] = [xMin - xPad, xMax + xPad];
const [y0, y1] = [yMin - yPad, yMax + yPad];
const frameLine = (a, b) => ({
  type: "line",
  data: [a, b],
  color: t.inkSoft,
  lineWidth: 2,
  marker: { enabled: false },
  enableMouseTracking: false,
  showInLegend: false,
});
const corner = project(x0, y0, floorZ);
const xEnd = project(x1, y0, floorZ);
const yEnd = project(x0, y1, floorZ);
const zEnd = project(x0, y0, topZ);

const ticks = (lo, hi, n) => Array.from({ length: n }, (_, i) => Math.round(lo + ((hi - lo) * i) / (n - 1)));
const tickSeries = (values, place, dataLabelOptions) => ({
  type: "scatter",
  data: values.map((v) => {
    const [sx, sy] = place(v);
    return { x: sx, y: sy, name: String(v) };
  }),
  marker: { enabled: true, radius: 2.5, fillColor: t.inkSoft, lineWidth: 0 },
  enableMouseTracking: false,
  showInLegend: false,
  dataLabels: {
    enabled: true,
    format: "{point.name}",
    allowOverlap: true,
    style: { color: t.inkSoft, fontSize: "14px", fontWeight: "400", textOutline: "none" },
    ...dataLabelOptions,
  },
});

const [xTitleX, xTitleY] = project(x1 + xPad * 1.4, y0, floorZ);
const [yTitleX, yTitleY] = project(x0, y1 + yPad * 1.4, floorZ);
const [zTitleX, zTitleY] = project(x0, y0, topZ + zPad * 0.9);
const startP = projected[0];
const endP = projected[projected.length - 1];

const axisTitles = {
  type: "scatter",
  data: [
    { x: xTitleX, y: xTitleY, name: "X" },
    { x: yTitleX, y: yTitleY, name: "Y" },
    { x: zTitleX, y: zTitleY, name: "Z" },
  ],
  marker: { enabled: false },
  enableMouseTracking: false,
  showInLegend: false,
  dataLabels: {
    enabled: true,
    format: "{point.name}",
    allowOverlap: true,
    style: { color: t.ink, fontSize: "18px", fontWeight: "600", textOutline: "none" },
  },
};

// Start and end markers
const endpoints = {
  type: "scatter",
  data: [
    { x: startP.x, y: startP.y, name: "start", marker: { fillColor: stopColor(0) }, dataLabels: { align: "right", x: -12, y: 4 } },
    { x: endP.x, y: endP.y, name: "end", marker: { fillColor: stopColor(1) }, dataLabels: { align: "left", x: 12, y: 4 } },
  ],
  marker: { enabled: true, radius: 7, lineColor: t.pageBg, lineWidth: 1.5 },
  enableMouseTracking: false,
  showInLegend: false,
  dataLabels: {
    enabled: true,
    format: "{point.name}",
    allowOverlap: true,
    style: { color: t.ink, fontSize: "16px", fontWeight: "500", textOutline: "none" },
  },
};

// Axis bounds fit every projected coordinate, with padding
const allPoints = [...projected.map((p) => [p.x, p.y]), corner, xEnd, yEnd, zEnd,
  [xTitleX, xTitleY], [yTitleX, yTitleY], [zTitleX, zTitleY]];
const allX = allPoints.map((p) => p[0]);
const allY = allPoints.map((p) => p[1]);
const spanX = Math.max(...allX) - Math.min(...allX);
const spanY = Math.max(...allY) - Math.min(...allY);

// Time key: a short gradient bar (core Highcharts has no colour axis) in the
// empty lower right, with its start and end times
const keyX0 = Math.min(...allX) + spanX * 0.58;
const keyX1 = Math.min(...allX) + spanX * 0.88;
const keyY = Math.min(...allY) + spanY * 0.05;
const KEY_STEPS = 40;
const keySeries = Array.from({ length: KEY_STEPS }, (_, i) => ({
  type: "line",
  data: [
    [keyX0 + ((keyX1 - keyX0) * i) / KEY_STEPS, keyY],
    [keyX0 + ((keyX1 - keyX0) * (i + 1.5)) / KEY_STEPS, keyY],
  ],
  color: stopColor(i / (KEY_STEPS - 1)),
  lineWidth: 14,
  marker: { enabled: false },
  enableMouseTracking: false,
  showInLegend: false,
}));
const keyLabels = {
  type: "scatter",
  data: [
    { x: keyX0, y: keyY, name: "t = 0", dataLabels: { align: "left", x: -4 } },
    { x: (keyX0 + keyX1) / 2, y: keyY, name: "Time (dimensionless)", dataLabels: { align: "center", y: -34 } },
    { x: keyX1, y: keyY, name: `t = ${tMax.toFixed(1)}`, dataLabels: { align: "right", x: 4 } },
  ],
  marker: { enabled: false },
  enableMouseTracking: false,
  showInLegend: false,
  dataLabels: {
    enabled: true,
    format: "{point.name}",
    verticalAlign: "top",
    y: 14,
    allowOverlap: true,
    style: { color: t.inkSoft, fontSize: "16px", fontWeight: "400", textOutline: "none" },
  },
};

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: { type: "line", backgroundColor: "transparent", animation: false, style: { fontFamily: "inherit" } },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "Lorenz Attractor · line-3d-trajectory · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "19px", fontWeight: "600" },
  },
  subtitle: {
    text: `σ=${SIGMA}, ρ=${RHO}, β=8/3 — ${data.length.toLocaleString("en-US")} RK4 points, color = time progression`,
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: { visible: false, min: Math.min(...allX) - spanX * 0.05, max: Math.max(...allX) + spanX * 0.05, startOnTick: false, endOnTick: false },
  yAxis: { visible: false, min: Math.min(...allY) - spanY * 0.06, max: Math.max(...allY) + spanY * 0.06, startOnTick: false, endOnTick: false, title: { text: null } },
  legend: { enabled: false },
  tooltip: {
    backgroundColor: t.elevatedBg,
    borderColor: t.inkSoft,
    borderRadius: 4,
    style: { color: t.ink, fontSize: "12px" },
    formatter() {
      const c = this.point.custom;
      return `<b>t = ${c.time.toFixed(2)}</b><br/>x: ${c.ox.toFixed(2)}<br/>y: ${c.oy.toFixed(2)}<br/>z: ${c.oz.toFixed(2)}`;
    },
  },
  plotOptions: { series: { animation: false } },
  series: [
    ...trajectorySeries,
    frameLine(corner, xEnd),
    frameLine(corner, yEnd),
    frameLine(corner, zEnd),
    tickSeries(ticks(xMin, xMax, 3), (v) => project(v, y0, floorZ), { verticalAlign: "top", y: 6 }),
    tickSeries(ticks(yMin, yMax, 3), (v) => project(x0, v, floorZ), { align: "left", x: 10, y: 16 }),
    tickSeries(ticks(zMin, zMax, 3), (v) => project(x0, y0, v), { align: "right", x: -8 }),
    axisTitles,
    ...keySeries,
    keyLabels,
    endpoints,
  ],
});
