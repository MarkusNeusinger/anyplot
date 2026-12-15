// anyplot.ai
// streamline-basic: Basic Streamline Plot
// Library: chartjs 4.4.7 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-09

//# anyplot-orientation: landscape
const THEME = window.ANYPLOT_THEME || "light";
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const X = "x position (cylinder radii)"; // role: x
const Y = "y position (cylinder radii)"; // role: y
const U = "u"; // role: u
const V = "v"; // role: v

// Data: replace this block with your own grid, one record per grid point.
// Sample: potential flow past a unit cylinder (uniform stream plus a doublet);
// points inside the cylinder carry no velocity (null).
const data = Array.from({ length: 129 * 73 }, (_, k) => {
  const x = -3.2 + Math.floor(k / 73) * 0.05;
  const y = -1.8 + (k % 73) * 0.05;
  const r2 = x * x + y * y;
  const inside = r2 < 1;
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
const X_MIN = xs[0];
const X_MAX = xs[xs.length - 1];
const Y_MIN = ys[0];
const Y_MAX = ys[ys.length - 1];
const DX = xs[1] - xs[0];
const DY = ys[1] - ys[0];

const grid = ys.map(() => xs.map(() => null));
data.forEach((d) => {
  grid[Math.round((d[Y] - Y_MIN) / DY)][Math.round((d[X] - X_MIN) / DX)] = d;
});

// Bilinear interpolation of the field; null when a corner has no velocity
function velocity(x, y) {
  const fi = (x - X_MIN) / DX;
  const fj = (y - Y_MIN) / DY;
  const i = Math.min(xs.length - 2, Math.max(0, Math.floor(fi)));
  const j = Math.min(ys.length - 2, Math.max(0, Math.floor(fj)));
  const cells = [grid[j][i], grid[j][i + 1], grid[j + 1][i], grid[j + 1][i + 1]];
  if (cells.some((c) => c == null || c[U] == null || c[V] == null)) return null;
  const a = fi - i;
  const b = fj - j;
  const mix = (key) => (cells[0][key] * (1 - a) + cells[1][key] * a) * (1 - b) + (cells[2][key] * (1 - a) + cells[3][key] * a) * b;
  return [mix(U), mix(V)];
}

function rk4Step(x, y, dt) {
  const k1 = velocity(x, y);
  if (!k1) return null;
  const k2 = velocity(x + (dt / 2) * k1[0], y + (dt / 2) * k1[1]);
  if (!k2) return null;
  const k3 = velocity(x + (dt / 2) * k2[0], y + (dt / 2) * k2[1]);
  if (!k3) return null;
  const k4 = velocity(x + dt * k3[0], y + dt * k3[1]);
  if (!k4) return null;
  return {
    x: x + (dt / 6) * (k1[0] + 2 * k2[0] + 2 * k3[0] + k4[0]),
    y: y + (dt / 6) * (k1[1] + 2 * k2[1] + 2 * k3[1] + k4[1]),
    speed: Math.hypot(k1[0], k1[1]),
  };
}

// Trace one streamline downstream from the left edge at height y0
const DT = 0.04;
function traceStreamline(y0) {
  let x = X_MIN;
  let y = y0;
  const points = [{ x, y }];
  const speeds = [];
  for (let step = 0; step < 400; step += 1) {
    const next = rk4Step(x, y, DT);
    if (!next || next.x > X_MAX || next.y < Y_MIN || next.y > Y_MAX) break;
    speeds.push(next.speed);
    x = next.x;
    y = next.y;
    points.push({ x, y });
  }
  return { points, avgSpeed: speeds.reduce((a, b) => a + b, 0) / speeds.length };
}

// Evenly spaced seed heights across the domain; the centre line is skipped
// because it runs into the stagnation point on the cylinder.
const N_SEEDS = 18;
const seeds = Array.from({ length: N_SEEDS }, (_, k) => Y_MIN + ((k + 0.5) * (Y_MAX - Y_MIN)) / N_SEEDS);
const streamlines = seeds.map(traceStreamline);
const minSpeed = Math.min(...streamlines.map((s) => s.avgSpeed));
const maxSpeed = Math.max(...streamlines.map((s) => s.avgSpeed));
const speedRatio = (v) => (maxSpeed > minSpeed ? (v - minSpeed) / (maxSpeed - minSpeed) : 0);

// The color at v (0..1) along [position, hex] stops, blended linearly in sRGB
const rampAt = (stops, v) => {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};

const datasets = streamlines.map(({ points, avgSpeed }) => ({
  label: "Streamline",
  data: points,
  borderColor: rampAt(t.seqMarks, speedRatio(avgSpeed)),
  borderWidth: 2 + 1.5 * speedRatio(avgSpeed),
  pointRadius: 0,
  fill: false,
  tension: 0,
}));

// Color bar naming the encoding, painted in the right margin of the chart
const COLORBAR_LABEL = "Mean speed |u| (free stream = 1)";
const colorBar = {
  id: "colorBar",
  afterDraw(chart) {
    const { ctx, chartArea } = chart;
    const barX = chartArea.right + 36;
    const barW = 22;
    const top = chartArea.top + 40;
    const bottom = chartArea.bottom - 40;
    const gradient = ctx.createLinearGradient(0, bottom, 0, top);
    t.seqMarks.forEach(([p, hex]) => gradient.addColorStop(p, hex));
    ctx.save();
    ctx.fillStyle = gradient;
    ctx.fillRect(barX, top, barW, bottom - top);
    ctx.strokeStyle = t.inkSoft;
    ctx.lineWidth = 1;
    ctx.strokeRect(barX, top, barW, bottom - top);
    ctx.fillStyle = t.inkSoft;
    ctx.font = "14px sans-serif";
    ctx.textAlign = "left";
    ctx.textBaseline = "middle";
    ctx.fillText(maxSpeed.toFixed(2), barX + barW + 8, top);
    ctx.fillText(minSpeed.toFixed(2), barX + barW + 8, bottom);
    ctx.translate(barX + barW + 76, (top + bottom) / 2);
    ctx.rotate(-Math.PI / 2);
    ctx.fillStyle = t.ink;
    ctx.font = "16px sans-serif";
    ctx.textAlign = "center";
    ctx.fillText(COLORBAR_LABEL, 0, 0);
    ctx.restore();
  },
};

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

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
    layout: { padding: { right: 160 } },
    plugins: {
      title: { display: true, text: title, color: t.ink, font: { size: titleFontSize } },
      legend: { display: false },
      tooltip: { enabled: false },
    },
    scales: {
      x: {
        type: "linear",
        min: X_MIN,
        max: X_MAX,
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
        title: { display: true, text: X, color: t.ink, font: { size: 16 } },
      },
      y: {
        type: "linear",
        min: Y_MIN,
        max: Y_MAX,
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
        title: { display: true, text: Y, color: t.ink, font: { size: 16 } },
      },
    },
  },
});
