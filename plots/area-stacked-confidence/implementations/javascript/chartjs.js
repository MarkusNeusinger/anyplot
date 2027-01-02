// anyplot.ai
// area-stacked-confidence: Stacked Area Chart with Confidence Bands
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const QUARTER = "Fiscal Quarter"; // role: x
const REVENUE = ["Hardware", "Software", "Services"]; // role: y
const LOWER = ["Hardware lower", "Software lower", "Services lower"]; // role: y_lower
const UPPER = ["Hardware upper", "Software upper", "Services upper"]; // role: y_upper

// Data: replace this block with your own records, one object per quarter
// (quarterly revenue forecast in $M by product line, 90% prediction intervals that widen with the horizon)
const data = (() => {
  // The browser has no seeded RNG, so a small linear congruential generator keeps the sample reproducible
  let state = 42;
  const rand = () => {
    state = (state * 1664525 + 1013904223) % 4294967296;
    return state / 4294967296;
  };
  const quarterCount = 20;
  const growthModels = [
    { base: 38, growth: 0.028 },
    { base: 24, growth: 0.052 },
    { base: 14, growth: 0.038 },
  ];
  const rows = Array.from({ length: quarterCount }, (_, q) => ({
    [QUARTER]: `Q${(q % 4) + 1} ${2024 + Math.floor(q / 4)}`,
  }));
  growthModels.forEach((model, i) => {
    for (let q = 0; q < quarterCount; q += 1) {
      const value = model.base * Math.pow(1 + model.growth, q) * (1 + (rand() - 0.5) * 0.06);
      const halfWidth = value * (0.05 + 0.009 * q);
      rows[q][REVENUE[i]] = value;
      rows[q][LOWER[i]] = value - halfWidth;
      rows[q][UPPER[i]] = value + halfWidth;
    }
  });
  return rows;
})();

// Plot: reads only data and the constants above
function hexToRgba(hex, alpha) {
  const r = parseInt(hex.slice(1, 3), 16);
  const g = parseInt(hex.slice(3, 5), 16);
  const b = parseInt(hex.slice(5, 7), 16);
  return `rgba(${r}, ${g}, ${b}, ${alpha})`;
}

// Stack the central values; each series' bounds sit on the cumulative base of the series below it
const quarters = data.map((d) => d[QUARTER]);
const running = data.map(() => 0);
const stacked = REVENUE.map((name, i) =>
  data.map((d, q) => {
    const base = running[q];
    if (d[name] == null) return null;
    running[q] += d[name];
    return { central: base + d[name], lower: base + d[LOWER[i]], upper: base + d[UPPER[i]] };
  })
);
const lines = REVENUE;

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// Each series is a translucent layer filled from the previous series' central line up to its own central line;
// its band (lower to upper bound, an even 40 % of the line's color) is drawn over the layers, and the central
// lines sit on top. inLegend marks the datasets that get a legend entry.
const datasets = [];

lines.forEach((line, i) => {
  const solidIndex = datasets.length;
  datasets.push({
    label: line,
    data: stacked[i].map((s) => s?.central ?? null),
    borderWidth: 0,
    pointRadius: 0,
    backgroundColor: hexToRgba(t.palette[i], 0.55),
    fill: i === 0 ? "origin" : solidIndex - 4,
    order: 2,
    inLegend: true,
  });

  datasets.push({
    label: `${line} central`,
    data: stacked[i].map((s) => s?.central ?? null),
    borderColor: t.palette[i],
    borderWidth: 2.5,
    pointRadius: 0,
    tension: 0,
    fill: false,
    order: 0,
    inLegend: false,
  });

  const lowerIndex = datasets.length;
  datasets.push({
    label: `${line} lower`,
    data: stacked[i].map((s) => s?.lower ?? null),
    borderWidth: 0,
    pointRadius: 0,
    fill: false,
    order: 1,
    inLegend: false,
  });

  datasets.push({
    label: `${line} 90% interval`,
    data: stacked[i].map((s) => s?.upper ?? null),
    borderWidth: 0,
    pointRadius: 0,
    backgroundColor: hexToRgba(t.palette[i], 0.4),
    fill: lowerIndex,
    order: 1,
    inLegend: true,
  });
});

new Chart(canvas, {
  type: "line",
  data: {
    labels: quarters,
    datasets,
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    interaction: { intersect: false },
    plugins: {
      title: {
        display: true,
        text: "area-stacked-confidence · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "500" },
        padding: { bottom: 6 },
      },
      subtitle: {
        display: true,
        text: "Shaded bands show the 90% prediction interval for each product line",
        color: t.inkSoft,
        font: { size: 14 },
        padding: { bottom: 16 },
      },
      legend: {
        position: "top",
        align: "end",
        labels: {
          color: t.ink,
          font: { size: 16 },
          filter: (item, chartData) => chartData.datasets[item.datasetIndex].inLegend,
          sort: (a, b) => a.datasetIndex - b.datasetIndex,
        },
      },
      tooltip: {
        mode: "index",
        filter: (item) => item.dataset.label.endsWith(" central"),
        callbacks: {
          label: (item) => {
            const row = data[item.dataIndex];
            const name = REVENUE[Math.floor(item.datasetIndex / 4)];
            const fmt = (v) => `$${v.toFixed(1)}M`;
            const i = REVENUE.indexOf(name);
            return `${name}: ${fmt(row[name])} (90% interval ${fmt(row[LOWER[i]])} to ${fmt(row[UPPER[i]])})`;
          },
        },
      },
    },
    scales: {
      x: {
        ticks: { color: t.inkSoft, font: { size: 14 }, maxRotation: 0, autoSkip: true, maxTicksLimit: 10 },
        grid: { display: false },
        title: { display: true, text: QUARTER, color: t.ink, font: { size: 16 } },
      },
      y: {
        beginAtZero: true,
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
        title: { display: true, text: "Revenue ($M)", color: t.ink, font: { size: 16 } },
      },
    },
  },
});
