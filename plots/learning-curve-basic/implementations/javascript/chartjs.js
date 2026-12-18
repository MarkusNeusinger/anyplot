// anyplot.ai
// learning-curve-basic: Model Learning Curve
// Library: chartjs 4.6.1 | JavaScript 22.24.0
// Quality: pending | Updated: 2026-12-18

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your table's column names
const SIZE = "Training Set Size (samples)"; // role: train_sizes
const FOLD = "Fold"; // role: fold
const TRAIN = "Training score"; // role: train_scores
const VALIDATION = "Validation score"; // role: validation_scores
const METRIC = "Cross-Validation Accuracy"; // role: extra

// Data: replace this block with your own rows, one per training size and fold
// (for example the stacked output of scikit-learn's learning_curve).
// Digit-classifier learning curve: 8 cross-validation folds at 10 training sizes.
const sizes = [90, 180, 360, 540, 720, 900, 1080, 1260, 1440, 1617];
const trainCenter = [0.996, 0.994, 0.993, 0.992, 0.99, 0.988, 0.987, 0.986, 0.985, 0.984];
const trainSpread = [0.002, 0.003, 0.004, 0.004, 0.005, 0.005, 0.005, 0.005, 0.005, 0.005];
const valCenter = [0.87, 0.905, 0.928, 0.941, 0.949, 0.954, 0.958, 0.961, 0.963, 0.965];
const valSpread = [0.035, 0.03, 0.025, 0.022, 0.02, 0.018, 0.017, 0.016, 0.015, 0.015];
const foldOffsets = [-1.5, -1, -0.5, -0.2, 0.2, 0.5, 1, 1.5]; // zero-mean fold deviations
const data = sizes.flatMap((size, i) =>
  foldOffsets.map((_, k) => ({
    [SIZE]: size,
    [FOLD]: k + 1,
    [TRAIN]: trainCenter[i] + trainSpread[i] * foldOffsets[(k + i) % foldOffsets.length],
    [VALIDATION]: valCenter[i] + valSpread[i] * foldOffsets[(k + 2 * i + 3) % foldOffsets.length],
  })),
);

// Plot: mean and standard deviation across folds at every training size
const sizeList = [...new Set(data.map((d) => d[SIZE]))];
const stats = (col) =>
  sizeList.map((size) => {
    const v = data.filter((d) => d[SIZE] === size).map((d) => d[col]);
    const mean = v.reduce((a, b) => a + b, 0) / v.length;
    const sd = v.length > 1 ? Math.sqrt(v.reduce((a, b) => a + (b - mean) ** 2, 0) / (v.length - 1)) : 0;
    return { size, mean, sd };
  });
const trainStats = stats(TRAIN);
const valStats = stats(VALIDATION);

const hexToRgba = (hex, alpha) =>
  `rgba(${parseInt(hex.slice(1, 3), 16)}, ${parseInt(hex.slice(3, 5), 16)}, ${parseInt(hex.slice(5, 7), 16)}, ${alpha})`;
const points = (s, f) => s.map((r) => ({ x: r.size, y: f(r) }));

const lo = Math.min(...[...trainStats, ...valStats].map((r) => r.mean - r.sd));
const hi = Math.max(...[...trainStats, ...valStats].map((r) => r.mean + r.sd));
const pad = (hi - lo) * 0.05;

const trainColor = t.palette[0];
const valColor = t.palette[1];

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// Bands are fill-only dataset pairs drawn first (hidden from the legend),
// so the mean lines sit on top of them.
const band = (label, s, color) => [
  { label: `${label} ±1 SD`, data: points(s, (r) => r.mean + r.sd), borderWidth: 0, pointRadius: 0, fill: false },
  {
    label: `${label} ±1 SD`,
    data: points(s, (r) => r.mean - r.sd),
    borderWidth: 0,
    pointRadius: 0,
    backgroundColor: hexToRgba(color, 0.18),
    fill: "-1",
  },
];
const line = (label, s, color) => ({
  label,
  data: points(s, (r) => r.mean),
  borderColor: color,
  backgroundColor: color,
  pointBackgroundColor: color,
  borderWidth: 3.5,
  pointRadius: 5,
  fill: false,
});

new Chart(canvas, {
  type: "line",
  data: {
    datasets: [
      ...band(TRAIN, trainStats, trainColor),
      ...band(VALIDATION, valStats, valColor),
      line(TRAIN, trainStats, trainColor),
      line(VALIDATION, valStats, valColor),
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    plugins: {
      title: {
        display: true,
        text: "learning-curve-basic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
      },
      legend: {
        labels: {
          color: t.ink,
          font: { size: 16 },
          filter: (item) => !item.text.includes("±1 SD"),
        },
      },
    },
    scales: {
      x: {
        type: "linear",
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
        title: { display: true, text: SIZE, color: t.ink, font: { size: 16 } },
      },
      y: {
        min: lo - pad,
        max: Math.min(1, hi + pad), // accuracy cannot exceed 1
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
        title: { display: true, text: METRIC, color: t.ink, font: { size: 16 } },
      },
    },
  },
});
