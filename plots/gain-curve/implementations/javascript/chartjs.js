// anyplot.ai
// gain-curve: Cumulative Gains Chart
// Library: chartjs 4.4.7 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-05

//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;
const INK_MUTED = t.theme === "light" ? "#6B6A63" : "#A8A79F";

function hexToRgba(hex, alpha) {
  const r = parseInt(hex.slice(1, 3), 16);
  const g = parseInt(hex.slice(3, 5), 16);
  const b = parseInt(hex.slice(5, 7), 16);
  return `rgba(${r}, ${g}, ${b}, ${alpha})`;
}

// Columns: set these to your data's column names
const OUTCOME = "Responded"; // role: y_true
const SCORE = "Predicted probability"; // role: y_score

// Data: simulated marketing-campaign response model, one object per customer
const data = (() => {
  // Fixed-seed LCG (no seeded Math.random in the browser)
  let seed = 42;
  const rand = () => {
    seed = (seed * 1664525 + 1013904223) % 4294967296;
    return seed / 4294967296;
  };
  const rows = [];
  for (let i = 0; i < 2000; i++) {
    const affinity = rand(); // latent propensity to respond, uniform 0..1
    const responded = rand() < affinity * affinity * 0.4 ? 1 : 0; // ~13% base rate, concentrated at high affinity
    const score = Math.max(0, Math.min(1, affinity + (rand() - 0.5) * 0.35)); // noisy model prediction of affinity
    rows.push({ [OUTCOME]: responded, [SCORE]: score });
  }
  return rows;
})();

// Plot: reads only data and the constants above
// Rank by predicted probability, descending — the gains-chart targeting order
const ranked = [...data].sort((a, b) => b[SCORE] - a[SCORE]);
const n = ranked.length;
const totalPositives = ranked.reduce((sum, d) => sum + d[OUTCOME], 0);
const positiveRatePct = (totalPositives / n) * 100;

// Model curve: cumulative % of positives captured vs. % of population targeted
const modelCurve = [{ x: 0, y: 0 }];
const stride = Math.ceil(n / 200);
let cumulativePositives = 0;
ranked.forEach((d, i) => {
  cumulativePositives += d[OUTCOME];
  if ((i + 1) % stride === 0 || i === n - 1) {
    modelCurve.push({
      x: ((i + 1) / n) * 100,
      y: (cumulativePositives / totalPositives) * 100,
    });
  }
});

// Reference curves
const randomBaseline = [
  { x: 0, y: 0 },
  { x: 100, y: 100 },
];
const perfectModel = [
  { x: 0, y: 0 },
  { x: positiveRatePct, y: 100 },
  { x: 100, y: 100 },
];

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "line",
  data: {
    datasets: [
      {
        label: "Model",
        data: modelCurve,
        borderColor: t.palette[0], // Imprint pos 1 — brand green
        backgroundColor: hexToRgba(t.palette[0], 0.15), // low-alpha fill reinforces the "gain" area under the curve
        borderWidth: 3.5,
        pointRadius: 0,
        tension: 0, // drawn straight through the computed points, not smoothed
        fill: "origin",
      },
      {
        label: "Perfect model",
        data: perfectModel,
        borderColor: INK_MUTED,
        backgroundColor: INK_MUTED, // legend swatch fill; line itself has no area fill
        borderWidth: 2,
        borderDash: [3, 3],
        pointRadius: 0,
        pointStyle: "line", // legend swatch is a plain line segment (the legend ignores borderDash)
        tension: 0,
        fill: false,
      },
      {
        label: "Random selection",
        data: randomBaseline,
        borderColor: t.ink,
        backgroundColor: t.ink, // legend swatch fill; line itself has no area fill
        borderWidth: 2,
        borderDash: [8, 6],
        pointRadius: 0,
        pointStyle: "line", // legend swatch is a plain line segment (the legend ignores borderDash)
        tension: 0,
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
        text: "gain-curve · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "500" },
        padding: { top: 12, bottom: 6 },
      },
      subtitle: {
        display: true,
        text: "Marketing campaign response model — customers ranked by predicted probability",
        color: t.inkSoft,
        font: { size: 14, style: "italic" },
        padding: { bottom: 14 },
      },
      legend: {
        position: "top",
        labels: {
          color: t.ink,
          font: { size: 16 },
          padding: 24,
          usePointStyle: true,
          pointStyleWidth: 40,
        },
      },
    },
    scales: {
      x: {
        type: "linear",
        min: 0,
        max: 100,
        title: {
          display: true,
          text: "Population Targeted (%)",
          color: t.ink,
          font: { size: 16, weight: "500" },
          padding: { top: 8 },
        },
        ticks: {
          color: t.inkSoft,
          font: { size: 14 },
          stepSize: 20,
          callback: (val) => val + "%",
        },
        grid: { display: false },
      },
      y: {
        type: "linear",
        min: 0,
        max: 100,
        title: {
          display: true,
          text: "Positive Cases Captured (%)",
          color: t.ink,
          font: { size: 16, weight: "500" },
          padding: { bottom: 8 },
        },
        ticks: {
          color: t.inkSoft,
          font: { size: 14 },
          stepSize: 20,
          callback: (val) => val + "%",
        },
        grid: { color: t.grid },
      },
    },
  },
});
