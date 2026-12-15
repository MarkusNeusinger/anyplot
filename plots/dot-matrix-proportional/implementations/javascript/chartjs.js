// anyplot.ai
// dot-matrix-proportional: Dot Matrix Chart for Proportional Counts
// Library: chartjs 4.4.7 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-05

//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;
// Theme-adaptive "muted" semantic anchor (default-style-guide.md) — the
// browser harness token set does not expose it, so it is derived here.
const MUTED = t.theme === "light" ? "#6B6A63" : "#A8A79F";

// Columns: set these to your data's column names
const CATEGORY = "Response"; // role: category
const COUNT = "Respondents"; // role: count
const TOTAL = "Total respondents"; // role: total

// Data: replace this block with your own records, one object per row
// Survey: "Should the city expand the downtown bike-lane network?"
const data = [
  { [CATEGORY]: "Agreed", [COUNT]: 47, [TOTAL]: 100 },
  { [CATEGORY]: "Disagreed", [COUNT]: 34, [TOTAL]: 100 },
  { [CATEGORY]: "No opinion", [COUNT]: 19, [TOTAL]: 100 },
];

// Plot: reads only data and the constants above
const total = Math.max(...data.map((d) => d[TOTAL]));
const cols = Math.ceil(Math.sqrt(total));
const rows = Math.ceil(total / cols);
// Semantic colors for the first three categories (green positive, red negative,
// muted neutral); further categories continue through the Imprint order.
const colors = [t.palette[0], t.palette[4], MUTED, t.palette[1], t.palette[2], t.palette[3], t.palette[5], t.palette[6], t.palette[7]];
// Unassigned dots (counts below the total) stay in the grid as a muted remainder.
const assigned = data.reduce((sum, d) => sum + d[COUNT], 0);
const groups = data.map((d, i) => ({ label: `${d[CATEGORY]} (${d[COUNT]})`, count: d[COUNT], color: colors[i] }));
if (assigned < total) {
  groups.push({ label: `Remainder (${total - assigned})`, count: total - assigned, color: MUTED });
}

// Fill cells in category order, left to right then top to bottom.
let cursor = 0;
const datasets = groups.map((g) => {
  const points = [];
  for (let i = cursor; i < cursor + g.count; i += 1) {
    points.push({ x: i % cols, y: rows - 1 - Math.floor(i / cols) });
  }
  cursor += g.count;
  return {
    label: g.label,
    data: points,
    backgroundColor: g.color,
    borderColor: t.pageBg,
    borderWidth: 1.5,
    pointStyle: "circle",
    pointRadius: (300 / Math.max(cols, rows)),
    pointHoverRadius: (300 / Math.max(cols, rows)),
  };
});

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "scatter",
  data: { datasets },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 8, bottom: 8, left: 8, right: 8 } },
    plugins: {
      title: {
        display: true,
        text: "dot-matrix-proportional · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
        padding: { bottom: 20 },
      },
      legend: {
        display: true,
        position: "bottom",
        labels: {
          color: t.ink,
          font: { size: 16 },
          usePointStyle: true,
          padding: 24,
        },
      },
      tooltip: { enabled: false },
    },
    scales: {
      x: {
        type: "linear",
        min: -0.7,
        max: cols - 0.3,
        display: false,
      },
      y: {
        type: "linear",
        min: -0.7,
        max: rows - 0.3,
        display: false,
      },
    },
  },
});
