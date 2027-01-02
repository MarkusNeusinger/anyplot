// anyplot.ai
// violin-basic: Basic Violin Plot
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-16

const t = window.ANYPLOT_TOKENS;

// --- Helpers: seeded generator, samplers, KDE ---------------------------------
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

function randExponential(rng, rate) {
  return -Math.log(1 - rng()) / rate;
}

function clamp(value, min, max) {
  return Math.min(max, Math.max(min, value));
}

function mean(values) {
  return values.reduce((sum, v) => sum + v, 0) / values.length;
}

function std(values) {
  const m = mean(values);
  const variance = values.reduce((sum, v) => sum + (v - m) ** 2, 0) / (values.length - 1);
  return Math.sqrt(variance);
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

function hexToRgba(hex, alpha) {
  const r = parseInt(hex.slice(1, 3), 16);
  const g = parseInt(hex.slice(3, 5), 16);
  const b = parseInt(hex.slice(5, 7), 16);
  return `rgba(${r}, ${g}, ${b}, ${alpha})`;
}

// Columns: set these to your data's column names
const GROUP = "Class Group"; // role: category
const SCORE = "Test Score (%)"; // role: value

// Data: test scores for four class groups, each with a distinct distribution shape
const rng = makeLcg(42);
const sampleSize = 150;
const generators = {
  "Class A": () => randNormal(rng, 75, 6),
  "Class B": () => (rng() < 0.5 ? randNormal(rng, 64, 4) : randNormal(rng, 86, 4)),
  "Class C": () => 58 + randExponential(rng, 1 / 9),
  "Class D": () => randNormal(rng, 91, 3),
};
const data = Object.entries(generators).flatMap(([name, generate]) =>
  Array.from({ length: sampleSize }, () => ({ [GROUP]: name, [SCORE]: clamp(generate(), 50, 100) })),
);

// Plot: one mirrored KDE silhouette per group, read from data
const groups = [...new Set(data.map((d) => d[GROUP]))];
const gridSize = 120;
const maxHalfWidth = 0.4; // categories are spaced 1 unit apart on the x-axis

const violins = groups.map((name, i) => {
  const catX = i + 1;
  const sorted = data
    .filter((d) => d[GROUP] === name && d[SCORE] != null)
    .map((d) => d[SCORE])
    .sort((a, b) => a - b);
  const bandwidth = 1.06 * std(sorted) * sorted.length ** (-1 / 5);
  // Tails end exactly at the group's own min and max
  const yMin = sorted[0];
  const yMax = sorted[sorted.length - 1];
  const step = (yMax - yMin) / (gridSize - 1);
  const evalPoints = Array.from({ length: gridSize }, (_, j) => yMin + j * step);
  const density = gaussianKde(sorted, evalPoints, bandwidth);
  const scale = maxHalfWidth / Math.max(...density);
  const halfWidths = density.map((v) => v * scale);

  return {
    catX,
    yMin,
    yMax,
    left: evalPoints.map((y, j) => ({ x: catX - halfWidths[j], y })),
    right: evalPoints.map((y, j) => ({ x: catX + halfWidths[j], y })),
    q1: quantile(sorted, 0.25),
    median: quantile(sorted, 0.5),
    q3: quantile(sorted, 0.75),
    widthAt: (y) => halfWidths[clamp(Math.round((y - yMin) / step), 0, gridSize - 1)],
  };
});

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// Each violin: left edge, right edge filled back to it (horizontal fill via indexAxis "y"),
// and a short cap at each end so the silhouette is closed
const datasets = [];

violins.forEach((violin, i) => {
  const color = t.palette[i] ?? "#6B6A63"; // past the eighth group: neutral, never recycled
  const leftIdx = datasets.length;
  const edge = { borderColor: color, borderWidth: 2, pointRadius: 0, tension: 0 };
  datasets.push({ ...edge, data: violin.left, fill: false });
  violin.hoverIdx = datasets.length; // the right edge answers the hover for the whole violin
  datasets.push({ ...edge, data: violin.right, backgroundColor: hexToRgba(color, 0.35), fill: leftIdx });
  [0, violin.left.length - 1].forEach((j) => {
    datasets.push({ ...edge, data: [violin.left[j], violin.right[j]], fill: false });
  });
});

violins.forEach((violin) => {
  [
    { y: violin.q1, span: violin.widthAt(violin.q1) * 0.7, color: t.inkSoft, width: 2, dash: [6, 4] },
    { y: violin.q3, span: violin.widthAt(violin.q3) * 0.7, color: t.inkSoft, width: 2, dash: [6, 4] },
    { y: violin.median, span: violin.widthAt(violin.median) * 0.95, color: t.ink, width: 3, dash: [] },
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

// Axis bounds from the data, rounded to clean ticks
const scores = data.map((d) => d[SCORE]).filter((v) => v != null);
const axisPad = (Math.max(...scores) - Math.min(...scores)) * 0.04;
const yAxisMin = Math.floor((Math.min(...scores) - axisPad) / 5) * 5;
const yAxisMax = Math.ceil((Math.max(...scores) + axisPad) / 5) * 5;

// Hover: the pointer anywhere inside a violin (fill or outline) opens one box for that violin
const unitMatch = SCORE.match(/\(([^)]+)\)\s*$/);
const unit = unitMatch ? ` ${unitMatch[1]}` : "";

Chart.Interaction.modes.violin = (chart, e) => {
  const { chartArea, scales } = chart;
  if (e.x == null || e.x < chartArea.left || e.x > chartArea.right || e.y < chartArea.top || e.y > chartArea.bottom) {
    return [];
  }
  const px = scales.x.getValueForPixel(e.x);
  const py = scales.y.getValueForPixel(e.y);
  const edgeTolerance = 4 / (scales.x.width / (scales.x.max - scales.x.min)); // 4 px in x units
  const hit = violins.find(
    (v) => py >= v.yMin && py <= v.yMax && Math.abs(px - v.catX) <= v.widthAt(py) + edgeTolerance,
  );
  if (!hit) return [];
  const meta = chart.getDatasetMeta(hit.hoverIdx);
  const nearest = Math.round(((py - hit.yMin) / (hit.yMax - hit.yMin)) * (gridSize - 1));
  return [{ element: meta.data[clamp(nearest, 0, gridSize - 1)], datasetIndex: hit.hoverIdx, index: clamp(nearest, 0, gridSize - 1) }];
};
Chart.Tooltip.positioners.pointer = (items, eventPosition) => eventPosition;

new Chart(canvas, {
  type: "line",
  data: { datasets },
  options: {
    indexAxis: "y",
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    interaction: { mode: "violin", intersect: false },
    elements: { point: { radius: 0, hoverRadius: 0, hitRadius: 0 } },
    plugins: {
      tooltip: {
        mode: "violin",
        intersect: false,
        position: "pointer",
        callbacks: {
          title: (items) => groups[violins.findIndex((v) => v.hoverIdx === items[0].datasetIndex)],
          label: (ctx) => {
            const v = violins.find((violin) => violin.hoverIdx === ctx.datasetIndex);
            return [
              `Median: ${v.median.toFixed(1)}${unit}`,
              `Q1: ${v.q1.toFixed(1)}${unit}`,
              `Q3: ${v.q3.toFixed(1)}${unit}`,
            ];
          },
        },
      },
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
        type: "linear",
        min: yAxisMin,
        max: yAxisMax,
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
        title: { display: true, text: SCORE, color: t.ink, font: { size: 16 } },
      },
    },
  },
});
