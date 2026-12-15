// anyplot.ai
// streamline-basic: Basic Streamline Plot
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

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

// Trace one streamline by RK4, integrating both ways from its seed
// Steps are arc lengths, so segments stay short where the flow is fast
const STEP = 0.03;
const MAX_STEPS = 700;

function unitVelocityAt(x, y) {
  const w = velocityAt(x, y);
  if (!w) return null;
  const speed = Math.hypot(w[0], w[1]);
  return speed > 0 ? [w[0] / speed, w[1] / speed] : null;
}

function rk4Step(x, y, h) {
  const k1 = unitVelocityAt(x, y);
  const k2 = k1 && unitVelocityAt(x + (h * k1[0]) / 2, y + (h * k1[1]) / 2);
  const k3 = k2 && unitVelocityAt(x + (h * k2[0]) / 2, y + (h * k2[1]) / 2);
  const k4 = k3 && unitVelocityAt(x + h * k3[0], y + h * k3[1]);
  if (!k4) return null;
  return [
    x + (h * (k1[0] + 2 * k2[0] + 2 * k3[0] + k4[0])) / 6,
    y + (h * (k1[1] + 2 * k2[1] + 2 * k3[1] + k4[1])) / 6,
  ];
}

function traceHalf(x0, y0, h) {
  const path = [];
  let point = [x0, y0];
  for (let i = 0; i < MAX_STEPS && point; i += 1) {
    if (!velocityAt(point[0], point[1])) break;
    path.push(point);
    point = rk4Step(point[0], point[1], h);
    // A closed loop around a vortex core ends where it meets its own start
    if (point && i > 20 && Math.hypot(point[0] - x0, point[1] - y0) < STEP) {
      path.push([x0, y0]);
      break;
    }
  }
  return path;
}

// Seeds: a column across the upstream edge plus short columns through each vortex
// core, so the swirl around every core is traced; each line is traced forward and
// backward, so the deflection emerges from the field.
const SEED_COUNT = 9;
const seedMargin = 0.07 * (Y_MAX - Y_MIN);
const CORE_OFFSETS = [-0.7, -0.45, -0.25, 0.25, 0.45, 0.7];
// Vortex cores are the grid points of strongest vorticity (dv/dx - du/dy), one per sign
const cores = [1, -1].map((sign) => {
  let best = { score: -Infinity, at: [X_MIN, Y_MIN] };
  for (let r = 1; r < ys.length - 1; r += 1) {
    for (let c = 1; c < xs.length - 1; c += 1) {
      const dvdx = (gridV[r][c + 1] - gridV[r][c - 1]) / (2 * DX);
      const dudy = (gridU[r + 1][c] - gridU[r - 1][c]) / (2 * DY);
      const score = sign * (dvdx - dudy);
      if (score > best.score) best = { score, at: [xs[c], ys[r]] };
    }
  }
  return best.at;
});
const seeds = [
  ...Array.from({ length: SEED_COUNT }, (_, i) => [
    X_MIN + 8 * DX,
    Y_MIN + seedMargin + (i * (Y_MAX - Y_MIN - 2 * seedMargin)) / (SEED_COUNT - 1),
  ]),
  ...cores.flatMap(([cx, cy]) => CORE_OFFSETS.map((offset) => [cx, cy + offset])),
];
const streamlines = seeds
  .map(([sx, sy]) => {
    const forward = traceHalf(sx, sy, STEP);
    const closed = forward.length > 21 && forward[forward.length - 1][0] === sx;
    const backward = closed ? [] : traceHalf(sx, sy, -STEP);
    const points = backward.reverse().concat(forward.slice(1));
    const speeds = points.map(([px, py]) => Math.hypot(...velocityAt(px, py)));
    const meanSpeed = speeds.reduce((sum, speed) => sum + speed, 0) / speeds.length;
    return { points, meanSpeed };
  })
  .filter((line) => line.points.length > 4);

const speedMin = Math.min(...streamlines.map((line) => line.meanSpeed));
const speedMax = Math.max(...streamlines.map((line) => line.meanSpeed));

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
  const ratio = speedMax > speedMin ? (line.meanSpeed - speedMin) / (speedMax - speedMin) : 0;
  return {
    type: "scatter",
    name: `Streamline ${index + 1}`,
    data: line.points,
    color: rampColor(ratio),
    lineWidth: 1.6 + ratio * 1.8,
    meanSpeed: line.meanSpeed,
    marker: { enabled: false, states: { hover: { enabled: true, radius: 5, lineWidth: 1 } } },
    showInLegend: false,
  };
});

// The core bundle has no colorAxis, so the legend is a stepped color key: five
// entries along the ramp, each named by the speed it stands for.
const KEY_STEPS = 5;
const legendKeySeries = Array.from({ length: KEY_STEPS }, (_, i) => {
  const ratio = i / (KEY_STEPS - 1);
  return {
    type: "scatter",
    name: (speedMin + ratio * (speedMax - speedMin)).toFixed(1),
    data: [],
    color: rampColor(ratio),
    marker: { enabled: true, radius: 7, symbol: "circle" },
  };
});

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "streamline-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: "Streamlines around a counter-rotating vortex pair · color and thickness encode each line's mean speed",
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
  legend: {
    title: { text: "Mean speed (km/h):", style: { color: t.inkSoft, fontSize: "14px", fontWeight: "400" } },
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  tooltip: {
    backgroundColor: t.elevatedBg,
    borderColor: t.inkSoft,
    style: { color: t.ink, fontSize: "13px" },
    formatter() {
      const speed = this.series.userOptions.meanSpeed;
      return speed === undefined
        ? false
        : `<b>${this.series.name}</b><br/>speed ≈ ${speed.toFixed(2)}<br/>(${this.x.toFixed(1)}, ${this.y.toFixed(1)}) km`;
    },
  },
  plotOptions: {
    series: { animation: false, marker: { enabled: false } },
  },
  series: [...legendKeySeries, ...streamlineSeries],
});
