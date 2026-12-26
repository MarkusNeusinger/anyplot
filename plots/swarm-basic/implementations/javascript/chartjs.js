// anyplot.ai
// swarm-basic: Basic Swarm Plot
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const CONDITION = "Experimental Condition"; // role: category
const REACTION = "Reaction Time (ms)"; // role: value

// Seeded generator so the sample is the same on every render
function makeRng(seed) {
  let state = seed >>> 0;
  return function () {
    state = (1664525 * state + 1013904223) >>> 0;
    return state / 4294967296;
  };
}

// Data: replace this block with your own records, one object per row
// Reaction times (ms) across a psychology experiment: 4 conditions, 40 obs each.
const rng = makeRng(42);
const conditionStats = [
  { name: "Control", mean: 340, sd: 35 },
  { name: "Caffeine", mean: 285, sd: 28 },
  { name: "Sleep-Deprived", mean: 415, sd: 55 },
  { name: "Exercise", mean: 305, sd: 38 },
];
const data = conditionStats.flatMap(({ name, mean, sd }) =>
  Array.from({ length: 40 }, () => {
    const u1 = Math.max(rng(), 1e-9);
    const u2 = rng();
    const z = Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
    return { [CONDITION]: name, [REACTION]: Math.max(150, Math.round((mean + z * sd) * 10) / 10) };
  }),
);

// Plot: reads only data and the constants above
// Swarm layout: place points in value order, each at the smallest sideways offset that clears every placed point
function computeSwarmOffsets(values, pxPerUnitY, pxPerUnitX, minDistPx) {
  const order = values.map((_, i) => i).sort((a, b) => values[a] - values[b]);
  const offsets = new Array(values.length).fill(0);
  const placed = [];
  for (const i of order) {
    for (let k = 0; ; k++) {
      const x = (k % 2 === 0 ? 1 : -1) * Math.ceil(k / 2) * 0.01;
      const clear = placed.every(
        (p) => Math.hypot((p.x - x) * pxPerUnitX, (p.v - values[i]) * pxPerUnitY) >= minDistPx,
      );
      if (clear) {
        offsets[i] = x;
        placed.push({ x, v: values[i] });
        break;
      }
    }
  }
  return offsets;
}

function median(values) {
  const sorted = [...values].sort((a, b) => a - b);
  const mid = Math.floor(sorted.length / 2);
  return sorted.length % 2 === 0 ? (sorted[mid - 1] + sorted[mid]) / 2 : sorted[mid];
}

const categories = [...new Set(data.map((d) => d[CONDITION]))];
const valuesByCategory = categories.map((c) => data.filter((d) => d[CONDITION] === c).map((d) => d[REACTION]));

// Approximate on-screen scale (CSS px) used to keep neighbouring points from touching
const allValues = valuesByCategory.flat();
const PX_PER_MS = 640 / (Math.max(...allValues) - Math.min(...allValues));
const PX_PER_CATEGORY = 330;
const MIN_DISTANCE_PX = 12;

const swarmDatasets = categories.map((category, catIdx) => {
  const values = valuesByCategory[catIdx];
  const offsets = computeSwarmOffsets(values, PX_PER_MS, PX_PER_CATEGORY, MIN_DISTANCE_PX);
  return {
    type: "scatter",
    label: category,
    data: values.map((v, i) => ({ x: catIdx + offsets[i], y: v })),
    backgroundColor: t.palette[catIdx],
    borderColor: t.pageBg,
    borderWidth: 1.5,
    pointRadius: 5,
    pointHoverRadius: 5,
    order: 2,
  };
});

// One subtle median bar per category; a null point breaks the line between groups
const medianPoints = categories.flatMap((_, catIdx) => {
  const med = median(valuesByCategory[catIdx]);
  return [
    { x: catIdx - 0.32, y: med },
    { x: catIdx + 0.32, y: med },
    { x: catIdx, y: null },
  ];
});

const medianDataset = {
  type: "line",
  label: "Median",
  data: medianPoints,
  borderColor: t.ink,
  borderWidth: 3,
  pointRadius: 0,
  spanGaps: false,
  order: 1,
};

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "scatter",
  data: { datasets: [...swarmDatasets, medianDataset] },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    plugins: {
      tooltip: {
        filter: (item) => item.parsed.y != null,
        callbacks: {
          title: () => "",
          label: (item) => `${item.dataset.label}: ${item.parsed.y.toFixed(1)} ms`,
        },
      },
      title: {
        display: true,
        text: "swarm-basic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
      },
      legend: {
        position: "top",
        labels: {
          color: t.ink,
          font: { size: 16 },
          usePointStyle: true,
          pointStyle: "circle",
          filter: (item) => item.text !== "Median",
        },
      },
    },
    scales: {
      x: {
        type: "linear",
        min: -0.6,
        max: categories.length - 1 + 0.6,
        afterBuildTicks: (axis) => {
          axis.ticks = categories.map((_, i) => ({ value: i }));
        },
        ticks: {
          color: t.inkSoft,
          font: { size: 14 },
          callback: (value) => categories[value] ?? "",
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
