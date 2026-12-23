// anyplot.ai
// bar-line-dual-axis: Combo Chart with Bars and a Line on Two Y Axes
// Library: chartjs 4.6.1 | JavaScript 22.24.0
// Quality: 87/100 | Created: 2026-12-23
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const MONTH = "Month"; // role: period
const DOWNLOADS = "Episode downloads (thousand)"; // role: bar_value
const LISTEN_THROUGH = "Average listen-through rate (%)"; // role: line_value

// Data: replace this block with your own records, one object per row
const data = [
  { [MONTH]: "2025-01", [DOWNLOADS]: 182, [LISTEN_THROUGH]: 71.4 },
  { [MONTH]: "2025-02", [DOWNLOADS]: 196, [LISTEN_THROUGH]: 70.8 },
  { [MONTH]: "2025-03", [DOWNLOADS]: 214, [LISTEN_THROUGH]: 69.9 },
  { [MONTH]: "2025-04", [DOWNLOADS]: 238, [LISTEN_THROUGH]: 68.2 },
  { [MONTH]: "2025-05", [DOWNLOADS]: 251, [LISTEN_THROUGH]: 66.5 },
  { [MONTH]: "2025-06", [DOWNLOADS]: 229, [LISTEN_THROUGH]: 67.1 },
  { [MONTH]: "2025-07", [DOWNLOADS]: 207, [LISTEN_THROUGH]: 68.6 },
  { [MONTH]: "2025-08", [DOWNLOADS]: 219, [LISTEN_THROUGH]: 69.3 },
  { [MONTH]: "2025-09", [DOWNLOADS]: 274, [LISTEN_THROUGH]: 65.8 },
  { [MONTH]: "2025-10", [DOWNLOADS]: 302, [LISTEN_THROUGH]: 63.9 },
  { [MONTH]: "2025-11", [DOWNLOADS]: 318, [LISTEN_THROUGH]: 62.7 },
  { [MONTH]: "2025-12", [DOWNLOADS]: 296, [LISTEN_THROUGH]: 64.4 },
];

// Plot: reads only data and the constants above
const BAR_COLOR = t.palette[0];
const LINE_COLOR = t.palette[1];

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "bar",
  data: {
    labels: data.map((d) => String(d[MONTH])),
    datasets: [
      {
        type: "line",
        label: LISTEN_THROUGH,
        data: data.map((d) => d[LISTEN_THROUGH]),
        yAxisID: "yLine",
        borderColor: LINE_COLOR,
        backgroundColor: LINE_COLOR,
        borderWidth: 5,
        pointRadius: 8,
        pointBorderWidth: 3,
        pointBorderColor: t.pageBg,
        pointBackgroundColor: LINE_COLOR,
        tension: 0,
        spanGaps: false,
        order: 0,
      },
      {
        type: "bar",
        label: DOWNLOADS,
        data: data.map((d) => d[DOWNLOADS]),
        yAxisID: "yBar",
        backgroundColor: BAR_COLOR,
        borderWidth: 0,
        borderRadius: 4,
        pointStyle: "rect",
        categoryPercentage: 0.8,
        barPercentage: 0.85,
        order: 1,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 10, right: 24, bottom: 10, left: 16 } },
    plugins: {
      title: {
        display: true,
        text: "bar-line-dual-axis · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "600" },
        padding: { top: 6, bottom: 10 },
      },
      legend: {
        position: "top",
        reverse: true,
        labels: { color: t.ink, font: { size: 16 }, usePointStyle: true, pointStyleWidth: 22, boxHeight: 14, padding: 24 },
      },
    },
    scales: {
      x: {
        offset: true,
        grid: { display: false },
        border: { color: t.inkSoft },
        ticks: { color: t.inkSoft, font: { size: 14 } },
        title: { display: true, text: MONTH, color: t.ink, font: { size: 16 } },
      },
      yBar: {
        position: "left",
        beginAtZero: true,
        grace: "8%",
        grid: { color: t.grid, drawTicks: false },
        border: { display: true, color: BAR_COLOR, width: 4 },
        ticks: { color: t.inkSoft, font: { size: 14 }, padding: 8 },
        title: { display: true, text: DOWNLOADS, color: t.ink, font: { size: 16 } },
      },
      yLine: {
        position: "right",
        // a bar chart defaults every value axis to zero; the line axis follows its own data instead
        beginAtZero: false,
        grace: "10%",
        grid: { display: false },
        border: { display: true, color: LINE_COLOR, width: 4 },
        ticks: { color: t.inkSoft, font: { size: 14 }, padding: 8 },
        title: { display: true, text: LISTEN_THROUGH, color: t.ink, font: { size: 16 } },
      },
    },
  },
});
