// anyplot.ai
// violin-swarm: Violin Plot with Overlaid Swarm Points
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// Seeded generator (the browser has no seedable Math.random)
function mulberry32(seed) {
  let a = seed;
  return function () {
    a |= 0;
    a = (a + 0x6d2b79f5) | 0;
    let z = Math.imul(a ^ (a >>> 15), 1 | a);
    z = (z + Math.imul(z ^ (z >>> 7), 61 | z)) ^ z;
    return ((z ^ (z >>> 14)) >>> 0) / 4294967296;
  };
}

// Columns: set these to your data's column names
const CONDITION = "Experimental Condition"; // role: category
const REACTION = "Reaction Time (ms)"; // role: value

// Data: replace this block with your own records, one object per row
const rand = mulberry32(42);
const randNormal = (mean, std) => {
  const u1 = Math.max(rand(), 1e-12);
  const u2 = rand();
  return mean + std * Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
};
const conditions = [
  { name: "Placebo", mean: 420, std: 55 },
  { name: "Low-Dose Caffeine", mean: 380, std: 45 },
  { name: "High-Dose Caffeine", mean: 350, std: 40 },
  { name: "Sleep-Deprived", mean: 480, std: 65 },
];
const data = conditions.flatMap((c) =>
  Array.from({ length: 45 }, () => ({ [CONDITION]: c.name, [REACTION]: Math.max(150, randNormal(c.mean, c.std)) })),
);

// Plot: reads only data and the constants above
const CATEGORY_NAMES = [...new Set(data.map((d) => d[CONDITION]))];
const rawValues = CATEGORY_NAMES.map((name) => data.filter((d) => d[CONDITION] === name).map((d) => d[REACTION]));

// --- Geometry: kernel density estimate -> violin outline + swarm jitter ----
function median(values) {
  const sorted = [...values].sort((a, b) => a - b);
  const mid = Math.floor(sorted.length / 2);
  return sorted.length % 2 === 0 ? (sorted[mid - 1] + sorted[mid]) / 2 : sorted[mid];
}

function stdDev(values) {
  const mean = values.reduce((a, b) => a + b, 0) / values.length;
  const variance = values.reduce((a, b) => a + (b - mean) ** 2, 0) / values.length;
  return Math.sqrt(variance);
}

function silvermanBandwidth(values) {
  return 1.06 * stdDev(values) * Math.pow(values.length, -0.2);
}

function kdeAt(values, bandwidth, y) {
  let sum = 0;
  for (const v of values) {
    const u = (y - v) / bandwidth;
    sum += Math.exp(-0.5 * u * u);
  }
  return sum / (values.length * bandwidth * Math.sqrt(2 * Math.PI));
}

const allValues = rawValues.flat();
const dataMin = Math.min(...allValues);
const dataMax = Math.max(...allValues);
const pad = (dataMax - dataMin) * 0.08;
const domainMin = dataMin - pad;
const domainMax = dataMax + pad;

const MAX_HALF_WIDTH = 0.4; // violin half-width in x-axis units (category spacing = 1)
const GRID_POINTS = 60;
const KDE_RANGE_SIGMAS = 3; // how far past the min/max observation the outline extends

// Each category gets its own local y-grid (clamped to the shared axis domain) so
// the outline tapers to a point near its own data instead of trailing a thin
// constant-width spike across the full shared axis range.
const categories = CATEGORY_NAMES.map((name, i) => {
  const values = rawValues[i];
  const bandwidth = silvermanBandwidth(values);
  const localMin = Math.max(domainMin, Math.min(...values) - KDE_RANGE_SIGMAS * bandwidth);
  const localMax = Math.min(domainMax, Math.max(...values) + KDE_RANGE_SIGMAS * bandwidth);
  const yGrid = Array.from(
    { length: GRID_POINTS },
    (_, gi) => localMin + ((localMax - localMin) * gi) / (GRID_POINTS - 1),
  );
  const densities = yGrid.map((y) => kdeAt(values, bandwidth, y));
  const maxDensity = Math.max(...densities);
  const halfWidths = densities.map((d) => (MAX_HALF_WIDTH * d) / maxDensity);
  halfWidths[0] = 0;
  halfWidths[halfWidths.length - 1] = 0;
  return { name, values, bandwidth, maxDensity, yGrid, halfWidths };
});

function halfWidthAt(category, y) {
  const d = kdeAt(category.values, category.bandwidth, y);
  return Math.max(0.015, (MAX_HALF_WIDTH * d) / category.maxDensity);
}

// Beeswarm-style jitter: place observations in value order, each at the smallest
// sideways offset that keeps it clear of the points already placed (distances
// measured in approximate screen pixels), clipped to the violin boundary.
const PX_PER_X_UNIT = 330; // approx. CSS pixels per category step
const PX_PER_MS = 1.5; // approx. CSS pixels per value unit
const MIN_GAP_PX = 10; // marker diameter plus ring
function computeSwarm(category, center) {
  const placed = [];
  [...category.values]
    .sort((a, b) => a - b)
    .forEach((v) => {
      const maxOffset = halfWidthAt(category, v) * 0.9;
      const clear = (off) =>
        placed.every((p) => Math.hypot((p.x - off) * PX_PER_X_UNIT, (p.y - v) * PX_PER_MS) >= MIN_GAP_PX);
      let offset = 0;
      for (let k = 0; !clear(offset) && k < 400; k++) {
        const step = (Math.floor(k / 2) + 1) * (0.5 / PX_PER_X_UNIT);
        offset = k % 2 === 0 ? step : -step;
        if (Math.abs(offset) > maxOffset) {
          offset = Math.max(-maxOffset, Math.min(maxOffset, offset));
          break;
        }
      }
      placed.push({ x: offset, y: v });
    });
  return placed.map((p) => ({ x: center + p.x, y: p.y }));
}

// --- Mount -------------------------------------------------------------------
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// --- Chart ---------------------------------------------------------------
// Each category contributes 3 datasets: a closed, translucent violin outline,
// a scatter dataset of jittered raw observations, and a median tick.
const datasets = [];
categories.forEach((category, i) => {
  const center = i + 1;
  const color = t.palette[i];
  const fillColor = `${color}66`; // ~40% alpha — keeps swarm points visible

  // One closed outline: down the right edge, back up the left edge, filled as a shape
  const rightPoints = category.halfWidths.map((hw, gi) => ({ x: center + hw, y: category.yGrid[gi] }));
  const leftPoints = category.halfWidths.map((hw, gi) => ({ x: center - hw, y: category.yGrid[gi] }));
  const outline = [...rightPoints, ...leftPoints.reverse()];
  outline.push(outline[0]);

  datasets.push({
    type: "line",
    label: category.name,
    data: outline,
    borderColor: color,
    borderWidth: 1.5,
    backgroundColor: fillColor,
    pointRadius: 0,
    fill: "shape",
    tension: 0,
  });
  datasets.push({
    type: "scatter",
    label: `${category.name} (observations)`,
    data: computeSwarm(category, center),
    backgroundColor: color,
    borderColor: t.pageBg,
    borderWidth: 1,
    pointRadius: 4.5,
    pointHoverRadius: 6.5,
  });

  // Secondary emphasis device: a short bold tick marking the median, so the
  // central tendency of each condition reads at a glance alongside the raw spread.
  const medianTickWidth = MAX_HALF_WIDTH * 0.55;
  datasets.push({
    type: "line",
    label: `${category.name} (median)`,
    data: [
      { x: center - medianTickWidth, y: median(category.values) },
      { x: center + medianTickWidth, y: median(category.values) },
    ],
    borderColor: t.ink,
    borderWidth: 3,
    pointRadius: 0,
    fill: false,
    tension: 0,
  });
});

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
        text: "violin-swarm · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
      },
      legend: { display: false },
      tooltip: {
        filter: (item) => item.dataset.type === "scatter",
        callbacks: {
          title: (items) => CATEGORY_NAMES[Math.round(items[0].parsed.x) - 1] ?? "",
          label: (item) => `${Math.round(item.parsed.y)} ms`,
        },
      },
    },
    scales: {
      x: {
        type: "linear",
        min: 0.5,
        max: CATEGORY_NAMES.length + 0.5,
        ticks: {
          stepSize: 1,
          color: t.inkSoft,
          font: { size: 14 },
          callback: (value) => CATEGORY_NAMES[Math.round(value) - 1] ?? "",
        },
        // min is 0.5 for side padding, so place ticks on the category centers 1..n
        afterBuildTicks: (scale) => {
          scale.ticks = CATEGORY_NAMES.map((_, i) => ({ value: i + 1 }));
        },
        grid: { display: false },
        title: { display: true, text: CONDITION, color: t.ink, font: { size: 16 } },
      },
      y: {
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
        title: { display: true, text: REACTION, color: t.ink, font: { size: 16 } },
      },
    },
  },
});
