// anyplot.ai
// coefficient-confidence: Coefficient Plot with Confidence Intervals
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;
// `muted` (other/rest/confidence-band-fill anchor) isn't in ANYPLOT_TOKENS —
// derive it from the theme per the style guide's theme-adaptive value.
const MUTED = window.ANYPLOT_THEME === "dark" ? "#A8A79F" : "#6B6A63";

// Columns: set these to your data's column names
const VARIABLE = "Variable";  // role: variable
const COEFFICIENT = "Coefficient Estimate ($1,000s per standard deviation)";  // role: coefficient
const CI_LOWER = "CI lower";  // role: ci_lower
const CI_UPPER = "CI upper";  // role: ci_upper
const SIGNIFICANT = "Significant";  // role: significant

// Data: coefficients from a multiple linear regression on standardized predictors
// (price change per one standard deviation), ordered by |coefficient| descending
const data = [
  { [VARIABLE]: "Square Footage", [COEFFICIENT]: 42.8, [CI_LOWER]: 36.1, [CI_UPPER]: 49.5, [SIGNIFICANT]: true },
  { [VARIABLE]: "Distance to City Center", [COEFFICIENT]: -31.4, [CI_LOWER]: -39.2, [CI_UPPER]: -23.6, [SIGNIFICANT]: true },
  { [VARIABLE]: "Bathrooms", [COEFFICIENT]: 24.6, [CI_LOWER]: 16.3, [CI_UPPER]: 32.9, [SIGNIFICANT]: true },
  { [VARIABLE]: "Age of Home", [COEFFICIENT]: -19.7, [CI_LOWER]: -28.5, [CI_UPPER]: -10.9, [SIGNIFICANT]: true },
  { [VARIABLE]: "Garage Spaces", [COEFFICIENT]: 16.2, [CI_LOWER]: 7.4, [CI_UPPER]: 25.0, [SIGNIFICANT]: true },
  { [VARIABLE]: "Lot Size", [COEFFICIENT]: 11.5, [CI_LOWER]: 2.1, [CI_UPPER]: 20.9, [SIGNIFICANT]: true },
  { [VARIABLE]: "Bedrooms", [COEFFICIENT]: 7.8, [CI_LOWER]: -2.6, [CI_UPPER]: 18.2, [SIGNIFICANT]: false },
  { [VARIABLE]: "Renovated Kitchen", [COEFFICIENT]: 5.3, [CI_LOWER]: -4.9, [CI_UPPER]: 15.5, [SIGNIFICANT]: false },
];

// Plot: reads only data and the constants above
// Point marker is a narrow capsule whose width is a fixed share of the full interval span
const span = Math.max(...data.map((d) => d[CI_UPPER])) - Math.min(...data.map((d) => d[CI_LOWER]));
const half = span * 0.004;
const labels = data.map((d) => d[VARIABLE]);
const ciRanges = data.map((d) => [d[CI_LOWER], d[CI_UPPER]]);
const significantEstimates = data.map((d) => (d[SIGNIFICANT] ? [d[COEFFICIENT] - half, d[COEFFICIENT] + half] : null));
const notSignificantEstimates = data.map((d) => (d[SIGNIFICANT] ? null : [d[COEFFICIENT] - half, d[COEFFICIENT] + half]));
// The zero line sits on a hidden 0..1 value axis, so it spans the full plot height
const zeroLine = [{ x: 0, y: 0 }, { x: 0, y: 1 }];

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "bar",
  data: {
    labels,
    datasets: [
      {
        label: "95% Confidence Interval",
        data: ciRanges,
        backgroundColor: MUTED + "55",
        borderWidth: 0,
        barThickness: 6,
        borderSkipped: false,
        grouped: false,
        yAxisID: "y",
      },
      {
        type: "line",
        yAxisID: "yZero",
        label: "Zero effect",
        data: zeroLine,
        borderColor: t.inkSoft,
        borderWidth: 2,
        borderDash: [8, 6],
        pointRadius: 0,
        fill: false,
        tension: 0,
      },
      {
        label: "Significant (95% CI excludes 0)",
        data: significantEstimates,
        backgroundColor: t.palette[0],
        borderWidth: 0,
        barThickness: 20,
        borderRadius: 10,
        borderSkipped: false,
        grouped: false,
        yAxisID: "y",
      },
      {
        label: "Not significant",
        data: notSignificantEstimates,
        backgroundColor: MUTED,
        borderWidth: 0,
        barThickness: 20,
        borderRadius: 10,
        borderSkipped: false,
        grouped: false,
        yAxisID: "y",
      },
    ],
  },
  options: {
    indexAxis: "y",
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 8, right: 24, bottom: 8, left: 8 } },
    plugins: {
      title: {
        display: true,
        text: "coefficient-confidence · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "500" },
        padding: { bottom: 20 },
      },
      legend: {
        position: "bottom",
        labels: { color: t.ink, font: { size: 15 }, boxWidth: 24, padding: 18 },
      },
      tooltip: {
        filter: (item) => item.dataset.yAxisID === "y",
        callbacks: {
          label: (item) => {
            const [lo, hi] = item.raw;
            return item.datasetIndex === 0
              ? `95% CI: ${lo} to ${hi} ($1,000s per standard deviation)`
              : `Estimate: ${((lo + hi) / 2).toFixed(1)} ($1,000s per standard deviation)`;
          },
        },
      },
    },
    scales: {
      x: {
        title: { display: true, text: COEFFICIENT, color: t.ink, font: { size: 17 } },
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
      },
      yZero: { type: "linear", min: 0, max: 1, display: false, grid: { display: false } },
      y: {
        ticks: { color: t.ink, font: { size: 15 } },
        grid: { display: false },
      },
    },
  },
});
