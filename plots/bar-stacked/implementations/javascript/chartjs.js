// anyplot.ai
// bar-stacked: Stacked Bar Chart
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const MONTH = "Month"; // role: category
const SOURCE = "Source"; // role: component
const ENERGY = "Energy Consumption (GWh)"; // role: value

// Data: monthly energy consumption by source (GWh) — renewables rising, gas falling
const months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun"];
const series = {
  Solar: [18, 22, 30, 38, 45, 50],
  Wind: [35, 32, 28, 25, 20, 18],
  Hydro: [40, 38, 36, 34, 32, 30],
  "Natural Gas": [52, 48, 44, 38, 30, 22],
};
const data = Object.entries(series).flatMap(([source, values]) =>
  months.map((month, i) => ({ [MONTH]: month, [SOURCE]: source, [ENERGY]: values[i] }))
);

// Plot: reads only data and the constants above
const categories = [...new Set(data.map((d) => d[MONTH]))];
const sources = [...new Set(data.map((d) => d[SOURCE]))];
const datasets = sources.map((source, i) => ({
  label: source,
  data: categories.map((m) => data.find((d) => d[MONTH] === m && d[SOURCE] === source)?.[ENERGY] ?? null),
  backgroundColor: t.palette[i],
  stack: "total",
  borderColor: t.pageBg,
  borderWidth: 1,
}));
const totals = categories.map((_, i) => datasets.reduce((sum, ds) => sum + (ds.data[i] ?? 0), 0));
// Total of the segments currently shown: a legend click hides a component and its share leaves the label
const visibleTotal = (chart, i) =>
  datasets.reduce((sum, ds, k) => sum + (chart.isDatasetVisible(k) ? (ds.data[i] ?? 0) : 0), 0);

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// Total-above-stack labels (own plugin, no external dependency)
const totalLabelsPlugin = {
  id: "totalLabels",
  afterDatasetsDraw(chart) {
    const {
      ctx,
      scales: { x: xScale, y: yScale },
    } = chart;
    ctx.save();
    ctx.fillStyle = t.ink;
    ctx.font = "600 15px sans-serif";
    ctx.textAlign = "center";
    ctx.textBaseline = "bottom";
    categories.forEach((_, i) => {
      if (!datasets.some((_ds, k) => chart.isDatasetVisible(k))) return;
      const total = visibleTotal(chart, i);
      ctx.fillText(`${total} GWh`, xScale.getPixelForValue(i), yScale.getPixelForValue(total) - 8);
    });
    ctx.restore();
  },
};

new Chart(canvas, {
  type: "bar",
  data: { labels: categories, datasets },
  plugins: [totalLabelsPlugin],
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 30 } },
    plugins: {
      title: {
        display: true,
        text: "bar-stacked · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 31 },
      },
      legend: {
        position: "top",
        labels: { color: t.ink, font: { size: 16 } },
      },
    },
    scales: {
      x: {
        stacked: true,
        categoryPercentage: 0.8,
        barPercentage: 0.6,
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { display: false },
        title: { display: true, text: MONTH, color: t.ink, font: { size: 16 } },
      },
      y: {
        stacked: true,
        beginAtZero: true,
        suggestedMax: Math.max(...totals) * 1.15,
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
        title: { display: true, text: ENERGY, color: t.ink, font: { size: 16 } },
      },
    },
  },
});
