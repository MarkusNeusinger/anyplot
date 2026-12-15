// anyplot.ai
// lollipop-grouped: Grouped Lollipop Chart
// Library: chartjs 4.4.7 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-02

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const REGION = "Region"; // role: category
const PRODUCT_LINE = "Product line"; // role: series
const REVENUE = "Quarterly Revenue ($M)"; // role: value

// Data: replace this block with your own records, one object per row
// Quarterly revenue ($M) by product line, across four sales regions,
// ordered by combined revenue (descending).
const data = [
  { [REGION]: "North America", [PRODUCT_LINE]: "Hardware", [REVENUE]: 42.5 },
  { [REGION]: "North America", [PRODUCT_LINE]: "Software", [REVENUE]: 38.1 },
  { [REGION]: "North America", [PRODUCT_LINE]: "Services", [REVENUE]: 21.6 },
  { [REGION]: "Europe", [PRODUCT_LINE]: "Hardware", [REVENUE]: 31.8 },
  { [REGION]: "Europe", [PRODUCT_LINE]: "Software", [REVENUE]: 35.4 },
  { [REGION]: "Europe", [PRODUCT_LINE]: "Services", [REVENUE]: 19.2 },
  { [REGION]: "Asia Pacific", [PRODUCT_LINE]: "Hardware", [REVENUE]: 24.2 },
  { [REGION]: "Asia Pacific", [PRODUCT_LINE]: "Software", [REVENUE]: 29.7 },
  { [REGION]: "Asia Pacific", [PRODUCT_LINE]: "Services", [REVENUE]: 16.8 },
  { [REGION]: "Latin America", [PRODUCT_LINE]: "Hardware", [REVENUE]: 15.6 },
  { [REGION]: "Latin America", [PRODUCT_LINE]: "Software", [REVENUE]: 12.3 },
  { [REGION]: "Latin America", [PRODUCT_LINE]: "Services", [REVENUE]: 9.1 },
];

// Plot: reads only data and the constants above
const regions = [...new Set(data.map((d) => d[REGION]))];
const productLines = [...new Set(data.map((d) => d[PRODUCT_LINE]))];
const valueOf = (region, line) =>
  data.find((d) => d[REGION] === region && d[PRODUCT_LINE] === line)?.[REVENUE] ?? null;
const series = productLines.map((line) => regions.map((region) => valueOf(region, line)));

// Emphasize the single top-performing lollipop with a larger dot + callout.
const top = { value: -Infinity, datasetIndex: -1, dataIndex: -1 };
series.forEach((values, datasetIndex) => {
  values.forEach((value, dataIndex) => {
    if (value != null && value > top.value) Object.assign(top, { value, datasetIndex, dataIndex });
  });
});

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// Chart.js has no native lollipop controller; drawing the marker with a plugin
// keeps every dataset a plain "bar" so the category scale's built-in grouped
// offset positions the stems (and therefore the dots) for us.
const lollipopDots = {
  id: "lollipopDots",
  afterDatasetsDraw(chart) {
    const { ctx } = chart;
    chart.data.datasets.forEach((dataset, datasetIndex) => {
      const meta = chart.getDatasetMeta(datasetIndex);
      meta.data.forEach((bar, dataIndex) => {
        if (dataset.data[dataIndex] == null) return;
        const isTop = datasetIndex === top.datasetIndex && dataIndex === top.dataIndex;
        const radius = isTop ? 17 : 13;
        const { x, y } = bar.getProps(["x", "y"], true);
        ctx.save();
        ctx.beginPath();
        ctx.arc(x, y, radius, 0, Math.PI * 2);
        ctx.fillStyle = dataset.backgroundColor;
        ctx.fill();
        ctx.lineWidth = 2;
        ctx.strokeStyle = t.pageBg;
        ctx.stroke();
        ctx.restore();
        if (isTop) {
          ctx.save();
          ctx.font = "bold 16px sans-serif";
          ctx.fillStyle = t.ink;
          ctx.textAlign = "center";
          ctx.textBaseline = "bottom";
          ctx.fillText(`Top: $${top.value}M`, x, y - radius - 8);
          ctx.restore();
        }
      });
    });
  },
};

new Chart(canvas, {
  type: "bar",
  data: {
    labels: regions,
    datasets: productLines.map((label, i) => ({
      label,
      data: series[i],
      backgroundColor: t.palette[i],
      borderRadius: 2,
      borderSkipped: false,
      categoryPercentage: 0.6,
      barPercentage: 0.06,
    })),
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 40, right: 20 } },
    plugins: {
      title: {
        display: true,
        text: "lollipop-grouped · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 24, weight: "500" },
        padding: { bottom: 24 },
      },
      legend: {
        position: "top",
        align: "end",
        labels: {
          color: t.ink,
          font: { size: 17 },
          usePointStyle: true,
          pointStyle: "circle",
          boxWidth: 16,
          boxHeight: 16,
        },
      },
    },
    scales: {
      x: {
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { display: false },
        border: { color: t.grid },
        title: {
          display: true,
          text: REGION,
          color: t.ink,
          font: { size: 16 },
        },
      },
      y: {
        beginAtZero: true,
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
        border: { display: false },
        title: {
          display: true,
          text: REVENUE,
          color: t.ink,
          font: { size: 16 },
        },
      },
    },
  },
  plugins: [lollipopDots],
});
