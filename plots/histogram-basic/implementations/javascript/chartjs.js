// anyplot.ai
// histogram-basic: Basic Histogram
// Library: chartjs 4.4.7 | JavaScript 22.23.2
// Quality: pending | Created: 2026-08-26

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const SCORE = "Exam Score"; // role: values

// Seeded generator (the browser has no seeded RNG) and a normal draw
function makeLcg(seed) {
  let state = seed >>> 0;
  return function lcg() {
    state = (1664525 * state + 1013904223) >>> 0;
    return state / 4294967296;
  };
}

function normal(rand, mean, stdDev) {
  let sum = 0;
  for (let i = 0; i < 12; i++) sum += rand();
  return mean + (sum - 6) * stdDev;
}

// Data: replace this block with your own records, one object per row
const rand = makeLcg(42);
// Most students cluster near a strong score; a smaller group struggles
const data = Array.from({ length: 400 }, () => {
  const score = rand() < 0.8 ? normal(rand, 78, 8) : normal(rand, 40, 10);
  return { [SCORE]: Math.max(0, Math.min(100, score)) };
});

// Plot: reads only data and the constants above
const values = data.map((d) => d[SCORE]).filter((v) => v != null);
const binCount = 20;
const minValue = Math.min(...values);
const maxValue = Math.max(...values);
const binWidth = (maxValue - minValue) / binCount;
const counts = new Array(binCount).fill(0);
values.forEach((v) => {
  const idx = Math.min(binCount - 1, Math.floor((v - minValue) / binWidth));
  counts[idx]++;
});
const labels = counts.map((_, i) => Math.round(minValue + i * binWidth));

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "bar",
  data: {
    labels,
    datasets: [
      {
        label: "Frequency",
        data: counts,
        backgroundColor: t.palette[0],
        borderColor: t.pageBg,
        borderWidth: 1,
        categoryPercentage: 1.0,
        barPercentage: 1.0,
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
        text: "histogram-basic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
      },
      legend: { display: false },
    },
    scales: {
      x: {
        ticks: {
          color: t.inkSoft,
          font: { size: 14 },
          autoSkip: true,
          maxTicksLimit: 10,
        },
        grid: { display: false },
        title: {
          display: true,
          text: SCORE,
          color: t.ink,
          font: { size: 16 },
        },
      },
      y: {
        beginAtZero: true,
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
        title: {
          display: true,
          text: "Frequency (Students)",
          color: t.ink,
          font: { size: 16 },
        },
      },
    },
  },
});
