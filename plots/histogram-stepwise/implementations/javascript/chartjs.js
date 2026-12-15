// anyplot.ai
// histogram-stepwise: Step Histogram
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// Seeded generator: the browser has no seeded RNG (LCG + Box-Muller).
function makeLcg(seed) {
  let state = seed;
  return () => {
    state = (state * 1664525 + 1013904223) % 4294967296;
    return state / 4294967296;
  };
}
const lcgRandom = makeLcg(42);
function randomNormal(mean, stdDev) {
  const u1 = 1 - lcgRandom();
  const u2 = lcgRandom();
  const z = Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
  return mean + z * stdDev;
}

// Constants
const BIN_WIDTH = 12;

// Columns: set these to your data's column names
const ENDPOINT = "Endpoint"; // role: group
const VALUES = ["Response Time (ms)"]; // role: values

// Data: replace this block with your own records, one object per row
const data = [
  { name: "API v1 (legacy)", mean: 220, stdDev: 55, n: 700 },
  { name: "API v2 (rewrite)", mean: 140, stdDev: 30, n: 700 },
].flatMap(({ name, mean, stdDev, n }) =>
  Array.from({ length: n }, () => ({
    [ENDPOINT]: name,
    [VALUES[0]]: Math.max(5, randomNormal(mean, stdDev)),
  })),
);

// Plot: reads only data and the constants above
const endpoints = [...new Set(data.map((d) => d[ENDPOINT]))];

// Shared bins across all endpoints (aligned edges for direct overlay)
const allLatencies = data.map((d) => d[VALUES[0]]);
const minEdge = Math.floor(Math.min(...allLatencies) / BIN_WIDTH) * BIN_WIDTH;
const maxEdge = Math.ceil(Math.max(...allLatencies) / BIN_WIDTH) * BIN_WIDTH;
const binCount = (maxEdge - minEdge) / BIN_WIDTH;
const edges = Array.from({ length: binCount + 1 }, (_, i) => minEdge + i * BIN_WIDTH);

// One point per bin's left edge (plus a trailing point at the final right
// edge, zero-padded at both ends) — Chart.js's native `stepped: "after"` line
// option draws the horizontal-then-vertical step outline between them.
function stepOutline(latencies) {
  const counts = new Array(binCount).fill(0);
  latencies.forEach((value) => {
    const idx = Math.min(binCount - 1, Math.max(0, Math.floor((value - minEdge) / BIN_WIDTH)));
    counts[idx] += 1;
  });

  const points = [{ x: edges[0], y: 0 }];
  for (let i = 0; i < binCount; i++) {
    points.push({ x: edges[i], y: counts[i] });
  }
  points.push({ x: edges[binCount], y: counts[binCount - 1] });
  points.push({ x: edges[binCount], y: 0 });
  return points;
}

// --- Mount -------------------------------------------------------------------
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// --- Chart -----------------------------------------------------------------
new Chart(canvas, {
  type: "line",
  data: {
    datasets: endpoints.map((endpoint, i) => ({
      label: endpoint,
      data: stepOutline(data.filter((d) => d[ENDPOINT] === endpoint).map((d) => d[VALUES[0]])),
      stepped: "after",
      borderColor: t.palette[i],
      backgroundColor: "transparent",
      // Rewrite's tighter, faster distribution is the story — give it the
      // heavier line weight so it reads as the visual focal point.
      borderWidth: i === 1 ? 4.5 : 2.75,
      pointRadius: 0,
      fill: false,
    })),
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: {
      padding: { right: 24, top: 8 },
    },
    plugins: {
      title: {
        display: true,
        text: "API Latency · histogram-stepwise · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 20, weight: "600" },
        padding: { bottom: 20 },
      },
      legend: {
        labels: {
          color: t.inkSoft,
          font: { size: 14 },
          boxWidth: 14,
          usePointStyle: true,
          pointStyle: "line",
        },
      },
    },
    scales: {
      x: {
        type: "linear",
        // Bounds hug the outer bin edges so no empty band flanks the outline.
        min: edges[0],
        max: edges[binCount],
        ticks: { color: t.inkSoft, font: { size: 13 } },
        grid: { display: false },
        title: {
          display: true,
          text: VALUES[0],
          color: t.ink,
          font: { size: 16 },
        },
      },
      y: {
        beginAtZero: true,
        ticks: { color: t.inkSoft, font: { size: 13 } },
        grid: { color: t.grid },
        title: {
          display: true,
          text: "Number of Requests",
          color: t.ink,
          font: { size: 16 },
        },
      },
    },
  },
});
