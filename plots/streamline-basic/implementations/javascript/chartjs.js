// anyplot.ai
// streamline-basic: Basic Streamline Plot
// Library: chartjs 4.4.7 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-09

//# anyplot-orientation: landscape
const THEME = window.ANYPLOT_THEME || "light";
const t = window.ANYPLOT_TOKENS;

// Constants
const DT = 0.04; // integration step of the streamline tracer
const MAX_STEPS = 400;
const SEEDS = 18; // streamlines, seeded evenly across the height of the grid

// Columns: set these to your data's column names
const X = "x position (cylinder radii)"; // role: x
const Y = "y position (cylinder radii)"; // role: y
const U = "u, horizontal velocity (free-stream units)"; // role: u
const V = "v, vertical velocity (free-stream units)"; // role: v
const SPEED = "Mean speed (free-stream units)";

// Data: replace this block with your own grid, one record per grid point.
// Potential flow past a unit circular cylinder in a uniform stream of speed 1;
// the analytic field continues smoothly just inside the surface, so cells next to it interpolate;
// only the singular core has no velocity.
const data = Array.from({ length: 129 * 73 }, (_, k) => {
  const x = -3.2 + 0.05 * Math.floor(k / 73);
  const y = -1.8 + 0.05 * (k % 73);
  const r2 = x * x + y * y;
  const inside = r2 < 0.25;
  return {
    [X]: Math.round(x * 100) / 100,
    [Y]: Math.round(y * 100) / 100,
    [U]: inside ? null : 1 - (x * x - y * y) / (r2 * r2),
    [V]: inside ? null : (-2 * x * y) / (r2 * r2),
  };
});

// Plot: reads only data and the constants above
const xs = [...new Set(data.map((d) => d[X]))].sort((a, b) => a - b);
const ys = [...new Set(data.map((d) => d[Y]))].sort((a, b) => a - b);
const xIndex = new Map(xs.map((x, i) => [x, i]));
const yIndex = new Map(ys.map((y, j) => [y, j]));
const field = ys.map(() => xs.map(() => null));
data.forEach((d) => {
  if (d[U] != null && d[V] != null) field[yIndex.get(d[Y])][xIndex.get(d[X])] = [d[U], d[V]];
});

const xMin = xs[0];
const xMax = xs[xs.length - 1];
const yMin = ys[0];
const yMax = ys[ys.length - 1];

// Bilinear interpolation of the gridded field; null outside the grid or next to a missing cell
function velocity(x, y) {
  if (x < xMin || x > xMax || y < yMin || y > yMax) return null;
  const nextX = xs.findIndex((v) => v > x);
  const nextY = ys.findIndex((v) => v > y);
  const ii = nextX < 0 ? xs.length - 2 : Math.max(0, nextX - 1);
  const jj = nextY < 0 ? ys.length - 2 : Math.max(0, nextY - 1);
  const corners = [field[jj][ii], field[jj][ii + 1], field[jj + 1][ii], field[jj + 1][ii + 1]];
  if (corners.some((c) => c == null)) return null;
  const fx = (x - xs[ii]) / (xs[ii + 1] - xs[ii]);
  const fy = (y - ys[jj]) / (ys[jj + 1] - ys[jj]);
  return [0, 1].map((k) => {
    const bottom = corners[0][k] * (1 - fx) + corners[1][k] * fx;
    const top = corners[2][k] * (1 - fx) + corners[3][k] * fx;
    return bottom * (1 - fy) + top * fy;
  });
}

function rk4Step(x, y, dt) {
  const k1 = velocity(x, y);
  const k2 = k1 && velocity(x + (dt / 2) * k1[0], y + (dt / 2) * k1[1]);
  const k3 = k2 && velocity(x + (dt / 2) * k2[0], y + (dt / 2) * k2[1]);
  const k4 = k3 && velocity(x + dt * k3[0], y + dt * k3[1]);
  if (!k4) return null;
  return {
    x: x + (dt / 6) * (k1[0] + 2 * k2[0] + 2 * k3[0] + k4[0]),
    y: y + (dt / 6) * (k1[1] + 2 * k2[1] + 2 * k3[1] + k4[1]),
    speed: Math.hypot(k1[0], k1[1]),
  };
}

// Trace one streamline downstream from the left edge of the grid
function traceStreamline(y0) {
  let x = xMin;
  let y = y0;
  const points = [{ x, y }];
  const speeds = [];
  for (let step = 0; step < MAX_STEPS; step += 1) {
    const next = rk4Step(x, y, DT);
    if (!next) break;
    speeds.push(next.speed);
    x = next.x;
    y = next.y;
    points.push({ x, y });
  }
  const avgSpeed = speeds.length ? speeds.reduce((a, b) => a + b, 0) / speeds.length : null;
  return { points, avgSpeed };
}

// Seed heights are symmetric about y = 0 and skip it: that streamline runs into the obstacle
const seedSpan = (yMax * (SEEDS - 1)) / SEEDS;
const seeds = Array.from({ length: SEEDS }, (_, i) => -seedSpan + (2 * seedSpan * i) / (SEEDS - 1));
const streamlines = seeds.map(traceStreamline).filter((s) => s.avgSpeed != null);

const speeds = streamlines.map((s) => s.avgSpeed);
const minSpeed = Math.min(...speeds);
const maxSpeed = Math.max(...speeds);
const speedRatio = (s) => (maxSpeed > minSpeed ? (s - minSpeed) / (maxSpeed - minSpeed) : 0);

// The color at v (0..1) along [position, hex] stops, blended linearly in sRGB
const rampAt = (stops, v) => {
  if (!Number.isFinite(v)) return "transparent";
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};

const datasets = streamlines.map(({ points, avgSpeed }) => ({
  label: SPEED,
  data: points,
  borderColor: rampAt(t.seqMarks, speedRatio(avgSpeed)),
  borderWidth: 2 + 1.5 * speedRatio(avgSpeed),
  pointRadius: 0,
  fill: false,
  tension: 0,
}));

// Color bar: Chart.js has no color scale, so a small plugin paints it beside the plot
const colorBar = {
  id: "speedColorBar",
  afterDraw(chart) {
    const { ctx, chartArea } = chart;
    const barW = 26;
    const left = chartArea.right + 36;
    const top = chartArea.top + chartArea.height * 0.15;
    const height = chartArea.height * 0.7;
    const gradient = ctx.createLinearGradient(0, top + height, 0, top);
    t.seqMarks.forEach(([p, c]) => gradient.addColorStop(p, c));
    ctx.save();
    ctx.fillStyle = gradient;
    ctx.fillRect(left, top, barW, height);
    ctx.strokeStyle = t.inkSoft;
    ctx.lineWidth = 1;
    ctx.strokeRect(left, top, barW, height);
    ctx.fillStyle = t.inkSoft;
    ctx.font = "14px sans-serif";
    ctx.textAlign = "left";
    ctx.textBaseline = "middle";
    ctx.fillText(maxSpeed.toFixed(2), left + barW + 8, top);
    ctx.fillText(minSpeed.toFixed(2), left + barW + 8, top + height);
    ctx.fillStyle = t.ink;
    ctx.font = "16px sans-serif";
    ctx.translate(left + barW + 62, top + height / 2);
    ctx.rotate(Math.PI / 2);
    ctx.textAlign = "center";
    ctx.fillText(SPEED, 0, 0);
    ctx.restore();
  },
};

// Mount
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// Chart
const title = "Flow Around a Cylinder · streamline-basic · javascript · chartjs · anyplot.ai";
const titleFontSize = Math.max(14, Math.round(22 * (title.length > 67 ? 67 / title.length : 1)));

new Chart(canvas, {
  type: "line",
  data: { datasets },
  plugins: [colorBar],
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { right: 130 } },
    plugins: {
      title: { display: true, text: title, color: t.ink, font: { size: titleFontSize } },
      legend: { display: false },
      tooltip: { enabled: false },
    },
    scales: {
      x: {
        type: "linear",
        min: xMin,
        max: xMax,
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
        title: { display: true, text: X, color: t.ink, font: { size: 16 } },
      },
      y: {
        type: "linear",
        min: yMin,
        max: yMax,
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
        title: { display: true, text: Y, color: t.ink, font: { size: 16 } },
      },
    },
  },
});
