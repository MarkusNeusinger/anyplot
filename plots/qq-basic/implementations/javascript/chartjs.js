// anyplot.ai
// qq-basic: Basic Q-Q Plot
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Seeded Park-Miller LCG + Box-Muller sampler, so the sample is reproducible
function makeNormalSampler(seed) {
  let state = seed;
  const uniform = () => {
    state = (state * 16807) % 2147483647;
    return state / 2147483647;
  };
  return () => {
    const u1 = Math.max(uniform(), 1e-12);
    const u2 = uniform();
    return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
  };
}

// Inverse standard-normal CDF (Acklam's rational approximation)
function normInv(p) {
  const a = [-3.969683028665376e1, 2.209460984245205e2, -2.759285104469687e2,
    1.383577518672690e2, -3.066479806614716e1, 2.506628277459239e0];
  const b = [-5.447609879822406e1, 1.615858368580409e2, -1.556989798598866e2,
    6.680131188771972e1, -1.328068155288572e1];
  const c = [-7.784894002430293e-3, -3.223964580411365e-1, -2.400758277161838e0,
    -2.549732539343734e0, 4.374664141464968e0, 2.938163982698783e0];
  const d = [7.784695709041462e-3, 3.224671290700398e-1, 2.445134137142996e0,
    3.754408661907416e0];
  const pLow = 0.02425;
  if (p < pLow) {
    const q = Math.sqrt(-2 * Math.log(p));
    return (((((c[0] * q + c[1]) * q + c[2]) * q + c[3]) * q + c[4]) * q + c[5]) /
      ((((d[0] * q + d[1]) * q + d[2]) * q + d[3]) * q + 1);
  }
  if (p <= 1 - pLow) {
    const q = p - 0.5;
    const r = q * q;
    return (((((a[0] * r + a[1]) * r + a[2]) * r + a[3]) * r + a[4]) * r + a[5]) * q /
      (((((b[0] * r + b[1]) * r + b[2]) * r + b[3]) * r + b[4]) * r + 1);
  }
  return -normInv(1 - p);
}

// Columns: set these to your data's column names
const RESIDUAL = "Standardized residual";  // role: sample

// Data: standardized residuals from a precision gauge calibration run
const nextNormal = makeNormalSampler(42);
const data = Array.from({ length: 100 }, () => ({ [RESIDUAL]: nextNormal() }));

// Plot: reads only data and the constants above
const sample = data.map((d) => d[RESIDUAL]).filter((v) => v != null).sort((x, y) => x - y);
const n = sample.length;
const qqPoints = sample.map((y, i) => ({ x: normInv((i + 0.5) / n), y }));

// Reference line through the quartiles of the sample and of the standard normal
const quantile = (p) => {
  const pos = p * (n - 1);
  const lower = Math.floor(pos);
  return sample[lower] + (sample[Math.min(lower + 1, n - 1)] - sample[lower]) * (pos - lower);
};
const slope = (quantile(0.75) - quantile(0.25)) / (normInv(0.75) - normInv(0.25));
const intercept = quantile(0.25) - slope * normInv(0.25);

const xs = qqPoints.map((p) => p.x);
const ys = qqPoints.map((p) => p.y);
const xPad = (Math.max(...xs) - Math.min(...xs)) * 0.06;
const yPad = (Math.max(...ys) - Math.min(...ys)) * 0.06;
// Padded extremes rounded outward to whole numbers, so every tick is an integer
const xMin = Math.floor(Math.min(...xs) - xPad);
const xMax = Math.ceil(Math.max(...xs) + xPad);
const yMin = Math.floor(Math.min(...ys) - yPad);
const yMax = Math.ceil(Math.max(...ys) + yPad);
const referenceLine = [xMin, xMax].map((x) => ({ x, y: intercept + slope * x }));

const canvas = document.createElement('canvas');
document.getElementById('container').appendChild(canvas);

// Title font scales with length (baseline: 22px at 67 chars)
const titleText = 'Calibration Residuals · qq-basic · javascript · chartjs · anyplot.ai';
const titleSize = Math.max(14, Math.round(22 * 67 / titleText.length));

new Chart(canvas, {
  type: 'scatter',
  data: {
    datasets: [
      {
        type: 'line',
        label: 'Quartile Reference Line',
        data: referenceLine,
        borderColor: t.ink,
        borderDash: [10, 6],
        borderWidth: 2,
        pointRadius: 0,
        fill: false,
        order: 2,
      },
      {
        type: 'scatter',
        label: 'Sample vs. Theoretical',
        data: qqPoints,
        backgroundColor: `${t.palette[0]}B3`,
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
    plugins: {
      title: {
        display: true,
        text: titleText,
        color: t.ink,
        font: { size: titleSize, weight: '500' },
        padding: { top: 8, bottom: 16 },
      },
      legend: {
        labels: { color: t.ink, font: { size: 16 }, boxWidth: 22, padding: 14 },
      },
    },
    scales: {
      x: {
        min: xMin,
        max: xMax,
        title: { display: true, text: 'Theoretical Quantiles', color: t.ink, font: { size: 16 } },
        ticks: { color: t.inkSoft, font: { size: 14 }, stepSize: 1 },
        grid: { color: t.grid },
        border: { color: t.inkSoft },
      },
      y: {
        min: yMin,
        max: yMax,
        title: { display: true, text: 'Sample Quantiles', color: t.ink, font: { size: 16 } },
        ticks: { color: t.inkSoft, font: { size: 14 }, stepSize: 1 },
        grid: { color: t.grid },
        border: { color: t.inkSoft },
      },
    },
  },
});
