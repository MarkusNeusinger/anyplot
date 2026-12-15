// anyplot.ai
// frequency-polygon-basic: Frequency Polygon for Distribution Comparison
// Library: chartjs 4.4.7 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-02
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Constants
const BIN_WIDTH = 25; // bin width in the unit of the values

// Columns: set these to your data's column names
const REACTION = "Reaction Time (ms)"; // role: values
const CONDITION = "Condition"; // role: group

// Data: replace this block with your own records, one object per observation
// Reaction times (ms) recorded across three experimental conditions in a
// psychology response-time study.
function makeLcg(seed) {
  let state = seed;
  return function lcg() {
    state = (state * 1664525 + 1013904223) % 4294967296;
    return state / 4294967296;
  };
}

function normalSamples(rng, n, mean, std) {
  const samples = [];
  for (let i = 0; i < n; i += 2) {
    const u1 = Math.max(rng(), 1e-9);
    const u2 = rng();
    const mag = std * Math.sqrt(-2 * Math.log(u1));
    samples.push(mean + mag * Math.cos(2 * Math.PI * u2));
    samples.push(mean + mag * Math.sin(2 * Math.PI * u2));
  }
  return samples.slice(0, n);
}

const rng = makeLcg(42);
const conditions = [
  { name: "Control", n: 300, mean: 480, std: 55 },
  { name: "Caffeine", n: 260, mean: 420, std: 48 },
  { name: "Sleep-deprived", n: 240, mean: 545, std: 70 },
];
const data = conditions.flatMap((c) =>
  normalSamples(rng, c.n, c.mean, c.std).map((v) => ({ [REACTION]: v, [CONDITION]: c.name })),
);

// Plot: reads only data and the constants above
const groups = [...new Set(data.map((d) => d[CONDITION]))];
const groupSamples = groups.map((g) => data.filter((d) => d[CONDITION] === g).map((d) => d[REACTION]));

// Shared bin edges across all groups for accurate comparison
const allValues = data.map((d) => d[REACTION]).filter((v) => v != null);
const minVal = Math.floor(Math.min(...allValues) / BIN_WIDTH) * BIN_WIDTH;
const maxVal = Math.ceil(Math.max(...allValues) / BIN_WIDTH) * BIN_WIDTH;
const binCount = Math.max(1, Math.round((maxVal - minVal) / BIN_WIDTH));

function frequencyPolygon(samples) {
  const counts = new Array(binCount).fill(0);
  samples.forEach((v) => {
    if (v == null) return;
    const idx = Math.min(Math.max(Math.floor((v - minVal) / BIN_WIDTH), 0), binCount - 1);
    counts[idx] += 1;
  });
  const midpoints = counts.map((_, i) => minVal + (i + 0.5) * BIN_WIDTH);
  // Extend to zero at both ends to close the polygon shape
  const points = [{ x: midpoints[0] - BIN_WIDTH, y: 0 }];
  counts.forEach((c, i) => points.push({ x: midpoints[i], y: c }));
  points.push({ x: midpoints[midpoints.length - 1] + BIN_WIDTH, y: 0 });
  return points;
}

const groupPoints = groupSamples.map((samples) => frequencyPolygon(samples));
const dashPatterns = [[], [10, 6], [3, 4]];

const datasets = groups.map((g, i) => {
  const points = groupPoints[i];
  return {
    label: g,
    data: points,
    borderColor: t.palette[i],
    backgroundColor: `${t.palette[i]}26`,
    borderDash: dashPatterns[i % dashPatterns.length],
    borderWidth: 3,
    fill: true,
    tension: 0,
    pointRadius: points.map((_, idx) => (idx === 0 || idx === points.length - 1 ? 0 : 4)),
    pointBackgroundColor: t.palette[i],
    pointBorderColor: t.pageBg,
    pointBorderWidth: 1,
  };
});

// --- Mount -------------------------------------------------------------------
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// --- Chart -------------------------------------------------------------------
new Chart(canvas, {
  type: "line",
  data: { datasets },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    parsing: false,
    plugins: {
      title: {
        display: true,
        text: "frequency-polygon-basic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
      },
      legend: {
        position: "top",
        labels: { color: t.ink, font: { size: 16 }, usePointStyle: true },
      },
    },
    scales: {
      x: {
        type: "linear",
        min: minVal - BIN_WIDTH / 2,
        max: maxVal + BIN_WIDTH / 2,
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { display: false },
        title: { display: true, text: REACTION, color: t.ink, font: { size: 16 } },
      },
      y: {
        beginAtZero: true,
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
        title: { display: true, text: "Frequency (count)", color: t.ink, font: { size: 16 } },
      },
    },
  },
});
