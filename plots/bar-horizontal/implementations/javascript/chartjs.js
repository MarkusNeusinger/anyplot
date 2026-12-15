// anyplot.ai
// bar-horizontal: Horizontal Bar Chart
// Library: chartjs 4.4.7 | JavaScript 22.23.1
// Quality: pending | Created: 2026-08-05

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const LANGUAGE = "Language"; // role: category
const SPEAKERS = "Native Speakers (millions)"; // role: value

// Data: replace this block with your own records, one object per row.
// Native speakers by language, descending so the largest bar sits on top.
const data = [
  { [LANGUAGE]: "Mandarin Chinese", [SPEAKERS]: 941 },
  { [LANGUAGE]: "Spanish", [SPEAKERS]: 486 },
  { [LANGUAGE]: "English", [SPEAKERS]: 380 },
  { [LANGUAGE]: "Hindi", [SPEAKERS]: 345 },
  { [LANGUAGE]: "Arabic", [SPEAKERS]: 274 },
  { [LANGUAGE]: "Bengali", [SPEAKERS]: 237 },
  { [LANGUAGE]: "Portuguese", [SPEAKERS]: 232 },
  { [LANGUAGE]: "Russian", [SPEAKERS]: 154 },
  { [LANGUAGE]: "Japanese", [SPEAKERS]: 123 },
  { [LANGUAGE]: "Vietnamese", [SPEAKERS]: 85 },
];

// Plot: reads only data and the constants above
const labels = data.map((d) => d[LANGUAGE]);
const values = data.map((d) => d[SPEAKERS]);
const maxValue = Math.max(...values.filter((v) => v != null));

// Brand green at full strength for the largest bar, muted for the rest —
// a focal-point highlight layered on top of the sort order.
function hexToRgba(hex, alpha) {
  const r = parseInt(hex.slice(1, 3), 16);
  const g = parseInt(hex.slice(3, 5), 16);
  const b = parseInt(hex.slice(5, 7), 16);
  return `rgba(${r}, ${g}, ${b}, ${alpha})`;
}
const barColors = values.map((v) =>
  v === maxValue ? t.palette[0] : hexToRgba(t.palette[0], 0.55),
);

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

const title =
  "World's Most Spoken Languages · bar-horizontal · javascript · chartjs · anyplot.ai";

// Custom Chart.js plugin: draw the value at the end of each bar so exact
// speaker counts are readable without a separate legend or tooltip.
// Chart.js always paints via requestAnimationFrame (even with animation:
// false), so `afterRender` also flips window.__anyplotReady — the harness's
// signal that drawing (including this plugin's afterDatasetsDraw) is done,
// instead of racing a generic fonts-ready/rAF heuristic against Chart's own
// scheduled frame.
const valueLabelsPlugin = {
  id: "valueLabels",
  afterDatasetsDraw(chart) {
    const { ctx } = chart;
    const meta = chart.getDatasetMeta(0);
    ctx.save();
    ctx.font = `600 13px ${Chart.defaults.font.family}`;
    ctx.fillStyle = t.ink;
    ctx.textAlign = "left";
    ctx.textBaseline = "middle";
    meta.data.forEach((bar, i) => {
      if (values[i] != null) ctx.fillText(`${values[i]}M`, bar.x + 8, bar.y);
    });
    ctx.restore();
  },
  afterRender() {
    window.__anyplotReady = true;
  },
};

new Chart(canvas, {
  type: "bar",
  data: {
    labels,
    datasets: [
      {
        label: SPEAKERS,
        data: values,
        backgroundColor: barColors,
        borderWidth: 0,
        barPercentage: 0.7,
        categoryPercentage: 0.8,
      },
    ],
  },
  plugins: [valueLabelsPlugin],
  options: {
    indexAxis: "y",
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 8, right: 56, bottom: 8, left: 8 } },
    plugins: {
      title: {
        display: true,
        text: title,
        color: t.ink,
        font: { size: 18, weight: "500" },
        padding: { bottom: 20 },
      },
      legend: { display: false },
    },
    scales: {
      x: {
        beginAtZero: true,
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
        title: {
          display: true,
          text: SPEAKERS,
          color: t.ink,
          font: { size: 16 },
        },
        border: { color: t.inkSoft },
      },
      y: {
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { display: false },
        border: { color: t.inkSoft },
      },
    },
  },
});
