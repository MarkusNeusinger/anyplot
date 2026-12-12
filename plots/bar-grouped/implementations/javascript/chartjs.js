// anyplot.ai
// bar-grouped: Grouped Bar Chart
// Library: chartjs 4.4.7 | JavaScript 22.23.1
// Quality: pending | Created: 2026-08-05

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const QUARTER = "Fiscal Quarter";  // role: category
const PRODUCT_LINE = "Product line";  // role: group
const REVENUE = "Revenue (USD Millions)";  // role: value

// Data: replace this block with your own records, one object per row
const data = [
  { [QUARTER]: "Q1", [PRODUCT_LINE]: "Hardware", [REVENUE]: 42 },
  { [QUARTER]: "Q2", [PRODUCT_LINE]: "Hardware", [REVENUE]: 38 },
  { [QUARTER]: "Q3", [PRODUCT_LINE]: "Hardware", [REVENUE]: 45 },
  { [QUARTER]: "Q4", [PRODUCT_LINE]: "Hardware", [REVENUE]: 51 },
  { [QUARTER]: "Q1", [PRODUCT_LINE]: "Software", [REVENUE]: 61 },
  { [QUARTER]: "Q2", [PRODUCT_LINE]: "Software", [REVENUE]: 68 },
  { [QUARTER]: "Q3", [PRODUCT_LINE]: "Software", [REVENUE]: 72 },
  { [QUARTER]: "Q4", [PRODUCT_LINE]: "Software", [REVENUE]: 79 },
  { [QUARTER]: "Q1", [PRODUCT_LINE]: "Services", [REVENUE]: 29 },
  { [QUARTER]: "Q2", [PRODUCT_LINE]: "Services", [REVENUE]: 33 },
  { [QUARTER]: "Q3", [PRODUCT_LINE]: "Services", [REVENUE]: 31 },
  { [QUARTER]: "Q4", [PRODUCT_LINE]: "Services", [REVENUE]: 37 },
];

// Plot: reads only data and the constants above
const quarters = [...new Set(data.map((d) => d[QUARTER]))];
const products = [...new Set(data.map((d) => d[PRODUCT_LINE]))];
const values = data.map((d) => d[REVENUE]).filter((v) => v != null);
const peakRow = data.reduce((best, d) => (d[REVENUE] != null && (best == null || d[REVENUE] > best[REVENUE]) ? d : best), null);
const peakDatasetIndex = products.indexOf(peakRow[PRODUCT_LINE]);
const peakQuarterIndex = quarters.indexOf(peakRow[QUARTER]);

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// Peak callout: a Chart.js plugin that reads the peak bar's live geometry
const peakCalloutPlugin = {
  id: "peakCallout",
  afterDatasetsDraw(chart) {
    const bar = chart.getDatasetMeta(peakDatasetIndex).data[peakQuarterIndex];
    if (!bar) return;

    const { ctx } = chart;
    const { x, y } = bar.getProps(["x", "y"], true);
    const label = `Peak: $${peakRow[REVENUE]}M`;

    ctx.save();
    ctx.font = "600 16px sans-serif";
    const boxWidth = ctx.measureText(label).width + 24;
    const boxHeight = 32;
    const boxX = x - boxWidth / 2;
    const boxY = y - boxHeight - 16;

    ctx.fillStyle = t.ink;
    ctx.beginPath();
    ctx.roundRect(boxX, boxY, boxWidth, boxHeight, 6);
    ctx.moveTo(x - 7, boxY + boxHeight);
    ctx.lineTo(x + 7, boxY + boxHeight);
    ctx.lineTo(x, boxY + boxHeight + 9);
    ctx.closePath();
    ctx.fill();

    ctx.fillStyle = t.pageBg;
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText(label, x, boxY + boxHeight / 2);
    ctx.restore();
  },
};

new Chart(canvas, {
  type: "bar",
  data: {
    labels: quarters,
    datasets: products.map((product, i) => ({
      label: product,
      data: quarters.map((q) => data.find((d) => d[QUARTER] === q && d[PRODUCT_LINE] === product)?.[REVENUE] ?? null),
      backgroundColor: t.palette[i],
      hoverBackgroundColor: t.palette[i],
      borderWidth: 0,
      borderRadius: 4,
    })),
  },
  plugins: [peakCalloutPlugin],
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 44, right: 24, bottom: 8, left: 8 } },
    plugins: {
      title: {
        display: true,
        text: "Quarterly Revenue by Product Line · bar-grouped · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "500" },
        padding: { bottom: 20 },
      },
      legend: {
        position: "top",
        align: "start",
        labels: { color: t.ink, font: { size: 16 }, boxWidth: 18, boxHeight: 18, usePointStyle: true, pointStyle: "rect" },
      },
      tooltip: {
        callbacks: {
          label: (item) => `${item.dataset.label}: $${item.formattedValue}M`,
        },
      },
    },
    scales: {
      x: {
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { display: false },
        title: { display: true, text: QUARTER, color: t.ink, font: { size: 15 } },
      },
      y: {
        ticks: { color: t.inkSoft, font: { size: 14 }, callback: (v) => `$${v}M` },
        grid: { color: t.grid },
        border: { display: false },
        title: { display: true, text: REVENUE, color: t.ink, font: { size: 15 } },
        beginAtZero: true,
        suggestedMax: Math.max(...values) * 1.15,
      },
    },
  },
});
