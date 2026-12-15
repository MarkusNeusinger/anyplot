// anyplot.ai
// pp-basic: Probability-Probability (P-P) Plot
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15
//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;

// Constants
// Error function (Abramowitz & Stegun, max error ~1.5e-7)
function erf(x) {
  const sign = x >= 0 ? 1 : -1;
  const a = Math.abs(x);
  const t1 = 1 / (1 + 0.3275911 * a);
  const poly =
    (((1.061405429 * t1 - 1.453152027) * t1 + 1.421413741) * t1 - 0.284496736) * t1 + 0.254829592;
  return sign * (1 - poly * t1 * Math.exp(-a * a));
}

function normCDF(x, mu, sigma) {
  return 0.5 * (1 + erf((x - mu) / (sigma * Math.SQRT2)));
}

// Columns: set these to your data's column names
const OBSERVED = "Fit residual (mm)";  // role: observed
const DISTRIBUTION = "Theoretical distribution";  // role: theoretical_distribution

// Data: replace this block with your own records, one object per observation
// 200 residuals (mm) of a linear fit of beam deflection against load; mildly right-skewed (z + 0.3*z^2),
// checked against a normal reference to test the normal-errors assumption
let seed = 987654321;
function lcg() {
  seed = (seed * 1664525 + 1013904223) >>> 0;
  return seed / 0x100000000;
}
function randn() {
  const u1 = Math.max(lcg(), 1e-10);
  const u2 = lcg();
  return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
}
const data = Array.from({ length: 200 }, () => {
  const z = randn();
  return { [OBSERVED]: z + 0.3 * z * z, [DISTRIBUTION]: "Normal" };
});

// Plot: reads only data and the constants above
const dist = data[0][DISTRIBUTION];
const sorted = data.map((d) => d[OBSERVED]).filter((v) => v != null).sort((a, b) => a - b);
const n = sorted.length;

// Fit the theoretical distribution: sample mean and standard deviation
const mean = sorted.reduce((s, v) => s + v, 0) / n;
const std = Math.sqrt(sorted.reduce((s, v) => s + (v - mean) ** 2, 0) / n);

// P-P coordinates: (theoretical CDF, empirical CDF) for each sorted observation
const ppPoints = sorted.map((val, i) => ({
  x: normCDF(val, mean, std),
  y: (i + 1) / (n + 1), // Hazen plotting position
}));

// 45-degree reference line: perfect distributional fit
const refLine = [
  { x: 0, y: 0 },
  { x: 1, y: 1 },
];

// KS 95% confidence band: +-1.36/sqrt(n) from the diagonal
const ksEps = 1.36 / Math.sqrt(n);
const xs = Array.from({ length: 101 }, (_, i) => i / 100);
const upperBand = xs.map((x) => ({ x, y: Math.min(1, x + ksEps) }));
const lowerBand = xs.map((x) => ({ x, y: Math.max(0, x - ksEps) }));

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// Suppress grid lines at axis boundaries (0 and 1) for an L-shaped frame
const innerGrid = (ctx) =>
  ctx.tick.value <= 0 || ctx.tick.value >= 1 ? "transparent" : t.grid;

// --- Chart -----------------------------------------------------------------
new Chart(canvas, {
  type: "scatter",
  data: {
    datasets: [
      {
        // Fill from upperBand to lowerBand (index +1) for the confidence envelope
        label: "95% confidence band",
        data: upperBand,
        type: "line",
        backgroundColor: t.palette[0] + "30",
        borderColor: "transparent",
        borderWidth: 0,
        pointRadius: 0,
        fill: "+1",
        tension: 0,
        order: 3,
      },
      {
        label: "_lower",
        data: lowerBand,
        type: "line",
        borderColor: "transparent",
        borderWidth: 0,
        pointRadius: 0,
        fill: false,
        tension: 0,
        order: 3,
      },
      {
        label: "Reference (perfect fit)",
        data: refLine,
        type: "line",
        borderColor: t.inkSoft,
        borderWidth: 2,
        borderDash: [8, 5],
        pointRadius: 0,
        fill: false,
        tension: 0,
        order: 2,
      },
      {
        label: "Empirical vs Theoretical CDF",
        data: ppPoints,
        backgroundColor: t.palette[0] + "a6",
        borderColor: t.pageBg,
        borderWidth: 1,
        pointRadius: 5,
        pointHoverRadius: 7,
        order: 1,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    // right padding balances the legend/title height so the plot area is square
    layout: { padding: { right: 94 } },
    plugins: {
      title: {
        display: true,
        text: "pp-basic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "600" },
        padding: { top: 10, bottom: 20 },
      },
      legend: {
        labels: {
          color: t.ink,
          font: { size: 14 },
          boxWidth: 14,
          padding: 16,
          filter: (item) => !item.text.startsWith("_"),
        },
      },
    },
    scales: {
      x: {
        type: "linear",
        min: 0,
        max: 1,
        border: { display: true, color: t.inkSoft },
        ticks: {
          color: t.inkSoft,
          font: { size: 14 },
          maxTicksLimit: 6,
        },
        grid: { color: innerGrid },
        title: {
          display: true,
          text: `Theoretical CDF (${dist})`,
          color: t.ink,
          font: { size: 16 },
          padding: { top: 12 },
        },
      },
      y: {
        type: "linear",
        min: 0,
        max: 1,
        border: { display: true, color: t.inkSoft },
        ticks: {
          color: t.inkSoft,
          font: { size: 14 },
          maxTicksLimit: 6,
        },
        grid: { color: innerGrid },
        title: {
          display: true,
          text: "Empirical CDF",
          color: t.ink,
          font: { size: 16 },
          padding: { bottom: 12 },
        },
      },
    },
  },
});
