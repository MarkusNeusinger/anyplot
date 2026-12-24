// anyplot.ai
// histogram-2d: 2D Histogram Heatmap
// Library: chartjs 4.6.1 | JavaScript 22.24.0
// Quality: pending | Updated: 2026-12-16

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const INDEX_A = "Broad Index Daily Return (%)"; // role: x
const INDEX_B = "Technology Index Daily Return (%)"; // role: y

// Data: correlated daily returns of two equity indices, seeded LCG
function makeLcg(seed) {
  let state = seed >>> 0;
  return () => {
    state = (state * 1664525 + 1013904223) >>> 0;
    return state / 4294967296;
  };
}
const rand = makeLcg(42);
const randNormal = () => Math.sqrt(-2 * Math.log(Math.max(rand(), 1e-12))) * Math.cos(2 * Math.PI * rand());

const data = Array.from({ length: 6000 }, () => {
  const z1 = randNormal();
  const z2 = randNormal();
  return { [INDEX_A]: z1 * 1.1, [INDEX_B]: 0.8 * z1 * 1.4 + Math.sqrt(1 - 0.8 * 0.8) * z2 * 1.4 };
});

// Plot: reads only data and the constants above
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

// a round bin width (1, 2 or 5 times a power of ten) that gives about 22 bins across the range
const niceWidth = (range) => {
  const raw = range / 22;
  const pow = Math.pow(10, Math.floor(Math.log10(raw)));
  return pow * ([1, 2, 5, 10].find((m) => m * pow >= raw * 0.75) ?? 10);
};

const xs = data.map((d) => d[INDEX_A]);
const ys = data.map((d) => d[INDEX_B]);
const widthX = niceWidth(Math.max(...xs) - Math.min(...xs));
const widthY = niceWidth(Math.max(...ys) - Math.min(...ys));
const x0 = Math.floor(Math.min(...xs) / widthX) * widthX;
const y0 = Math.floor(Math.min(...ys) / widthY) * widthY;
const binsX = Math.floor((Math.max(...xs) - x0) / widthX) + 1;
const binsY = Math.floor((Math.max(...ys) - y0) / widthY) + 1;

const counts = new Map();
for (const d of data) {
  const key = Math.floor((d[INDEX_A] - x0) / widthX) * binsY + Math.floor((d[INDEX_B] - y0) / widthY);
  counts.set(key, (counts.get(key) ?? 0) + 1);
}
const maxCount = Math.max(...counts.values());
// log color scale: one point sits at the low end, the densest bin at the high end
const logRatio = (c) => Math.log(c) / Math.log(maxCount);

const bins = [...counts].map(([key, count]) => {
  const bx = Math.floor(key / binsY);
  const by = key % binsY;
  return { x: x0 + (bx + 0.5) * widthX, y: [y0 + by * widthY, y0 + (by + 1) * widthY], count };
});

const COLORBAR_WIDTH = 28;
const COLORBAR_OFFSET = 30;
const COLORBAR_RESERVED = 150;

// color bar beside the plot area; the bins themselves are drawn by Chart.js
const colorBarPlugin = {
  id: "colorBar",
  afterDraw(chart) {
    const { ctx, chartArea } = chart;
    const barX = chartArea.right + COLORBAR_OFFSET;
    const barHeight = chartArea.bottom - chartArea.top;
    const gradient = ctx.createLinearGradient(0, chartArea.bottom, 0, chartArea.top);
    for (let s = 0; s <= 20; s++) gradient.addColorStop(s / 20, rampAt(t.seqFields, s / 20));

    ctx.save();
    ctx.fillStyle = gradient;
    ctx.fillRect(barX, chartArea.top, COLORBAR_WIDTH, barHeight);
    ctx.strokeStyle = t.inkSoft;
    ctx.lineWidth = 1;
    ctx.strokeRect(barX, chartArea.top, COLORBAR_WIDTH, barHeight);

    ctx.fillStyle = t.inkSoft;
    ctx.font = "14px sans-serif";
    ctx.textAlign = "left";
    ctx.textBaseline = "middle";
    for (const tick of [1, 3, 10, 30, 100].filter((v) => v <= maxCount)) {
      const y = chartArea.bottom - logRatio(tick) * barHeight;
      ctx.fillRect(barX + COLORBAR_WIDTH, y - 0.5, 5, 1);
      ctx.fillText(String(tick), barX + COLORBAR_WIDTH + 9, y);
    }

    ctx.translate(barX + COLORBAR_WIDTH + 62, chartArea.top + barHeight / 2);
    ctx.rotate(-Math.PI / 2);
    ctx.textAlign = "center";
    ctx.fillStyle = t.ink;
    ctx.font = "16px sans-serif";
    ctx.fillText("Point count (log scale)", 0, 0);
    ctx.restore();
  },
};

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "bar",
  data: {
    datasets: [
      {
        label: "Points per bin",
        data: bins,
        backgroundColor: bins.map((b) => rampAt(t.seqFields, logRatio(b.count))),
        borderWidth: 0,
        barPercentage: 1,
        categoryPercentage: 1,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { right: COLORBAR_RESERVED } },
    plugins: {
      title: {
        display: true,
        text: "histogram-2d · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 24 },
      },
      legend: { display: false },
      tooltip: { enabled: false },
    },
    scales: {
      x: {
        type: "linear",
        min: x0,
        max: x0 + binsX * widthX,
        offset: false,
        ticks: { color: t.inkSoft, font: { size: 16 }, callback: (v) => (Number.isInteger(v) ? v : "") },
        grid: { display: false },
        title: { display: true, text: INDEX_A, color: t.ink, font: { size: 18 } },
      },
      y: {
        type: "linear",
        min: y0,
        max: y0 + binsY * widthY,
        ticks: { color: t.inkSoft, font: { size: 16 }, callback: (v) => (Number.isInteger(v) ? v : "") },
        grid: { display: false },
        title: { display: true, text: INDEX_B, color: t.ink, font: { size: 18 } },
      },
    },
  },
  plugins: [colorBarPlugin],
});
