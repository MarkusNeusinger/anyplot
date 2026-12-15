// anyplot.ai
// precision-recall: Precision-Recall Curve
// Library: chartjs 4.4.7 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-05

const t = window.ANYPLOT_TOKENS;

// Constants
const ISO_F1_LEVELS = [0.3, 0.5, 0.7]; // F1 values of the reference contours

// Columns: set these to your data's column names
const Y_TRUE = "y_true"; // role: y_true
const Y_SCORES = ["y_score"]; // role: y_scores

// Data: replace this block with your own records, one object per patient
function makeLcg(seed) {
  let state = seed;
  return function next() {
    state = (state * 9301 + 49297) % 233280;
    return state / 233280;
  };
}
const uniform = makeLcg(42);
function gaussian(mean, std) {
  const u1 = Math.max(uniform(), 1e-9);
  const u2 = uniform();
  return mean + std * Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
}
const N_PATIENTS = 400;
const nPositive = Math.round(N_PATIENTS * 0.12);
const data = Array.from({ length: N_PATIENTS }, (_, i) => {
  const positive = i < nPositive;
  return { [Y_TRUE]: positive ? 1 : 0, [Y_SCORES[0]]: Math.min(1, Math.max(0, positive ? gaussian(0.72, 0.16) : gaussian(0.28, 0.18))) };
});

// Plot: reads only data and the constants above
const SCORE = Y_SCORES[0];
const scored = data.filter((d) => d[SCORE] != null).sort((a, b) => b[SCORE] - a[SCORE]);
const totalPositive = scored.filter((d) => d[Y_TRUE] === 1).length;
const baselinePrecision = totalPositive / scored.length;

// Stepped curve through descending-score thresholds, sklearn-style
let tp = 0;
const prCurve = [{ x: 0, y: 1 }];
scored.forEach((d, i) => {
  tp += d[Y_TRUE] === 1 ? 1 : 0;
  prCurve.push({ x: tp / totalPositive, y: tp / (i + 1) });
});

let averagePrecision = 0;
for (let i = 1; i < prCurve.length; i++) {
  averagePrecision += (prCurve[i].x - prCurve[i - 1].x) * prCurve[i].y;
}

// Best-F1 threshold, used for the callout
const f1At = ({ x: r, y: p }) => (p + r > 0 ? (2 * p * r) / (p + r) : 0);
const kneePoint = prCurve.slice(1).reduce((best, pt) => (f1At(pt) > f1At(best) ? pt : best));
const bestF1 = f1At(kneePoint);

// Iso-F1 contours: precision as a function of recall at a fixed F1, with the label at the recall = 1 end
const isoF1Datasets = ISO_F1_LEVELS.map((f1) => ({
  label: `F1 = ${f1.toFixed(1)}`,
  data: Array.from({ length: 101 }, (_, i) => i / 100)
    .filter((r) => 2 * r - f1 > 1e-6 && (f1 * r) / (2 * r - f1) <= 1)
    .map((r) => ({ x: r, y: (f1 * r) / (2 * r - f1) })),
  isoF1: true,
  borderColor: t.inkSoft,
  borderWidth: 1,
  borderDash: [2, 4],
  pointRadius: 0,
  fill: false,
}));

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// Plugin: labels the iso-F1 contours and calls out the best-F1 point on the curve
const apCalloutPlugin = {
  id: "apCallout",
  afterDatasetsDraw(chart) {
    const { ctx, chartArea, scales } = chart;
    const x = scales.x.getPixelForValue(kneePoint.x);
    const y = scales.y.getPixelForValue(kneePoint.y);
    const onLeftHalf = kneePoint.x <= 0.5;
    const labelX = onLeftHalf ? x + 50 : x - 50;
    const labelY = Math.min(Math.max(y - 50, chartArea.top + 24), chartArea.bottom - 20);

    ctx.save();
    ctx.font = "500 14px sans-serif";
    ctx.fillStyle = t.inkSoft;
    ctx.textAlign = "left";
    ctx.textBaseline = "top";
    chart.data.datasets.forEach((ds) => {
      if (!ds.isoF1) return;
      const at = ds.data.find((pt) => pt.x >= 0.88) ?? ds.data[ds.data.length - 1];
      ctx.fillText(ds.label, scales.x.getPixelForValue(at.x), scales.y.getPixelForValue(at.y) + 6);
    });

    ctx.beginPath();
    ctx.arc(x, y, 6, 0, 2 * Math.PI);
    ctx.fillStyle = t.palette[0];
    ctx.fill();
    ctx.lineWidth = 2;
    ctx.strokeStyle = t.pageBg;
    ctx.stroke();

    ctx.beginPath();
    ctx.moveTo(x, y);
    ctx.lineTo(labelX, labelY + 6);
    ctx.strokeStyle = t.inkSoft;
    ctx.lineWidth = 1;
    ctx.stroke();

    ctx.font = "600 15px sans-serif";
    ctx.fillStyle = t.ink;
    ctx.textAlign = onLeftHalf ? "left" : "right";
    ctx.textBaseline = "bottom";
    ctx.fillText(`Best F1 = ${bestF1.toFixed(2)} (AP = ${averagePrecision.toFixed(2)})`, labelX, labelY);
    ctx.restore();
  },
};

new Chart(canvas, {
  type: "line",
  data: {
    datasets: [
      {
        label: `Diagnostic test (AP = ${averagePrecision.toFixed(2)})`,
        data: prCurve,
        borderColor: t.palette[0],
        backgroundColor: t.palette[0] + "24",
        stepped: "after",
        borderWidth: 3.5,
        pointRadius: 0,
        fill: "origin",
      },
      ...isoF1Datasets,
      {
        label: `Baseline (prevalence = ${baselinePrecision.toFixed(2)})`,
        data: [
          { x: 0, y: baselinePrecision },
          { x: 1, y: baselinePrecision },
        ],
        borderColor: t.inkSoft,
        borderDash: [8, 6],
        borderWidth: 2,
        pointRadius: 0,
        fill: false,
      },
    ],
  },
  plugins: [apCalloutPlugin],
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    plugins: {
      title: {
        display: true,
        text: "precision-recall · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "500" },
        padding: { bottom: 24 },
      },
      legend: {
        position: "top",
        align: "end",
        labels: {
          color: t.ink,
          font: { size: 15 },
          boxWidth: 24,
          boxHeight: 3,
          filter: (item, chartData) => !chartData.datasets[item.datasetIndex].isoF1,
        },
      },
    },
    scales: {
      x: {
        type: "linear",
        min: 0,
        max: 1,
        title: { display: true, text: "Recall", color: t.ink, font: { size: 16 } },
        ticks: { color: t.inkSoft, font: { size: 14 }, stepSize: 0.2 },
        grid: { color: t.grid },
      },
      y: {
        min: 0,
        max: 1,
        title: { display: true, text: "Precision", color: t.ink, font: { size: 16 } },
        ticks: { color: t.inkSoft, font: { size: 14 }, stepSize: 0.2 },
        grid: { color: t.grid },
      },
    },
  },
});
