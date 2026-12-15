// anyplot.ai
// bar-error: Bar Chart with Error Bars
// Library: chartjs 4.4.7 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-02

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const TREATMENT = "Fertilizer Treatment"; // role: category
const HEIGHT = "Plant Height (cm)"; // role: value
const SD = "Standard Deviation (cm)"; // role: error

// Data: replace this block with your own records, one object per row
const data = [
  { [TREATMENT]: "Control", [HEIGHT]: 24.5, [SD]: 2.1 },
  { [TREATMENT]: "Nitrogen", [HEIGHT]: 31.2, [SD]: 2.8 },
  { [TREATMENT]: "Phosphorus", [HEIGHT]: 27.8, [SD]: 2.3 },
  { [TREATMENT]: "Potassium", [HEIGHT]: 26.1, [SD]: 2.0 },
  { [TREATMENT]: "N+P", [HEIGHT]: 34.6, [SD]: 3.1 },
  { [TREATMENT]: "NPK Combined", [HEIGHT]: 39.8, [SD]: 3.4 },
];

// Plot: reads only data and the constants above
const maxWithError = Math.max(...data.map((d) => d[HEIGHT] + d[SD]));

// Error bars: native Chart.js plugin API, drawn on the canvas
const errorBarsPlugin = {
  id: "errorBars",
  afterDatasetsDraw(chart) {
    const { ctx, scales: { y } } = chart;
    const meta = chart.getDatasetMeta(0);
    const capWidth = 16;

    ctx.save();
    ctx.strokeStyle = t.ink;
    ctx.lineWidth = 2.5;
    ctx.lineCap = "round";

    meta.data.forEach((bar, i) => {
      const xCenter = bar.x;
      const yTop = y.getPixelForValue(data[i][HEIGHT] + data[i][SD]);
      const yBottom = y.getPixelForValue(data[i][HEIGHT] - data[i][SD]);

      ctx.beginPath();
      ctx.moveTo(xCenter, yTop);
      ctx.lineTo(xCenter, yBottom);
      ctx.stroke();

      ctx.beginPath();
      ctx.moveTo(xCenter - capWidth / 2, yTop);
      ctx.lineTo(xCenter + capWidth / 2, yTop);
      ctx.stroke();

      ctx.beginPath();
      ctx.moveTo(xCenter - capWidth / 2, yBottom);
      ctx.lineTo(xCenter + capWidth / 2, yBottom);
      ctx.stroke();
    });

    ctx.restore();
  },
};

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "bar",
  data: {
    labels: data.map((d) => d[TREATMENT]),
    datasets: [
      {
        label: "Mean " + HEIGHT,
        data: data.map((d) => d[HEIGHT]),
        backgroundColor: t.palette[0],
        borderWidth: 0,
        barPercentage: 0.6,
      },
    ],
  },
  plugins: [errorBarsPlugin],
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 20 } },
    plugins: {
      title: {
        display: true,
        text: "bar-error · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "500" },
        padding: { bottom: 8 },
      },
      subtitle: {
        display: true,
        text: "Error bars show ±1 standard deviation across replicate plots",
        color: t.inkSoft,
        font: { size: 16 },
        padding: { bottom: 20 },
      },
      legend: { display: false },
    },
    scales: {
      x: {
        title: { display: true, text: TREATMENT, color: t.ink, font: { size: 18 } },
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { display: false },
      },
      y: {
        beginAtZero: true,
        suggestedMax: Math.ceil(maxWithError * 1.1),
        title: { display: true, text: HEIGHT, color: t.ink, font: { size: 18 } },
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
      },
    },
  },
});
