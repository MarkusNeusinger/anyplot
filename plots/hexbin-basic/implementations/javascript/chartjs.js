// anyplot.ai
// hexbin-basic: Basic Hexbin Plot
// Library: chartjs 4.4.7 | JavaScript 22.23.2
// Quality: pending | Created: 2026-08-25

const t = window.ANYPLOT_TOKENS;

// Seeded generator: the browser has no seeded Math.random (LCG + Box-Muller)
function makeRng(seed) {
  let s = seed >>> 0;
  return function rng() {
    s = (s * 1664525 + 1013904223) >>> 0;
    return s / 4294967296;
  };
}

// Columns: set these to your data's column names
const EAST = "Distance East of Downtown (km)"; // role: x
const NORTH = "Distance North of Downtown (km)"; // role: y

// Data: simulated GPS pings around a city center, clustered by land use
const rng = makeRng(42);
const gaussian = () => Math.sqrt(-2 * Math.log(Math.max(rng(), 1e-9))) * Math.cos(2 * Math.PI * rng());
const CLUSTERS = [
  { n: 2600, cx: 0.0, cy: 0.0, sx: 3.2, sy: 2.4 }, // downtown core
  { n: 1500, cx: 5.5, cy: 3.2, sx: 1.6, sy: 1.3 }, // business park
  { n: 1200, cx: -4.5, cy: -5.5, sx: 1.9, sy: 1.4 }, // airport corridor
  { n: 700, cx: 7.2, cy: -3.8, sx: 1.1, sy: 0.9 }, // suburban mall
];
const data = CLUSTERS.flatMap((c) =>
  Array.from({ length: c.n }, () => ({ [EAST]: c.cx + gaussian() * c.sx, [NORTH]: c.cy + gaussian() * c.sy })),
);

// Plot: reads only data and the constants above
const xs = data.map((d) => d[EAST]).filter((v) => v != null);
const ys = data.map((d) => d[NORTH]).filter((v) => v != null);
const padX = (Math.max(...xs) - Math.min(...xs)) * 0.05;
const padY = (Math.max(...ys) - Math.min(...ys)) * 0.05;
const domain = {
  xMin: Math.min(...xs) - padX,
  xMax: Math.max(...xs) + padX,
  yMin: Math.min(...ys) - padY,
  yMax: Math.max(...ys) + padY,
};

// The color at v (0..1) along [position, hex] stops, blended linearly in sRGB
const rampAt = (stops, v) => {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};

// Hexagonal binning (pointy-top axial grid). Points are binned in pixel space
// with a fixed pixel radius, so every hexagon stays regular on screen whatever
// the data's x:y ratio is.
const GRIDSIZE = 24;
const HEX_ANGLES = [0, 1, 2, 3, 4, 5].map((i) => (Math.PI / 180) * (60 * i - 30));
let maxCount = 0;

// Plugin: bin the points and draw the aggregated hexagons (log-scaled color)
const hexbinPlugin = {
  id: "hexbinPlugin",
  afterDatasetsDraw(chart) {
    const { ctx, scales, chartArea } = chart;
    const size = (chartArea.right - chartArea.left) / GRIDSIZE / Math.sqrt(3);

    const bins = new Map();
    for (const d of data) {
      const px = scales.x.getPixelForValue(d[EAST]);
      const py = scales.y.getPixelForValue(d[NORTH]);
      const q = ((Math.sqrt(3) / 3) * px - py / 3) / size;
      const r = ((2 / 3) * py) / size;
      const s = -q - r;
      let rq = Math.round(q);
      let rr = Math.round(r);
      const rs = Math.round(s);
      const dq = Math.abs(rq - q);
      const dr = Math.abs(rr - r);
      const ds = Math.abs(rs - s);
      if (dq > dr && dq > ds) rq = -rr - rs;
      else if (dr > ds) rr = -rq - rs;
      const key = rq + "," + rr;
      bins.set(key, (bins.get(key) || 0) + 1);
    }
    maxCount = Math.max(...bins.values());

    ctx.save();
    for (const [key, count] of bins) {
      const [q, r] = key.split(",").map(Number);
      const cx = size * Math.sqrt(3) * (q + r / 2);
      const cy = size * 1.5 * r;
      ctx.beginPath();
      HEX_ANGLES.forEach((a, i) => {
        const vx = cx + size * Math.cos(a);
        const vy = cy + size * Math.sin(a);
        if (i === 0) ctx.moveTo(vx, vy);
        else ctx.lineTo(vx, vy);
      });
      ctx.closePath();
      ctx.fillStyle = rampAt(t.seqFields, Math.log1p(count) / Math.log1p(maxCount));
      ctx.fill();
      ctx.strokeStyle = t.pageBg;
      ctx.lineWidth = 1.5;
      ctx.stroke();
    }
    ctx.restore();
  },
};

// Plugin: density color bar (Chart.js has no built-in colorbar); its afterDraw
// runs after the hexbin pass of the same draw, so maxCount is current.
const colorbarPlugin = {
  id: "colorbarPlugin",
  afterDraw(chart) {
    const { ctx, chartArea } = chart;
    const barWidth = 28;
    const barX = chartArea.right + 34;
    const barTop = chartArea.top;
    const barHeight = chartArea.bottom - chartArea.top;

    const gradient = ctx.createLinearGradient(0, chartArea.bottom, 0, barTop);
    for (const [p, c] of t.seqFields) gradient.addColorStop(p, c);

    ctx.save();
    ctx.fillStyle = gradient;
    ctx.fillRect(barX, barTop, barWidth, barHeight);
    ctx.strokeStyle = t.inkSoft;
    ctx.lineWidth = 1;
    ctx.strokeRect(barX, barTop, barWidth, barHeight);

    ctx.fillStyle = t.inkSoft;
    ctx.font = "14px sans-serif";
    ctx.textAlign = "left";
    ctx.textBaseline = "middle";
    for (const frac of [0, 0.25, 0.5, 0.75, 1]) {
      const count = Math.round(Math.expm1(frac * Math.log1p(maxCount)));
      const py = chartArea.bottom - frac * barHeight;
      ctx.beginPath();
      ctx.moveTo(barX + barWidth, py);
      ctx.lineTo(barX + barWidth + 5, py);
      ctx.stroke();
      ctx.fillText(String(count), barX + barWidth + 9, py);
    }

    ctx.translate(barX + barWidth + 48, barTop + barHeight / 2);
    ctx.rotate(Math.PI / 2);
    ctx.textAlign = "center";
    ctx.textBaseline = "alphabetic";
    ctx.fillStyle = t.ink;
    ctx.font = "15px sans-serif";
    ctx.fillText("Points per bin (log scale)", 0, 0);
    ctx.restore();
  },
};

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// An empty scatter dataset supplies the axes; the plugins draw the bins
new Chart(canvas, {
  type: "scatter",
  data: { datasets: [{ data: [] }] },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { right: 150 } },
    plugins: {
      title: {
        display: true,
        text: "hexbin-basic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "500" },
      },
      legend: { display: false },
      tooltip: { enabled: false },
    },
    scales: {
      x: {
        type: "linear",
        min: domain.xMin,
        max: domain.xMax,
        title: { display: true, text: EAST, color: t.ink, font: { size: 16 } },
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
      },
      y: {
        type: "linear",
        min: domain.yMin,
        max: domain.yMax,
        title: { display: true, text: NORTH, color: t.ink, font: { size: 16 } },
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
      },
    },
  },
  plugins: [hexbinPlugin, colorbarPlugin],
});
