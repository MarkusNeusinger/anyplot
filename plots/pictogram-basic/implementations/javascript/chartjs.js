// anyplot.ai
// pictogram-basic: Pictogram Chart (Isotype Visualization)
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Constants
const ICON_VALUE = 7; // one icon = 7 million 60 kg bags
const ICON_RADIUS = 34; // icon radius in CSS px

// Columns: set these to your data's column names
const COUNTRY = "Country";  // role: category
const PRODUCTION = "Production (million 60 kg bags)";  // role: value

// Data: Top coffee-producing countries (million 60 kg bags per year, approx.)
const data = [
  { [COUNTRY]: "Brazil", [PRODUCTION]: 63 },
  { [COUNTRY]: "Vietnam", [PRODUCTION]: 29 },
  { [COUNTRY]: "Colombia", [PRODUCTION]: 14 },
  { [COUNTRY]: "Indonesia", [PRODUCTION]: 10 },
  { [COUNTRY]: "Ethiopia", [PRODUCTION]: 9 },
];

// Plot: reads only data and the constants above
const categories = data.map((d) => d[COUNTRY]);
const values = data.map((d) => d[PRODUCTION]);
const maxCols = Math.ceil(Math.max(...values) / ICON_VALUE);
const unitLabel = PRODUCTION.replace(/^Production \(|\)$/g, "");

// Full icons: one scatter point per icon, row index on y, icon centre on x
const fullPoints = [];
// Partial icons: one scatter point per fractional remainder
const partialPoints = [];
const partialStyles = [];
values.forEach((v, i) => {
  const full = Math.floor(v / ICON_VALUE);
  const frac = (v % ICON_VALUE) / ICON_VALUE;
  for (let j = 0; j < full; j++) fullPoints.push({ x: (j + 0.5) * ICON_VALUE, y: i });
  if (frac > 0.01) {
    partialPoints.push({ x: (full + 0.5) * ICON_VALUE, y: i });
    // Partial icon: a 32 % ghost of the full circle with the filled share clipped left-to-right
    const size = ICON_RADIUS * 2 + 4;
    const icon = document.createElement("canvas");
    icon.width = size;
    icon.height = size;
    const c = icon.getContext("2d");
    c.fillStyle = t.palette[0];
    c.globalAlpha = 0.32;
    c.beginPath();
    c.arc(size / 2, size / 2, ICON_RADIUS, 0, Math.PI * 2);
    c.fill();
    c.globalAlpha = 1;
    c.beginPath();
    c.rect(size / 2 - ICON_RADIUS, 0, ICON_RADIUS * 2 * frac, size);
    c.clip();
    c.beginPath();
    c.arc(size / 2, size / 2, ICON_RADIUS, 0, Math.PI * 2);
    c.fill();
    partialStyles.push(icon);
  }
});

// Fill entire canvas with the page background before Chart.js renders
const bgPlugin = {
  id: "bg",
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
        label: "1 icon = " + ICON_VALUE + " " + unitLabel,
        data: fullPoints,
        pointStyle: "circle",
        pointRadius: ICON_RADIUS,
        pointHoverRadius: ICON_RADIUS,
        backgroundColor: t.palette[0],
        borderColor: t.pageBg,
        borderWidth: 2,
      },
      {
        label: "partial icon = fractional remainder",
        data: partialPoints,
        pointStyle: partialStyles,
        pointRadius: ICON_RADIUS,
        pointHoverRadius: ICON_RADIUS,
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
        text: "pictogram-basic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "bold" },
        padding: { top: 16, bottom: 20 },
      },
      legend: {
        position: "bottom",
        align: "start",
        labels: {
          color: t.ink,
          font: { size: 18 },
          usePointStyle: true,
          pointStyle: "circle",
          boxWidth: ICON_RADIUS,
          boxHeight: ICON_RADIUS,
          padding: 22,
          generateLabels: (chart) => [
            {
              text: chart.data.datasets[0].label,
              fillStyle: t.palette[0],
              strokeStyle: t.palette[0],
              pointStyle: "circle",
              fontColor: t.ink,
              datasetIndex: 0,
            },
          ],
        },
      },
      tooltip: { enabled: false },
    },
    scales: {
      y: {
        type: "linear",
        reverse: true,
        min: -0.6,
        max: categories.length - 0.4,
        afterBuildTicks: (axis) => {
          axis.ticks = categories.map((_, i) => ({ value: i }));
        },
        ticks: {
          color: t.ink,
          font: { size: 18 },
          callback: (v) => categories[v],
        },
        grid: { display: false },
        border: { display: false },
      },
      x: {
        min: 0,
        max: maxCols * ICON_VALUE,
        display: false,
      },
    },
    layout: {
      padding: { top: 10, bottom: 20, left: 20, right: 30 },
    },
  },
});
