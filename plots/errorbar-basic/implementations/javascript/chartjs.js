// anyplot.ai
// errorbar-basic: Basic Error Bar Plot
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const TEMPERATURE = "Growth temperature";  // role: x
const LENGTH = "Stem length (cm)";  // role: y
const ERROR = "Standard deviation (cm)";  // role: error

// Data: temperature x plant growth study, mean stem length +/- 1 SD per condition
const data = [
  { [TEMPERATURE]: "15 °C", [LENGTH]: 12.3, [ERROR]: 2.1 },
  { [TEMPERATURE]: "20 °C", [LENGTH]: 18.7, [ERROR]: 1.8 },
  { [TEMPERATURE]: "25 °C", [LENGTH]: 24.2, [ERROR]: 2.3 },
  { [TEMPERATURE]: "30 °C", [LENGTH]: 21.5, [ERROR]: 2.9 },
  { [TEMPERATURE]: "35 °C", [LENGTH]: 16.1, [ERROR]: 3.4 },
];

// Plot: reads only data and the constants above
const labels = data.map((d) => d[TEMPERATURE]);
const lower = data.map((d) => d[LENGTH] - d[ERROR]);
const upper = data.map((d) => d[LENGTH] + d[ERROR]);

// Fill the canvas with the theme background before anything is drawn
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

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// Caps are horizontal-dash point markers, so every cap shares one width and weight
const capDataset = (values) => ({
  type: "line",
  data: values,
  showLine: false,
  pointStyle: "line",
  pointRadius: 22,
  pointHoverRadius: 22,
  borderWidth: 4,
  borderColor: t.ink,
  order: 2,
});

new Chart(canvas, {
  plugins: [bgPlugin],
  data: {
    labels,
    datasets: [
      {
        // Error bar stems: thin floating bars from lower to upper bound
        type: "bar",
        label: ERROR,
        data: data.map((d, i) => [lower[i], upper[i]]),
        backgroundColor: t.ink,
        borderWidth: 0,
        barThickness: 4,
        order: 3,
      },
      capDataset(upper),
      capDataset(lower),
      {
        // Mean markers drawn on top of the stems
        type: "line",
        label: LENGTH,
        data: data.map((d) => d[LENGTH]),
        showLine: false,
        pointStyle: "circle",
        pointRadius: 13,
        pointHoverRadius: 13,
        backgroundColor: t.palette[0],
        borderColor: t.pageBg,
        borderWidth: 3,
        order: 1,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 10, right: 24, bottom: 10, left: 10 } },
    plugins: {
      title: {
        display: true,
        text: "errorbar-basic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "500" },
        padding: { top: 12, bottom: 18 },
      },
      legend: { display: false },
      tooltip: {
        mode: "index",
        intersect: false,
        // One entry per group: the mean marker and the stem range; the caps stay silent
        filter: (item) => item.datasetIndex === 0 || item.datasetIndex === 3,
        callbacks: {
          label(item) {
            const d = data[item.dataIndex];
            const r = (v) => Number(v.toFixed(2));
            if (item.datasetIndex === 3) return `${LENGTH}: ${r(d[LENGTH])}`;
            return `${ERROR}: ${r(d[ERROR])} (range ${r(lower[item.dataIndex])} to ${r(upper[item.dataIndex])} cm)`;
          },
        },
      },
    },
    scales: {
      x: {
        offset: true,
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { display: false },
        border: { color: t.ink },
        title: { display: true, text: TEMPERATURE, color: t.ink, font: { size: 15 } },
      },
      y: {
        beginAtZero: false,
        grace: "8%",
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
        border: { color: t.ink },
        title: { display: true, text: LENGTH + ", mean ± 1 SD", color: t.ink, font: { size: 15 } },
      },
    },
  },
});
