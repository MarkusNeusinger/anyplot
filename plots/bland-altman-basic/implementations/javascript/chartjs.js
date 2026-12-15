// anyplot.ai
// bland-altman-basic: Bland-Altman Agreement Plot
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const METHOD1 = "New Device (mmHg)";  // role: method1
const METHOD2 = "Reference (mmHg)";  // role: method2

// Data: replace this block with your own records, one object per row
// Paired systolic blood pressure readings from the same subjects, fixed-seed LCG.
let seed = 42;
const nextUniform = () => {
  seed = (seed * 1103515245 + 12345) & 0x7fffffff;
  return seed / 0x7fffffff;
};
const nextGaussian = () => {
  const u1 = Math.max(nextUniform(), 1e-9);
  const u2 = nextUniform();
  return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
};
const data = Array.from({ length: 80 }, () => {
  const reference = 120 + nextGaussian() * 15;
  const bias = 3.2 + nextGaussian() * 5.5;
  return { [METHOD1]: reference + bias, [METHOD2]: reference };
});

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[METHOD1] != null && d[METHOD2] != null);
const points = rows.map((d) => ({
  x: (d[METHOD1] + d[METHOD2]) / 2,
  y: d[METHOD1] - d[METHOD2],
}));

const diffs = points.map((p) => p.y);
const meanDiff = diffs.reduce((a, b) => a + b, 0) / diffs.length;
const variance = diffs.reduce((a, b) => a + (b - meanDiff) ** 2, 0) / (diffs.length - 1);
const sd = Math.sqrt(variance);
const upperLoA = meanDiff + 1.96 * sd;
const lowerLoA = meanDiff - 1.96 * sd;

const xValues = points.map((p) => p.x);
const xDataMin = Math.min(...xValues);
const xDataMax = Math.max(...xValues);
const xPad = (xDataMax - xDataMin) * 0.08;
const xMin = xDataMin - xPad;
const xMax = xDataMax + xPad;
const yDataMin = Math.min(...diffs, lowerLoA);
const yDataMax = Math.max(...diffs, upperLoA);
const yPad = (yDataMax - yDataMin) * 0.06;
const yMin = yDataMin - yPad;
const yMax = yDataMax + yPad;

// Round ticks strictly inside the bounds, so no tick or grid line sits on the padded edge
const roundTicks = (lo, hi, step) => {
  const ticks = [];
  for (let v = Math.ceil(lo / step) * step; v < hi; v += step) if (v > lo) ticks.push({ value: v });
  return ticks;
};

// --- Colors -------------------------------------------------------------
function hexToRgba(hex, alpha) {
  const r = parseInt(hex.slice(1, 3), 16);
  const g = parseInt(hex.slice(3, 5), 16);
  const b = parseInt(hex.slice(5, 7), 16);
  return `rgba(${r}, ${g}, ${b}, ${alpha})`;
}
const pointFill = hexToRgba(t.palette[0], 0.55);

// --- Mount -----------------------------------------------------------------
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// --- Reference-line label plugin (native Chart.js plugin API, no external deps) --
const referenceLabelsPlugin = {
  id: "referenceLabels",
  afterDatasetsDraw(chart) {
    const { ctx, scales } = chart;
    const labelX = scales.x.getPixelForValue(xDataMin + (xDataMax - xDataMin) * 0.02);
    ctx.save();
    ctx.font = "600 15px sans-serif";
    ctx.textAlign = "left";
    ctx.textBaseline = "bottom";
    ctx.fillStyle = t.ink;
    ctx.fillText(`Bias ${meanDiff.toFixed(2)} mmHg`, labelX, scales.y.getPixelForValue(meanDiff) - 6);
    ctx.fillStyle = t.inkSoft;
    ctx.fillText(`+1.96 SD  ${upperLoA.toFixed(2)} mmHg`, labelX, scales.y.getPixelForValue(upperLoA) - 6);
    ctx.fillText(`-1.96 SD  ${lowerLoA.toFixed(2)} mmHg`, labelX, scales.y.getPixelForValue(lowerLoA) - 6);
    ctx.restore();
  },
};

// --- Chart -----------------------------------------------------------------
new Chart(canvas, {
  type: "scatter",
  data: {
    datasets: [
      {
        type: "scatter",
        label: "Paired readings",
        data: points,
        backgroundColor: pointFill,
        borderColor: t.pageBg,
        borderWidth: 1.5,
        pointRadius: 7,
        pointHoverRadius: 9,
      },
      {
        type: "line",
        label: "Mean bias",
        data: [
          { x: xMin, y: meanDiff },
          { x: xMax, y: meanDiff },
        ],
        borderColor: t.ink,
        borderWidth: 3,
        pointRadius: 0,
        fill: false,
        tension: 0,
      },
      {
        type: "line",
        label: "+1.96 SD limit",
        data: [
          { x: xMin, y: upperLoA },
          { x: xMax, y: upperLoA },
        ],
        borderColor: t.inkSoft,
        borderWidth: 2.5,
        borderDash: [10, 6],
        pointRadius: 0,
        fill: false,
        tension: 0,
      },
      {
        type: "line",
        label: "-1.96 SD limit",
        data: [
          { x: xMin, y: lowerLoA },
          { x: xMax, y: lowerLoA },
        ],
        borderColor: t.inkSoft,
        borderWidth: 2.5,
        borderDash: [10, 6],
        pointRadius: 0,
        fill: false,
        tension: 0,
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
        text: "bland-altman-basic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
      },
      legend: {
        labels: { color: t.ink, font: { size: 16 } },
      },
    },
    scales: {
      x: {
        min: xMin,
        max: xMax,
        title: {
          display: true,
          text: `Mean of ${METHOD1.replace(" (mmHg)", "")} and ${METHOD2.replace(" (mmHg)", "")} (mmHg)`,
          color: t.ink,
          font: { size: 16 },
        },
        ticks: { color: t.inkSoft, font: { size: 14 } },
        afterBuildTicks: (scale) => {
          scale.ticks = roundTicks(scale.min, scale.max, 20);
        },
        grid: { color: t.grid },
        border: { display: false },
      },
      y: {
        min: yMin,
        max: yMax,
        title: {
          display: true,
          text: `Difference: ${METHOD1.replace(" (mmHg)", "")} − ${METHOD2.replace(" (mmHg)", "")} (mmHg)`,
          color: t.ink,
          font: { size: 16 },
        },
        ticks: { color: t.inkSoft, font: { size: 14 } },
        afterBuildTicks: (scale) => {
          scale.ticks = roundTicks(scale.min, scale.max, 5);
        },
        grid: { color: t.grid },
        border: { display: false },
      },
    },
  },
  plugins: [referenceLabelsPlugin],
});
