// anyplot.ai
// bar-stacked-grouped: Grouped Stacked Bar Chart (Clustered Stacked Bars)
// Library: chartjs 4.6.1 | JavaScript 22.24.0
// Quality: 90/100 | Created: 2026-12-23
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const QUARTER = "Fiscal quarter";  // role: category
const VERSION = "Figures";  // role: group
const CHANNEL = "Sales channel";  // role: component
const REVENUE = "Revenue (million USD)";  // role: value

// Data: replace this block with your own records, one object per row
const quarterNames = ["Q1 2025", "Q2 2025", "Q3 2025", "Q4 2025"];
const revenueTable = {
  "Stores": { "Prior year": [182, 176, 190, 248], "Plan": [178, 172, 186, 240], "Actual": [171, 169, 180, 236] },
  "Web shop": { "Prior year": [64, 60, 66, 98], "Plan": [72, 70, 76, 112], "Actual": [75, 74, 81, 121] },
  "Mobile app": { "Prior year": [28, 30, 33, 52], "Plan": [38, 41, 45, 70], "Actual": [42, 46, 52, 79] },
  "Click & collect": { "Prior year": [18, 19, 21, 30], "Plan": [22, 23, 25, 35], "Actual": [21, 24, 27, 38] },
  "Marketplace": { "Prior year": [0, 0, 6, 12], "Plan": [14, 16, 19, 28], "Actual": [11, 15, 21, 31] },
};
const data = quarterNames.flatMap((quarter, q) =>
  Object.entries(revenueTable).flatMap(([channel, byVersion]) =>
    Object.entries(byVersion).map(([version, values]) => ({
      [QUARTER]: quarter,
      [VERSION]: version,
      [CHANNEL]: channel,
      [REVENUE]: values[q],
    })),
  ),
);

// Plot: reads only data and the constants above
const quarters = [...new Set(data.map((d) => d[QUARTER]))];
const versions = [...new Set(data.map((d) => d[VERSION]))];
const channels = [...new Set(data.map((d) => d[CHANNEL]))];
const valueOf = (q, v, c) =>
  data.find((d) => d[QUARTER] === q && d[VERSION] === v && d[CHANNEL] === c)?.[REVENUE] ?? null;

// One dataset per (version, channel); `stack` puts each version in its own column of the cluster.
// A zero or missing segment is null, so it leaves no sliver and no border.
const datasets = versions.flatMap((version) =>
  channels.map((channel, i) => ({
    label: channel,
    stack: version,
    data: quarters.map((q) => {
      const v = valueOf(q, version, channel);
      return v != null && v > 0 ? v : null;
    }),
    backgroundColor: t.palette[i],
    borderColor: t.pageBg,
    borderWidth: { top: 2 },
    borderSkipped: false,
  })),
);

// Stack totals from the segments, one per (quarter, version)
const totals = versions.map((version) =>
  quarters.map((q) => channels.reduce((sum, c) => sum + (valueOf(q, version, c) ?? 0), 0)),
);
const top = Math.max(...totals.flat());

// Writes the version name under each stack and its total above it
const stackLabels = {
  id: "stackLabels",
  afterDatasetsDraw(chart) {
    const { ctx, chartArea, scales } = chart;
    ctx.save();
    ctx.textAlign = "center";
    versions.forEach((version, g) => {
      const meta = chart.getDatasetMeta(g * channels.length);
      if (meta.hidden) return;
      meta.data.forEach((bar, j) => {
        ctx.fillStyle = t.inkSoft;
        ctx.font = "500 14px sans-serif";
        ctx.textBaseline = "top";
        ctx.fillText(version, bar.x, chartArea.bottom + 10);
        ctx.fillStyle = t.ink;
        ctx.font = "600 13px sans-serif";
        ctx.textBaseline = "bottom";
        ctx.fillText(totals[g][j].toFixed(0), bar.x, scales.y.getPixelForValue(totals[g][j]) - 5);
      });
    });
    ctx.restore();
  },
};

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "bar",
  data: { labels: quarters, datasets },
  plugins: [stackLabels],
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 8, right: 24, bottom: 8, left: 12 } },
    datasets: { bar: { categoryPercentage: 0.78, barPercentage: 0.94 } },
    plugins: {
      title: {
        display: true,
        text: "bar-stacked-grouped · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "600" },
        padding: { top: 4, bottom: 8 },
      },
      subtitle: {
        display: true,
        text: `${REVENUE} by ${CHANNEL.toLowerCase()}: ${versions.join(" · ")} per ${QUARTER.toLowerCase()}`,
        color: t.inkSoft,
        font: { size: 15 },
        padding: { bottom: 12 },
      },
      legend: {
        position: "right",
        reverse: true,
        title: { display: true, text: CHANNEL, color: t.ink, font: { size: 16, weight: "600" } },
        labels: {
          color: t.ink,
          font: { size: 15 },
          boxWidth: 22,
          boxHeight: 22,
          padding: 14,
          filter: (item, chartData) => chartData.datasets[item.datasetIndex].stack === versions[0],
        },
        onClick: (e, item, legend) => {
          const chart = legend.chart;
          const hide = chart.isDatasetVisible(item.datasetIndex);
          chart.data.datasets.forEach((ds, k) => {
            if (ds.label === item.text) chart.setDatasetVisibility(k, !hide);
          });
          chart.update();
        },
      },
      tooltip: {
        callbacks: {
          title: (items) => `${items[0].label} · ${items[0].dataset.stack}`,
          label: (item) => `${item.dataset.label}: ${item.parsed.y}`,
        },
      },
    },
    scales: {
      x: {
        stacked: true,
        grid: { display: false },
        border: { color: t.inkSoft },
        ticks: { color: t.ink, font: { size: 17, weight: "600" }, padding: 34 },
        title: { display: true, text: QUARTER, color: t.ink, font: { size: 16 } },
      },
      y: {
        stacked: true,
        beginAtZero: true,
        suggestedMax: top * 1.06,
        grid: { color: t.grid },
        border: { display: false },
        ticks: { color: t.inkSoft, font: { size: 14 } },
        title: { display: true, text: REVENUE, color: t.ink, font: { size: 16 } },
      },
    },
  },
});
