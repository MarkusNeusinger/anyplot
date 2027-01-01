// anyplot.ai
// cat-box-strip: Box Plot with Strip Overlay
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// Seeded generator (LCG + Box-Muller): the browser has no seeded RNG
function makeLcg(seed) {
  let state = seed;
  return () => {
    state = (state * 1103515245 + 12345) % 2147483648;
    return state / 2147483648;
  };
}
const nextRandom = makeLcg(42);
const nextGaussian = () =>
  Math.sqrt(-2 * Math.log(Math.max(nextRandom(), 1e-9))) *
  Math.cos(2 * Math.PI * nextRandom());
const hexToRgba = (hex, alpha) =>
  `rgba(${parseInt(hex.slice(1, 3), 16)}, ${parseInt(hex.slice(3, 5), 16)}, ${parseInt(hex.slice(5, 7), 16)}, ${alpha})`;
// Groups past the eighth reuse the palette
const colorOf = (i) => t.palette[i % t.palette.length];
const fmt = (v) => v.toFixed(1);
const quantile = (sorted, p) => {
  const idx = p * (sorted.length - 1);
  const lo = Math.floor(idx);
  const hi = Math.ceil(idx);
  return sorted[lo] + (sorted[hi] - sorted[lo]) * (idx - lo);
};

// Columns: set these to your data's column names
const LIGHT = "Light Condition"; // role: category
const HEIGHT = "Plant Height (cm)"; // role: value

// Data: replace this block with your own records, one object per row
const groups = [
  { name: "Low Light", mean: 12, sd: 3 },
  { name: "Medium Light", mean: 22, sd: 4 },
  { name: "High Light", mean: 34, sd: 5 },
  { name: "Full Sun", mean: 41, sd: 6 },
];
const data = groups.flatMap((g) =>
  Array.from({ length: 80 }, () => ({
    [LIGHT]: g.name,
    [HEIGHT]: Math.max(1, g.mean + g.sd * nextGaussian()),
  })),
);

// Plot: reads only data and the constants above
const categories = [...new Set(data.map((d) => d[LIGHT]))];
const groupValues = categories.map((c) =>
  data.filter((d) => d[LIGHT] === c && d[HEIGHT] != null).map((d) => d[HEIGHT]),
);

const stats = groupValues.map((values) => {
  const sorted = [...values].sort((a, b) => a - b);
  const q1 = quantile(sorted, 0.25);
  const q3 = quantile(sorted, 0.75);
  const iqr = q3 - q1;
  const inside = sorted.filter((v) => v >= q1 - 1.5 * iqr && v <= q3 + 1.5 * iqr);
  return {
    q1,
    median: quantile(sorted, 0.5),
    q3,
    whiskerMin: inside[0],
    whiskerMax: inside[inside.length - 1],
  };
});

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// Floating bars carry whisker and box, a line marker the median, scatter the
// strip. Chart.js draws a lower `order` on top, so the strip lies over all.
const whiskerDataset = {
  type: "bar",
  role: "whisker",
  order: 5,
  label: "Whisker range",
  data: stats.map((s, i) => ({ x: i, y: [s.whiskerMin, s.whiskerMax] })),
  backgroundColor: (ctx) => hexToRgba(colorOf(ctx.dataIndex), 0.5),
  barThickness: 6,
  borderWidth: 0,
  grouped: false,
};

const boxDataset = {
  type: "bar",
  role: "box",
  order: 4,
  label: "Interquartile range",
  data: stats.map((s, i) => ({ x: i, y: [s.q1, s.q3] })),
  backgroundColor: (ctx) => hexToRgba(colorOf(ctx.dataIndex), 0.35),
  borderColor: (ctx) => colorOf(ctx.dataIndex),
  borderWidth: 2,
  borderSkipped: false,
  barThickness: 90,
  grouped: false,
};

// A line-style marker as wide as the box: 3.5 CSS px is 7 px in the PNG
const medianDataset = {
  type: "scatter",
  role: "median",
  order: 3,
  label: "Median",
  data: stats.map((s, i) => ({ x: i, y: s.median })),
  pointStyle: "line",
  pointRotation: 0,
  pointRadius: 45,
  pointHoverRadius: 45,
  pointBorderColor: t.ink,
  pointBorderWidth: 3.5,
  showLine: false,
};

const stripDatasets = categories.map((category, i) => ({
  type: "scatter",
  role: "point",
  order: 0,
  label: category,
  data: groupValues[i].map((value) => ({
    x: i + (nextRandom() - 0.5) * 0.36,
    y: value,
  })),
  backgroundColor: hexToRgba(colorOf(i), 0.45),
  pointRadius: 3.5,
  pointHoverRadius: 3.5,
  pointBorderWidth: 1,
  pointBorderColor: t.pageBg,
}));

// Whisker end caps: short horizontal strokes at the whisker ends
const capDataset = {
  type: "scatter",
  role: "cap",
  order: 2,
  label: "Whisker caps",
  data: stats.flatMap((s, i) => [
    { x: i, y: s.whiskerMin },
    { x: i, y: s.whiskerMax },
  ]),
  pointStyle: "line",
  pointRotation: 0,
  pointRadius: 20,
  pointHoverRadius: 20,
  pointBorderColor: (ctx) => colorOf(Math.floor(ctx.dataIndex / 2)),
  pointBorderWidth: 2.5,
  showLine: false,
};

new Chart(canvas, {
  type: "bar",
  data: {
    datasets: [
      whiskerDataset,
      boxDataset,
      medianDataset,
      ...stripDatasets,
      capDataset,
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    plugins: {
      title: {
        display: true,
        text: "cat-box-strip · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
      },
      legend: { display: false },
      tooltip: {
        callbacks: {
          // Strip points carry their condition in the label; the rest get it as heading
          title: (items) =>
            items[0].dataset.role === "point"
              ? []
              : categories[Math.round(items[0].parsed.x)],
          label: (ctx) => {
            const role = ctx.dataset.role;
            const s = stats[Math.round(ctx.parsed.x)];
            if (role === "point") return `${ctx.dataset.label}: ${fmt(ctx.parsed.y)} cm`;
            if (role === "box" || role === "median")
              return [
                `Median ${fmt(s.median)} cm`,
                `Q1 ${fmt(s.q1)} cm`,
                `Q3 ${fmt(s.q3)} cm`,
              ];
            if (role === "whisker")
              return [`Upper whisker ${fmt(s.whiskerMax)} cm`, `Lower whisker ${fmt(s.whiskerMin)} cm`];
            return `Whisker end ${fmt(ctx.parsed.y)} cm`;
          },
        },
      },
    },
    scales: {
      x: {
        type: "linear",
        min: -0.6,
        max: categories.length - 1 + 0.6,
        ticks: {
          stepSize: 1,
          color: t.inkSoft,
          font: { size: 14 },
          callback: (value) =>
            categories[value] !== undefined ? categories[value] : "",
        },
        grid: { display: false },
        title: { display: true, text: LIGHT, color: t.ink, font: { size: 16 } },
      },
      y: {
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
        title: { display: true, text: HEIGHT, color: t.ink, font: { size: 16 } },
      },
    },
  },
});
