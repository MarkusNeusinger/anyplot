// anyplot.ai
// violin-split: Split Violin Plot
// Library: chartjs 4.4.7 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-09

const t = window.ANYPLOT_TOKENS;

// --- Helpers: seeded generator, sampler, statistics ----------------------
function makeLcg(seed) {
  let state = seed >>> 0;
  return function next() {
    state = (Math.imul(1664525, state) + 1013904223) >>> 0;
    return state / 4294967296;
  };
}

function randNormal(rng, mean, sd) {
  const u1 = Math.max(rng(), 1e-9);
  const u2 = rng();
  return mean + sd * Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
}

function quantile(sorted, q) {
  const idx = q * (sorted.length - 1);
  const lo = Math.floor(idx);
  const hi = Math.ceil(idx);
  return sorted[lo] + (sorted[hi] - sorted[lo]) * (idx - lo);
}

function gaussianKde(values, points) {
  const n = values.length;
  const m = values.reduce((s, v) => s + v, 0) / n;
  const sd = Math.sqrt(values.reduce((s, v) => s + (v - m) ** 2, 0) / Math.max(n - 1, 1)) || 1;
  const bw = 1.06 * sd * n ** (-1 / 5);
  return points.map((p) => values.reduce((s, v) => s + Math.exp(-0.5 * ((p - v) / bw) ** 2), 0) / (n * bw));
}

// Columns: set these to your data's column names
const SUBJECT = "Subject"; // role: category
const GROUP = "Group"; // role: split_group
const SCORE = "Exam score (points)"; // role: value

// Data: exam scores by subject, control vs. new teaching method
const rng = makeLcg(2026);
const cohorts = [
  { name: "Reading", params: { Control: [68, 10], "New method": [74, 9] } },
  { name: "Writing", params: { Control: [65, 12], "New method": [71, 8] } },
  { name: "Math", params: { Control: [60, 14], "New method": [60, 14] } },
  { name: "Science", params: { Control: [70, 9], "New method": [82, 7] } },
  { name: "History", params: { Control: [72, 11], "New method": [75, 13] } },
];
const data = cohorts.flatMap((c) =>
  Object.entries(c.params).flatMap(([group, [mean, sd]]) =>
    Array.from({ length: 130 }, () => ({
      [SUBJECT]: c.name,
      [GROUP]: group,
      [SCORE]: Math.round(Math.min(100, Math.max(20, randNormal(rng, mean, sd))) * 10) / 10,
    })),
  ),
);

// Plot: reads only data and the constants above
const subjects = [...new Set(data.map((d) => d[SUBJECT]))];
const groups = [...new Set(data.map((d) => d[GROUP]))];
const groupColors = groups.map((_, i) => t.palette[i]);
const toRgba = (hex, a) =>
  `rgba(${parseInt(hex.slice(1, 3), 16)}, ${parseInt(hex.slice(3, 5), 16)}, ${parseInt(hex.slice(5, 7), 16)}, ${a})`;

const maxHalfWidth = 0.42;
const markerOffset = 0.09; // quartile/median markers sit inside each half
const gridSize = 90;

const halfDatasets = [];
const markerDatasets = [];
subjects.forEach((subject, si) => {
  const center = si + 1;
  groups.forEach((group, gi) => {
    const side = gi === 0 ? -1 : 1;
    const values = data.filter((d) => d[SUBJECT] === subject && d[GROUP] === group).map((d) => d[SCORE]);
    const sorted = [...values].sort((a, b) => a - b);
    const lo = sorted[0];
    const hi = sorted[sorted.length - 1];
    const grid = Array.from({ length: gridSize }, (_, j) => lo + ((hi - lo) * j) / (gridSize - 1));
    const density = gaussianKde(values, grid);
    const peak = Math.max(...density);

    halfDatasets.push({
      label: group,
      data: grid.map((y, j) => ({ x: center + (side * density[j] * maxHalfWidth) / peak, y })),
      borderColor: groupColors[gi],
      backgroundColor: toRgba(groupColors[gi], 0.55),
      borderWidth: 2.5,
      pointRadius: 0,
      fill: { target: { value: center } },
      order: 2,
    });

    const mx = center + side * markerOffset;
    markerDatasets.push({
      label: `${group} IQR`,
      data: [
        { x: mx, y: quantile(sorted, 0.25) },
        { x: mx, y: quantile(sorted, 0.75) },
      ],
      borderColor: t.ink,
      borderWidth: 4,
      pointRadius: 0,
      fill: false,
      order: 1,
    });
    markerDatasets.push({
      label: `${group} median`,
      data: [{ x: mx, y: quantile(sorted, 0.5) }],
      borderColor: groupColors[gi],
      backgroundColor: t.pageBg,
      pointBackgroundColor: t.pageBg,
      pointBorderColor: groupColors[gi],
      pointBorderWidth: 3,
      pointRadius: 7,
      showLine: false,
      order: 0,
    });
  });
});

const scores = data.map((d) => d[SCORE]);
const axisPad = (Math.max(...scores) - Math.min(...scores)) * 0.05;
const yMin = Math.floor((Math.min(...scores) - axisPad) / 10) * 10;
const yMax = Math.ceil((Math.max(...scores) + axisPad) / 10) * 10;

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "line",
  data: { datasets: [...markerDatasets, ...halfDatasets] },
  options: {
    indexAxis: "y",
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    plugins: {
      title: {
        display: true,
        text: "violin-split · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
      },
      subtitle: {
        display: true,
        text: "Left = control · right = new method · width = density (KDE) · tick = IQR & median",
        color: t.inkSoft,
        font: { size: 14, style: "italic" },
        padding: { bottom: 12 },
      },
      legend: {
        labels: {
          color: t.ink,
          font: { size: 16 },
          filter: (item, chart) =>
            groups.includes(item.text) && chart.datasets.findIndex((d) => d.label === item.text) === item.datasetIndex,
        },
      },
      tooltip: { enabled: false },
    },
    scales: {
      x: {
        type: "linear",
        min: 0.5,
        max: subjects.length + 0.5,
        afterBuildTicks: (axis) => {
          axis.ticks = subjects.map((_, i) => ({ value: i + 1 }));
        },
        ticks: {
          color: t.inkSoft,
          font: { size: 14 },
          callback: (value) => subjects[Math.round(value) - 1] ?? "",
        },
        grid: { display: false },
        title: { display: true, text: SUBJECT, color: t.ink, font: { size: 16 } },
      },
      y: {
        type: "linear",
        min: yMin,
        max: yMax,
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
        title: { display: true, text: SCORE, color: t.ink, font: { size: 16 } },
      },
    },
  },
});
