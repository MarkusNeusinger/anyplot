// anyplot.ai
// violin-split: Split Violin Plot
// Library: chartjs 4.4.7 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-09

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const SUBJECT = "Subject"; // role: category
const SCORE = "Exam score (points, 0-100)"; // role: value
const COHORT = "Cohort"; // role: split_group

// Data: replace this block with your own records, one object per row
const data = (() => {
  const rows = [];
  // Deterministic LCG, since the browser has no seeded RNG
  let state = 2026;
  const rng = () => {
    state = (Math.imul(1664525, state) + 1013904223) >>> 0;
    return state / 4294967296;
  };
  const randNormal = (mean, sd) => {
    const u1 = Math.max(rng(), 1e-9);
    const u2 = rng();
    return mean + Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2) * sd;
  };
  const subjects = [
    { name: "Reading", control: [68, 10], treatment: [74, 9] },
    { name: "Writing", control: [65, 12], treatment: [71, 8] },
    { name: "Math", control: [60, 14], treatment: [60, 14] },
    { name: "Science", control: [70, 9], treatment: [82, 7] },
    { name: "History", control: [72, 11], treatment: [75, 13] },
  ];
  for (const s of subjects) {
    for (const [cohort, [mean, sd]] of [["Control", s.control], ["New method", s.treatment]]) {
      for (let i = 0; i < 130; i++) {
        rows.push({ [SUBJECT]: s.name, [COHORT]: cohort, [SCORE]: Math.min(100, Math.max(20, randNormal(mean, sd))) });
      }
    }
  }
  return rows;
})();

// Plot: reads only data and the constants above
const subjects = [...new Set(data.map((d) => d[SUBJECT]))];
const cohorts = [...new Set(data.map((d) => d[COHORT]))];
const GRID_SIZE = 110;
const MAX_HALF_WIDTH = 0.42; // widest point of a half, in category units
const MARKER_OFFSET = 0.09; // distance of the quartile markers from the center line

function quantile(sorted, q) {
  const idx = q * (sorted.length - 1);
  const lo = Math.floor(idx);
  const hi = Math.ceil(idx);
  return sorted[lo] + (sorted[hi] - sorted[lo]) * (idx - lo);
}

// Gaussian KDE with Silverman's bandwidth
function gaussianKde(values, points) {
  const n = values.length;
  const m = values.reduce((s, v) => s + v, 0) / n;
  const sd = Math.sqrt(values.reduce((s, v) => s + (v - m) ** 2, 0) / (n - 1));
  const h = 1.06 * sd * n ** (-1 / 5);
  const norm = 1 / (n * h * Math.sqrt(2 * Math.PI));
  return points.map((p) => values.reduce((s, v) => s + Math.exp(-0.5 * ((p - v) / h) ** 2), 0) * norm);
}

const hexToRgba = (hex, alpha) =>
  `rgba(${parseInt(hex.slice(1, 3), 16)}, ${parseInt(hex.slice(3, 5), 16)}, ${parseInt(hex.slice(5, 7), 16)}, ${alpha})`;

const allScores = data.map((d) => d[SCORE]).filter((v) => v != null);
const dataMin = Math.min(...allScores);
const dataMax = Math.max(...allScores);
const axisPad = (dataMax - dataMin) * 0.02;

const halfDatasets = [];
const iqrPoints = cohorts.map(() => []);
const medianPoints = cohorts.map(() => []);

subjects.forEach((subject, si) => {
  const center = si + 1;
  const groups = cohorts.map((c) =>
    data
      .filter((d) => d[SUBJECT] === subject && d[COHORT] === c && d[SCORE] != null)
      .map((d) => d[SCORE])
      .sort((a, b) => a - b),
  );
  const lo = Math.min(...groups.map((g) => g[0]));
  const hi = Math.max(...groups.map((g) => g[g.length - 1]));
  const grid = Array.from({ length: GRID_SIZE }, (_, j) => lo + (j * (hi - lo)) / (GRID_SIZE - 1));

  groups.forEach((values, gi) => {
    const side = gi === 0 ? -1 : 1; // first cohort left, second right
    const density = gaussianKde(values, grid);
    const scale = MAX_HALF_WIDTH / Math.max(...density);
    halfDatasets.push({
      type: "line",
      indexAxis: "y",
      label: si === 0 ? cohorts[gi] : "",
      data: grid.map((y, j) => ({ x: center + side * density[j] * scale, y })),
      fill: { target: { value: center } },
      backgroundColor: hexToRgba(t.palette[gi], 0.55),
      borderColor: t.palette[gi],
      borderWidth: 2.5,
      pointRadius: 0,
      pointHitRadius: 0,
      tension: 0.25,
    });
    const x = center + side * MARKER_OFFSET;
    iqrPoints[gi].push({ x, y: quantile(values, 0.25) }, { x, y: quantile(values, 0.75) }, { x: NaN, y: NaN });
    medianPoints[gi].push({ x, y: quantile(values, 0.5) });
  });
});

const iqrDatasets = cohorts.map((_, gi) => ({
  type: "scatter",
  label: "",
  data: iqrPoints[gi],
  showLine: true,
  borderColor: t.ink,
  borderWidth: 3,
  pointRadius: 0,
}));
const medianDatasets = cohorts.map((_, gi) => ({
  type: "scatter",
  label: "",
  data: medianPoints[gi],
  pointStyle: "circle",
  pointRadius: 6,
  backgroundColor: t.pageBg,
  borderColor: t.palette[gi],
  borderWidth: 2.5,
}));

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "line",
  data: { datasets: [...halfDatasets, ...iqrDatasets, ...medianDatasets] },
  options: {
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
        onClick: null,
        labels: {
          color: t.ink,
          font: { size: 16 },
          filter: (item) => item.text !== "",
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
        min: Math.floor((dataMin - axisPad) / 5) * 5,
        max: Math.ceil((dataMax + axisPad) / 5) * 5,
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
        title: { display: true, text: SCORE, color: t.ink, font: { size: 16 } },
      },
    },
  },
});
