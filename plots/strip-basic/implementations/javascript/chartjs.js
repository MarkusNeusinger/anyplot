// anyplot.ai
// strip-basic: Basic Strip Plot
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

const makeLcg = (seed) => {
  let state = seed;
  return () => {
    state = (state * 1664525 + 1013904223) % 4294967296;
    return state / 4294967296;
  };
};

// Columns: set these to your data's column names
const GROUP = "Treatment Group"; // role: category
const RESPONSE = "Response Time (minutes)"; // role: value

// Data: patient response time to a treatment across escalating drug doses (fixed-seed LCG)
const rand = makeLcg(42);
const gaussian = () => Math.sqrt(-2 * Math.log(Math.max(rand(), 1e-9))) * Math.cos(2 * Math.PI * rand());

const doses = [
  { name: "Placebo", mean: 42, sd: 8 },
  { name: "Low Dose", mean: 35, sd: 7 },
  { name: "Standard Dose", mean: 24, sd: 6 },
  { name: "High Dose", mean: 18, sd: 5 },
];
const data = doses.flatMap((dose) =>
  Array.from({ length: 45 }, () => ({
    [GROUP]: dose.name,
    [RESPONSE]: Math.max(2, dose.mean + dose.sd * gaussian()),
  })),
);

// Plot: reads only data and the constants above
const categories = [...new Set(data.map((d) => d[GROUP]))];
const jitterWidth = 0.22;
const jitter = makeLcg(7);

const withAlpha = (hex, alpha) =>
  `rgba(${parseInt(hex.slice(1, 3), 16)}, ${parseInt(hex.slice(3, 5), 16)}, ${parseInt(hex.slice(5, 7), 16)}, ${alpha})`;

// Local neighbour count drives a scriptable fill: denser sub-clusters read more saturated.
const values = data.map((d) => d[RESPONSE]);
const xTol = jitterWidth * 0.6;
const yTol = (Math.max(...values) - Math.min(...values)) * 0.06;

const scatterDatasets = categories.map((label, i) => {
  const points = data
    .filter((d) => d[GROUP] === label)
    .map((d) => ({ x: i + (jitter() - 0.5) * 2 * jitterWidth, y: d[RESPONSE] }));
  const densities = points.map((p, idx) =>
    points.filter((q, j) => j !== idx && Math.abs(q.x - p.x) < xTol && Math.abs(q.y - p.y) < yTol).length,
  );
  const maxDensity = Math.max(1, ...densities);
  return {
    label,
    data: points,
    order: 0,
    pointBackgroundColor: (ctx) => withAlpha(t.palette[i % t.palette.length], 0.5 + 0.2 * (densities[ctx.dataIndex] / maxDensity)),
    pointRadius: 6,
    pointHoverRadius: 6,
    pointBorderWidth: 1,
    pointBorderColor: t.pageBg,
  };
});

// Dashed per-group mean lines, drawn behind the points.
const meanLineDatasets = categories.map((label, i) => {
  const groupValues = data.filter((d) => d[GROUP] === label).map((d) => d[RESPONSE]);
  const mean = groupValues.reduce((a, b) => a + b, 0) / groupValues.length;
  return {
    label: "Group mean",
    type: "line",
    order: 1,
    data: [
      { x: i - jitterWidth - 0.06, y: mean },
      { x: i + jitterWidth + 0.06, y: mean },
    ],
    borderColor: withAlpha(t.ink, 0.55),
    borderWidth: 2,
    borderDash: [6, 4],
    pointRadius: 0,
    fill: false,
  };
});

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "scatter",
  data: { datasets: [...meanLineDatasets, ...scatterDatasets] },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    parsing: false,
    plugins: {
      title: {
        display: true,
        text: "strip-basic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 26 },
        padding: { bottom: 24 },
      },
      legend: {
        position: "top",
        labels: {
          color: t.ink,
          font: { size: 16 },
          // one key for the dashed mean lines; the strips are already named on the x axis
          filter: (item) => item.datasetIndex === 0,
        },
      },
    },
    scales: {
      x: {
        type: "linear",
        min: -0.6,
        max: categories.length - 1 + 0.6,
        ticks: {
          color: t.inkSoft,
          font: { size: 14 },
          stepSize: 1,
          callback: (value) => (Number.isInteger(value) && categories[value] !== undefined ? categories[value] : ""),
        },
        grid: { display: false },
        title: { display: true, text: GROUP, color: t.ink, font: { size: 16 } },
      },
      y: {
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
        title: { display: true, text: RESPONSE, color: t.ink, font: { size: 16 } },
      },
    },
  },
});
