// anyplot.ai
// histogram-2d: 2D Histogram Heatmap
// Library: chartjs 4.4.7 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-05

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const RETURN_A = "Asset A Daily Return (%)"; // role: x
const RETURN_B = "Asset B Daily Return (%)"; // role: y
const COUNT_LABEL = "Point count (log scale)";

// Constants
const N_BINS = 22;

// Data: replace this block with your own records, one object per row
function makeLcg(seed) {
  let state = seed >>> 0;
  return () => {
    state = (state * 1664525 + 1013904223) >>> 0;
    return state / 4294967296;
  };
}
const rand = makeLcg(42);
const randNormal = () => Math.sqrt(-2 * Math.log(Math.max(rand(), 1e-12))) * Math.cos(2 * Math.PI * rand());
const CORRELATION = 0.65;
const data = Array.from({ length: 6000 }, () => {
  const z1 = randNormal();
  const z2 = randNormal();
  return {
    [RETURN_A]: z1 * 1.4,
    [RETURN_B]: CORRELATION * z1 * 1.1 + Math.sqrt(1 - CORRELATION * CORRELATION) * z2 * 1.1,
  };
});

// Plot: bin the joint distribution on a regular grid
const xs = data.map((d) => d[RETURN_A]).filter((v) => v != null);
const ys = data.map((d) => d[RETURN_B]).filter((v) => v != null);
const xMin = Math.min(...xs);
const xMax = Math.max(...xs);
const yMin = Math.min(...ys);
const yMax = Math.max(...ys);
const binWidthX = (xMax - xMin) / N_BINS;
const binWidthY = (yMax - yMin) / N_BINS;

// counts[by][bx]
const counts = Array.from({ length: N_BINS }, () => new Array(N_BINS).fill(0));
for (const d of data) {
  if (d[RETURN_A] == null || d[RETURN_B] == null) continue;
  const bx = Math.min(N_BINS - 1, Math.floor((d[RETURN_A] - xMin) / binWidthX));
  const by = Math.min(N_BINS - 1, Math.floor((d[RETURN_B] - yMin) / binWidthY));
  counts[by][bx] += 1;
}
const maxCount = Math.max(...counts.flat());
const logMax = Math.log1p(maxCount);

// the color at v (0..1) along [position, hex] stops, blended linearly in sRGB
const rampAt = (stops, v) => {
  if (!Number.isFinite(v)) return "transparent";
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};

// One stacked bar dataset per y-bin row; every segment has height 1, so the
// bars tile the plot area as a regular grid. Empty bins stay transparent.
const datasets = counts.map((row, by) => ({
  data: row.map(() => 1),
  backgroundColor: row.map((c) => (c > 0 ? rampAt(t.seqFields, Math.log1p(c) / logMax) : "transparent")),
  borderWidth: 0,
  barPercentage: 1,
  categoryPercentage: 1,
}));
const xLabels = Array.from({ length: N_BINS }, (_, i) => (xMin + (i + 0.5) * binWidthX).toFixed(1));

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// Colorbar drawn beside the plot: gradient over the same ramp stops, ticks at round counts
const COLORBAR_WIDTH = 30;
const COLORBAR_OFFSET = 30;
const colorbarPlugin = {
  id: "densityColorbar",
  afterDraw(chart) {
    const { ctx, chartArea } = chart;
    const barX = chartArea.right + COLORBAR_OFFSET;
    const barH = chartArea.bottom - chartArea.top;
    const gradient = ctx.createLinearGradient(0, chartArea.bottom, 0, chartArea.top);
    for (const [p, hex] of t.seqFields) gradient.addColorStop(p, hex);
    ctx.save();
    ctx.fillStyle = gradient;
    ctx.fillRect(barX, chartArea.top, COLORBAR_WIDTH, barH);
    ctx.strokeStyle = t.inkSoft;
    ctx.lineWidth = 1;
    ctx.strokeRect(barX, chartArea.top, COLORBAR_WIDTH, barH);
    ctx.fillStyle = t.inkSoft;
    ctx.font = "14px sans-serif";
    ctx.textAlign = "left";
    ctx.textBaseline = "middle";
    const tickValues = [1, 3, 10, 30, 100, 300].filter((v) => v < maxCount * 0.9).concat(maxCount);
    for (const v of tickValues) {
      const y = chartArea.bottom - (Math.log1p(v) / logMax) * barH;
      ctx.fillRect(barX + COLORBAR_WIDTH, y - 0.5, 5, 1);
      ctx.fillText(String(v), barX + COLORBAR_WIDTH + 10, y);
    }
    ctx.translate(barX + COLORBAR_WIDTH + 62, chartArea.top + barH / 2);
    ctx.rotate(-Math.PI / 2);
    ctx.textAlign = "center";
    ctx.fillStyle = t.ink;
    ctx.font = "16px sans-serif";
    ctx.fillText(COUNT_LABEL, 0, 0);
    ctx.restore();
  },
};

new Chart(canvas, {
  type: "bar",
  data: { labels: xLabels, datasets },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { right: 150 } },
    plugins: {
      title: {
        display: true,
        text: "histogram-2d · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
      },
      legend: { display: false },
      tooltip: { enabled: false },
    },
    scales: {
      x: {
        stacked: true,
        grid: { display: false },
        border: { color: t.inkSoft },
        ticks: { color: t.inkSoft, font: { size: 14 }, maxRotation: 0, autoSkip: true, maxTicksLimit: 11 },
        title: { display: true, text: RETURN_A, color: t.ink, font: { size: 16 } },
      },
      y: {
        stacked: true,
        min: 0,
        max: N_BINS,
        grid: { display: false },
        border: { color: t.inkSoft },
        ticks: {
          color: t.inkSoft,
          font: { size: 14 },
          stepSize: 2,
          callback: (v) => (yMin + (v + 0) * binWidthY).toFixed(1),
        },
        title: { display: true, text: RETURN_B, color: t.ink, font: { size: 16 } },
      },
    },
  },
  plugins: [colorbarPlugin],
});
