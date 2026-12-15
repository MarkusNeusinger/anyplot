// anyplot.ai
// errorbar-asymmetric: Asymmetric Error Bars Plot
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const GROUP = "Treatment Group"; // role: x
const IMPROVEMENT = "Symptom Improvement (%)"; // role: y
const ERROR_LOWER = "Error below (%)"; // role: error_lower
const ERROR_UPPER = "Error above (%)"; // role: error_upper

// Data: replace this block with your own records, one object per row.
// Mean symptom improvement (%) per treatment group, with asymmetric 90% CI
// bounds (5th-95th percentile) back-transformed from a log-scale model.
const data = [
  { [GROUP]: "Placebo", [IMPROVEMENT]: 2.1, [ERROR_LOWER]: 1.8, [ERROR_UPPER]: 3.4 },
  { [GROUP]: "Drug 10 mg", [IMPROVEMENT]: 8.4, [ERROR_LOWER]: 3.1, [ERROR_UPPER]: 6.7 },
  { [GROUP]: "Drug 20 mg", [IMPROVEMENT]: 15.2, [ERROR_LOWER]: 4.5, [ERROR_UPPER]: 9.8 },
  { [GROUP]: "Drug 40 mg", [IMPROVEMENT]: 22.7, [ERROR_LOWER]: 5.2, [ERROR_UPPER]: 12.1 },
  { [GROUP]: "Standard care", [IMPROVEMENT]: 11.3, [ERROR_LOWER]: 7.4, [ERROR_UPPER]: 9.9 },
  { [GROUP]: "Combination", [IMPROVEMENT]: 18.9, [ERROR_LOWER]: 4.0, [ERROR_UPPER]: 8.3 },
];

// Plot: reads only data and the constants above
const labels = data.map((d) => d[GROUP]);
const means = data.map((d) => d[IMPROVEMENT]);
const lows = data.map((d) => d[IMPROVEMENT] - d[ERROR_LOWER]);
const highs = data.map((d) => d[IMPROVEMENT] + d[ERROR_UPPER]);
const yAxisMax = Math.ceil((Math.max(...highs.filter((v) => v != null)) * 1.08) / 2) * 2;
const bestIndex = means.indexOf(Math.max(...means.filter((v) => v != null)));

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// Chart.js has no error-bar type: the dataset carries the points, this plugin draws whiskers and caps
const asymmetricErrorBars = {
  id: "asymmetricErrorBars",
  afterDatasetsDraw(chart) {
    const { ctx, scales } = chart;
    const capHalfWidth = 20;
    ctx.save();
    ctx.strokeStyle = t.palette[0];
    ctx.lineWidth = 3;
    ctx.lineCap = "round";
    labels.forEach((_, i) => {
      if (means[i] == null) return;
      const xPixel = scales.x.getPixelForValue(i);
      const yLowPixel = scales.y.getPixelForValue(lows[i]);
      const yHighPixel = scales.y.getPixelForValue(highs[i]);

      ctx.beginPath();
      ctx.moveTo(xPixel, yLowPixel);
      ctx.lineTo(xPixel, yHighPixel);
      ctx.stroke();

      ctx.beginPath();
      ctx.moveTo(xPixel - capHalfWidth, yLowPixel);
      ctx.lineTo(xPixel + capHalfWidth, yLowPixel);
      ctx.moveTo(xPixel - capHalfWidth, yHighPixel);
      ctx.lineTo(xPixel + capHalfWidth, yHighPixel);
      ctx.stroke();
    });
    ctx.restore();

    // Callout on the group with the largest mean
    if (bestIndex >= 0) {
      ctx.save();
      ctx.fillStyle = t.inkSoft;
      ctx.font = "italic 13px sans-serif";
      ctx.textAlign = "center";
      ctx.fillText(
        "Largest response",
        scales.x.getPixelForValue(bestIndex),
        scales.y.getPixelForValue(highs[bestIndex]) - 16
      );
      ctx.restore();
    }
  },
};

new Chart(canvas, {
  type: "line",
  data: {
    labels,
    datasets: [
      {
        label: IMPROVEMENT,
        data: means,
        showLine: false,
        pointBackgroundColor: t.palette[0],
        pointBorderColor: t.pageBg,
        pointBorderWidth: 2,
        pointRadius: 10,
        pointHoverRadius: 10,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 10, right: 30, bottom: 10, left: 10 } },
    plugins: {
      title: {
        display: true,
        text: "errorbar-asymmetric · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "500" },
        padding: { bottom: 6 },
      },
      subtitle: {
        display: true,
        text: "Points show mean improvement; bars show asymmetric 90% CI (5th–95th percentile)",
        color: t.inkSoft,
        font: { size: 14, style: "italic" },
        padding: { bottom: 16 },
      },
      legend: { display: false },
    },
    scales: {
      x: {
        ticks: { color: t.inkSoft, font: { size: 14 } },
        offset: true,
        grid: { display: false },
        title: { display: true, text: GROUP, color: t.ink, font: { size: 16 } },
      },
      y: {
        min: 0,
        max: yAxisMax,
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
        title: { display: true, text: IMPROVEMENT, color: t.ink, font: { size: 16 } },
      },
    },
  },
  plugins: [asymmetricErrorBars],
});
