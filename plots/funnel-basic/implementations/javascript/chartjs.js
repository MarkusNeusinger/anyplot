// anyplot.ai
// funnel-basic: Basic Funnel Chart
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const STAGE = "Stage";  // role: stage
const VALUE = "Visitors";  // role: value

// Data: E-commerce checkout funnel, visitors thinning out at each step
const data = [
  { [STAGE]: "Website Visitors", [VALUE]: 12000 },
  { [STAGE]: "Product Page Views", [VALUE]: 6400 },
  { [STAGE]: "Added to Cart", [VALUE]: 3100 },
  { [STAGE]: "Checkout Started", [VALUE]: 1450 },
  { [STAGE]: "Purchase Completed", [VALUE]: 820 },
];

// Plot: reads only data and the constants above
const stages = data.map((d) => d[STAGE]);
const values = data.map((d) => d[VALUE]);

// Floating (centered) horizontal bars: each spans [-value/2, value/2], so
// stacking them by decreasing value produces the tapering funnel silhouette.
const segments = values.map((v) => [-v / 2, v / 2]);
const maxHalfWidth = Math.max(...values) / 2;
const colors = stages.map((_, i) => t.palette[i]);

// --- Mount -------------------------------------------------------------------
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// --- Value labels (native Chart.js plugin API) --------------------------------
// The bar dataset draws the segments; this plugin only writes each stage's
// value and its share of the first stage beside its own bar, in the page's ink.
const funnelLabels = {
  id: "funnelLabels",
  afterDatasetsDraw(chart) {
    const { ctx } = chart;
    ctx.save();
    ctx.textAlign = "left";
    ctx.textBaseline = "middle";
    ctx.font = "700 20px sans-serif";
    ctx.fillStyle = t.ink;
    chart.getDatasetMeta(0).data.forEach((bar, i) => {
      if (values[i] == null) return;
      const { y } = bar.getCenterPoint();
      const x = chart.scales.x.getPixelForValue(values[i] / 2) + 14;
      const share = Math.round((values[i] / values[0]) * 100);
      ctx.fillText(`${values[i].toLocaleString()} (${share}%)`, x, y);
    });
    ctx.restore();
  },
};

// --- Chart -------------------------------------------------------------------
new Chart(canvas, {
  type: "bar",
  data: {
    labels: stages,
    datasets: [
      {
        data: segments,
        backgroundColor: colors,
        borderColor: t.pageBg,
        borderWidth: 3,
        borderSkipped: false,
      },
    ],
  },
  options: {
    indexAxis: "y",
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 44, left: 48, right: 24, bottom: 36 } },
    barPercentage: 1,
    categoryPercentage: 1,
    plugins: {
      title: {
        display: true,
        text: "funnel-basic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "500" },
        padding: { bottom: 24 },
      },
      legend: { display: false },
    },
    scales: {
      x: {
        display: false,
        min: -maxHalfWidth * 1.05,
        max: maxHalfWidth * 1.4,
        grid: { display: false },
        border: { display: false },
      },
      y: {
        ticks: { color: t.inkSoft, font: { size: 16 } },
        grid: { display: false },
        border: { display: false },
      },
    },
  },
  plugins: [funnelLabels],
});
