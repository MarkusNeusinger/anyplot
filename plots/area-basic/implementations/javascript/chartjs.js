// anyplot.ai
// area-basic: Basic Area Chart
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-01

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const DAY = "Date (September 2025)"; // role: x
const VISITORS = "Visitors per day"; // role: y

// Data: daily website visitors over a 30-day month; replace with your own records
// Deterministic seeded LCG so the silhouette is identical across renders.
let seed = 42;
const rand = () => {
  seed = (seed * 1664525 + 1013904223) >>> 0;
  return seed / 0x100000000;
};
const data = Array.from({ length: 30 }, (_, i) => {
  const date = new Date(Date.UTC(2025, 8, i + 1));
  const weekend = date.getUTCDay() === 0 || date.getUTCDay() === 6 ? 520 : 0;
  const noise = (rand() - 0.5) * 600;
  return { [DAY]: date.toISOString().slice(0, 10), [VISITORS]: Math.round(2200 + 38 * i + weekend + noise) };
});

// Plot: reads only data and the constants above
const labels = data.map((d) =>
  new Date(d[DAY]).toLocaleDateString("en-US", { month: "short", day: "numeric", timeZone: "UTC" }),
);
const visitors = data.map((d) => d[VISITORS]);

// --- Imprint brand-green fill, vertical gradient for depth ------------------
function hexToRgba(hex, alpha) {
  const r = parseInt(hex.slice(1, 3), 16);
  const g = parseInt(hex.slice(3, 5), 16);
  const b = parseInt(hex.slice(5, 7), 16);
  return `rgba(${r}, ${g}, ${b}, ${alpha})`;
}
const BRAND = t.palette[0];
// CanvasGradient: opaque brand green at the line, fading to transparent at the axis.
const areaGradient = (ctx) => {
  const { chartArea } = ctx.chart;
  if (!chartArea) return hexToRgba(BRAND, 0.35);
  const g = ctx.chart.ctx.createLinearGradient(0, chartArea.top, 0, chartArea.bottom);
  g.addColorStop(0, hexToRgba(BRAND, 0.7));
  g.addColorStop(1, hexToRgba(BRAND, 0.05));
  return g;
};

// --- Mount ------------------------------------------------------------------
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// --- Chart ------------------------------------------------------------------
new Chart(canvas, {
  type: "line",
  data: {
    labels,
    datasets: [
      {
        label: VISITORS,
        data: visitors,
        borderColor: BRAND,
        backgroundColor: areaGradient,
        fill: { target: "origin", above: areaGradient },
        borderWidth: 3.5,
        pointRadius: 0,
        pointHoverRadius: 6,
        pointHoverBackgroundColor: BRAND,
        pointHoverBorderColor: t.pageBg,
        pointHoverBorderWidth: 2,
        tension: 0,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 24, right: 32, bottom: 12, left: 12 } },
    plugins: {
      title: {
        display: true,
        text: "area-basic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "500" },
        padding: { top: 8, bottom: 28 },
      },
      legend: { display: false },
      tooltip: {
        backgroundColor: t.elevatedBg,
        titleColor: t.ink,
        bodyColor: t.inkSoft,
        borderColor: t.grid,
        borderWidth: 1,
        padding: 12,
        titleFont: { size: 16 },
        bodyFont: { size: 14 },
      },
    },
    scales: {
      x: {
        title: {
          display: true,
          text: DAY,
          color: t.ink,
          font: { size: 20 },
          padding: { top: 14 },
        },
        ticks: {
          color: t.inkSoft,
          font: { size: 16 },
          maxRotation: 0,
          autoSkip: true,
          maxTicksLimit: 10,
        },
        grid: { display: false },
        border: { color: t.grid },
      },
      y: {
        title: {
          display: true,
          text: VISITORS,
          color: t.ink,
          font: { size: 20 },
          padding: { bottom: 14 },
        },
        ticks: {
          color: t.inkSoft,
          font: { size: 16 },
          padding: 8,
          callback: (v) => v.toLocaleString("en-US"),
        },
        grid: { color: t.grid, drawTicks: false },
        border: { display: false },
        beginAtZero: true,
        suggestedMax: Math.max(...visitors) * 1.1,
      },
    },
    interaction: { mode: "index", intersect: false },
  },
});
