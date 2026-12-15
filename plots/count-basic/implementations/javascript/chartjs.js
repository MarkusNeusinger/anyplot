// anyplot.ai
// count-basic: Basic Count Plot
// Library: chartjs 4.4.7 | JavaScript 22.23.1
// Quality: pending | Created: 2026-08-11

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const CATEGORY = "Support ticket category"; // role: category

// Data: raw categorical observations, one row per support ticket
// (mirrors a countplot / value_counts() workflow rather than pre-aggregated bars)
function lcg(seed) {
  let state = seed;
  return function () {
    state = (state * 1664525 + 1013904223) % 4294967296;
    return state / 4294967296;
  };
}
const rand = lcg(42);
const categories = ["Billing", "Technical", "Shipping", "Account", "Feature Request", "Other"];
const weights = [0.27, 0.24, 0.18, 0.15, 0.11, 0.05];
const cumulative = weights.reduce((acc, w) => {
  acc.push((acc.length ? acc[acc.length - 1] : 0) + w);
  return acc;
}, []);
const data = Array.from({ length: 320 }, () => {
  const r = rand();
  const idx = cumulative.findIndex((c) => r <= c);
  return { [CATEGORY]: categories[idx === -1 ? categories.length - 1 : idx] };
});

// Plot: count the rows per category, sorted by descending frequency
const tally = new Map();
data.forEach((d) => tally.set(d[CATEGORY], (tally.get(d[CATEGORY]) ?? 0) + 1));
const sorted = [...tally.entries()].sort((a, b) => b[1] - a[1]);
const labels = sorted.map(([label]) => label);
const values = sorted.map(([, value]) => value);

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// Chart.js plugin: the exact count above every bar
const countLabelPlugin = {
  id: "countLabels",
  afterDatasetsDraw(chart) {
    const { ctx } = chart;
    ctx.save();
    ctx.font = "600 16px sans-serif";
    ctx.textAlign = "center";
    ctx.textBaseline = "bottom";
    ctx.fillStyle = t.ink;
    chart.getDatasetMeta(0).data.forEach((bar, i) => {
      ctx.fillText(String(values[i]), bar.x, bar.y - 8);
    });
    ctx.restore();
  },
};

new Chart(canvas, {
  type: "bar",
  data: {
    labels,
    datasets: [
      {
        label: "Tickets",
        data: values,
        backgroundColor: t.palette[0],
        borderWidth: 0,
        borderRadius: 4,
        maxBarThickness: 140,
        categoryPercentage: 0.85,
        barPercentage: 0.9,
      },
    ],
  },
  plugins: [countLabelPlugin],
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 20, right: 10, bottom: 10, left: 10 } },
    plugins: {
      title: {
        display: true,
        text: "count-basic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "500" },
        padding: { bottom: 6 },
      },
      subtitle: {
        display: true,
        text: `n = ${data.length} tickets`,
        color: t.inkSoft,
        font: { size: 14, style: "italic" },
        padding: { bottom: 16 },
      },
      legend: { display: false },
      tooltip: { enabled: false },
    },
    scales: {
      x: {
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { display: false },
        title: { display: true, text: CATEGORY, color: t.ink, font: { size: 16 } },
      },
      y: {
        beginAtZero: true,
        ticks: { color: t.inkSoft, font: { size: 14 }, precision: 0 },
        grid: { color: t.grid },
        title: { display: true, text: "Count", color: t.ink, font: { size: 16 } },
      },
    },
  },
});
