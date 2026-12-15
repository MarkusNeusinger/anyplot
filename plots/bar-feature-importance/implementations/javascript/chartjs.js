// anyplot.ai
// bar-feature-importance: Feature Importance Bar Chart
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const FEATURE = "Feature";  // role: feature
const IMPORTANCE = "Importance (Gini)";  // role: importance

// Data: replace this block with your own records, one object per row
// Feature importances from a gradient-boosted model predicting house sale
// price (King County-style housing data); they sum to 1.0 like a fitted
// model's normalized feature_importances_.
const data = [
  { [FEATURE]: "Waterfront view", [IMPORTANCE]: 0.014 },
  { [FEATURE]: "Renovation year", [IMPORTANCE]: 0.018 },
  { [FEATURE]: "Condition rating", [IMPORTANCE]: 0.021 },
  { [FEATURE]: "Number of floors", [IMPORTANCE]: 0.025 },
  { [FEATURE]: "Bedroom count", [IMPORTANCE]: 0.032 },
  { [FEATURE]: "Basement area (sqft)", [IMPORTANCE]: 0.039 },
  { [FEATURE]: "Zip code", [IMPORTANCE]: 0.049 },
  { [FEATURE]: "Bathroom count", [IMPORTANCE]: 0.057 },
  { [FEATURE]: "Year built", [IMPORTANCE]: 0.067 },
  { [FEATURE]: "View quality score", [IMPORTANCE]: 0.076 },
  { [FEATURE]: "Latitude", [IMPORTANCE]: 0.094 },
  { [FEATURE]: "Above-ground area (sqft)", [IMPORTANCE]: 0.12 },
  { [FEATURE]: "Construction grade", [IMPORTANCE]: 0.164 },
  { [FEATURE]: "Living area (sqft)", [IMPORTANCE]: 0.224 },
];

// Plot: reads only data and the constants above
// Highest importance first: Chart.js horizontal bars place labels[0] at the top.
const rows = data
  .filter((d) => d[IMPORTANCE] != null)
  .sort((a, b) => b[IMPORTANCE] - a[IMPORTANCE]);
const labels = rows.map((d) => d[FEATURE]);
const values = rows.map((d) => d[IMPORTANCE]);
const minValue = Math.min(...values);
const maxValue = Math.max(...values);

// Color at v (0..1) along the Imprint sequential marks ramp ([position, hex] stops)
const rampAt = (stops, v) => {
  if (!Number.isFinite(v)) return "transparent";
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};
const span = maxValue - minValue || 1;
const barColors = values.map((v) => rampAt(t.seqMarks, (v - minValue) / span));

// Subtle emphasis on the single most important feature (index 0, at the top)
const borderWidths = values.map((_, i) => (i === 0 ? 2 : 0));
const borderColors = values.map((_, i) => (i === 0 ? t.ink : "transparent"));

// Value labels at bar end (native Chart.js plugin API, no external deps)
const valueLabelsPlugin = {
  id: "valueLabels",
  afterDatasetsDraw(chart) {
    const { ctx } = chart;
    const meta = chart.getDatasetMeta(0);
    ctx.save();
    ctx.fillStyle = t.ink;
    ctx.textBaseline = "middle";
    ctx.textAlign = "left";
    meta.data.forEach((bar, i) => {
      ctx.font = i === 0 ? "700 15px sans-serif" : "500 15px sans-serif";
      ctx.fillText(values[i].toFixed(3), bar.x + 10, bar.y);
    });
    ctx.restore();
  },
};

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "bar",
  data: {
    labels,
    datasets: [
      {
        label: IMPORTANCE,
        data: values,
        backgroundColor: barColors,
        borderColor: borderColors,
        borderWidth: borderWidths,
        barPercentage: 0.75,
        categoryPercentage: 0.85,
      },
    ],
  },
  options: {
    indexAxis: "y",
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { right: 90, top: 10 } },
    plugins: {
      title: {
        display: true,
        text: "bar-feature-importance · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "500" },
        padding: { bottom: 24 },
      },
      legend: { display: false },
      tooltip: { enabled: false },
    },
    scales: {
      x: {
        beginAtZero: true,
        max: Math.ceil(maxValue / 0.05) * 0.05,
        ticks: { color: t.inkSoft, font: { size: 14 }, stepSize: 0.05 },
        grid: { color: t.grid },
        title: { display: true, text: IMPORTANCE, color: t.ink, font: { size: 18 } },
        border: { color: t.inkSoft },
      },
      y: {
        ticks: { color: t.inkSoft, font: { size: 15 } },
        grid: { display: false },
        title: { display: true, text: FEATURE, color: t.ink, font: { size: 18 } },
        border: { color: t.inkSoft },
      },
    },
  },
  plugins: [valueLabelsPlugin],
});
