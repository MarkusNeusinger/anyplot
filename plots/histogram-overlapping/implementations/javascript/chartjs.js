// anyplot.ai
// histogram-overlapping: Overlapping Histograms
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const SCORE = "Exam Score"; // role: values
const SECTION = "Section"; // role: group
const COUNT_LABEL = "Number of Students";

// Data: replace this block with your own records, one object per row
// Small LCG PRNG + Box-Muller transform — the browser has no seeded RNG.
let seed = 42;
const lcgRandom = () => {
  seed = (seed * 1664525 + 1013904223) % 4294967296;
  return seed / 4294967296;
};
const randomNormal = (mean, stdDev) => {
  const u1 = 1 - lcgRandom();
  const u2 = lcgRandom();
  return mean + Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2) * stdDev;
};
const sections = [
  { name: "Morning Section", mean: 72, stdDev: 13, n: 300 },
  { name: "Afternoon Section", mean: 80, stdDev: 6, n: 300 },
];
const data = sections.flatMap((s) =>
  Array.from({ length: s.n }, () => ({
    [SECTION]: s.name,
    [SCORE]: Math.min(100, Math.max(0, randomNormal(s.mean, s.stdDev))),
  })),
);

// Plot: reads only data and the constants above
const groups = [...new Set(data.map((d) => d[SECTION]))].map((name) => {
  const scores = data.filter((d) => d[SECTION] === name).map((d) => d[SCORE]);
  return { name, scores, mean: scores.reduce((a, b) => a + b, 0) / scores.length };
});

// Shared bins across all groups (aligned edges for a fair comparison)
const allScores = data.map((d) => d[SCORE]);
const binWidth = 5;
const minEdge = Math.floor(Math.min(...allScores) / binWidth) * binWidth;
const maxEdge = Math.ceil(Math.max(...allScores) / binWidth) * binWidth;
const binCount = (maxEdge - minEdge) / binWidth;
const binCenters = Array.from({ length: binCount }, (_, i) => minEdge + (i + 0.5) * binWidth);

groups.forEach((group) => {
  group.counts = new Array(binCount).fill(0);
  group.scores.forEach((score) => {
    const idx = Math.min(binCount - 1, Math.max(0, Math.floor((score - minEdge) / binWidth)));
    group.counts[idx] += 1;
  });
});

const withAlpha = (hex, alpha) => {
  const [r, g, b] = [1, 3, 5].map((k) => parseInt(hex.slice(k, k + 2), 16));
  return `rgba(${r}, ${g}, ${b}, ${alpha})`;
};

// Mean-marker plugin: a dashed vertical line + label at each group's mean,
// positioned via the shared bin grid (fractional category index).
const meanMarkerPlugin = {
  id: "meanMarkers",
  afterDatasetsDraw(chart) {
    const { ctx, chartArea, scales } = chart;
    ctx.save();
    groups.forEach((group, i) => {
      const xPixel = scales.x.getPixelForValue(group.mean);

      ctx.strokeStyle = t.palette[i];
      ctx.lineWidth = 2;
      ctx.setLineDash([6, 4]);
      ctx.beginPath();
      ctx.moveTo(xPixel, chartArea.top);
      ctx.lineTo(xPixel, chartArea.bottom);
      ctx.stroke();

      ctx.setLineDash([]);
      ctx.fillStyle = t.palette[i];
      ctx.font = "600 13px sans-serif";
      ctx.textAlign = i === 0 ? "right" : "left";
      ctx.fillText(`mean ${group.mean.toFixed(0)}`, xPixel + (i === 0 ? -6 : 6), chartArea.top + 16);
    });
    ctx.restore();
  },
};

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "bar",
  data: {
    datasets: groups.map((group, i) => ({
      label: group.name,
      data: group.counts.map((count, k) => ({ x: binCenters[k], y: count })),
      backgroundColor: withAlpha(t.palette[i], 0.55),
      borderColor: t.palette[i],
      borderWidth: 1.5,
      barPercentage: 1.0,
      categoryPercentage: 1.0,
      grouped: false,
    })),
  },
  plugins: [meanMarkerPlugin],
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
        text: "histogram-overlapping · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "500" },
        padding: { bottom: 20 },
      },
      legend: {
        labels: {
          color: t.inkSoft,
          font: { size: 14 },
          boxWidth: 14,
          usePointStyle: true,
          pointStyle: "rectRounded",
        },
      },
    },
    scales: {
      x: {
        type: "linear",
        min: minEdge,
        max: maxEdge,
        ticks: {
          color: t.inkSoft,
          font: { size: 13 },
          stepSize: binWidth,
          maxRotation: 0,
        },
        grid: { display: false },
        title: { display: true, text: SCORE, color: t.ink, font: { size: 16 } },
      },
      y: {
        beginAtZero: true,
        ticks: { color: t.inkSoft, font: { size: 13 } },
        grid: { color: t.grid },
        title: { display: true, text: COUNT_LABEL, color: t.ink, font: { size: 16 } },
      },
    },
  },
});
