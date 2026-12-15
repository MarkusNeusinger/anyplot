// anyplot.ai
// point-basic: Point Estimate Plot
// Library: chartjs 4.4.7 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-05

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const PREDICTOR = "Predictor";  // role: category
const ESTIMATE = "Standardized Coefficient";  // role: estimate
const LOWER = "CI lower (95%)";  // role: lower_bound
const UPPER = "CI upper (95%)";  // role: upper_bound

// Data: replace this block with your own records, one object per row
// Standardized regression coefficients predicting home sale price, with 95%
// confidence intervals, sorted by effect size (strongest positive on top).
const data = [
  { [PREDICTOR]: "Square Footage", [ESTIMATE]: 0.42, [LOWER]: 0.35, [UPPER]: 0.49 },
  { [PREDICTOR]: "Renovated", [ESTIMATE]: 0.31, [LOWER]: 0.19, [UPPER]: 0.43 },
  { [PREDICTOR]: "Bathrooms", [ESTIMATE]: 0.18, [LOWER]: 0.09, [UPPER]: 0.27 },
  { [PREDICTOR]: "Garage Spaces", [ESTIMATE]: 0.12, [LOWER]: 0.02, [UPPER]: 0.22 },
  { [PREDICTOR]: "Lot Size", [ESTIMATE]: 0.08, [LOWER]: -0.03, [UPPER]: 0.19 },
  { [PREDICTOR]: "Age of Home", [ESTIMATE]: -0.15, [LOWER]: -0.24, [UPPER]: -0.06 },
  { [PREDICTOR]: "Distance to Downtown", [ESTIMATE]: -0.22, [LOWER]: -0.31, [UPPER]: -0.13 },
];

// Plot: reads only data and the constants above
const labels = data.map((d) => d[PREDICTOR]);

const withAlpha = (hex, alpha) => {
  const r = parseInt(hex.slice(1, 3), 16);
  const g = parseInt(hex.slice(3, 5), 16);
  const b = parseInt(hex.slice(5, 7), 16);
  return `rgba(${r}, ${g}, ${b}, ${alpha})`;
};

// --- Title (length-scaled per anyplot title rules) -------------------------
const title = "House Price Model Coefficients · point-basic · javascript · chartjs · anyplot.ai";
const titleFontSize = title.length > 67 ? Math.max(14, Math.round(22 * (67 / title.length))) : 22;

// --- Custom draw plugins (native Chart.js plugin API, no external deps) ----
// Dashed reference line at the null-effect value (x = 0).
const referenceLinePlugin = {
  id: "referenceLine",
  beforeDatasetsDraw(chart) {
    const { ctx, chartArea, scales } = chart;
    const xZero = scales.x.getPixelForValue(0);
    if (xZero < chartArea.left || xZero > chartArea.right) return;
    ctx.save();
    ctx.strokeStyle = t.inkSoft;
    ctx.lineWidth = 1.5;
    ctx.setLineDash([6, 6]);
    ctx.beginPath();
    ctx.moveTo(xZero, chartArea.top);
    ctx.lineTo(xZero, chartArea.bottom);
    ctx.stroke();
    ctx.restore();
  },
};

// Caps at each confidence-interval endpoint, derived from the floating bar's
// real pixel bounds (chart.getDatasetMeta), not decorative marks.
const errorCapsPlugin = {
  id: "errorCaps",
  afterDatasetsDraw(chart) {
    const meta = chart.getDatasetMeta(0);
    const ctx = chart.ctx;
    const capHalf = 9;
    ctx.save();
    ctx.strokeStyle = t.palette[0];
    ctx.lineWidth = 2.5;
    meta.data.forEach((bar) => {
      [bar.x, bar.base].forEach((px) => {
        ctx.beginPath();
        ctx.moveTo(px, bar.y - capHalf);
        ctx.lineTo(px, bar.y + capHalf);
        ctx.stroke();
      });
    });
    ctx.restore();
  },
};

// --- Mount -------------------------------------------------------------------
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// --- Chart (mixed bar + line: floating bar draws the CI, line draws the point estimate marker only)
new Chart(canvas, {
  data: {
    labels,
    datasets: [
      {
        type: "bar",
        label: "95% CI",
        data: data.map((d) => [d[LOWER], d[UPPER]]),
        backgroundColor: withAlpha(t.palette[0], 0.35),
        barThickness: 6,
        borderWidth: 0,
      },
      {
        type: "line",
        label: "Estimate",
        data: data.map((d) => d[ESTIMATE]),
        showLine: false,
        pointStyle: "circle",
        pointRadius: 9,
        pointBackgroundColor: t.palette[0],
        pointBorderColor: t.pageBg,
        pointBorderWidth: 2,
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
      title: { display: true, text: title, color: t.ink, font: { size: titleFontSize, weight: 600 } },
      legend: { display: false },
    },
    scales: {
      x: {
        title: { display: true, text: `${ESTIMATE} (95% CI)`, color: t.ink, font: { size: 16 } },
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
      },
      y: {
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { display: false },
      },
    },
  },
  plugins: [referenceLinePlugin, errorCapsPlugin],
});
