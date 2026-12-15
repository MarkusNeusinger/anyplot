// anyplot.ai
// scatter-basic: Basic Scatter Plot
// Library: chartjs 4.4.7 | JavaScript 22.23.0
// Quality: pending | Updated: 2026-06-25

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const RAINFALL = "Annual Rainfall (mm)"; // role: x
const YIELD = "Wheat Yield (t/ha)"; // role: y

// Data: annual rainfall vs wheat yield across 150 agricultural regions (r ≈ 0.7)
const makeLcg = (seed) => () => {
  seed = (seed * 1664525 + 1013904223) >>> 0;
  return seed / 0x100000000;
};
const rand = makeLcg(42);
const data = Array.from({ length: 150 }, () => {
  const rainfall = 250 + rand() * 750;
  const baseline = 1.2 + ((rainfall - 250) / 750) * 4.2;
  const yieldValue = baseline + (rand() - 0.5) * 4.0;
  return { [RAINFALL]: +rainfall.toFixed(1), [YIELD]: +Math.max(0.2, yieldValue).toFixed(2) };
});

// Plot: reads only data and the constants above
const bgPlugin = {
  id: "canvasBg",
  beforeDraw(chart) {
    const { ctx, width, height } = chart;
    ctx.save();
    ctx.fillStyle = t.pageBg;
    ctx.fillRect(0, 0, width, height);
    ctx.restore();
  },
};

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "scatter",
  plugins: [bgPlugin],
  data: {
    datasets: [
      {
        label: "Agricultural region",
        data: data.map((d) => ({ x: d[RAINFALL], y: d[YIELD] })),
        backgroundColor: t.palette[0] + "b3", // Imprint position 1 at 70% opacity
        borderColor: t.pageBg,
        borderWidth: 1.5,
        pointRadius: 5,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 16, right: 48, bottom: 16, left: 16 } },
    plugins: {
      title: {
        display: true,
        text: "scatter-basic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 32, weight: "normal" },
        padding: { top: 8, bottom: 24 },
      },
      legend: { display: false },
    },
    scales: {
      x: {
        ticks: { color: t.inkSoft, font: { size: 18 }, maxTicksLimit: 8 },
        grid: { color: t.grid },
        border: { display: false },
        title: { display: true, text: RAINFALL, color: t.ink, font: { size: 22 }, padding: { top: 8 } },
      },
      y: {
        ticks: { color: t.inkSoft, font: { size: 18 } },
        grid: { color: t.grid },
        border: { display: false },
        title: { display: true, text: YIELD, color: t.ink, font: { size: 22 }, padding: { bottom: 8 } },
      },
    },
  },
});
