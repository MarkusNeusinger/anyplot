// anyplot.ai
// line-3d-trajectory: 3D Line Plot for Trajectory Visualization
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-09-10

const t = window.ANYPLOT_TOKENS;

// Constants: Lorenz attractor (σ=10, ρ=28, β=8/3), fixed-step RK4
const SIGMA = 10;
const RHO = 28;
const BETA = 8 / 3;
const DT = 0.0126;
const STEPS = 2000;

const derivative = (x, y, z) => [SIGMA * (y - x), x * (RHO - z) - y, x * y - BETA * z];
const rk4 = (x, y, z) => {
  const [k1x, k1y, k1z] = derivative(x, y, z);
  const [k2x, k2y, k2z] = derivative(x + (k1x * DT) / 2, y + (k1y * DT) / 2, z + (k1z * DT) / 2);
  const [k3x, k3y, k3z] = derivative(x + (k2x * DT) / 2, y + (k2y * DT) / 2, z + (k2z * DT) / 2);
  const [k4x, k4y, k4z] = derivative(x + k3x * DT, y + k3y * DT, z + k3z * DT);
  return [
    x + (DT / 6) * (k1x + 2 * k2x + 2 * k3x + k4x),
    y + (DT / 6) * (k1y + 2 * k2y + 2 * k3y + k4y),
    z + (DT / 6) * (k1z + 2 * k2z + 2 * k3z + k4z),
  ];
};

// Columns: set these to your data's column names
const X = "x"; // role: x
const Y = "y"; // role: y
const Z = "z"; // role: z
const TIME = "Time (s)"; // role: color

// Data: replace this block with your own records, one object per row
const data = Array.from({ length: STEPS + 1 })
  .reduce((states, _, i) => (i === 0 ? [[0.6, 0.6, 0.6]] : [...states, rk4(...states[i - 1])]), [])
  .map(([x, y, z], i) => ({ [X]: x, [Y]: y, [Z]: z, [TIME]: i * DT }));

// Plot: reads only data and the constants above
const col = (name) => data.map((d) => d[name]);
const [xMin, xMax] = [Math.min(...col(X)), Math.max(...col(X))];
const [yMin, yMax] = [Math.min(...col(Y)), Math.max(...col(Y))];
const [zMin, zMax] = [Math.min(...col(Z)), Math.max(...col(Z))];
const [tMin, tMax] = [Math.min(...col(TIME)), Math.max(...col(TIME))];

// 3D -> 2D orthographic projection (elevation 22°, azimuth 55°). The core
// bundle has no highcharts-3d module, so the path is projected by hand into
// plain (x, y) screen coordinates and drawn as ordinary line series.
const ELEV = (22 * Math.PI) / 180;
const AZIM = (55 * Math.PI) / 180;
const cosAz = Math.cos(AZIM);
const sinAz = Math.sin(AZIM);
const cosEl = Math.cos(ELEV);
const sinEl = Math.sin(ELEV);

const project = (vx, vy, vz) => {
  const xr = vx * cosAz + vy * sinAz;
  const yr = -vx * sinAz + vy * cosAz;
  return [xr, yr * sinEl + vz * cosEl];
};

// Each projected point carries its pre-projection coordinates and time
// fraction so the tooltip can show them on hover.
const projectedPoints = data.map((d) => {
  const [sx, sy] = project(d[X], d[Y], d[Z]);
  return { x: sx, y: sy, custom: { ox: d[X], oy: d[Y], oz: d[Z], frac: (d[TIME] - tMin) / (tMax - tMin) } };
});

// Time progression along the Imprint marks ramp (position, hex stops)
const hexToRgb = (hex) => {
  const n = parseInt(hex.slice(1), 16);
  return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
};
const timeColor = (frac) => {
  const stops = t.seqMarks;
  let i = 1;
  while (i < stops.length - 1 && stops[i][0] < frac) i += 1;
  const [p0, c0] = stops[i - 1];
  const [p1, c1] = stops[i];
  const w = Math.min(1, Math.max(0, (frac - p0) / (p1 - p0)));
  const [a, b] = [hexToRgb(c0), hexToRgb(c1)];
  return `rgb(${a.map((v, k) => Math.round(v + (b[k] - v) * w)).join(", ")})`;
};

// Highcharts core has no per-point line-color gradient, so the path is a
// chain of short overlapping segments, each with its own color.
const SEGMENTS = 140;
const pointsPerSegment = Math.ceil(projectedPoints.length / SEGMENTS);
const trajectorySeries = [];
for (let s = 0; s < SEGMENTS; s += 1) {
  const start = Math.max(0, s * pointsPerSegment - 1);
  const end = Math.min(projectedPoints.length, (s + 1) * pointsPerSegment);
  if (end - start < 2) continue;
  trajectorySeries.push({
    type: "line",
    data: projectedPoints.slice(start, end),
    color: timeColor(s / (SEGMENTS - 1)),
    lineWidth: 2.2,
    marker: { enabled: false, states: { hover: { enabled: true, radius: 4, lineWidth: 1 } } },
    enableMouseTracking: true,
    stickyTracking: false,
    showInLegend: false,
  });
}

// Axis frame: an L-shaped X/Y/Z reference below the attractor
const padFrac = 0.12;
const xPad = (xMax - xMin) * padFrac;
const yPad = (yMax - yMin) * padFrac;
const zPad = (zMax - zMin) * padFrac;
const floorZ = zMin - zPad;
const topZ = zMax + zPad * 1.6;
const corner = project(xMin - xPad, yMin - yPad, floorZ);
const xEnd = project(xMax + xPad, yMin - yPad, floorZ);
const yEnd = project(xMin - xPad, yMax + yPad, floorZ);
const zEnd = project(xMin - xPad, yMin - yPad, topZ);

const axisFrameSeries = [xEnd, yEnd, zEnd].map((end) => ({
  type: "line",
  data: [corner, end],
  color: t.inkSoft,
  lineWidth: 2,
  marker: { enabled: false },
  enableMouseTracking: false,
  showInLegend: false,
}));

const [xTitleX, xTitleY] = project(xMax + xPad * 2.2, yMin - yPad, floorZ);
const [yTitleX, yTitleY] = project(xMin - xPad, yMax + yPad * 2.2, floorZ);
const [zTitleX, zTitleY] = project(xMin - xPad, yMin - yPad, topZ * 1.08);
const startP = projectedPoints[0];
const endP = projectedPoints[projectedPoints.length - 1];

const labelSeries = [
  {
    type: "scatter",
    data: [
      { x: xTitleX, y: xTitleY, name: X.toUpperCase() },
      { x: yTitleX, y: yTitleY, name: Y.toUpperCase() },
      { x: zTitleX, y: zTitleY, name: Z.toUpperCase() },
    ],
    marker: { enabled: false },
    enableMouseTracking: false,
    showInLegend: false,
    dataLabels: {
      enabled: true,
      format: "{point.name}",
      allowOverlap: true,
      style: { color: t.ink, fontSize: "20px", fontWeight: "600", textOutline: "none" },
    },
  },
  {
    type: "scatter",
    data: [
      { x: startP.x, y: startP.y, name: "start", marker: { enabled: true, radius: 6, fillColor: timeColor(0), lineColor: t.pageBg, lineWidth: 1.5 } },
      { x: endP.x, y: endP.y, name: "end", marker: { enabled: true, radius: 6, fillColor: timeColor(1), lineColor: t.pageBg, lineWidth: 1.5 } },
    ],
    enableMouseTracking: false,
    showInLegend: false,
    dataLabels: {
      enabled: true,
      format: "{point.name}",
      y: -14,
      allowOverlap: true,
      style: { color: t.inkSoft, fontSize: "16px", fontWeight: "500", textOutline: "none" },
    },
  },
];

// Axis bounds: fit every projected coordinate with padding
const allPoints = [
  ...projectedPoints.map((p) => [p.x, p.y]),
  corner,
  xEnd,
  yEnd,
  zEnd,
  [xTitleX, xTitleY],
  [yTitleX, yTitleY],
  [zTitleX, zTitleY],
];
const allX = allPoints.map((p) => p[0]);
const allY = allPoints.map((p) => p[1]);
const boundsPadX = (Math.max(...allX) - Math.min(...allX)) * 0.06;
const boundsPadY = (Math.max(...allY) - Math.min(...allY)) * 0.06;

Highcharts.chart("container", {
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
    // 76 characters, past the 67-character baseline: round(22 * 67 / 76) = 19px
    text: "Lorenz Attractor · line-3d-trajectory · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "19px", fontWeight: "600" },
  },
  subtitle: {
    text: `σ=${SIGMA}, ρ=${RHO}, β=8/3 — ${(data.length - 1).toLocaleString("en-US")} RK4 steps, color = ${TIME} from start to end`,
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: {
    visible: false,
    min: Math.min(...allX) - boundsPadX,
    max: Math.max(...allX) + boundsPadX,
    startOnTick: false,
    endOnTick: false,
  },
  yAxis: {
    visible: false,
    min: Math.min(...allY) - boundsPadY,
    max: Math.max(...allY) + boundsPadY,
    startOnTick: false,
    endOnTick: false,
    title: { text: null },
  },
  legend: { enabled: false },
  tooltip: {
    enabled: true,
    backgroundColor: t.elevatedBg,
    borderColor: t.inkSoft,
    borderRadius: 4,
    style: { color: t.ink, fontSize: "12px" },
    formatter() {
      const c = this.point.custom;
      return `<b>${TIME}: ${(tMin + c.frac * (tMax - tMin)).toFixed(1)}</b><br/>${X}: ${c.ox.toFixed(2)}<br/>${Y}: ${c.oy.toFixed(2)}<br/>${Z}: ${c.oz.toFixed(2)}`;
    },
  },
  plotOptions: { series: { animation: false } },
  series: [...trajectorySeries, ...axisFrameSeries, ...labelSeries],
});
