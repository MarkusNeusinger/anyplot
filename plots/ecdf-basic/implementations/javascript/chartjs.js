// anyplot.ai
// ecdf-basic: Basic ECDF Plot
// Library: chartjs 4.4.7 | JavaScript 22.23.0
// Quality: pending | Created: 2026-06-25

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const FINISH = "Finish time (minutes)"; // role: values

// Data: replace this block with your own records, one object per row
let seed = 42;
const lcg = () => {
  seed = (seed * 1664525 + 1013904223) & 0xffffffff;
  return (seed >>> 0) / 0xffffffff;
};
const data = Array.from({ length: 200 }, () => {
  const u1 = lcg() + 1e-10;
  const u2 = lcg();
  const z = Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
  return { [FINISH]: 250 + 32 * z };
});

// Plot: reads only data and the constants above
const sorted = data
  .map((d) => d[FINISH])
  .filter((v) => v != null)
  .sort((a, b) => a - b);
const n = sorted.length;
const span = sorted[n - 1] - sorted[0];
// Start the curve at 0 just left of the smallest observation, then rise 1/n at each value
const ecdf = [{ x: sorted[0] - span * 0.03, y: 0 }, ...sorted.map((x, i) => ({ x, y: (i + 1) / n }))];

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// Fill the canvas with the theme surface before anything else is drawn
const bgPlugin = {
  id: "bg",
  beforeDraw(chart) {
    const { ctx } = chart;
    ctx.save();
    ctx.fillStyle = t.pageBg;
    ctx.fillRect(0, 0, chart.width, chart.height);
    ctx.restore();
  },
};

new Chart(canvas, {
  type: "line",
  plugins: [bgPlugin],
  data: {
    datasets: [
      {
        label: FINISH,
        data: ecdf,
        borderColor: t.palette[0],
        backgroundColor: "transparent",
        borderWidth: 4,
        stepped: "before",
        pointRadius: 0,
        pointHoverRadius: 0,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { right: 24, bottom: 8 } },
    plugins: {
      title: {
        display: true,
        text: "ecdf-basic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 24 },
        padding: { bottom: 24 },
      },
      legend: { display: false },
    },
    scales: {
      x: {
        type: "linear",
        border: { display: false },
        title: { display: true, text: FINISH, color: t.ink, font: { size: 20 } },
        ticks: { color: t.inkSoft, font: { size: 16 } },
        grid: { color: t.grid },
      },
      y: {
        min: 0,
        max: 1,
        border: { display: false },
        title: { display: true, text: "Cumulative proportion", color: t.ink, font: { size: 20 } },
        ticks: { color: t.inkSoft, font: { size: 16 }, stepSize: 0.25, callback: (v) => v.toFixed(2) },
        grid: { color: t.grid },
      },
    },
  },
});
