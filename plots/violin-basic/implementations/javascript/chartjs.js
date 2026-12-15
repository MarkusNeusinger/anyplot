// anyplot.ai
// violin-basic: Basic Violin Plot
// Library: chartjs 4.4.7 | JavaScript 22.23.2
// Quality: pending | Created: 2026-08-26

const t = window.ANYPLOT_TOKENS;

// Constants
const MAX_HALF_WIDTH = 0.4; // categories are spaced 1 unit apart on the x-axis
const GRID_SIZE = 120;

function clamp(value, min, max) {
  return Math.min(max, Math.max(min, value));
}

// Columns: set these to your data's column names
const GROUP = "Class Group"; // role: category
const SCORE = "Test Score (%)"; // role: value

// Data: replace this block with your own records, one object per row
function makeLcg(seed) {
  let state = seed >>> 0;
  return function next() {
    state = (Math.imul(1664525, state) + 1013904223) >>> 0;
    return state / 4294967296;
  };
}

function randNormal(rng, mean, std) {
  const u1 = Math.max(rng(), 1e-9);
  const u2 = rng();
  const z = Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
  return mean + z * std;
}

const rng = makeLcg(42);
const generators = {
  "Class A": () => randNormal(rng, 75, 6),
  "Class B": () => (rng() < 0.5 ? randNormal(rng, 64, 4) : randNormal(rng, 86, 4)),
  "Class C": () => 58 - 9 * Math.log(1 - rng()),
  "Class D": () => randNormal(rng, 91, 3),
};
const data = Object.entries(generators).flatMap(([name, draw]) =>
  Array.from({ length: 150 }, () => ({ [GROUP]: name, [SCORE]: clamp(draw(), 50, 100) })),
);

// Plot: reads only data and the constants above
const groups = [...new Set(data.map((d) => d[GROUP]))];

function mean(values) {
  return values.reduce((sum, v) => sum + v, 0) / values.length;
}

function std(values) {
  const m = mean(values);
  return Math.sqrt(values.reduce((sum, v) => sum + (v - m) ** 2, 0) / (values.length - 1));
}

function gaussianKde(values, evalPoints, bandwidth) {
  const norm = 1 / (values.length * bandwidth * Math.sqrt(2 * Math.PI));
  return evalPoints.map((point) => {
    let sum = 0;
    for (const v of values) {
      const u = (point - v) / bandwidth;
      sum += Math.exp(-0.5 * u * u);
    }
    return sum * norm;
  });
}

function quantile(sortedValues, q) {
  const idx = q * (sortedValues.length - 1);
  const lower = Math.floor(idx);
  const upper = Math.ceil(idx);
  if (lower === upper) return sortedValues[lower];
  return sortedValues[lower] + (sortedValues[upper] - sortedValues[lower]) * (idx - lower);
}

// Mirrored density silhouette per group (Silverman bandwidth, Gaussian kernel)
const violins = groups.map((name, i) => {
  const sorted = data
    .filter((d) => d[GROUP] === name && d[SCORE] != null)
    .map((d) => d[SCORE])
    .sort((a, b) => a - b);
  const bandwidth = 1.06 * std(sorted) * sorted.length ** (-1 / 5);
  // Pad the 1st/99th percentile so the density tapers, but stop at the group's
  // own data range so a tail never implies scores that were not observed.
  const pad = bandwidth * 1.5;
  const yMin = Math.max(quantile(sorted, 0.01) - pad, sorted[0]);
  const yMax = Math.min(quantile(sorted, 0.99) + pad, sorted[sorted.length - 1]);
  const step = (yMax - yMin) / (GRID_SIZE - 1);
  const evalPoints = Array.from({ length: GRID_SIZE }, (_, j) => yMin + j * step);
  const density = gaussianKde(sorted, evalPoints, bandwidth);
  const scale = MAX_HALF_WIDTH / Math.max(...density);

  return {
    catX: i + 1,
    left: evalPoints.map((y, j) => ({ x: i + 1 - density[j] * scale, y })),
    right: evalPoints.map((y, j) => ({ x: i + 1 + density[j] * scale, y })),
    q1: quantile(sorted, 0.25),
    median: quantile(sorted, 0.5),
    q3: quantile(sorted, 0.75),
    widthAt: (y) => density[clamp(Math.round((y - yMin) / step), 0, GRID_SIZE - 1)] * scale,
  };
});

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

function hexToRgba(hex, alpha) {
  const r = parseInt(hex.slice(1, 3), 16);
  const g = parseInt(hex.slice(3, 5), 16);
  const b = parseInt(hex.slice(5, 7), 16);
  return `rgba(${r}, ${g}, ${b}, ${alpha})`;
}

// Mirrored fill areas first, quartile/median markers on top
const datasets = [];

violins.forEach((violin, i) => {
  const color = t.palette[i % t.palette.length];
  datasets.push({
    data: violin.left,
    borderColor: color,
    borderWidth: 2,
    pointRadius: 0,
    fill: false,
    tension: 0,
  });
  datasets.push({
    data: violin.right,
    borderColor: color,
    backgroundColor: hexToRgba(color, 0.35),
    borderWidth: 2,
    pointRadius: 0,
    fill: "-1",
    tension: 0,
  });
});

violins.forEach((violin) => {
  // Quartile spans keep a minimum half-width so they stay legible in narrow necks
  const minSpan = 0.08;
  const q1Span = Math.max(violin.widthAt(violin.q1) * 0.7, minSpan);
  const q3Span = Math.max(violin.widthAt(violin.q3) * 0.7, minSpan);
  const medianSpan = Math.max(violin.widthAt(violin.median) * 0.95, minSpan);

  [
    { y: violin.q1, span: q1Span, color: t.inkSoft, width: 2.5, dash: [6, 4] },
    { y: violin.q3, span: q3Span, color: t.inkSoft, width: 2.5, dash: [6, 4] },
    { y: violin.median, span: medianSpan, color: t.ink, width: 3, dash: [] },
  ].forEach((marker) => {
    datasets.push({
      data: [
        { x: violin.catX - marker.span, y: marker.y },
        { x: violin.catX + marker.span, y: marker.y },
      ],
      borderColor: marker.color,
      borderWidth: marker.width,
      borderDash: marker.dash,
      pointRadius: 0,
      fill: false,
      tension: 0,
    });
  });
});

// Round to clean tick bounds around the observed range
const scores = data.map((d) => d[SCORE]).filter((v) => v != null);
const rawMin = Math.min(...scores);
const rawMax = Math.max(...scores);
const axisPad = (rawMax - rawMin) * 0.08;
const yAxisMin = Math.floor((rawMin - axisPad) / 5) * 5;
const yAxisMax = Math.ceil((rawMax + axisPad) / 5) * 5;

new Chart(canvas, {
  type: "line",
  data: { datasets },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    plugins: {
      title: {
        display: true,
        text: "violin-basic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
      },
      subtitle: {
        display: true,
        text: "Solid line = median · Dashed lines = Q1 / Q3",
        color: t.inkSoft,
        font: { size: 14, style: "italic" },
        padding: { bottom: 12 },
      },
      legend: { display: false },
    },
    scales: {
      x: {
        type: "linear",
        min: 0.5,
        max: groups.length + 0.5,
        afterBuildTicks: (axis) => {
          axis.ticks = groups.map((_, i) => ({ value: i + 1 }));
        },
        ticks: {
          color: t.inkSoft,
          font: { size: 14 },
          callback: (value) => groups[Math.round(value) - 1] ?? "",
        },
        grid: { display: false },
        title: { display: true, text: GROUP, color: t.ink, font: { size: 16 } },
      },
      y: {
        min: yAxisMin,
        max: yAxisMax,
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
        title: { display: true, text: SCORE, color: t.ink, font: { size: 16 } },
      },
    },
  },
});
