// anyplot.ai
// bar-permutation-importance: Permutation Feature Importance Plot
// Library: chartjs 4.4.7 | JavaScript 22.23.2
// Quality: pending | Created: 2026-08-26

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const FEATURE = "Feature"; // role: feature
const MEAN = "Mean decrease in ROC-AUC (permutation importance)"; // role: importance_mean
const STD = "Std across shuffles"; // role: importance_std

// Data: sklearn.inspection.permutation_importance-style output (n_repeats=10)
// for a flight-delay classifier, one record per feature.
const data = [
  { [FEATURE]: "Departure delay (min)", [MEAN]: 0.182, [STD]: 0.014 },
  { [FEATURE]: "Distance (miles)", [MEAN]: 0.146, [STD]: 0.011 },
  { [FEATURE]: "Scheduled hour", [MEAN]: 0.098, [STD]: 0.009 },
  { [FEATURE]: "Day of week", [MEAN]: 0.071, [STD]: 0.008 },
  { [FEATURE]: "Carrier", [MEAN]: 0.058, [STD]: 0.007 },
  { [FEATURE]: "Origin airport", [MEAN]: 0.045, [STD]: 0.006 },
  { [FEATURE]: "Destination airport", [MEAN]: 0.038, [STD]: 0.006 },
  { [FEATURE]: "Weather severity", [MEAN]: 0.031, [STD]: 0.005 },
  { [FEATURE]: "Aircraft age (yrs)", [MEAN]: 0.019, [STD]: 0.004 },
  { [FEATURE]: "Season", [MEAN]: 0.014, [STD]: 0.004 },
  { [FEATURE]: "Number of stops", [MEAN]: 0.009, [STD]: 0.003 },
  { [FEATURE]: "Passenger count", [MEAN]: -0.002, [STD]: 0.003 },
  { [FEATURE]: "Ticket price", [MEAN]: -0.006, [STD]: 0.004 },
];

// Plot: reads only data and the constants above
// Highest importance on top; whiskers must fit inside the value-axis range.
const rows = data.filter((d) => d[MEAN] != null).sort((a, b) => b[MEAN] - a[MEAN]);
const means = rows.map((d) => d[MEAN]);
const stds = rows.map((d) => d[STD] ?? 0);
const lo = Math.min(...rows.map((d, i) => means[i] - stds[i]));
const hi = Math.max(...rows.map((d, i) => means[i] + stds[i]));
const pad = (hi - lo) * 0.12;

// The color at v (0..1) along [position, hex] stops, blended linearly in sRGB
const rampAt = (stops, v) => {
  if (!Number.isFinite(v)) return "transparent";
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};
const meanMin = Math.min(...means);
const meanMax = Math.max(...means);
const span = meanMax - meanMin || 1;
// Most important features sit at the start of the marks ramp
const barColors = means.map((m) => rampAt(t.seqMarks, 1 - (m - meanMin) / span));

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// Dashed vertical reference line at zero, full height of the bars
const zeroLinePlugin = {
  id: "zeroLine",
  afterDatasetsDraw(chart) {
    const {
      ctx,
      scales: { x },
      chartArea: { top, bottom },
    } = chart;
    const xZero = x.getPixelForValue(0);
    ctx.save();
    ctx.strokeStyle = t.inkSoft;
    ctx.lineWidth = 1.5;
    ctx.setLineDash([6, 4]);
    ctx.beginPath();
    ctx.moveTo(xZero, top);
    ctx.lineTo(xZero, bottom);
    ctx.stroke();
    ctx.restore();
  },
};

// Horizontal error bars (mean ± std) with end caps
const errorBarsPlugin = {
  id: "errorBars",
  afterDatasetsDraw(chart) {
    const {
      ctx,
      scales: { x },
    } = chart;
    ctx.save();
    ctx.strokeStyle = t.ink;
    ctx.lineWidth = 2;
    const capHalf = 7;
    chart.getDatasetMeta(0).data.forEach((bar, i) => {
      const y = bar.y;
      const xLo = x.getPixelForValue(means[i] - stds[i]);
      const xHi = x.getPixelForValue(means[i] + stds[i]);
      ctx.beginPath();
      ctx.moveTo(xLo, y);
      ctx.lineTo(xHi, y);
      ctx.moveTo(xLo, y - capHalf);
      ctx.lineTo(xLo, y + capHalf);
      ctx.moveTo(xHi, y - capHalf);
      ctx.lineTo(xHi, y + capHalf);
      ctx.stroke();
    });
    ctx.restore();
  },
};

new Chart(canvas, {
  type: "bar",
  data: {
    labels: rows.map((d) => d[FEATURE]),
    datasets: [
      {
        data: means,
        backgroundColor: barColors,
        borderWidth: 0,
        barPercentage: 0.85,
        categoryPercentage: 0.8,
      },
    ],
  },
  options: {
    indexAxis: "y",
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { right: 24 } },
    plugins: {
      title: {
        display: true,
        text: "bar-permutation-importance · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
      },
      legend: { display: false },
    },
    scales: {
      x: {
        min: lo - pad,
        max: hi + pad,
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
        title: { display: true, text: MEAN, color: t.ink, font: { size: 16 } },
      },
      y: {
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { display: false },
        title: { display: true, text: FEATURE, color: t.ink, font: { size: 16 } },
      },
    },
  },
  plugins: [zeroLinePlugin, errorBarsPlugin],
});
