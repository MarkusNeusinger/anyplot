// anyplot.ai
// line-markers: Line Plot with Markers
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

function withAlpha(hex, alpha) {
  const r = parseInt(hex.slice(1, 3), 16);
  const g = parseInt(hex.slice(3, 5), 16);
  const b = parseInt(hex.slice(5, 7), 16);
  return `rgba(${r}, ${g}, ${b}, ${alpha})`;
}

// Columns: set these to your data's column names
const INSPECTION = "Inspection Number"; // role: x
const LINES = ["Assembly Line A", "Assembly Line B"]; // role: y

// Data: replace this block with your own records, one object per row
const data = [
  { [INSPECTION]: 1, "Assembly Line A": 24.8, "Assembly Line B": 23.9 },
  { [INSPECTION]: 2, "Assembly Line A": 25.1, "Assembly Line B": 24.2 },
  { [INSPECTION]: 3, "Assembly Line A": 24.6, "Assembly Line B": 24.6 },
  { [INSPECTION]: 4, "Assembly Line A": 25.3, "Assembly Line B": 23.7 },
  { [INSPECTION]: 5, "Assembly Line A": 24.9, "Assembly Line B": 24.1 },
  { [INSPECTION]: 6, "Assembly Line A": 25.6, "Assembly Line B": 24.4 },
  { [INSPECTION]: 7, "Assembly Line A": 25.0, "Assembly Line B": 23.8 },
  { [INSPECTION]: 8, "Assembly Line A": 24.7, "Assembly Line B": 24.5 },
  { [INSPECTION]: 9, "Assembly Line A": 25.2, "Assembly Line B": 24.0 },
  { [INSPECTION]: 10, "Assembly Line A": 24.5, "Assembly Line B": 24.3 },
  { [INSPECTION]: 11, "Assembly Line A": 25.4, "Assembly Line B": 23.6 },
  { [INSPECTION]: 12, "Assembly Line A": 24.9, "Assembly Line B": 24.2 },
  { [INSPECTION]: 13, "Assembly Line A": 25.1, "Assembly Line B": 23.9 },
  { [INSPECTION]: 14, "Assembly Line A": 24.8, "Assembly Line B": 24.4 },
];

// Plot: reads only data and the constants above
const lines = LINES;
const shapes = ["circle", "triangle", "rect", "rectRot", "star", "crossRot", "cross", "rectRounded"];

const datasets = lines.map((line, i) => {
  const filled = i % 2 === 0;
  return {
    label: line,
    data: data.map((d) => ({ x: d[INSPECTION], y: d[line] })),
    borderColor: t.palette[i],
    backgroundColor: withAlpha(t.palette[i], 0.12),
    // shade the band between the first two lines only
    fill: i === 0 && lines.length > 1 ? "+1" : false,
    pointStyle: shapes[i % shapes.length],
    pointRadius: filled ? 7 : 8,
    pointHoverRadius: filled ? 7 : 8,
    // filled markers for even series, hollow (page-colored) for odd ones
    pointBackgroundColor: filled ? t.palette[i] : t.pageBg,
    pointBorderColor: filled ? t.pageBg : t.palette[i],
    pointBorderWidth: filled ? 1.5 : 2,
    borderWidth: 3,
    tension: 0,
    // later series draw on top, so a hollow marker stays whole where values coincide
    order: lines.length - i,
  };
});

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "line",
  data: { datasets },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    plugins: {
      title: {
        display: true,
        text: "line-markers · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "500" },
      },
      legend: {
        position: "top",
        labels: {
          color: t.ink,
          font: { size: 16 },
          usePointStyle: true,
          // keep the legend in data order, whatever the draw order is
          sort: (a, b) => a.datasetIndex - b.datasetIndex,
        },
      },
    },
    scales: {
      x: {
        type: "linear",
        // half a step of air either side keeps the first and last markers off the axis lines and tick labels
        min: Math.min(...data.map((d) => d[INSPECTION])) - 0.5,
        max: Math.max(...data.map((d) => d[INSPECTION])) + 0.5,
        // one tick per inspection, so the half-step padding does not shift the labels to .5
        afterBuildTicks: (scale) => {
          scale.ticks = data.map((d) => ({ value: d[INSPECTION] }));
        },
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { display: false },
        border: { color: t.inkSoft },
        title: { display: true, text: INSPECTION, color: t.ink, font: { size: 16 } },
      },
      y: {
        grace: "4%",
        ticks: { color: t.inkSoft, font: { size: 14 }, padding: 10 },
        grid: { color: t.grid, drawTicks: false },
        border: { color: t.inkSoft },
        title: { display: true, text: "Bolt Torque (N·m)", color: t.ink, font: { size: 16 } },
      },
    },
  },
});
