// anyplot.ai
// parallel-basic: Basic Parallel Coordinates Plot
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const TURBINE_CLASS = "Turbine class"; // role: category
const DIMENSIONS = ["Rotor diameter (m)", "Hub height (m)", "Rated power (MW)", "Annual yield (GWh)"]; // role: dimension_
const [ROTOR, HUB, POWER, YIELD] = DIMENSIONS;

// Data: replace this block with your own records, one object per row
// Tiny fixed-seed LCG (the browser has no seeded RNG) + Box-Muller.
let lcgSeed = 2024;
function lcgRand() {
  lcgSeed = (lcgSeed * 1664525 + 1013904223) >>> 0;
  return lcgSeed / 4294967296;
}
function randNormal() {
  const u1 = Math.max(lcgRand(), 1e-9);
  const u2 = lcgRand();
  return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
}
// Invented fleet: rotor diameter range (m) and capacity factor per class.
const classes = [
  { name: "Small onshore", rotorMean: 78, rotorSd: 13, capacityFactor: 0.28 },
  { name: "Large onshore", rotorMean: 110, rotorSd: 14, capacityFactor: 0.34 },
  { name: "Offshore", rotorMean: 140, rotorSd: 14, capacityFactor: 0.42 },
];
const data = classes.flatMap((c) =>
  Array.from({ length: 15 }, () => {
    const rotor = c.rotorMean + c.rotorSd * randNormal();
    const hub = 0.55 * rotor + 25 + 5 * randNormal();
    const power = (rotor / 100) ** 2 * 2.6 * (1 + 0.08 * randNormal());
    const annual = power * 8.76 * c.capacityFactor * (1 + 0.06 * randNormal());
    return {
      [TURBINE_CLASS]: c.name,
      [ROTOR]: rotor,
      [HUB]: hub,
      [POWER]: power,
      [YIELD]: annual,
    };
  })
);

// Plot: reads only data and the constants above
const groups = [...new Set(data.map((d) => d[TURBINE_CLASS]))];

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
  label: d[TURBINE_CLASS],
  row: d,
  data: DIMENSIONS.map((dim, i) =>
    d[dim] == null ? null : (d[dim] - mins[i]) / (maxs[i] - mins[i] || 1)
  ),
  borderColor: hexToRgba(t.palette[groups.indexOf(d[TURBINE_CLASS])], 0.6),
  borderWidth: 2,
  pointRadius: 0,
  pointHoverRadius: 0,
  pointHitRadius: 12,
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
    interaction: { mode: "nearest", intersect: true },
    plugins: {
      title: {
        display: true,
        text: "parallel-basic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
      },
      legend: {
        title: { display: true, text: TURBINE_CLASS, color: t.ink, font: { size: 16 } },
        labels: {
          color: t.ink,
          font: { size: 16 },
          boxWidth: 24,
          // Collapse the per-observation datasets into one entry per class.
          generateLabels: () =>
            groups.map((name, i) => ({
              text: name,
              fillStyle: t.palette[i],
              strokeStyle: t.palette[i],
              lineWidth: 2,
              fontColor: t.ink,
              datasetIndex: data.findIndex((d) => d[TURBINE_CLASS] === name),
            })),
        },
        onClick: null,
      },
      tooltip: {
        callbacks: {
          title: (items) => items[0].dataset.label,
          // Show the turbine's real values, not the normalized ones.
          label: (item) => {
            const row = item.dataset.row;
            return DIMENSIONS.map((dim) => `${dim}: ${row[dim].toFixed(1)}`);
          },
        },
      },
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
          text: "Normalized value (min–max scaled per axis)",
          color: t.ink,
          font: { size: 16 },
        },
      },
    },
  },
});
