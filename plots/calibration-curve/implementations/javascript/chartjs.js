// anyplot.ai
// calibration-curve: Calibration Curve
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const Y_TRUE = "Actual default (0/1)"; // role: y_true
const Y_PROB = ["Loan default model"]; // role: y_prob

// Data: replace this block with your own records, one object per row
// Loan default risk model: actual default (0/1) and the predicted default
// probability from a mildly overconfident classifier. A small LCG gives
// reproducible pseudo-randomness (the browser has no seeded RNG).
let seed = 42;
const rand = () => {
  seed = (1103515245 * seed + 12345) % 2147483648;
  return seed / 2147483648;
};
const data = Array.from({ length: 3000 }, () => {
  const trueRisk = rand();
  const defaulted = rand() < trueRisk ? 1 : 0;
  // Overconfident model: pushes predictions away from 0.5 toward the extremes.
  const predictedRisk = Math.min(0.99, Math.max(0.01, 0.5 + (trueRisk - 0.5) * 1.4));
  return { [Y_TRUE]: defaulted, [Y_PROB[0]]: predictedRisk };
});

// Plot: reads only data and the constants above
const binCount = 10;
const series = Y_PROB.map((model) => {
  // Rows with a missing outcome or probability have no place in a bin.
  const rows = data.filter((d) => d[Y_TRUE] != null && d[model] != null);
  // Brier score: mean squared error between predicted probability and outcome
  const brier = rows.reduce((sum, d) => sum + (d[model] - d[Y_TRUE]) ** 2, 0) / rows.length;
  // Bin predictions into equal-width intervals, then compute per-bin means
  const bins = Array.from({ length: binCount }, () => ({ probSum: 0, positives: 0, count: 0 }));
  rows.forEach((d) => {
    const bin = bins[Math.min(binCount - 1, Math.floor(d[model] * binCount))];
    bin.probSum += d[model];
    bin.positives += d[Y_TRUE];
    bin.count += 1;
  });
  const points = bins.filter((bin) => bin.count > 0).map((bin) => ({ x: bin.probSum / bin.count, y: bin.positives / bin.count }));
  return { model, brier, points };
});

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "line",
  data: {
    datasets: [
      {
        label: "Perfect calibration",
        data: [
          { x: 0, y: 0 },
          { x: 1, y: 1 },
        ],
        borderColor: t.ink,
        backgroundColor: "transparent",
        borderDash: [8, 6],
        borderWidth: 2,
        pointRadius: 0,
        fill: false,
        tension: 0,
      },
      ...series.map(({ model, brier, points }, i) => ({
        label: `${model} (Brier score: ${brier.toFixed(3)})`,
        data: points,
        borderColor: t.palette[i],
        backgroundColor: `${t.palette[i]}33`,
        borderWidth: 3,
        pointRadius: 7,
        pointHoverRadius: 7,
        pointBackgroundColor: t.palette[i],
        pointBorderColor: t.pageBg,
        pointBorderWidth: 1.5,
        fill: 0,
        tension: 0,
      })),
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: 24 },
    plugins: {
      title: {
        display: true,
        text: "calibration-curve · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "500" },
        padding: { bottom: 20 },
      },
      legend: {
        position: "bottom",
        labels: { color: t.ink, font: { size: 16 }, boxWidth: 24, padding: 20 },
      },
    },
    scales: {
      x: {
        type: "linear",
        min: 0,
        max: 1,
        ticks: { color: t.inkSoft, font: { size: 14 }, stepSize: 0.2 },
        grid: { display: false },
        title: { display: true, text: "Mean Predicted Probability", color: t.ink, font: { size: 16 } },
      },
      y: {
        type: "linear",
        min: 0,
        max: 1,
        ticks: { color: t.inkSoft, font: { size: 14 }, stepSize: 0.2 },
        grid: { color: t.grid },
        title: { display: true, text: "Fraction of Positives", color: t.ink, font: { size: 16 } },
      },
    },
  },
});
