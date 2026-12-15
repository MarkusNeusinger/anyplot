// anyplot.ai
// line-impurity-comparison: Gini Impurity vs Entropy Comparison
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const PROB = "Probability of Positive Class (p)"; // role: p

// Data: probability values across the full range [0, 1]
const POINTS = 100;
const data = Array.from({ length: POINTS }, (_, i) => ({ [PROB]: i / (POINTS - 1) }));

// Plot: reads only data and the constants above
const GINI = "Gini Impurity: 2p(1-p)";
const ENTROPY = "Entropy: -p·log₂(p) - (1-p)·log₂(1-p)";
const impurity = {
  [GINI]: (p) => 2 * p * (1 - p),
  // Edge cases: 0 * log2(0) is undefined, defined as 0 by convention.
  [ENTROPY]: (p) => (p === 0 ? 0 : -p * Math.log2(p)) + (p === 1 ? 0 : -(1 - p) * Math.log2(1 - p)),
};
const curve = (name) => data.map((d) => ({ x: d[PROB], y: impurity[name](d[PROB]) }));
const giniPoints = curve(GINI);
const entropyPoints = curve(ENTROPY);
const xMin = Math.min(...data.map((d) => d[PROB]));
const xMax = Math.max(...data.map((d) => d[PROB]));
const yMax = Math.max(...giniPoints.map((q) => q.y), ...entropyPoints.map((q) => q.y));
// Both curves are symmetric about the middle of the range, where they peak.
const peakP = (xMin + xMax) / 2;

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// Custom plugin: annotate the shared maximum
const maxImpurityAnnotation = {
  id: "maxImpurityAnnotation",
  afterDatasetsDraw(chart) {
    const { ctx, chartArea, scales } = chart;
    const x = scales.x.getPixelForValue(peakP);

    ctx.save();
    ctx.strokeStyle = t.inkSoft;
    ctx.lineWidth = 1.5;
    ctx.setLineDash([6, 5]);
    ctx.beginPath();
    ctx.moveTo(x, chartArea.top);
    ctx.lineTo(x, chartArea.bottom);
    ctx.stroke();
    ctx.setLineDash([]);

    ctx.fillStyle = t.ink;
    ctx.font = "16px sans-serif";
    ctx.textAlign = "center";
    ctx.fillText(`Max impurity at p = ${peakP.toFixed(1)}`, x, chartArea.top - 10);
    ctx.restore();
  },
};
Chart.register(maxImpurityAnnotation);

new Chart(canvas, {
  type: "line",
  data: {
    datasets: [
      {
        label: GINI,
        data: giniPoints,
        borderColor: t.palette[0],
        backgroundColor: t.palette[0],
        borderWidth: 4,
        pointRadius: 0,
        pointStyle: "line",
        tension: 0,
      },
      {
        label: ENTROPY,
        data: entropyPoints,
        borderColor: t.palette[1],
        backgroundColor: t.palette[1],
        borderWidth: 3,
        borderDash: [10, 6],
        pointRadius: 0,
        pointStyle: "line",
        tension: 0,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    parsing: false,
    plugins: {
      title: {
        display: true,
        text: "line-impurity-comparison · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
        padding: { top: 10, bottom: 34 },
      },
      legend: {
        position: "bottom",
        labels: { color: t.ink, font: { size: 16 }, usePointStyle: true },
      },
    },
    scales: {
      x: {
        type: "linear",
        min: xMin,
        max: xMax,
        title: { display: true, text: PROB, color: t.ink, font: { size: 18 } },
        ticks: { color: t.inkSoft, font: { size: 14 }, stepSize: 0.1 },
        grid: { display: false },
      },
      y: {
        min: 0,
        max: yMax,
        title: { display: true, text: "Impurity Measure", color: t.ink, font: { size: 18 } },
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
      },
    },
  },
});
