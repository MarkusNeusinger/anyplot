// anyplot.ai
// histogram-density: Density Histogram
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const HEART_RATE = "Resting Heart Rate (bpm)"; // role: values

// Seeded generator: the browser has no seeded RNG
const makeLcg = (seed) => () => {
  seed = (seed * 1103515245 + 12345) & 0x7fffffff;
  return seed / 0x7fffffff;
};

// Data: resting heart rate (bpm) for 600 adults, ~Normal(72, 8); replace with your own records
const rand = makeLcg(42);
const data = Array.from({ length: 600 }, () => {
  const z = Math.sqrt(-2 * Math.log(rand())) * Math.cos(2 * Math.PI * rand());
  return { [HEART_RATE]: 72 + 8 * z };
});

// Plot: reads only data and the constants above
const values = data.map((d) => d[HEART_RATE]).filter((v) => v != null);
const n = values.length;
const mean = values.reduce((a, b) => a + b, 0) / n;
const std = Math.sqrt(values.reduce((a, b) => a + (b - mean) ** 2, 0) / n);

const binCount = 24;
const dataMin = Math.min(...values);
const dataMax = Math.max(...values);
const binWidth = (dataMax - dataMin) / binCount;

const counts = new Array(binCount).fill(0);
for (const value of values) {
  counts[Math.min(binCount - 1, Math.floor((value - dataMin) / binWidth))]++;
}

// Normalize so total bar area equals 1 (density, not raw count).
const density = counts.map((c) => c / (n * binWidth));
const binCenters = counts.map((_, i) => dataMin + (i + 0.5) * binWidth);
const labels = binCenters.map((c) => c.toFixed(1));

// Theoretical normal PDF (fitted mean and std) at each bin center.
const pdfValues = binCenters.map(
  (x) => Math.exp(-0.5 * ((x - mean) / std) ** 2) / (std * Math.sqrt(2 * Math.PI)),
);

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "bar",
  data: {
    labels,
    datasets: [
      {
        type: "bar",
        label: "Empirical density",
        data: density,
        backgroundColor: t.palette[0],
        borderWidth: 0,
        borderRadius: 2,
        categoryPercentage: 1.0,
        barPercentage: 1.0,
        order: 2,
      },
      {
        type: "line",
        label: "Normal PDF (theoretical)",
        data: pdfValues,
        borderColor: t.palette[1],
        backgroundColor: "transparent",
        borderWidth: 3,
        pointRadius: 0,
        tension: 0.35,
        fill: false,
        order: 1,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { right: 30 } },
    plugins: {
      title: {
        display: true,
        text: "histogram-density · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 24 },
      },
      legend: {
        labels: {
          color: t.ink,
          font: { size: 16 },
          usePointStyle: true,
          boxWidth: 24,
          boxHeight: 12,
          padding: 20,
          generateLabels: (chart) =>
            chart.data.datasets.map((ds, i) => ({
              text: ds.label,
              datasetIndex: i,
              hidden: !chart.isDatasetVisible(i),
              fontColor: t.ink,
              pointStyle: ds.type === "line" ? "line" : "rect",
              fillStyle: ds.type === "line" ? ds.borderColor : t.palette[0],
              strokeStyle: ds.type === "line" ? ds.borderColor : t.palette[0],
              lineWidth: ds.type === "line" ? 3 : 0,
            })),
        },
      },
      tooltip: {
        callbacks: {
          label: (ctx) => {
            if (ctx.dataset.type === "bar") {
              const z = ((binCenters[ctx.dataIndex] - mean) / std).toFixed(2);
              return `${ctx.dataset.label}: ${ctx.parsed.y.toFixed(4)} (z = ${z})`;
            }
            return `${ctx.dataset.label}: ${ctx.parsed.y.toFixed(4)}`;
          },
        },
      },
    },
    scales: {
      x: {
        ticks: {
          color: t.inkSoft,
          font: { size: 14 },
          maxRotation: 0,
          autoSkip: true,
          maxTicksLimit: 12,
        },
        grid: { display: false },
        title: {
          display: true,
          text: HEART_RATE,
          color: t.ink,
          font: { size: 18 },
        },
      },
      y: {
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
        title: {
          display: true,
          text: "Density",
          color: t.ink,
          font: { size: 18 },
        },
        beginAtZero: true,
      },
    },
  },
});
