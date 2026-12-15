// anyplot.ai
// hexbin-basic: Basic Hexbin Plot
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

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
// Axis limits on round values (steps of 2 km) one step beyond the data
const STEP = 2;
const lo = (vs) => (Math.floor(Math.min(...vs) / STEP) - 1) * STEP;
const hi = (vs) => (Math.ceil(Math.max(...vs) / STEP) + 1) * STEP;
const domain = { xMin: lo(xs), xMax: hi(xs), yMin: lo(ys), yMax: hi(ys) };

// The color at v (0..1) along [position, hex] stops, blended linearly in sRGB
const rampAt = (stops, v) => {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};

// A hexagon marker image (pointy-top) that a scatter point can use as its pointStyle
const hexImage = (size, fill) => {
  const w = Math.sqrt(3) * size;
  const h = 2 * size;
  const pts = [0, 1, 2, 3, 4, 5]
    .map((i) => {
      const a = (Math.PI / 180) * (60 * i - 30);
      return `${(w / 2 + size * Math.cos(a)).toFixed(2)},${(h / 2 + size * Math.sin(a)).toFixed(2)}`;
    })
    .join(" ");
  const svg =
    `<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}"><polygon points="${pts}" ` +
    `fill="${fill}" stroke="${t.pageBg}" stroke-width="1.5" stroke-linejoin="round"/></svg>`;
  const img = new Image(w, h);
  img.src = "data:image/svg+xml;charset=utf-8," + encodeURIComponent(svg);
  return img;
};

// Density color bar (Chart.js has no built-in colorbar): a gradient strip with ticks at round counts
const colorbarPlugin = {
  id: "colorbarPlugin",
  afterDraw(chart) {
    const maxCount = chart.config.options.colorbarMax;
    if (!maxCount) return;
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
    for (const count of [1, 3, 10, 30, 100, 300, 1000].filter((c) => c <= maxCount)) {
      const py = chartArea.bottom - (Math.log1p(count) / Math.log1p(maxCount)) * barHeight;
      ctx.beginPath();
      ctx.moveTo(barX + barWidth, py);
      ctx.lineTo(barX + barWidth + 5, py);
      ctx.stroke();
      ctx.fillText(String(count), barX + barWidth + 9, py);
    }

    ctx.translate(barX + barWidth + 54, barTop + barHeight / 2);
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

// One scatter point per occupied bin, drawn by Chart.js with a hexagon pointStyle
const chart = new Chart(canvas, {
  type: "scatter",
  data: { datasets: [{ data: [], pointStyle: [], pointRadius: 1, pointHoverRadius: 1, clip: false }] },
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
        ticks: { color: t.inkSoft, font: { size: 14 }, stepSize: STEP },
        grid: { color: t.grid },
      },
      y: {
        type: "linear",
        min: domain.yMin,
        max: domain.yMax,
        title: { display: true, text: NORTH, color: t.ink, font: { size: 16 } },
        ticks: { color: t.inkSoft, font: { size: 14 }, stepSize: STEP },
        grid: { color: t.grid },
      },
    },
  },
  plugins: [colorbarPlugin],
});

// Hexagonal binning (pointy-top axial grid). Points are binned in pixel space
// with a fixed pixel radius, so every hexagon stays regular on screen whatever
// the data's x:y ratio is.
const GRIDSIZE = 24;
const { scales, chartArea } = chart;
const size = (chartArea.right - chartArea.left) / GRIDSIZE / Math.sqrt(3);
const bins = new Map();
for (const d of data) {
  const px = scales.x.getPixelForValue(d[EAST]) - chartArea.left;
  const py = scales.y.getPixelForValue(d[NORTH]) - chartArea.top;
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
const maxCount = Math.max(...bins.values());

const cells = [...bins].map(([key, count]) => {
  const [q, r] = key.split(",").map(Number);
  const px = chartArea.left + size * Math.sqrt(3) * (q + r / 2);
  const py = chartArea.top + size * 1.5 * r;
  const color = rampAt(t.seqFields, Math.log1p(count) / Math.log1p(maxCount));
  return { x: scales.x.getValueForPixel(px), y: scales.y.getValueForPixel(py), style: hexImage(size, color) };
});
Promise.all(cells.map((c) => c.style.decode())).then(() => {
  const ds = chart.data.datasets[0];
  ds.data = cells.map(({ x, y }) => ({ x, y }));
  ds.pointStyle = cells.map((c) => c.style);
  chart.options.colorbarMax = maxCount;
  chart.update();
});
