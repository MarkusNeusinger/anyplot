// anyplot.ai
// residual-plot: Residual Plot
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// Seeded generator: the browser has no seedable Math.random
function makeLcg(seed) {
  let state = seed;
  return () => {
    state = (state * 1664525 + 1013904223) % 4294967296;
    return state / 4294967296;
  };
}

const hexToRgba = (hex, alpha) =>
  `rgba(${parseInt(hex.slice(1, 3), 16)}, ${parseInt(hex.slice(3, 5), 16)}, ${parseInt(hex.slice(5, 7), 16)}, ${alpha})`;

// Columns: set these to your data's column names
const Y_PRED = "Fitted Value ($1,000s)"; // role: y_pred
const Y_TRUE = "Observed Value ($1,000s)"; // role: y_true
const RESIDUAL_LABEL = "Residual ($1,000s)";

// Data: simulated regression diagnostics, fitted house-price predictions
// ($1000s) with residuals whose spread grows with the fitted value
const lcg = makeLcg(42);
const gaussian = () => Math.sqrt(-2 * Math.log(1 - lcg())) * Math.cos(2 * Math.PI * lcg());
const data = Array.from({ length: 220 }, () => {
  const fitted = 150 + lcg() * 450; // fitted price, $150k-$600k
  const noiseScale = 8 + (fitted - 150) * 0.05; // heteroscedastic spread
  return { [Y_PRED]: fitted, [Y_TRUE]: fitted + gaussian() * noiseScale };
});

// Plot: reads only data and the constants above
const n = data.length;
const residuals = data.map((d) => d[Y_TRUE] - d[Y_PRED]);
const mean = residuals.reduce((a, b) => a + b, 0) / n;
const stdDev = Math.sqrt(residuals.reduce((a, b) => a + (b - mean) ** 2, 0) / n);
const threshold = 2 * stdDev;

const fitted = data.map((d) => d[Y_PRED]);
const normalPoints = [];
const outlierPoints = [];
for (let i = 0; i < n; i++) {
  const point = { x: fitted[i], y: residuals[i] };
  if (Math.abs(residuals[i]) > threshold) {
    outlierPoints.push(point);
  } else {
    normalPoints.push(point);
  }
}

const xMin = Math.min(...fitted);
const xMax = Math.max(...fitted);

// Rolling-mean smoothing trend (sorted by fitted value) to surface any
// residual non-linearity — optional per spec, adds diagnostic value.
const sortedIdx = fitted.map((_, i) => i).sort((a, b) => fitted[a] - fitted[b]);
const sortedX = sortedIdx.map((i) => fitted[i]);
const sortedY = sortedIdx.map((i) => residuals[i]);
const windowSize = Math.max(15, Math.round(n * 0.12));
const trendPoints = sortedX.map((x, i) => {
  const lo = Math.max(0, i - Math.floor(windowSize / 2));
  const hi = Math.min(n, i + Math.ceil(windowSize / 2));
  const slice = sortedY.slice(lo, hi);
  const avg = slice.reduce((a, b) => a + b, 0) / slice.length;
  return { x, y: avg };
});

// --- Mount -------------------------------------------------------------------
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// --- Chart ---------------------------------------------------------------------
new Chart(canvas, {
  type: "scatter",
  data: {
    datasets: [
      {
        label: "±2σ threshold",
        data: [
          { x: xMin, y: threshold },
          { x: xMax, y: threshold },
        ],
        showLine: true,
        borderColor: t.amber,
        borderWidth: 1.5,
        borderDash: [6, 4],
        pointRadius: 0,
        pointStyle: "line",
        fill: "+2",
        backgroundColor:
          t.pageBg === "#1A1A17" ? "rgba(240,239,232,0.06)" : "rgba(26,26,23,0.04)",
      },
      {
        label: "Zero reference",
        data: [
          { x: xMin, y: 0 },
          { x: xMax, y: 0 },
        ],
        showLine: true,
        borderColor: t.ink,
        borderWidth: 2,
        pointRadius: 0,
        pointStyle: "line",
      },
      {
        label: "−2σ band",
        data: [
          { x: xMin, y: -threshold },
          { x: xMax, y: -threshold },
        ],
        showLine: true,
        borderColor: t.amber,
        borderWidth: 1.5,
        borderDash: [6, 4],
        pointRadius: 0,
        pointStyle: "line",
      },
      {
        label: "Residuals",
        data: normalPoints,
        backgroundColor: hexToRgba(t.palette[0], 0.7),
        borderColor: t.pageBg,
        borderWidth: 1,
        pointRadius: 6,
        pointHoverRadius: 7,
      },
      {
        label: "Smoothed trend",
        data: trendPoints,
        showLine: true,
        borderColor: t.palette[1],
        borderWidth: 2,
        borderDash: [3, 3],
        pointRadius: 0,
        pointStyle: "line",
        fill: false,
        tension: 0.3,
      },
      {
        label: "Outliers (>2σ)",
        data: outlierPoints,
        backgroundColor: t.palette[4],
        borderColor: t.pageBg,
        borderWidth: 1,
        pointRadius: 7,
        pointStyle: "triangle",
        pointHoverRadius: 8,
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
        text: "residual-plot · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "500" },
        padding: { bottom: 20 },
      },
      legend: {
        labels: {
          color: t.inkSoft,
          font: { size: 14 },
          usePointStyle: true,
          pointStyleWidth: 28,
          filter: (item) => item.text !== "−2σ band",
        },
      },
      tooltip: { enabled: false },
    },
    scales: {
      x: {
        type: "linear",
        title: { display: true, text: Y_PRED, color: t.ink, font: { size: 16 } },
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
        border: { color: t.inkSoft },
      },
      y: {
        title: { display: true, text: RESIDUAL_LABEL, color: t.ink, font: { size: 16 } },
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
        border: { color: t.inkSoft },
      },
    },
  },
});
