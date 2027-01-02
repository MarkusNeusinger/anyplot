// anyplot.ai
// streamline-basic: Basic Streamline Plot
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Updated: 2027-01-02

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const EAST = "Distance East (km)"; // role: x
const NORTH = "Distance North (km)"; // role: y
const FLOW_U = "Eastward velocity"; // role: u
const FLOW_V = "Northward velocity"; // role: v

// Data: replace this block with your own grid, one object per grid point
// A counter-rotating vortex pair in a uniform eastward wind: superposed
// point-vortex velocity, softened near each core to avoid the 1/r singularity.
const AMBIENT_WIND = 1.6;
const VORTICES = [
  { x: -2, y: 0, strength: 6 },
  { x: 2, y: 0, strength: -6 },
];
const gridPoint = (gx, gy) => {
  let u = AMBIENT_WIND;
  let v = 0;
  for (const vortex of VORTICES) {
    const dx = gx - vortex.x;
    const dy = gy - vortex.y;
    const rSquared = Math.max(dx * dx + dy * dy, 0.05);
    u += (-vortex.strength * dy) / (2 * Math.PI * rSquared);
    v += (vortex.strength * dx) / (2 * Math.PI * rSquared);
  }
  return { [EAST]: gx, [NORTH]: gy, [FLOW_U]: u, [FLOW_V]: v };
};
const data = Array.from({ length: 101 }, (_, i) =>
  Array.from({ length: 57 }, (_, j) => gridPoint(-5 + i * 0.1, -2.8 + j * 0.1)),
).flat();

// Plot: reads only data and the constants above
const xs = [...new Set(data.map((d) => d[EAST]))].sort((a, b) => a - b);
const ys = [...new Set(data.map((d) => d[NORTH]))].sort((a, b) => a - b);
const X_MIN = xs[0];
const X_MAX = xs[xs.length - 1];
const Y_MIN = ys[0];
const Y_MAX = ys[ys.length - 1];
const DX = (X_MAX - X_MIN) / (xs.length - 1);
const DY = (Y_MAX - Y_MIN) / (ys.length - 1);

const gridU = ys.map(() => new Array(xs.length).fill(null));
const gridV = ys.map(() => new Array(xs.length).fill(null));
for (const d of data) {
  const col = Math.round((d[EAST] - X_MIN) / DX);
  const row = Math.round((d[NORTH] - Y_MIN) / DY);
  gridU[row][col] = d[FLOW_U];
  gridV[row][col] = d[FLOW_V];
}

// Bilinear interpolation of the gridded field; null outside the grid or on a gap
function velocityAt(x, y) {
  const fx = (x - X_MIN) / DX;
  const fy = (y - Y_MIN) / DY;
  if (!(fx >= 0 && fy >= 0 && fx <= xs.length - 1 && fy <= ys.length - 1)) return null;
  const c = Math.min(Math.floor(fx), xs.length - 2);
  const r = Math.min(Math.floor(fy), ys.length - 2);
  const wx = fx - c;
  const wy = fy - r;
  const mix = (grid) => {
    const corners = [grid[r][c], grid[r][c + 1], grid[r + 1][c], grid[r + 1][c + 1]];
    if (corners.some((value) => value == null)) return null;
    return (
      corners[0] * (1 - wx) * (1 - wy) +
      corners[1] * wx * (1 - wy) +
      corners[2] * (1 - wx) * wy +
      corners[3] * wx * wy
    );
  };
  const u = mix(gridU);
  const v = mix(gridV);
  return u == null || v == null ? null : [u, v];
}

// Unit flow direction: stepping along it moves a fixed arc length, so the points
// sit at even distances however fast the flow is
function directionAt(x, y) {
  const velocity = velocityAt(x, y);
  if (!velocity) return null;
  const speed = Math.hypot(velocity[0], velocity[1]);
  return speed > 1e-6 ? [velocity[0] / speed, velocity[1] / speed] : null;
}

// Trace one streamline by RK4 in arc length, integrating both ways from its seed
const STEP = 0.03;
const MAX_STEPS = 1500;
const MIN_LOOP_STEPS = 20;

function rk4Step(x, y, h) {
  const k1 = directionAt(x, y);
  const k2 = k1 && directionAt(x + (h * k1[0]) / 2, y + (h * k1[1]) / 2);
  const k3 = k2 && directionAt(x + (h * k2[0]) / 2, y + (h * k2[1]) / 2);
  const k4 = k3 && directionAt(x + h * k3[0], y + h * k3[1]);
  if (!k4) return null;
  return [
    x + (h * (k1[0] + 2 * k2[0] + 2 * k3[0] + k4[0])) / 6,
    y + (h * (k1[1] + 2 * k2[1] + 2 * k3[1] + k4[1])) / 6,
  ];
}

// Walks until the grid edge, and ends a closed loop by joining it to its seed
function traceHalf(x0, y0, h) {
  const path = [];
  let point = [x0, y0];
  for (let i = 0; i < MAX_STEPS && point; i += 1) {
    if (!directionAt(point[0], point[1])) break;
    if (i > MIN_LOOP_STEPS && Math.hypot(point[0] - x0, point[1] - y0) < STEP) {
      path.push([x0, y0]);
      break;
    }
    path.push(point);
    point = rk4Step(point[0], point[1], h);
  }
  return path;
}

// Seeds: an upstream row across the full inflow edge, plus nested rings inside the
// recirculation of each vortex; every line is traced from its seed, so the
// deflection and the closed loops emerge from the field.
const SEED_COUNT = 13;
const seedMargin = 0.07 * (Y_MAX - Y_MIN);
const upstreamSeeds = Array.from({ length: SEED_COUNT }, (_, i) => [
  X_MIN + 8 * DX,
  Y_MIN + seedMargin + (i * (Y_MAX - Y_MIN - 2 * seedMargin)) / (SEED_COUNT - 1),
]);
const RING_OFFSETS = [0.15, 0.32, 0.5];
// Vortex cores are where the vorticity dv/dx - du/dy peaks, one of each sign
const vorticity = data.map((d) => {
  const col = Math.round((d[EAST] - X_MIN) / DX);
  const row = Math.round((d[NORTH] - Y_MIN) / DY);
  if (col < 1 || row < 1 || col > xs.length - 2 || row > ys.length - 2) return 0;
  return (gridV[row][col + 1] - gridV[row][col - 1]) / (2 * DX) - (gridU[row + 1][col] - gridU[row - 1][col]) / (2 * DY);
});
// (a softened core is a plateau, so the core is the centroid of its cells above 90% of the peak)
const cores = [Math.max(...vorticity), Math.min(...vorticity)].map((extreme) => {
  const cells = data.filter((_, i) => vorticity[i] * Math.sign(extreme) >= 0.9 * Math.abs(extreme));
  const mean = (key) => cells.reduce((sum, d) => sum + d[key], 0) / cells.length;
  return { x: mean(EAST), y: mean(NORTH), sign: Math.sign(extreme) };
});
const ringSeeds = cores.flatMap((core) => RING_OFFSETS.map((offset) => [core.x, core.y + core.sign * offset]));

const streamlines = [...upstreamSeeds, ...ringSeeds]
  .map(([sx, sy]) => {
    const forward = traceHalf(sx, sy, STEP);
    const closed = forward.length > 1 && forward[forward.length - 1][0] === sx && forward[forward.length - 1][1] === sy;
    const backward = closed ? [] : traceHalf(sx, sy, -STEP);
    const points = backward.reverse().concat(forward.slice(backward.length ? 1 : 0));
    const speeds = points.map(([px, py]) => Math.hypot(...velocityAt(px, py)));
    const meanSpeed = speeds.reduce((sum, speed) => sum + speed, 0) / speeds.length;
    return { points, meanSpeed };
  })
  .filter((line) => line.points.length > 4);

// Color bar range: round speed values around the lines' mean speeds
const BAR_TICK = 0.5;
const speedLo = Math.floor(Math.min(...streamlines.map((line) => line.meanSpeed)) / BAR_TICK) * BAR_TICK;
const speedHi = Math.ceil(Math.max(...streamlines.map((line) => line.meanSpeed)) / BAR_TICK) * BAR_TICK;
const barTicks = Array.from(
  { length: Math.round((speedHi - speedLo) / BAR_TICK) + 1 },
  (_, i) => speedLo + i * BAR_TICK,
);

// Imprint sequential ramp for marks (speed → color), interpolated between its stops
function rampColor(ratio) {
  const stops = t.seqMarks;
  let k = 1;
  while (k < stops.length - 1 && ratio > stops[k][0]) k += 1;
  const [p0, hexA] = stops[k - 1];
  const [p1, hexB] = stops[k];
  const mix = Math.min(Math.max((ratio - p0) / (p1 - p0), 0), 1);
  const a = parseInt(hexA.slice(1), 16);
  const b = parseInt(hexB.slice(1), 16);
  const channel = (shift) =>
    Math.round(((a >> shift) & 255) + (((b >> shift) & 255) - ((a >> shift) & 255)) * mix);
  return `rgb(${channel(16)}, ${channel(8)}, ${channel(0)})`;
}

// A scatter series with lineWidth draws segments in data order; line/spline
// would sort by x and scramble paths that loop around the vortex cores.
const streamlineSeries = streamlines.map((line, index) => {
  const ratio = (line.meanSpeed - speedLo) / (speedHi - speedLo);
  return {
    type: "scatter",
    name: `Streamline ${index + 1}`,
    data: line.points,
    color: rampColor(ratio),
    lineWidth: 1.8 + ratio * 1.6,
    meanSpeed: line.meanSpeed,
    marker: { enabled: false, states: { hover: { enabled: true, radius: 4, lineWidth: 1 } } },
    showInLegend: false,
  };
});

// The core bundle has no colorAxis, so the color bar is drawn with the renderer
const BAR_TITLE = "Mean speed of the line (m/s)";
function drawColorBar(chart) {
  const { renderer, plotLeft, plotTop, plotWidth, plotHeight } = chart;
  const barX = plotLeft + plotWidth + 36;
  const barW = 22;
  const barH = plotHeight * 0.8;
  const barY = plotTop + (plotHeight - barH) / 2;
  if (chart.colorBar) chart.colorBar.destroy();
  const group = renderer.g("color-bar").attr({ zIndex: 5 }).add();
  chart.colorBar = group;
  renderer
    .rect(barX, barY, barW, barH)
    .attr({
      fill: { linearGradient: { x1: 0, y1: 1, x2: 0, y2: 0 }, stops: t.seqMarks },
      stroke: t.inkSoft,
      "stroke-width": 1,
    })
    .add(group);
  for (const tick of barTicks) {
    const ty = barY + barH * (1 - (tick - speedLo) / (speedHi - speedLo));
    renderer.path(["M", barX + barW, ty, "L", barX + barW + 5, ty]).attr({ stroke: t.inkSoft, "stroke-width": 1 }).add(group);
    renderer
      .text(tick.toFixed(1), barX + barW + 9, ty + 5)
      .css({ color: t.inkSoft, fontSize: "14px" })
      .add(group);
  }
  renderer
    .text(BAR_TITLE, barX + barW / 2, barY - 16)
    .attr({ align: "center" })
    .css({ color: t.inkSoft, fontSize: "14px" })
    .add(group);
}

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    marginRight: 150,
    events: { render() { drawColorBar(this); } },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "streamline-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: "Streamlines around a counter-rotating vortex pair · color and thickness show the mean speed of each line (m/s)",
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: {
    title: { text: EAST, style: { color: t.inkSoft, fontSize: "16px" } },
    min: X_MIN,
    max: X_MAX,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  yAxis: {
    title: { text: NORTH, style: { color: t.inkSoft, fontSize: "16px" } },
    min: Y_MIN,
    max: Y_MAX,
    startOnTick: false,
    endOnTick: false,
    gridLineColor: t.grid,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  legend: { enabled: false },
  tooltip: {
    backgroundColor: t.elevatedBg,
    borderColor: t.inkSoft,
    style: { color: t.ink, fontSize: "13px" },
    formatter() {
      return `<b>${this.series.name}</b><br/>mean speed ${this.series.userOptions.meanSpeed.toFixed(2)} m/s<br/>(${this.x.toFixed(2)}, ${this.y.toFixed(2)}) km`;
    },
  },
  plotOptions: {
    series: { animation: false, marker: { enabled: false }, cropThreshold: Infinity, findNearestPointBy: "xy" },
  },
  series: streamlineSeries,
});
