// anyplot.ai
// parallel-basic: Basic Parallel Coordinates Plot
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const SPECIES = "Species"; // role: category
const DIMENSIONS = ["Sepal Length", "Sepal Width", "Petal Length", "Petal Width"]; // role: dimension_

// Data: replace this block with your own records, one object per row
// Tiny fixed-seed LCG + Box-Muller so the sample is reproducible without
// Math.random (the browser has no seeded RNG).
let lcgSeed = 42;
function lcgRand() {
  lcgSeed = (lcgSeed * 1103515245 + 12345) & 0x7fffffff;
  return lcgSeed / 0x7fffffff;
}
function randNormal() {
  const u1 = Math.max(lcgRand(), 1e-9);
  const u2 = lcgRand();
  return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
}
// Approximate per-species mean/sd for each dimension (cm), iris-inspired.
const speciesStats = [
  { name: "Setosa", stats: [[5.0, 0.35], [3.42, 0.38], [1.46, 0.17], [0.24, 0.11]] },
  { name: "Versicolor", stats: [[5.94, 0.52], [2.77, 0.31], [4.26, 0.47], [1.33, 0.2]] },
  { name: "Virginica", stats: [[6.59, 0.64], [2.97, 0.32], [5.55, 0.55], [2.03, 0.27]] },
];
const data = speciesStats.flatMap((sp) =>
  Array.from({ length: 20 }, () =>
    Object.fromEntries([
      [SPECIES, sp.name],
      ...DIMENSIONS.map((dim, d) => [dim, sp.stats[d][0] + sp.stats[d][1] * randNormal()]),
    ])
  )
);

// Plot: reads only data and the constants above
const species = [...new Set(data.map((d) => d[SPECIES]))];

// Min-max normalize each dimension independently so all axes share one 0-1
// scale, per the spec's normalization note.
const finite = (dim) => data.map((d) => d[dim]).filter((v) => v != null);
const mins = DIMENSIONS.map((dim) => Math.min(...finite(dim)));
const maxs = DIMENSIONS.map((dim) => Math.max(...finite(dim)));

function hexToRgba(hex, alpha) {
  const r = parseInt(hex.slice(1, 3), 16);
  const g = parseInt(hex.slice(3, 5), 16);
  const b = parseInt(hex.slice(5, 7), 16);
  return `rgba(${r}, ${g}, ${b}, ${alpha})`;
}

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// One line dataset per observation (Chart.js has no native parallel-coords
// type); category x-axis ticks stand in for the per-dimension axes. Alpha lets
// bundles of similar observations read darker than single lines.
const datasets = data.map((d) => ({
  data: DIMENSIONS.map((dim, i) =>
    d[dim] == null ? null : (d[dim] - mins[i]) / (maxs[i] - mins[i] || 1)
  ),
  borderColor: hexToRgba(t.palette[species.indexOf(d[SPECIES])], 0.6),
  borderWidth: 2,
  pointRadius: 0,
  pointHoverRadius: 0,
  tension: 0,
  fill: false,
}));

new Chart(canvas, {
  type: "line",
  data: { labels: DIMENSIONS, datasets },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { left: 8, right: 56, bottom: 8 } },
    plugins: {
      title: {
        display: true,
        text: "parallel-basic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
      },
      legend: {
        labels: {
          color: t.ink,
          font: { size: 16 },
          boxWidth: 24,
          // Collapse the per-observation datasets into one entry per species.
          generateLabels: () =>
            species.map((name, i) => ({
              text: name,
              fillStyle: t.palette[i],
              strokeStyle: t.palette[i],
              lineWidth: 2,
              fontColor: t.ink,
              datasetIndex: data.findIndex((d) => d[SPECIES] === name),
            })),
        },
        onClick: () => {},
      },
      tooltip: { enabled: false },
    },
    scales: {
      x: {
        type: "category",
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.ink, lineWidth: 1.5, tickLength: 0 },
      },
      y: {
        min: 0,
        max: 1,
        ticks: { color: t.inkSoft, font: { size: 14 }, stepSize: 0.25, callback: (v) => v.toFixed(2) },
        grid: { display: false },
        title: {
          display: true,
          text: "Normalized Value (min–max scaled per dimension)",
          color: t.ink,
          font: { size: 16 },
        },
      },
    },
  },
});
