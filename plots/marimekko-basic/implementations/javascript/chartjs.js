// anyplot.ai
// marimekko-basic: Basic Marimekko Chart
// Library: chartjs 4.4.7 | JavaScript 22.23.1
// Quality: pending | Created: 2026-07-24
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const REGION = "Region"; // role: x_category
const PRODUCT = "Product line"; // role: y_category
const REVENUE = "Revenue ($M)"; // role: value

// Data: replace this block with your own records, one object per row.
// Product mix differs per region: North America and Asia Pacific are
// hardware-led, Europe is software-led, Latin America is services-led.
const data = [
  { [REGION]: "North America", [PRODUCT]: "Hardware", [REVENUE]: 210 },
  { [REGION]: "North America", [PRODUCT]: "Software", [REVENUE]: 190 },
  { [REGION]: "North America", [PRODUCT]: "Services", [REVENUE]: 100 },
  { [REGION]: "Europe", [PRODUCT]: "Hardware", [REVENUE]: 60 },
  { [REGION]: "Europe", [PRODUCT]: "Software", [REVENUE]: 190 },
  { [REGION]: "Europe", [PRODUCT]: "Services", [REVENUE]: 50 },
  { [REGION]: "Asia Pacific", [PRODUCT]: "Hardware", [REVENUE]: 100 },
  { [REGION]: "Asia Pacific", [PRODUCT]: "Software", [REVENUE]: 70 },
  { [REGION]: "Asia Pacific", [PRODUCT]: "Services", [REVENUE]: 60 },
  { [REGION]: "Latin America", [PRODUCT]: "Hardware", [REVENUE]: 15 },
  { [REGION]: "Latin America", [PRODUCT]: "Software", [REVENUE]: 25 },
  { [REGION]: "Latin America", [PRODUCT]: "Services", [REVENUE]: 60 },
];

// Plot: reads only data and the constants above
const regions = [...new Set(data.map((d) => d[REGION]))];
const products = [...new Set(data.map((d) => d[PRODUCT]))];
const revenue = regions.map((r) =>
  products.map((p) => data.find((d) => d[REGION] === r && d[PRODUCT] === p)?.[REVENUE] ?? 0),
);
const regionTotals = revenue.map((row) => row.reduce((sum, v) => sum + v, 0));
const grandTotal = regionTotals.reduce((sum, v) => sum + v, 0);
const topProductIndex = revenue.map((row) => row.indexOf(Math.max(...row)));

// Layout: a fine category grid stands in for variable bar widths.
// Chart.js sizes every bar in a dataset uniformly, so each region becomes a
// run of adjacent zero-gap grid slots proportional to its revenue share; a
// single blank slot between runs reads as the gap between mekko columns.
const GRID_UNITS = 100;
const columnWidths = regionTotals.map((total) => Math.max(1, Math.round((total / grandTotal) * GRID_UNITS)));
const widest = columnWidths.indexOf(Math.max(...columnWidths));
columnWidths[widest] += GRID_UNITS - columnWidths.reduce((a, b) => a + b, 0);

const labels = [];
const slotRegion = []; // region index per grid slot, -1 for a gap slot
const centerSlot = []; // the grid slot index used to anchor each region's label
regions.forEach((region, ri) => {
  const start = labels.length;
  for (let i = 0; i < columnWidths[ri]; i++) {
    labels.push("");
    slotRegion.push(ri);
  }
  const center = start + Math.floor(columnWidths[ri] / 2);
  labels[center] = region;
  centerSlot.push(center);
  if (ri < regions.length - 1) {
    labels.push("");
    slotRegion.push(-1);
  }
});

// Relative luminance (WCAG) decides whether the value label reads better in
// near-black ink or near-cream, so it stays legible on every palette color.
function relativeLuminance(hex) {
  const [r, g, b] = hex
    .slice(1)
    .match(/../g)
    .map((c) => parseInt(c, 16) / 255)
    .map((c) => (c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4));
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}
// Value label on the largest segment of each region.
const fills = products.map((_, pi) => t.palette[pi] ?? t.inkSoft); // groups past the palette fall back to a neutral
const calloutPlugin = {
  id: "segmentCallouts",
  afterDatasetsDraw(chart) {
    const { ctx } = chart;
    ctx.save();
    ctx.font = "bold 15px sans-serif";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    regions.forEach((region, ri) => {
      const pi = topProductIndex[ri];
      const bar = chart.getDatasetMeta(pi).data[centerSlot[ri]];
      if (!bar) return;
      const share = (revenue[ri][pi] / regionTotals[ri]) * 100;
      const full = `$${revenue[ri][pi]}M · ${share.toFixed(0)}%`;
      const short = `${share.toFixed(0)}%`;
      const segmentWidth = bar.width * columnWidths[ri];
      const text = ctx.measureText(full).width <= segmentWidth - 8 ? full : short;
      if (ctx.measureText(text).width > segmentWidth - 8) return;
      ctx.fillStyle = relativeLuminance(fills[pi]) > 0.19 ? "#1A1A17" : "#FAF8F1";
      ctx.fillText(text, bar.x, (bar.y + bar.base) / 2);
    });
    ctx.restore();
  },
};

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "bar",
  plugins: [calloutPlugin],
  data: {
    labels,
    datasets: products.map((product, pi) => ({
      label: product,
      data: slotRegion.map((ri) => (ri === -1 ? 0 : (revenue[ri][pi] / regionTotals[ri]) * 100)),
      backgroundColor: fills[pi],
      borderWidth: 0,
      barPercentage: 1,
      categoryPercentage: 1,
    })),
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { right: 24 } },
    plugins: {
      title: {
        display: true,
        text: "marimekko-basic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
      },
      legend: {
        labels: { color: t.ink, font: { size: 16 } },
      },
      tooltip: {
        filter: (item) => item.parsed.y > 0,
        callbacks: {
          title: (items) => regions[slotRegion[items[0].dataIndex]],
          label: (item) => {
            const ri = slotRegion[item.dataIndex];
            const value = revenue[ri][item.datasetIndex];
            return `${item.dataset.label}: $${value}M (${item.parsed.y.toFixed(0)}%)`;
          },
        },
      },
    },
    scales: {
      x: {
        stacked: true,
        ticks: { color: t.inkSoft, font: { size: 14 }, autoSkip: false, maxRotation: 0 },
        grid: { display: false },
        title: {
          display: true,
          text: `${REGION} — bar width ∝ total revenue`,
          color: t.ink,
          font: { size: 16 },
        },
      },
      y: {
        stacked: true,
        min: 0,
        max: 100,
        ticks: {
          color: t.inkSoft,
          font: { size: 14 },
          stepSize: 25,
          callback: (value) => `${value}%`,
        },
        grid: { color: t.grid },
        title: { display: true, text: `Share of ${REGION} Revenue`, color: t.ink, font: { size: 16 } },
      },
    },
  },
});
