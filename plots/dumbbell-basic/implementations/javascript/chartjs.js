// anyplot.ai
// dumbbell-basic: Basic Dumbbell Chart
// Library: chartjs 4.4.7 | JavaScript 22.23.1
// Quality: pending | Created: 2026-06-30

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const DEPT = "Department";  // role: category
const BEFORE = "Before Program";  // role: start_value
const AFTER = "After Program";  // role: end_value

// Data: training scores before and after a skills development program (10 departments)
const data = [
  { [DEPT]: "Legal",       [BEFORE]: 65, [AFTER]: 72 },
  { [DEPT]: "Admin",       [BEFORE]: 58, [AFTER]: 68 },
  { [DEPT]: "Finance",     [BEFORE]: 69, [AFTER]: 83 },
  { [DEPT]: "HR",          [BEFORE]: 70, [AFTER]: 86 },
  { [DEPT]: "Marketing",   [BEFORE]: 74, [AFTER]: 90 },
  { [DEPT]: "Support",     [BEFORE]: 61, [AFTER]: 78 },
  { [DEPT]: "Operations",  [BEFORE]: 57, [AFTER]: 75 },
  { [DEPT]: "Sales",       [BEFORE]: 63, [AFTER]: 81 },
  { [DEPT]: "Product",     [BEFORE]: 72, [AFTER]: 91 },
  { [DEPT]: "Engineering", [BEFORE]: 68, [AFTER]: 88 },
];

// Plot: sort ascending by improvement so the largest gain appears at the top
const rows = [...data].sort((a, b) => (a[AFTER] - a[BEFORE]) - (b[AFTER] - b[BEFORE]));
const labels = rows.map((d) => d[DEPT]);
const beforeData = rows.map((d, i) => ({ x: d[BEFORE], y: i }));
const afterData = rows.map((d, i) => ({ x: d[AFTER], y: i }));
const allValues = rows.flatMap((d) => [d[BEFORE], d[AFTER]]);
const xMin = Math.floor((Math.min(...allValues) - 2) / 5) * 5;
const xMax = Math.ceil((Math.max(...allValues) + 2) / 5) * 5;

// Mount
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// Plugin: fill full canvas with theme background
const bgPlugin = {
  id: "background",
  beforeDraw(chart) {
    const ctx = chart.ctx;
    ctx.save();
    ctx.fillStyle = t.pageBg;
    ctx.fillRect(0, 0, chart.width, chart.height);
    ctx.restore();
  },
};

// Plugin: draw dumbbell connecting lines behind the dots
const dumbbellPlugin = {
  id: "dumbbell",
  beforeDatasetsDraw(chart) {
    const ctx   = chart.ctx;
    const meta0 = chart.getDatasetMeta(0); // Before points
    const meta1 = chart.getDatasetMeta(1); // After points

    ctx.save();
    ctx.strokeStyle = t.inkSoft;
    ctx.lineWidth   = 2.5;
    ctx.globalAlpha = 0.55;
    ctx.lineCap     = "round";

    for (let i = 0; i < meta0.data.length; i++) {
      const p0 = meta0.data[i];
      const p1 = meta1.data[i];
      if (!p0 || !p1) continue;
      ctx.beginPath();
      ctx.moveTo(p0.x, p0.y);
      ctx.lineTo(p1.x, p1.y);
      ctx.stroke();
    }
    ctx.restore();
  },
};

// Chart
new Chart(canvas, {
  type: "scatter",
  plugins: [bgPlugin, dumbbellPlugin],
  data: {
    datasets: [
      {
        label: BEFORE,
        data: beforeData,
        backgroundColor: t.palette[0],  // #009E73 brand green — Imprint pos 1
        borderColor: t.pageBg,
        borderWidth: 2,
        pointRadius: 11,
        pointHoverRadius: 13,
        clip: false,
      },
      {
        label: AFTER,
        data: afterData,
        backgroundColor: t.palette[1],  // #C475FD lavender — Imprint pos 2
        borderColor: t.pageBg,
        borderWidth: 2,
        pointRadius: 11,
        pointHoverRadius: 13,
        clip: false,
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
        text: "dumbbell-basic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "500" },
        padding: { top: 16, bottom: 18 },
      },
      legend: {
        position: "top",
        labels: {
          color: t.ink,
          font: { size: 16 },
          boxWidth: 18,
          padding: 20,
        },
      },
    },
    scales: {
      x: {
        title: {
          display: true,
          text: "Training Score",
          color: t.ink,
          font: { size: 16 },
          padding: { top: 8 },
        },
        ticks: {
          color: t.inkSoft,
          font: { size: 14 },
        },
        // L-frame: the gridline on the right edge is hidden
        grid: { color: (ctx) => (ctx.tick.value === xMax ? "transparent" : t.grid) },
        min: xMin,
        max: xMax,
      },
      y: {
        type: "linear",
        min: -0.5,
        max: rows.length - 0.5,
        // one tick per row, centred on its dots
        afterBuildTicks(axis) {
          axis.ticks = rows.map((_, i) => ({ value: i }));
        },
        ticks: {
          color: t.inkSoft,
          font: { size: 14 },
          callback: (value) => labels[value] ?? "",
        },
        grid: { display: false },
        border: { display: false },
      },
    },
    layout: {
      padding: { left: 10, right: 24, top: 8, bottom: 12 },
    },
  },
});
