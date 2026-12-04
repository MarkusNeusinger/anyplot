// anyplot.ai
// bar-tornado-sensitivity: Tornado Diagram for Sensitivity Analysis
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-04

const t = window.ANYPLOT_TOKENS;
const BASE_VALUE = 5.0;

// One-way NPV sensitivity for a renewable energy project ($ millions, base = $5M)
// Sorted by total range (|high - low|) descending — widest bar at top
const parameters = [
  { label: "Electricity Price",   low: 1.2, high: 9.8 },
  { label: "Capacity Factor",     low: 2.3, high: 7.9 },
  { label: "Discount Rate",       low: 7.2, high: 3.1 },
  { label: "Construction Cost",   low: 6.5, high: 2.8 },
  { label: "Project Lifetime",    low: 3.2, high: 6.8 },
  { label: "Carbon Credit Price", low: 3.8, high: 6.4 },
  { label: "Operating Cost",      low: 5.8, high: 3.9 },
  { label: "Financing Rate",      low: 5.4, high: 4.2 },
  { label: "Grid Connection Fee", low: 4.7, high: 5.3 },
];

// Floating bars: each scenario is one dataset of [start, end] pairs, low result -> base and base -> high result.
// Both datasets are ungrouped so they share the bar slot; an inverted parameter (low result above base)
// simply puts its low segment on the right, with the scenario colour unchanged.
const lowColor  = t.palette[0];  // Imprint green — first series, low scenario
const highColor = t.palette[1];  // Imprint purple — high scenario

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
    const bx = x.getPixelForValue(BASE_VALUE);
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
    ctx.fillText("Base: $5M", bx, y.top - 6);
    ctx.restore();
  },
};

new Chart(canvas, {
  type: "bar",
  data: {
    labels: parameters.map(p => p.label),
    datasets: [
      {
        label: "Low Scenario",
        data: parameters.map(p => [p.low, BASE_VALUE]),
        backgroundColor: lowColor,
        borderWidth: 0,
        grouped: false,
      },
      {
        label: "High Scenario",
        data: parameters.map(p => [BASE_VALUE, p.high]),
        backgroundColor: highColor,
        borderWidth: 0,
        grouped: false,
      },
    ],
  },
  options: {
    indexAxis: "y",
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    plugins: {
      title: {
        display: true,
        text: "bar-tornado-sensitivity · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "bold" },
        padding: { top: 10, bottom: 18 },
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
        min: 0,
        title: {
          display: true,
          text: "Net Present Value ($ millions)",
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
