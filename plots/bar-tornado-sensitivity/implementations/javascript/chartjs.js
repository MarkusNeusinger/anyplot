// anyplot.ai
// bar-tornado-sensitivity: Tornado Diagram for Sensitivity Analysis
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const PARAMETER = "Parameter";  // role: parameter
const LOW = "Net Present Value ($ millions), low input";  // role: low_value
const HIGH = "Net Present Value ($ millions), high input";  // role: high_value
const BASE = "Net Present Value ($ millions), base case";  // role: base_value
const METRIC = "Net Present Value ($ millions)";

// Data: one-way NPV sensitivity for a renewable energy project, one row per parameter
const data = [
  { [PARAMETER]: "Electricity Price",   [LOW]: 1.2, [HIGH]: 9.8, [BASE]: 5.0 },
  { [PARAMETER]: "Capacity Factor",     [LOW]: 2.3, [HIGH]: 7.9, [BASE]: 5.0 },
  { [PARAMETER]: "Discount Rate",       [LOW]: 7.2, [HIGH]: 3.1, [BASE]: 5.0 },
  { [PARAMETER]: "Construction Cost",   [LOW]: 6.5, [HIGH]: 2.8, [BASE]: 5.0 },
  { [PARAMETER]: "Project Lifetime",    [LOW]: 3.2, [HIGH]: 6.8, [BASE]: 5.0 },
  { [PARAMETER]: "Carbon Credit Price", [LOW]: 3.8, [HIGH]: 6.4, [BASE]: 5.0 },
  { [PARAMETER]: "Operating Cost",      [LOW]: 5.8, [HIGH]: 3.9, [BASE]: 5.0 },
  { [PARAMETER]: "Financing Rate",      [LOW]: 5.4, [HIGH]: 4.2, [BASE]: 5.0 },
  { [PARAMETER]: "Grid Connection Fee", [LOW]: 4.7, [HIGH]: 5.3, [BASE]: 5.0 },
];

// Plot: reads only data and the constants above
const base = data[0][BASE];
const rows = [...data].sort((a, b) => Math.abs(b[HIGH] - b[LOW]) - Math.abs(a[HIGH] - a[LOW]));

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

const bgPlugin = {
  id: "bg",
  beforeDraw({ ctx, width, height }) {
    ctx.save();
    ctx.fillStyle = t.pageBg;
    ctx.fillRect(0, 0, width, height);
    ctx.restore();
  },
};

const baseLinePlugin = {
  id: "baseLine",
  afterDraw({ ctx, scales: { x, y } }) {
    const bx = x.getPixelForValue(base);
    ctx.save();
    ctx.beginPath();
    ctx.moveTo(bx, y.top);
    ctx.lineTo(bx, y.bottom);
    ctx.strokeStyle = t.ink;
    ctx.lineWidth = 2.5;
    ctx.setLineDash([8, 5]);
    ctx.stroke();
    ctx.setLineDash([]);
    ctx.font = "bold 13px sans-serif";
    ctx.fillStyle = t.inkSoft;
    ctx.textAlign = "center";
    ctx.fillText(`Base: $${base}M`, bx, y.top - 6);
    ctx.restore();
  },
};

new Chart(canvas, {
  type: "bar",
  data: {
    labels: rows.map((d) => d[PARAMETER]),
    datasets: [
      {
        label: "Low Scenario",
        data: rows.map((d) => [d[LOW], d[BASE]]),
        backgroundColor: t.palette[0],
        borderWidth: 0,
        borderSkipped: false,
      },
      {
        label: "High Scenario",
        data: rows.map((d) => [d[BASE], d[HIGH]]),
        backgroundColor: t.palette[1],
        borderWidth: 0,
        borderSkipped: false,
      },
    ],
  },
  options: {
    indexAxis: "y",
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    grouped: false,
    plugins: {
      title: {
        display: true,
        text: "bar-tornado-sensitivity · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "bold" },
        padding: { top: 10, bottom: 18 },
      },
      tooltip: {
        callbacks: {
          label: (ctx) => {
            const value = ctx.datasetIndex === 0 ? ctx.raw[0] : ctx.raw[1];
            const name = ctx.datasetIndex === 0 ? "Low case" : "High case";
            return `${name}: $${value.toFixed(1)}M`;
          },
        },
      },
      legend: {
        position: "bottom",
        labels: {
          color: t.ink,
          font: { size: 16 },
          padding: 24,
          boxWidth: 20,
          boxHeight: 14,
        },
      },
    },
    scales: {
      x: {
        beginAtZero: true,
        title: {
          display: true,
          text: METRIC,
          color: t.ink,
          font: { size: 18 },
        },
        ticks: {
          color: t.inkSoft,
          font: { size: 14 },
          callback: (v) => `$${v}M`,
        },
        grid: { color: t.grid },
      },
      y: {
        ticks: {
          color: t.inkSoft,
          font: { size: 14 },
        },
        grid: { display: false },
      },
    },
    layout: {
      padding: { left: 16, right: 40, top: 20, bottom: 16 },
    },
  },
  plugins: [bgPlugin, baseLinePlugin],
});
