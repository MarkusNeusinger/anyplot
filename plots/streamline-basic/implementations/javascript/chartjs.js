// anyplot.ai
// streamline-basic: Basic Streamline Plot
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-16

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const X = "x position (cylinder radii)"; // role: x
const Y = "y position (cylinder radii)"; // role: y
const U = "Horizontal velocity u"; // role: u
const V = "Vertical velocity v"; // role: v

// Data: replace this block with your own grid, one record per grid point.
// Sample: potential flow past a circular cylinder of radius 1 in a free stream of speed 1.
const data = Array.from({ length: 129 * 73 }, (_, k) => {
  const x = -3.2 + Math.floor(k / 73) * 0.05;
  const y = -1.8 + (k % 73) * 0.05;
  const r2 = x * x + y * y;
  const degenerate = r2 < 1e-9;
  return {
    [X]: x,
    [Y]: y,
    [U]: degenerate ? 0 : 1 - (x * x - y * y) / (r2 * r2),
    [V]: degenerate ? 0 : (-2 * x * y) / (r2 * r2),
  };
});

// Plot: reads only data and the constants above
const xs = [...new Set(data.map((d) => d[X]))].sort((a, b) => a - b);
const ys = [...new Set(data.map((d) => d[Y]))].sort((a, b) => a - b);
const xMin = xs[0];
const xMax = xs[xs.length - 1];
const yMin = ys[0];
const yMax = ys[ys.length - 1];
const nx = xs.length;
const ny = ys.length;
const gridU = new Float64Array(nx * ny);
const gridV = new Float64Array(nx * ny);
const xIndex = new Map(xs.map((v, i) => [v, i]));
const yIndex = new Map(ys.map((v, i) => [v, i]));
data.forEach((d) => {
  const k = xIndex.get(d[X]) * ny + yIndex.get(d[Y]);
  gridU[k] = d[U];
  gridV[k] = d[V];
});

// Bilinear interpolation of the gridded field
function velocity(x, y) {
  const fx = ((x - xMin) / (xMax - xMin)) * (nx - 1);
  const fy = ((y - yMin) / (yMax - yMin)) * (ny - 1);
  const i = Math.min(nx - 2, Math.max(0, Math.floor(fx)));
  const j = Math.min(ny - 2, Math.max(0, Math.floor(fy)));
  const a = fx - i;
  const b = fy - j;
  const at = (g, p, q) => g[(i + p) * ny + j + q];
  const mix = (g) =>
    at(g, 0, 0) * (1 - a) * (1 - b) + at(g, 1, 0) * a * (1 - b) + at(g, 0, 1) * (1 - a) * b + at(g, 1, 1) * a * b;
  return [mix(gridU), mix(gridV)];
}

// RK4 step of arc length ds along the field direction
function rk4Step(x, y, ds) {
  const dir = (px, py) => {
    const [u, v] = velocity(px, py);
    const s = Math.hypot(u, v) || 1;
    return [u / s, v / s];
  };
  const [k1u, k1v] = dir(x, y);
  const [k2u, k2v] = dir(x + (ds / 2) * k1u, y + (ds / 2) * k1v);
  const [k3u, k3v] = dir(x + (ds / 2) * k2u, y + (ds / 2) * k2v);
  const [k4u, k4v] = dir(x + ds * k3u, y + ds * k3v);
  return {
    x: x + (ds / 6) * (k1u + 2 * k2u + 2 * k3u + k4u),
    y: y + (ds / 6) * (k1v + 2 * k2v + 2 * k3v + k4v),
  };
}

// Trace one streamline downstream from the left edge
const DS = 0.03;
function traceStreamline(y0) {
  let x = xMin;
  let y = y0;
  const points = [{ x, y }];
  const speeds = [Math.hypot(...velocity(x, y))];
  for (let step = 0; step < 4000; step += 1) {
    const next = rk4Step(x, y, DS);
    x = next.x;
    y = next.y;
    points.push({ x, y });
    speeds.push(Math.hypot(...velocity(x, y)));
    if (x >= xMax || y <= yMin || y >= yMax) break;
  }
  return { points, speeds };
}

// Seeds spread evenly across the domain height, never on y = 0 (the stagnation streamline)
const N_SEEDS = 18;
const seeds = Array.from({ length: N_SEEDS }, (_, i) => yMin + ((i + 0.5) * (yMax - yMin)) / N_SEEDS);
const streamlines = seeds.map(traceStreamline);
const allSpeeds = streamlines.flatMap((s) => s.speeds);
const lo = Math.min(...allSpeeds);
const hi = Math.max(...allSpeeds);
const share = (v) => (hi > lo ? (v - lo) / (hi - lo) : 0);

// Color at v (0..1) along [position, hex] stops, blended linearly in sRGB
const rampAt = (stops, v) => {
  if (!Number.isFinite(v)) return "transparent";
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};

// Each short segment takes the mean speed of its two end points: color and width follow the same value
const segmentShare = (ctx, speeds) => share((speeds[ctx.p0DataIndex] + speeds[ctx.p1DataIndex]) / 2);
const datasets = streamlines.map(({ points, speeds }) => ({
  label: "Streamline",
  data: points,
  speeds,
  borderColor: rampAt(t.seqMarks, share(speeds[0])),
  borderWidth: 2,
  borderCapStyle: "round",
  borderJoinStyle: "round",
  segment: {
    borderColor: (ctx) => rampAt(t.seqMarks, segmentShare(ctx, speeds)),
    borderWidth: (ctx) => 2 + 2 * segmentShare(ctx, speeds),
  },
  pointRadius: 0,
  pointHoverRadius: 3,
  fill: false,
  tension: 0,
}));

// Color bar to the right of the plot, naming the encoded speed
const colorBar = {
  id: "speedColorBar",
  afterDraw(chart) {
    const { ctx, chartArea, width } = chart;
    const barW = 26;
    const x0 = width - 110;
    const y0 = chartArea.top + 40;
    const barH = chartArea.bottom - chartArea.top - 80;
    const grad = ctx.createLinearGradient(0, y0 + barH, 0, y0);
    t.seqMarks.forEach(([p, c]) => grad.addColorStop(p, c));
    ctx.save();
    ctx.fillStyle = grad;
    ctx.fillRect(x0, y0, barW, barH);
    ctx.strokeStyle = t.inkSoft;
    ctx.lineWidth = 1;
    ctx.strokeRect(x0, y0, barW, barH);
    ctx.fillStyle = t.inkSoft;
    ctx.font = "14px sans-serif";
    ctx.textAlign = "left";
    ctx.textBaseline = "middle";
    const tickStep = 0.2;
    const firstTick = Math.ceil(lo / tickStep - 1e-9);
    const lastTick = Math.floor(hi / tickStep + 1e-9);
    for (let n = firstTick; n <= lastTick; n += 1) {
      const value = n * tickStep;
      const y = y0 + barH - ((value - lo) / (hi - lo)) * barH;
      ctx.fillRect(x0 + barW, y - 0.5, 5, 1);
      ctx.fillText(value.toFixed(1), x0 + barW + 9, y);
    }
    ctx.fillStyle = t.ink;
    ctx.font = "16px sans-serif";
    ctx.textAlign = "center";
    ctx.textBaseline = "bottom";
    ctx.fillText("Speed",x0 + barW / 2 + 10, y0 - 26);
    ctx.fillText("(free stream = 1)", x0 + barW / 2 + 10, y0 - 6);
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
    layout: { padding: { right: 130 } },
    plugins: {
      title: { display: true, text: title, color: t.ink, font: { size: titleFontSize } },
      legend: { display: false },
      tooltip: {
        callbacks: {
          title: () => "",
          label: (c) => `Speed ${c.dataset.speeds[c.dataIndex].toFixed(2)} (free stream = 1)`,
        },
      },
    },
    interaction: { mode: "nearest", intersect: false },
    scales: {
      x: {
        type: "linear",
        min: xMin,
        max: xMax,
        ticks: { color: t.inkSoft, font: { size: 14 }, stepSize: 1 },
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
