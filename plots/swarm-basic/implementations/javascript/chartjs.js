// anyplot.ai
// swarm-basic: Basic Swarm Plot
// Library: chartjs 4.4.7 | JavaScript 22.23.1
// Quality: pending | Created: 2026-07-26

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
// Swarm layout: bin by value, spread points symmetrically within each bin
function computeSwarmOffsets(values, targetPointsPerBin, step) {
  const min = Math.min(...values);
  const max = Math.max(...values);
  const binCount = Math.max(8, Math.round(values.length / targetPointsPerBin));
  const binSize = (max - min) / binCount || 1;
  const binCounts = new Array(binCount).fill(0);
  const sortedIdx = values.map((_, i) => i).sort((a, b) => values[a] - values[b]);
  const offsets = new Array(values.length).fill(0);
  for (const i of sortedIdx) {
    const binIdx = Math.min(binCount - 1, Math.floor((values[i] - min) / binSize));
    const count = binCounts[binIdx];
    const side = count % 2 === 0 ? 1 : -1;
    offsets[i] = side * Math.ceil(count / 2) * step;
    binCounts[binIdx] = count + 1;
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

const swarmDatasets = categories.map((category, catIdx) => {
  const values = valuesByCategory[catIdx];
  const offsets = computeSwarmOffsets(values, 2.5, 0.05);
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
