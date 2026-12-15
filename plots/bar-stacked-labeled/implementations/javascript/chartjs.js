// anyplot.ai
// bar-stacked-labeled: Stacked Bar Chart with Total Labels
// Library: chartjs 4.4.7 | JavaScript 22.23.2
// Quality: pending | Created: 2026-08-26

const t = window.ANYPLOT_TOKENS;
const FONT_STACK = "-apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif";

// Columns: set these to your data's column names
const QUARTER = "Quarter"; // role: category
const PRODUCT_LINE = "Product line"; // role: component
const REVENUE = "Revenue ($M)"; // role: value

// Data: quarterly revenue by product line, in $M. Segments deliberately diverge
// instead of growing in lockstep: Hardware dips in Q3, Services plateaus in
// Q4, and Software accelerates.
const data = [
  { [QUARTER]: "Q1", [PRODUCT_LINE]: "Hardware", [REVENUE]: 4.2 },
  { [QUARTER]: "Q2", [PRODUCT_LINE]: "Hardware", [REVENUE]: 4.6 },
  { [QUARTER]: "Q3", [PRODUCT_LINE]: "Hardware", [REVENUE]: 4.5 },
  { [QUARTER]: "Q4", [PRODUCT_LINE]: "Hardware", [REVENUE]: 5.0 },
  { [QUARTER]: "Q1", [PRODUCT_LINE]: "Software", [REVENUE]: 3.1 },
  { [QUARTER]: "Q2", [PRODUCT_LINE]: "Software", [REVENUE]: 3.8 },
  { [QUARTER]: "Q3", [PRODUCT_LINE]: "Software", [REVENUE]: 4.6 },
  { [QUARTER]: "Q4", [PRODUCT_LINE]: "Software", [REVENUE]: 5.6 },
  { [QUARTER]: "Q1", [PRODUCT_LINE]: "Services", [REVENUE]: 1.8 },
  { [QUARTER]: "Q2", [PRODUCT_LINE]: "Services", [REVENUE]: 2.0 },
  { [QUARTER]: "Q3", [PRODUCT_LINE]: "Services", [REVENUE]: 2.3 },
  { [QUARTER]: "Q4", [PRODUCT_LINE]: "Services", [REVENUE]: 2.2 },
];

// Plot: reads only data and the constants above
const quarters = [...new Set(data.map((d) => d[QUARTER]))];
const productLines = [...new Set(data.map((d) => d[PRODUCT_LINE]))];
const revenueByProduct = productLines.map((line) =>
  quarters.map((q) => data.find((d) => d[QUARTER] === q && d[PRODUCT_LINE] === line)?.[REVENUE] ?? null),
);
const totals = quarters.map((_, i) => revenueByProduct.reduce((sum, series) => sum + (series[i] ?? 0), 0));

// Fastest-growing segment (first -> last quarter) for a subtle legend cue.
const growthRates = revenueByProduct.map((series) => {
  const first = series.find((v) => v != null);
  const last = [...series].reverse().find((v) => v != null);
  return (last - first) / first;
});
const fastestGrowingIndex = growthRates.indexOf(Math.max(...growthRates));

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

function drawRoundedRect(ctx, x, y, w, h, r) {
  ctx.beginPath();
  ctx.moveTo(x + r, y);
  ctx.arcTo(x + w, y, x + w, y + h, r);
  ctx.arcTo(x + w, y + h, x, y + h, r);
  ctx.arcTo(x, y + h, x, y, r);
  ctx.arcTo(x, y, x + w, y, r);
  ctx.closePath();
}

// --- Total-label plugin ------------------------------------------------------
// Core Chart.js has no built-in data-label rendering; drawing text in an
// `afterDatasetsDraw` hook is the idiomatic Chart.js way to annotate bars
// (documented pattern, not a third-party plugin). A softly-elevated pill
// behind each total lifts it above library-default text-only labels.
const totalLabelsPlugin = {
  id: "totalLabels",
  afterDatasetsDraw(chart) {
    const { ctx, scales } = chart;
    const meta = chart.getDatasetMeta(chart.data.datasets.length - 1);
    ctx.save();
    ctx.font = `700 17px ${FONT_STACK}`;
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    meta.data.forEach((bar, i) => {
      const label = `$${totals[i].toFixed(1)}M`;
      const textWidth = ctx.measureText(label).width;
      const cx = bar.x;
      const cy = scales.y.getPixelForValue(totals[i]) - 22;
      const paddingX = 10;
      const paddingY = 6;
      ctx.fillStyle = t.elevatedBg;
      ctx.strokeStyle = t.grid;
      ctx.lineWidth = 1;
      drawRoundedRect(ctx, cx - textWidth / 2 - paddingX, cy - paddingY - 8, textWidth + paddingX * 2, paddingY * 2 + 16, 8);
      ctx.fill();
      ctx.stroke();
      ctx.fillStyle = t.ink;
      ctx.fillText(label, cx, cy);
    });
    ctx.restore();
  },
};

// --- Chart ---------------------------------------------------------------
new Chart(canvas, {
  type: "bar",
  data: {
    labels: quarters,
    datasets: productLines.map((name, i) => {
      const isTopSegment = i === productLines.length - 1;
      return {
        label: name,
        data: revenueByProduct[i],
        backgroundColor: t.palette[i],
        borderWidth: 0,
        // Default borderSkipped ("start" = bottom) keeps only the exposed
        // top of the stack rounded, so the seam with the segment below stays flush.
        borderRadius: isTopSegment ? 6 : 0,
        hoverBorderWidth: 2,
        hoverBorderColor: t.ink,
        stack: "revenue",
      };
    }),
  },
  plugins: [totalLabelsPlugin],
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    interaction: { mode: "index", intersect: false },
    layout: {
      padding: { top: 48 },
    },
    datasets: {
      bar: { categoryPercentage: 0.55, barPercentage: 0.85 },
    },
    plugins: {
      title: {
        display: true,
        text: "bar-stacked-labeled · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: 700, family: FONT_STACK },
        padding: { bottom: 20 },
      },
      legend: {
        position: "top",
        align: "end",
        labels: {
          color: t.ink,
          font: { size: 15, weight: 500, family: FONT_STACK },
          boxWidth: 18,
          generateLabels(chart) {
            const items = Chart.defaults.plugins.legend.labels.generateLabels(chart);
            const fastest = items[fastestGrowingIndex];
            if (fastest) fastest.text = `${fastest.text}  ▲ fastest-growing`;
            return items;
          },
        },
      },
      tooltip: {
        callbacks: {
          label: (ctx) => `${ctx.dataset.label}: $${ctx.parsed.y.toFixed(1)}M`,
        },
      },
    },
    scales: {
      x: {
        stacked: true,
        ticks: { color: t.inkSoft, font: { size: 14, weight: 600, family: FONT_STACK } },
        grid: { display: false },
        title: { display: true, text: QUARTER, color: t.ink, font: { size: 15, weight: 500, family: FONT_STACK } },
      },
      y: {
        stacked: true,
        beginAtZero: true,
        suggestedMax: Math.max(...totals) * 1.2,
        ticks: {
          color: t.inkSoft,
          font: { size: 14, weight: 600, family: FONT_STACK },
          callback: (value) => `$${value}M`,
        },
        grid: { color: t.grid, lineWidth: 1, borderDash: [3, 4] },
        title: { display: true, text: REVENUE, color: t.ink, font: { size: 15, weight: 500, family: FONT_STACK } },
      },
    },
  },
});
