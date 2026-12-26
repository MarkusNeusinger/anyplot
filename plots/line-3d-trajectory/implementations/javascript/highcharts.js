// anyplot.ai
// line-3d-trajectory: 3D Line Plot for Trajectory Visualization
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-10

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const TIME = "Time (s)";
const AHEAD = "Ahead of the thrower (m)"; // role: x
const LEFT = "Left of the thrower (m)"; // role: y
const HEIGHT = "Height (m)"; // role: z
const SPEED = "Speed (m/s)"; // role: color

// Data: a boomerang throw, 401 points over 8 s. It leaves the thrower, flies a
// left-hand circle 36 m across and ends 4 m from the thrower. The speed falls
// from 25 to 9 m/s and the points are spaced by that speed, so the path length
// matches the speed profile.
const N_POINTS = 401;
const DURATION = 8;
const SPEED_START = 25;
const SPEED_END = 9;
const DECAY = 3;
const RADIUS = 18;
const [CENTER_X, CENTER_Y] = [13, 13];
const END_DISTANCE = 4;
const [H_START, H_PEAK, H_END] = [1.8, 9, 1.2];

const decayAt = (s) => Math.exp(-(s * DURATION) / DECAY);
const speedAt = (s) =>
  SPEED_END + ((SPEED_START - SPEED_END) * (decayAt(s) - decayAt(1))) / (1 - decayAt(1));
const startAngle = Math.atan2(-CENTER_Y, -CENTER_X);
const sweep =
  Math.PI +
  Math.acos(
    (END_DISTANCE ** 2 - CENTER_X ** 2 - CENTER_Y ** 2 - RADIUS ** 2) /
      (2 * RADIUS * Math.hypot(CENTER_X, CENTER_Y)),
  );
const startOffset = [-(CENTER_X + RADIUS * Math.cos(startAngle)), -(CENTER_Y + RADIUS * Math.sin(startAngle))];
const loft = (H_PEAK - (H_START + H_END) / 2) / 1.0005;

const fractions = Array.from({ length: N_POINTS }, (_, i) => i / (N_POINTS - 1));
const speeds = fractions.map(speedAt);
// distance flown by each time step, as the share of the whole flight
const flown = [0];
for (let i = 1; i < N_POINTS; i += 1) flown.push(flown[i - 1] + (speeds[i] + speeds[i - 1]) / 2);
const data = fractions.map((s, i) => {
  const u = flown[i] / flown[N_POINTS - 1];
  const angle = startAngle + sweep * u;
  const fade = (1 - Math.min(1, u * 5)) ** 2;
  return {
    [TIME]: s * DURATION,
    [AHEAD]: CENTER_X + RADIUS * Math.cos(angle) + startOffset[0] * fade,
    [LEFT]: CENTER_Y + RADIUS * Math.sin(angle) + startOffset[1] * fade,
    [HEIGHT]: H_START + (H_END - H_START) * u + loft * Math.sin(Math.PI * u),
    [SPEED]: speeds[i],
  };
});

// Plot: reads only data and the constants above
const rows = data.filter((d) => [AHEAD, LEFT, HEIGHT, SPEED].every((k) => Number.isFinite(d[k])));
const extent = (key) => [Math.min(...rows.map((d) => d[key])), Math.max(...rows.map((d) => d[key]))];
const niceStep = (span) => {
  const raw = span / 4;
  const mag = 10 ** Math.floor(Math.log10(raw));
  return [1, 2, 5, 10].map((m) => m * mag).find((s) => s >= raw);
};
const ticksIn = (lo, hi, step) => {
  const out = [];
  for (let v = Math.ceil(lo / step - 1e-9) * step; v <= hi + 1e-9; v += step) out.push(Number(v.toFixed(6)));
  return out;
};

// One round-valued box for all three axes, in metres
const [aMin, aMax] = extent(AHEAD);
const [lMin, lMax] = extent(LEFT);
const [hMin, hMax] = extent(HEIGHT);
const [xLo, xHi] = [Math.floor(aMin + 0.05), Math.ceil(aMax - 0.05)];
const [yLo, yHi] = [Math.floor(lMin + 0.05), Math.ceil(lMax - 0.05)];
const zStep = niceStep(hMax);
const [zLo, zHi] = [Math.min(0, Math.floor(hMin)), Math.ceil(hMax / zStep) * zStep];
const xTicks = ticksIn(xLo, xHi, niceStep(xHi - xLo));
const yTicks = ticksIn(yLo, yHi, niceStep(yHi - yLo));
const zTicks = ticksIn(zLo, zHi, zStep);
const [vMin, vMax] = extent(SPEED);
const vTicks = ticksIn(vMin, vMax, niceStep(vMax - vMin));

// Oblique view from above (elevation 28°, azimuth 55°), orthographic: x ahead, y left, z up
const ELEV = (28 * Math.PI) / 180;
const AZIM = (55 * Math.PI) / 180;
const project = (x, y, z) => [
  x * Math.cos(AZIM) + y * Math.sin(AZIM),
  (-x * Math.sin(AZIM) + y * Math.cos(AZIM)) * Math.sin(ELEV) + z * Math.cos(ELEV),
];
const P = (x, y, z) => {
  const [sx, sy] = project(x, y, z);
  return { x: sx, y: sy };
};
// the unit step on the screen (y down) that moves from `from` to `to`
const towards = (from, to) => {
  const [dx, dy] = [to.x - from.x, -(to.y - from.y)];
  const len = Math.hypot(dx, dy) || 1;
  return [dx / len, dy / len];
};
const GAP = null;

// Chart frame: margins fixed in px, so the plot area has a known size and one metre
// takes the same number of px on every axis
const [width, height] = [window.ANYPLOT_SIZE.width, window.ANYPLOT_SIZE.height];
const margin = { top: 56, right: 170, bottom: 96, left: 120 };
const plotW = width - margin.left - margin.right;
const plotH = height - margin.top - margin.bottom;
const corners = [xLo, xHi].flatMap((x) => [yLo, yHi].flatMap((y) => [zLo, zHi].map((z) => P(x, y, z))));
const [sxMin, sxMax] = [Math.min(...corners.map((c) => c.x)), Math.max(...corners.map((c) => c.x))];
const [syMin, syMax] = [Math.min(...corners.map((c) => c.y)), Math.max(...corners.map((c) => c.y))];
const scale = Math.min(plotW / (sxMax - sxMin), plotH / (syMax - syMin));
const [cx, cy] = [(sxMin + sxMax) / 2, (syMin + syMax) / 2];
const view = { x: [cx - plotW / scale / 2, cx + plotW / scale / 2], y: [cy - plotH / scale / 2, cy + plotH / scale / 2] };

// Floor, two back walls and their gridlines (one faint line series, paths split by gaps)
const gridPaths = [];
const addLine = (a, b) => gridPaths.push(a, b, { x: a.x, y: GAP });
xTicks.forEach((x) => {
  addLine(P(x, yLo, zLo), P(x, yHi, zLo));
  addLine(P(x, yHi, zLo), P(x, yHi, zHi));
});
yTicks.forEach((y) => {
  addLine(P(xLo, y, zLo), P(xHi, y, zLo));
  addLine(P(xLo, y, zLo), P(xLo, y, zHi));
});
zTicks.forEach((z) => {
  addLine(P(xLo, yLo, z), P(xLo, yHi, z));
  addLine(P(xLo, yHi, z), P(xHi, yHi, z));
});
const edgePaths = [];
const addEdge = (a, b) => edgePaths.push(a, b, { x: a.x, y: GAP });
addEdge(P(xLo, yLo, zLo), P(xHi, yLo, zLo));
addEdge(P(xHi, yLo, zLo), P(xHi, yHi, zLo));
addEdge(P(xHi, yHi, zLo), P(xLo, yHi, zLo));
addEdge(P(xLo, yHi, zLo), P(xLo, yLo, zLo));
[[xLo, yLo], [xLo, yHi], [xHi, yHi]].forEach(([x, y]) => addEdge(P(x, y, zLo), P(x, y, zHi)));
addEdge(P(xLo, yLo, zHi), P(xLo, yHi, zHi));
addEdge(P(xLo, yHi, zHi), P(xHi, yHi, zHi));

// Tick marks and tick labels sit outside the box; axis titles sit one step further out
const centre = P((xLo + xHi) / 2, (yLo + yHi) / 2, (zLo + zHi) / 2);
const TICK_PX = 7;
const tickMarks = [];
const labelPoints = [];
// outward screen direction of an axis edge: perpendicular to the edge, pointing away from the box centre
const outward = (a, b, mid) => {
  const [ex, ey] = towards(a, b);
  const [nx, ny] = [-ey, ex];
  const [px, py] = towards(centre, mid);
  return nx * px + ny * py >= 0 ? [nx, ny] : [-nx, -ny];
};
const edgeAxes = [
  { a: P(xLo, yLo, zLo), b: P(xHi, yLo, zLo), ticks: xTicks, at: (v) => P(v, yLo, zLo), title: AHEAD, titleAt: P((xLo + xHi) / 2, yLo, zLo) },
  { a: P(xHi, yLo, zLo), b: P(xHi, yHi, zLo), ticks: yTicks, at: (v) => P(xHi, v, zLo), title: LEFT, titleAt: P(xHi, (yLo + yHi) / 2, zLo) },
  { a: P(xLo, yLo, zLo), b: P(xLo, yLo, zHi), ticks: zTicks, at: (v) => P(xLo, yLo, v), title: HEIGHT, titleAt: P(xLo, yLo, (zLo + zHi) / 2) },
];
const titlePoints = [];
edgeAxes.forEach(({ a, b, ticks, at, title, titleAt }, k) => {
  const away = outward(a, b, titleAt);
  const vertical = k === 2;
  ticks.forEach((v) => {
    const p = at(v);
    const [ax, ay] = [p.x + (away[0] * TICK_PX) / scale, p.y - (away[1] * TICK_PX) / scale];
    tickMarks.push(p, { x: ax, y: ay }, { x: p.x, y: GAP });
    labelPoints.push({
      ...p,
      name: String(v),
      dataLabels: { x: away[0] * (vertical ? 22 : 24), y: away[1] * 22 + 1, align: "center", verticalAlign: "middle" },
    });
  });
  const [ex, ey] = towards(a, b);
  const angle = (Math.atan2(ey, ex) * 180) / Math.PI;
  titlePoints.push({
    ...titleAt,
    name: title,
    dataLabels: {
      x: away[0] * (vertical ? 62 : 70),
      y: away[1] * (vertical ? 62 : 70),
      rotation: vertical ? -90 : angle,
      align: "center",
      verticalAlign: "middle",
    },
  });
});

// The path: one short line per step, colored by its speed on the theme's marks ramp
// (the core bundle has no colorAxis, so each segment takes its own color)
const rampAt = (stops, v) => {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};
const speedShare = (v) => (v - vMin) / (vMax - vMin || 1);
// the time column is optional: a table without one just gets no time line on hover
const pathPoints = rows.map((d) => ({
  ...P(d[AHEAD], d[LEFT], d[HEIGHT]),
  custom: { time: d[TIME], speed: d[SPEED], ahead: d[AHEAD], left: d[LEFT], height: d[HEIGHT] },
}));
const segmentSeries = pathPoints.slice(1).map((p, i) => ({
  type: "line",
  data: [pathPoints[i], p],
  color: rampAt(t.seqMarks, speedShare((rows[i][SPEED] + rows[i + 1][SPEED]) / 2)),
  lineWidth: 3,
  linecap: "round",
  marker: { enabled: false },
  enableMouseTracking: false,
  showInLegend: false,
}));

// Start and End: dots on the path with names set clear of it and a thin leader line
const first = pathPoints[0];
const last = pathPoints[pathPoints.length - 1];
const markerFor = (v) => ({ enabled: true, symbol: "circle", radius: 7, fillColor: rampAt(t.seqMarks, speedShare(v)), lineColor: t.pageBg, lineWidth: 2 });
const START_LABEL = [-75, -35];
const END_LABEL = [-80, -50];
const leader = (p, [dx, dy]) => [p, { x: p.x + dx / scale, y: p.y - dy / scale }, { x: p.x, y: GAP }];
const endpointSeries = [
  {
    type: "line",
    data: [...leader(first, START_LABEL), ...leader(last, END_LABEL)],
    color: t.inkSoft,
    lineWidth: 1,
    marker: { enabled: false },
    enableMouseTracking: false,
    showInLegend: false,
  },
  {
    type: "scatter",
    data: [
      { ...first, name: "Start", marker: markerFor(rows[0][SPEED]) },
      { ...last, name: "End", marker: markerFor(rows[rows.length - 1][SPEED]) },
    ],
    enableMouseTracking: false,
    showInLegend: false,
    dataLabels: { enabled: false },
  },
  {
    type: "scatter",
    data: [
      { x: first.x + START_LABEL[0] / scale, y: first.y - START_LABEL[1] / scale, name: "Start" },
      { x: last.x + END_LABEL[0] / scale, y: last.y - END_LABEL[1] / scale, name: "End" },
    ],
    marker: { enabled: false },
    enableMouseTracking: false,
    showInLegend: false,
    dataLabels: {
      enabled: true,
      format: "{point.name}",
      align: "center",
      verticalAlign: "middle",
      style: { color: t.ink, fontSize: "16px", fontWeight: "600", textOutline: "none" },
    },
  },
];

const labelSeries = (points, style) => ({
  type: "scatter",
  data: points,
  marker: { enabled: false },
  enableMouseTracking: false,
  showInLegend: false,
  dataLabels: { enabled: true, format: "{point.name}", allowOverlap: true, crop: false, overflow: "allow", style },
});
const lineSeries = (points, color, lineWidth) => ({
  type: "line",
  data: points,
  color,
  lineWidth,
  marker: { enabled: false },
  enableMouseTracking: false,
  showInLegend: false,
  cropThreshold: Infinity,
  clip: false,
});

Highcharts.chart(
  "container",
  {
    palette: { colorScheme: t.theme },
    chart: {
      type: "line",
      backgroundColor: "transparent",
      animation: false,
      style: { fontFamily: "inherit" },
      marginTop: margin.top,
      marginRight: margin.right,
      marginBottom: margin.bottom,
      marginLeft: margin.left,
    },
    credits: { enabled: false },
    title: {
      // 75 characters: the 22px default scaled by 67/75 (prompts/plot-generator.md)
      text: "Boomerang Throw · line-3d-trajectory · javascript · highcharts · anyplot.ai",
      style: { color: t.ink, fontSize: "20px", fontWeight: "600" },
    },
    xAxis: { visible: false, min: view.x[0], max: view.x[1], startOnTick: false, endOnTick: false },
    yAxis: { visible: false, min: view.y[0], max: view.y[1], startOnTick: false, endOnTick: false, title: { text: null } },
    legend: { enabled: false },
    tooltip: {
      backgroundColor: t.elevatedBg,
      borderColor: t.inkSoft,
      borderRadius: 4,
      style: { color: t.ink, fontSize: "14px" },
      useHTML: false,
      formatter() {
        const c = this.point.custom;
        return `${Number.isFinite(c.time) ? `<b>t = ${c.time.toFixed(1)} s</b><br/>` : ""}Speed: ${c.speed.toFixed(1)} m/s<br/>Ahead: ${c.ahead.toFixed(1)} m<br/>Left: ${c.left.toFixed(1)} m<br/>Height: ${c.height.toFixed(1)} m`;
      },
    },
    plotOptions: {
      series: { animation: false, states: { inactive: { opacity: 1 }, hover: { lineWidthPlus: 0, halo: { size: 0 } } } },
    },
    series: [
      lineSeries(gridPaths, t.grid, 1),
      lineSeries(edgePaths, t.inkSoft, 1.4),
      lineSeries(tickMarks, t.inkSoft, 1.4),
      ...segmentSeries,
      ...endpointSeries,
      labelSeries(labelPoints, { color: t.inkSoft, fontSize: "14px", fontWeight: "400", textOutline: "none" }),
      labelSeries(titlePoints, { color: t.ink, fontSize: "16px", fontWeight: "600", textOutline: "none" }),
      {
        type: "scatter",
        name: "Throw",
        data: pathPoints,
        marker: { enabled: false, states: { hover: { enabled: true, radius: 6, fillColor: t.ink, lineColor: t.pageBg, lineWidth: 2 } } },
        stickyTracking: true,
        showInLegend: false,
      },
    ],
  },
  (chart) => {
    // Color bar for the speed, drawn beside the plot with the same ramp as the path
    const barW = 22;
    const barH = Math.min(300, chart.plotHeight * 0.7);
    const barX = chart.plotLeft + chart.plotWidth + 62;
    const barY = chart.plotTop + (chart.plotHeight - barH) / 2;
    const text = (str, x, y, size, color, weight, anchor) =>
      chart.renderer.text(str, x, y).css({ color, fontSize: size, fontWeight: weight }).attr({ align: anchor, zIndex: 6 }).add();
    chart.renderer
      .rect(barX, barY, barW, barH)
      .attr({ fill: { linearGradient: { x1: 0, y1: 1, x2: 0, y2: 0 }, stops: t.seqMarks }, stroke: t.inkSoft, "stroke-width": 1, zIndex: 5 })
      .add();
    vTicks.forEach((v) => {
      const y = barY + barH * (1 - speedShare(v));
      chart.renderer.path(["M", barX + barW, y, "L", barX + barW + 6, y]).attr({ stroke: t.inkSoft, "stroke-width": 1.4, zIndex: 6 }).add();
      text(String(v), barX + barW + 12, y + 5, "14px", t.inkSoft, "400", "left");
    });
    text(SPEED, barX + barW / 2, barY - 16, "16px", t.ink, "600", "center");
  },
);
