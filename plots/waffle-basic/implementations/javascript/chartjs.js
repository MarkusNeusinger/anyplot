// anyplot.ai
// waffle-basic: Basic Waffle Chart
// Library: chartjs 4.4.7 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-09

//# anyplot-orientation: square

// Chart.js has no waffle chart type, so the squares are the points of a scatter
// chart: one dataset per category, square point markers on a 10x10 lattice, and
// Chart.js's own legend carries the category names and percentages.

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const CATEGORY = "Channel"; // role: category
const SHARE = "Share of budget (%)"; // role: value

// Data: quarterly marketing budget by channel
const data = [
  { [CATEGORY]: "Digital ads", [SHARE]: 32 },
  { [CATEGORY]: "Content & SEO", [SHARE]: 24 },
  { [CATEGORY]: "Events", [SHARE]: 18 },
  { [CATEGORY]: "Sponsorships", [SHARE]: 14 },
  { [CATEGORY]: "Email & CRM", [SHARE]: 8 },
  { [CATEGORY]: "Other", [SHARE]: 4 },
];

// Plot: a 10x10 grid where each square is 1% of the total
const GRID_SIDE = 10;
const total = data.reduce((s, d) => s + d[SHARE], 0);
const exact = data.map((d) => (d[SHARE] / total) * GRID_SIDE * GRID_SIDE);
const counts = exact.map(Math.floor);
// Largest remainder: hand the leftover squares to the biggest fractions so the
// categories together fill the grid exactly.
exact
  .map((v, i) => [v - Math.floor(v), i])
  .sort((a, b) => b[0] - a[0])
  .slice(0, GRID_SIDE * GRID_SIDE - counts.reduce((s, c) => s + c, 0))
  .forEach(([, i]) => counts[i]++);

// Fill row by row, one contiguous block per category (row 0 at the top).
let next = 0;
const datasets = data.map((d, i) => {
  const points = Array.from({ length: counts[i] }, (_, k) => {
    const cellIdx = next + k;
    return { x: cellIdx % GRID_SIDE, y: Math.floor(cellIdx / GRID_SIDE) };
  });
  next += counts[i];
  return {
    label: `${d[CATEGORY]} — ${d[SHARE]}%`,
    data: points,
    backgroundColor: t.palette[i],
    borderWidth: 0,
    pointStyle: "rect",
    // A square marker is SQRT2 * radius wide: size it to fill 92 % of a lattice cell.
    radius: (c) => {
      const a = c.chart.chartArea;
      if (!a) return 1;
      const cell = Math.min(a.right - a.left, a.bottom - a.top) / GRID_SIDE;
      return (cell * 0.92) / Math.SQRT2;
    },
    hoverRadius: (c) => {
      const a = c.chart.chartArea;
      if (!a) return 1;
      const cell = Math.min(a.right - a.left, a.bottom - a.top) / GRID_SIDE;
      return (cell * 0.92) / Math.SQRT2;
    },
  };
});

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// Keep the lattice square: widen the side padding until the plot area is as wide as it is tall.
const squareArea = {
  id: "squareArea",
  afterLayout(chart) {
    const a = chart.chartArea;
    const extra = (a.right - a.left - (a.bottom - a.top)) / 2;
    const pad = chart.options.layout.padding;
    if (Math.abs(extra) > 0.5) {
      pad.left = Math.max(0, pad.left + extra);
      pad.right = Math.max(0, pad.right + extra);
      chart.update("none");
    }
  },
};

new Chart(canvas, {
  type: "scatter",
  data: { datasets },
  plugins: [squareArea],
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { left: 24, right: 24, top: 8, bottom: 24 } },
    plugins: {
      title: {
        display: true,
        text: "waffle-basic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 26 },
        padding: { top: 16, bottom: 24 },
      },
      legend: {
        position: "bottom",
        labels: {
          color: t.ink,
          font: { size: 22 },
          usePointStyle: true,
          pointStyle: "rect",
          boxWidth: 22,
          boxHeight: 22,
          padding: 22,
        },
      },
      tooltip: { enabled: false },
    },
    // Position is layout, not data: both axes are hidden, row 0 sits at the top.
    scales: {
      x: { display: false, min: -0.5, max: GRID_SIDE - 0.5, grid: { display: false } },
      y: { display: false, reverse: true, min: -0.5, max: GRID_SIDE - 0.5, grid: { display: false } },
    },
  },
});
