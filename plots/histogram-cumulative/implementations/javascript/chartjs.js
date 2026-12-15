// anyplot.ai
// histogram-cumulative: Cumulative Histogram
// Library: chartjs 4.4.7 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-05

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const TIME = "Delivery Time (minutes)"; // role: numeric
const SHARE_LABEL = "Cumulative Share of Deliveries";

// Data: replace this block with your own records, one object per row.
// Package delivery times (minutes), right-skewed, from a fixed-seed LCG.
const makeLcg = (seed) => () => {
  seed = (seed * 1664525 + 1013904223) % 4294967296;
  return seed / 4294967296;
};
const rand = makeLcg(42);
const randomNormal = (mean, stdDev) => {
  const u1 = rand() || 1e-9;
  const u2 = rand();
  return mean + Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2) * stdDev;
};
const data = Array.from({ length: 400 }, () => ({
  [TIME]: Math.max(5, Math.exp(randomNormal(Math.log(30), 0.35))),
}));

// Plot: reads only data and the constants above
const deliveryTimes = data.map((d) => d[TIME]).filter((v) => v != null && Number.isFinite(v));
const sampleCount = deliveryTimes.length;

// Nearest-rank percentile helper on the raw (unbinned) sample.
const sortedTimes = [...deliveryTimes].sort((a, b) => a - b);
const percentile = (p) => sortedTimes[Math.min(sortedTimes.length - 1, Math.floor(p * sortedTimes.length))];
const p90Value = percentile(0.9);

// Trim the long, near-featureless tail: bin only up to the 96th percentile
// and collapse the sparse remainder into a single "overflow" bin, so the
// informative rise of the S-curve gets most of the horizontal space.
const binWidth = 5;
const binMax = Math.ceil(percentile(0.96) / binWidth) * binWidth;
const binCount = binMax / binWidth;
const binCounts = new Array(binCount + 1).fill(0);
for (const value of deliveryTimes) {
  const idx = value >= binMax ? binCount : Math.floor(value / binWidth);
  binCounts[idx] += 1;
}

const binLabels = binCounts.map((_, i) => (i < binCount ? `${i * binWidth}–${(i + 1) * binWidth}` : `${binMax}+`));
let running = 0;
const cumulativeProportion = binCounts.map((count) => {
  running += count;
  return running / sampleCount;
});
const p90BinIndex = Math.min(binCount - 1, Math.floor(p90Value / binWidth));

// --- Mount -------------------------------------------------------------------
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// --- Custom plugin: dashed p90 guide line + label ---------------------------
// Drawn with the canvas 2D API directly against the chart's own scales — a
// plain inline Chart.js plugin, not a community/annotation package.
const p90MarkerPlugin = {
  id: "p90Marker",
  afterDraw(chart) {
    const { ctx, chartArea, scales } = chart;
    const x = scales.x.getPixelForValue(p90BinIndex);
    const nearRightEdge = x > chartArea.left + (chartArea.right - chartArea.left) * 0.85;

    ctx.save();
    ctx.strokeStyle = t.amber;
    ctx.lineWidth = 2;
    ctx.setLineDash([6, 4]);
    ctx.beginPath();
    ctx.moveTo(x, chartArea.top);
    ctx.lineTo(x, chartArea.bottom);
    ctx.stroke();
    ctx.setLineDash([]);

    ctx.fillStyle = t.amber;
    ctx.font = "600 14px sans-serif";
    ctx.textAlign = nearRightEdge ? "right" : "left";
    ctx.fillText(`p90 ≈ ${Math.round(p90Value)} min`, x + (nearRightEdge ? -8 : 8), chartArea.top + 18);
    ctx.restore();
  },
};

// --- Chart ---------------------------------------------------------------
new Chart(canvas, {
  type: "line",
  data: {
    labels: binLabels,
    datasets: [
      {
        label: "Cumulative proportion",
        data: cumulativeProportion,
        borderColor: t.palette[0],
        backgroundColor: `${t.palette[0]}26`,
        borderWidth: 3,
        pointRadius: 0,
        pointHoverRadius: 0,
        stepped: "after",
        fill: "origin",
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    plugins: {
      title: {
        display: true,
        text: "histogram-cumulative · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "500" },
        padding: { bottom: 20 },
      },
      legend: { display: false },
      tooltip: { enabled: false },
    },
    scales: {
      x: {
        ticks: { color: t.inkSoft, font: { size: 14 }, maxRotation: 0, autoSkip: true },
        grid: { display: false },
        title: { display: true, text: TIME, color: t.ink, font: { size: 16 } },
      },
      y: {
        min: 0,
        max: 1,
        ticks: {
          color: t.inkSoft,
          font: { size: 14 },
          callback: (value) => `${Math.round(value * 100)}%`,
        },
        grid: { color: t.grid },
        title: { display: true, text: SHARE_LABEL, color: t.ink, font: { size: 16 } },
      },
    },
  },
  plugins: [p90MarkerPlugin],
});
