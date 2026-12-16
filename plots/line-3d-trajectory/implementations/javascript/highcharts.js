// anyplot.ai
// line-3d-trajectory: 3D Line Plot for Trajectory Visualization
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-09-10

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const X = "x"; // role: x
const Y = "y"; // role: y
const Z = "z"; // role: z
const TIME = "Time t"; // role: color

// Data: Lorenz attractor (sigma=10, rho=28, beta=8/3), fixed-step RK4, one row per point
const STEPS = 1999;
const DT = 0.012;
const derivative = (x, y, z) => [10 * (y - x), x * (28 - z) - y, x * y - (8 / 3) * z];
const rk4Step = ([x, y, z]) => {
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
const states = [[0.6, 0.6, 0.6]];
for (let i = 1; i <= STEPS; i += 1) states.push(rk4Step(states[i - 1]));
const data = states.map(([x, y, z], i) => ({ [X]: x, [Y]: y, [Z]: z, [TIME]: i * DT }));

// Plot: reads only data and the constants above
const col = (name) => data.map((d) => d[name]);
const [xMin, xMax] = [Math.min(...col(X)), Math.max(...col(X))];
const [yMin, yMax] = [Math.min(...col(Y)), Math.max(...col(Y))];
const [zMin, zMax] = [Math.min(...col(Z)), Math.max(...col(Z))];
const tMax = Math.max(...col(TIME));

// 3D -> 2D orthographic projection (elevation 22°, azimuth 55°). The core bundle
// has no highcharts-3d module, so points are projected into screen (x, y) here
// and drawn as ordinary line series.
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

// Time colour: the theme's imprint_seq marks stops, interpolated by position
const seqColor = (frac) => {
  const stops = t.seqMarks;
  const hi = Math.max(1, stops.findIndex(([pos]) => pos >= frac));
  const [p0, c0] = stops[hi - 1];
  const [p1, c1] = stops[hi];
  return Highcharts.color(c0).tweenTo(Highcharts.color(c1), Math.min(1, Math.max(0, (frac - p0) / (p1 - p0))));
};

// One continuous path as short, overlapping chained line series, one colour each
const SEGMENTS = 100;
const perSegment = Math.ceil(projected.length / SEGMENTS);
const trajectorySeries = [];
for (let s = 0; s < SEGMENTS; s += 1) {
  const points = projected.slice(Math.max(0, s * perSegment - 1), (s + 1) * perSegment + 1);
  if (points.length < 2) continue;
  trajectorySeries.push({
    type: "spline",
    data: points,
    color: seqColor(s / (SEGMENTS - 1)),
    lineWidth: 2.2,
    marker: { enabled: false, states: { hover: { enabled: true, radius: 4, lineWidth: 1 } } },
    stickyTracking: false,
    showInLegend: false,
  });
}

// L-shaped X/Y/Z frame below the attractor, with ticks and values
const pad = 0.12;
const [x0, x1] = [xMin - (xMax - xMin) * pad, xMax + (xMax - xMin) * pad];
const [y0, y1] = [yMin - (yMax - yMin) * pad, yMax + (yMax - yMin) * pad];
const [z0, z1] = [zMin - (zMax - zMin) * pad, zMax + (zMax - zMin) * pad * 1.6];
const corner = project(x0, y0, z0);
const frameLine = (end) => ({
  type: "line",
  data: [corner, end],
  color: t.inkSoft,
  lineWidth: 2,
  marker: { enabled: false },
  enableMouseTracking: false,
  showInLegend: false,
});

const niceTicks = (lo, hi) => {
  const raw = (hi - lo) / 4;
  const mag = 10 ** Math.floor(Math.log10(raw));
  const step = mag * ([1, 2, 5, 10].find((m) => m * mag >= raw) ?? 10);
  const ticks = [];
  for (let v = Math.ceil(lo / step) * step; v <= hi; v += step) ticks.push(Math.round(v * 1e6) / 1e6);
  return ticks;
};
const TICK = 0.025;
const spanXY = Math.max(xMax - xMin, yMax - yMin);
const axisTicks = [
  { values: niceTicks(xMin, xMax), at: (v) => [v, y0, z0], out: (v) => [v, y0 - spanXY * TICK, z0 - spanXY * TICK] },
  { values: niceTicks(yMin, yMax), at: (v) => [x0, v, z0], out: (v) => [x0 - spanXY * TICK, v, z0 - spanXY * TICK] },
  { values: niceTicks(zMin, zMax), at: (v) => [x0, y0, v], out: (v) => [x0 - spanXY * TICK, y0 - spanXY * TICK, v] },
];
const tickMarks = axisTicks.flatMap((a) => a.values.flatMap((v) => [project(...a.at(v)), project(...a.out(v)), null]));
const tickLabel = (a, align, dx, dy) => ({
  type: "scatter",
  data: a.values.map((v) => {
    const [px, py] = project(...a.out(v));
    return { x: px, y: py, name: String(v) };
  }),
  marker: { enabled: false },
  enableMouseTracking: false,
  showInLegend: false,
  dataLabels: {
    enabled: true,
    format: "{point.name}",
    align,
    x: dx,
    y: dy,
    allowOverlap: true,
    style: { color: t.inkSoft, fontSize: "14px", fontWeight: "400", textOutline: "none" },
  },
});

const axisTitle = (name, at) => {
  const [px, py] = project(...at);
  return { x: px, y: py, name };
};
const axisTitles = [
  axisTitle(X, [x1 + (x1 - x0) * 0.1, y0, z0]),
  axisTitle(Y, [x0, y1 + (y1 - y0) * 0.1, z0]),
  axisTitle(Z, [x0, y0, z1 + (z1 - z0) * 0.06]),
].map((p, i) => ({ ...p, name: [X, Y, Z][i].toUpperCase() }));

// Time key: a gradient bar under the plot, drawn from the same ramp as the path
const frameXs = [corner, project(x1, y0, z0), project(x0, y1, z0)].map((p) => p[0]);
const allX = [...projected.map((p) => p.x), ...frameXs];
const allY = [...projected.map((p) => p.y), corner[1], project(x0, y0, z1)[1], project(x1, y0, z0)[1], project(x0, y1, z0)[1]];
const [sxMin, sxMax] = [Math.min(...allX), Math.max(...allX)];
const [syMin, syMax] = [Math.min(...allY), Math.max(...allY)];
const barW = (sxMax - sxMin) * 0.4;
const barX0 = (sxMin + sxMax) / 2 - barW / 2;
const barY = syMin - (syMax - syMin) * 0.13;
const KEY_BINS = 60;
const keySeries = Array.from({ length: KEY_BINS }, (_, i) => ({
  type: "line",
  data: [
    [barX0 + (barW * i) / KEY_BINS - barW * 0.002, barY],
    [barX0 + (barW * (i + 1)) / KEY_BINS + barW * 0.002, barY],
  ],
  color: seqColor(i / (KEY_BINS - 1)),
  lineWidth: 16,
  linecap: "butt",
  marker: { enabled: false },
  enableMouseTracking: false,
  showInLegend: false,
}));
const keyLabels = {
  type: "scatter",
  data: [
    { x: barX0, y: barY, name: "0" },
    { x: barX0 + barW, y: barY, name: tMax.toFixed(0) },
  ],
  marker: { enabled: false },
  enableMouseTracking: false,
  showInLegend: false,
  dataLabels: {
    enabled: true,
    format: "{point.name}",
    y: 32,
    allowOverlap: true,
    style: { color: t.inkSoft, fontSize: "14px", fontWeight: "400", textOutline: "none" },
  },
};
const keyTitle = {
  type: "scatter",
  data: [{ x: barX0 + barW / 2, y: barY, name: `${TIME} (time progression)` }],
  marker: { enabled: false },
  enableMouseTracking: false,
  showInLegend: false,
  dataLabels: {
    enabled: true,
    format: "{point.name}",
    y: 32,
    allowOverlap: true,
    style: { color: t.ink, fontSize: "16px", fontWeight: "500", textOutline: "none" },
  },
};

const endpoints = {
  type: "scatter",
  data: [
    { x: projected[0].x, y: projected[0].y, name: "start", marker: { enabled: true, radius: 6, fillColor: seqColor(0), lineColor: t.pageBg, lineWidth: 1.5 } },
    {
      x: projected[projected.length - 1].x,
      y: projected[projected.length - 1].y,
      name: "end",
      dataLabels: { x: 46, y: -26 },
      marker: { enabled: true, radius: 6, fillColor: seqColor(1), lineColor: t.pageBg, lineWidth: 1.5 },
    },
  ],
  enableMouseTracking: false,
  showInLegend: false,
  dataLabels: {
    enabled: true,
    format: "{point.name}",
    y: 26,
    allowOverlap: true,
    backgroundColor: t.pageBg,
    borderRadius: 3,
    padding: 3,
    style: { color: t.ink, fontSize: "16px", fontWeight: "500", textOutline: "none" },
  },
};

const labelSeries = {
  type: "scatter",
  data: axisTitles,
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

const boundsX = [sxMin - (sxMax - sxMin) * 0.07, sxMax + (sxMax - sxMin) * 0.07];
const boundsY = [barY - (syMax - syMin) * 0.12, syMax + (syMax - syMin) * 0.06];

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: { type: "line", backgroundColor: "transparent", animation: false, style: { fontFamily: "inherit" } },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    // 76 characters, above the 67-character baseline: round(22 * 67 / 76) = 19px
    text: "Lorenz Attractor · line-3d-trajectory · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "19px", fontWeight: "600" },
  },
  subtitle: {
    text: `σ=10, ρ=28, β=8/3 — ${data.length.toLocaleString("en-US")} RK4 points, Δt = ${(tMax / Math.max(1, data.length - 1)).toFixed(3)}`,
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: { visible: false, min: boundsX[0], max: boundsX[1], startOnTick: false, endOnTick: false },
  yAxis: { visible: false, min: boundsY[0], max: boundsY[1], startOnTick: false, endOnTick: false, title: { text: null } },
  legend: { enabled: false },
  tooltip: {
    backgroundColor: t.elevatedBg,
    borderColor: t.inkSoft,
    borderRadius: 4,
    style: { color: t.ink, fontSize: "12px" },
    formatter() {
      const c = this.point.custom;
      return `<b>${TIME} = ${c.time.toFixed(2)}</b><br/>${X}: ${c.ox.toFixed(2)}<br/>${Y}: ${c.oy.toFixed(2)}<br/>${Z}: ${c.oz.toFixed(2)}`;
    },
  },
  plotOptions: { series: { animation: false } },
  series: [
    ...trajectorySeries,
    frameLine(project(x1, y0, z0)),
    frameLine(project(x0, y1, z0)),
    frameLine(project(x0, y0, z1)),
    { type: "line", data: tickMarks, color: t.inkSoft, lineWidth: 1.5, cropThreshold: Infinity, marker: { enabled: false }, enableMouseTracking: false, showInLegend: false },
    tickLabel(axisTicks[0], "right", 4, 20),
    tickLabel(axisTicks[1], "left", -4, 20),
    tickLabel(axisTicks[2], "right", -6, 5),
    labelSeries,
    endpoints,
    ...keySeries,
    keyLabels,
    keyTitle,
  ],
});
