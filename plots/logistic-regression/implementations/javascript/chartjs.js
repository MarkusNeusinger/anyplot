// anyplot.ai
// logistic-regression: Logistic Regression Curve Plot
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// Constants
const THRESHOLD = 0.5; // default decision threshold of a binary classifier
const Z_95 = 1.96; // two-sided 95% normal quantile

// Columns: set these to your data's column names
const GLUCOSE = "Fasting Glucose Level (mg/dL)"; // role: x
const DIABETES = "Diabetes"; // role: y
const PROBABILITY = "Predicted Probability of Diabetes"; // role: probability
const CI_LOWER = "CI lower"; // role: ci_lower
const CI_UPPER = "CI upper"; // role: ci_upper

// Data: replace this block with your own records, one object per row
// (the fit and its 95% interval are computed here from the simulated outcomes)
const data = (() => {
  let seed = 42;
  const rand = () => {
    seed = (seed * 1103515245 + 12345) & 0x7fffffff;
    return seed / 0x7fffffff;
  };
  const n = 150;
  const rows = [];
  for (let i = 0; i < n; i++) {
    const glucose = 70 + rand() * 130;
    const trueProbability = 1 / (1 + Math.exp(-0.08 * (glucose - 140)));
    rows.push({ x: glucose, label: rand() < trueProbability ? 1 : 0 });
  }

  // Gradient-descent logistic regression on standardized x, with the
  // coefficient covariance from the Fisher information at the optimum
  const xMean = rows.reduce((s, r) => s + r.x, 0) / n;
  const xStd = Math.sqrt(rows.reduce((s, r) => s + (r.x - xMean) ** 2, 0) / n);
  let b0 = 0;
  let b1 = 0;
  for (let epoch = 0; epoch < 1500; epoch++) {
    let g0 = 0;
    let g1 = 0;
    for (const r of rows) {
      const z = (r.x - xMean) / xStd;
      const err = 1 / (1 + Math.exp(-(b0 + b1 * z))) - r.label;
      g0 += err;
      g1 += err * z;
    }
    b0 -= (0.5 * g0) / n;
    b1 -= (0.5 * g1) / n;
  }
  let sw = 0;
  let swz = 0;
  let swzz = 0;
  for (const r of rows) {
    const z = (r.x - xMean) / xStd;
    const p = 1 / (1 + Math.exp(-(b0 + b1 * z)));
    sw += p * (1 - p);
    swz += p * (1 - p) * z;
    swzz += p * (1 - p) * z * z;
  }
  const det = sw * swzz - swz * swz;

  return rows.map((r) => {
    const z = (r.x - xMean) / xStd;
    const logit = b0 + b1 * z;
    const se = Math.sqrt((swzz - 2 * z * swz + z * z * sw) / det);
    const sig = (v) => 1 / (1 + Math.exp(-v));
    return {
      [GLUCOSE]: r.x,
      [DIABETES]: r.label,
      [PROBABILITY]: sig(logit),
      [CI_LOWER]: sig(logit - Z_95 * se),
      [CI_UPPER]: sig(logit + Z_95 * se),
    };
  });
})();

// Plot: reads only data and the constants above
const rows = data
  .filter((d) => [d[GLUCOSE], d[PROBABILITY], d[CI_LOWER], d[CI_UPPER]].every(Number.isFinite))
  .sort((a, b) => a[GLUCOSE] - b[GLUCOSE]);
const outcomeCut = Math.max(...rows.map((d) => d[DIABETES])) / 2;

// Observations at their exact x, jittered along y only (deterministic, by row order)
const jitter = (i) => 0.015 + ((i * 0.6180339887) % 1) * 0.055;
const classZero = [];
const classOne = [];
rows.forEach((d, i) => {
  if (d[DIABETES] > outcomeCut) classOne.push({ x: d[GLUCOSE], y: 1 - jitter(i) });
  else classZero.push({ x: d[GLUCOSE], y: jitter(i) });
});

const curvePoints = rows.map((d) => ({ x: d[GLUCOSE], y: d[PROBABILITY] }));
const bandUpperPoints = rows.map((d) => ({ x: d[GLUCOSE], y: d[CI_UPPER] }));
const bandLowerPoints = rows.map((d) => ({ x: d[GLUCOSE], y: d[CI_LOWER] }));

const xMin = Math.floor(rows[0][GLUCOSE] / 5) * 5;
const xMax = Math.ceil(rows[rows.length - 1][GLUCOSE] / 5) * 5;
const thresholdPoints = [
  { x: xMin, y: THRESHOLD },
  { x: xMax, y: THRESHOLD },
];

// Fitted coefficients recovered from the logit of the fitted probabilities
const logitOf = (p) => Math.log(p / (1 - p));
const first = rows[0];
const last = rows[rows.length - 1];
const slope = (logitOf(last[PROBABILITY]) - logitOf(first[PROBABILITY])) / (last[GLUCOSE] - first[GLUCOSE]);
const intercept = logitOf(first[PROBABILITY]) - slope * first[GLUCOSE];
const correct = rows.filter((d) => (d[PROBABILITY] >= THRESHOLD ? 1 : 0) === (d[DIABETES] > outcomeCut ? 1 : 0)).length;
const accuracyPct = Math.round((100 * correct) / rows.length);

function hexToRgba(hex, alpha) {
  const r = parseInt(hex.slice(1, 3), 16);
  const g = parseInt(hex.slice(3, 5), 16);
  const b = parseInt(hex.slice(5, 7), 16);
  return `rgba(${r}, ${g}, ${b}, ${alpha})`;
}

const curveColor = t.palette[2]; // #4467A3 blue — the fitted model, distinct from class colors

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "scatter",
  data: {
    datasets: [
      {
        type: "line",
        data: bandUpperPoints,
        borderWidth: 0,
        pointRadius: 0,
        fill: false,
        tension: 0.3,
      },
      {
        type: "line",
        label: "95% Confidence Interval",
        data: bandLowerPoints,
        borderWidth: 0,
        pointRadius: 0,
        fill: 0,
        backgroundColor: hexToRgba(curveColor, 0.16),
        tension: 0.3,
      },
      {
        type: "scatter",
        label: `No ${DIABETES} (y = 0)`,
        data: classZero,
        backgroundColor: hexToRgba(t.palette[0], 0.6),
        borderColor: t.pageBg,
        borderWidth: 1,
        pointRadius: 6,
      },
      {
        type: "scatter",
        label: `${DIABETES} (y = 1)`,
        data: classOne,
        backgroundColor: hexToRgba(t.palette[1], 0.6),
        borderColor: t.pageBg,
        borderWidth: 1,
        pointRadius: 6,
      },
      {
        type: "line",
        label: "Fitted Probability",
        data: curvePoints,
        borderColor: curveColor,
        borderWidth: 2.5,
        pointRadius: 0,
        fill: false,
        tension: 0.3,
      },
      {
        type: "line",
        label: `Decision Threshold (p = ${THRESHOLD})`,
        data: thresholdPoints,
        borderColor: t.ink,
        borderWidth: 2,
        borderDash: [8, 6],
        pointRadius: 0,
        fill: false,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    plugins: {
      title: {
        display: true,
        text: "logistic-regression · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
      },
      subtitle: {
        display: true,
        text: `Fitted model: p = sigmoid(${intercept.toFixed(2)} + ${slope.toFixed(3)} · glucose) · Accuracy: ${accuracyPct}%`,
        color: t.inkSoft,
        font: { size: 14 },
        padding: { bottom: 10 },
      },
      legend: {
        labels: {
          color: t.ink,
          font: { size: 16 },
          filter: (legendItem) => legendItem.text !== undefined,
        },
      },
    },
    scales: {
      x: {
        type: "linear",
        min: xMin,
        max: xMax,
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
        title: { display: true, text: GLUCOSE, color: t.ink, font: { size: 18 } },
      },
      y: {
        min: 0,
        max: 1,
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
        title: { display: true, text: PROBABILITY, color: t.ink, font: { size: 18 } },
      },
    },
  },
});
