// anyplot.ai
// rug-basic: Basic Rug Plot
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const REACTION_TIME = "Reaction Time (ms)"; // role: values

// Data: replace this block with your own records, one object per row
// Reaction times (ms) from a two-alternative choice task: most responses are
// fast, a slower "lapse" cluster shows attentional dips, and a handful of
// outliers sit far past the main mass (deterministic fixed-seed LCG).
function lcg(seed) {
  let state = seed >>> 0;
  return function () {
    state = (1664525 * state + 1013904223) >>> 0;
    return state / 4294967296;
  };
}
const rand = lcg(42);
function gaussian(mean, sd) {
  const u1 = Math.max(rand(), 1e-9);
  const u2 = rand();
  const z = Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
  return mean + z * sd;
}

const reactionTimes = [];
for (let i = 0; i < 140; i++) reactionTimes.push(Math.max(140, gaussian(320, 42)));
for (let i = 0; i < 75; i++) reactionTimes.push(Math.max(140, gaussian(560, 65)));
reactionTimes.push(880, 905, 930, 860, 950); // slow outliers
const data = reactionTimes.map((v) => ({ [REACTION_TIME]: v }));

// Plot: the rug marks every trial's exact position; the translucent histogram
// behind it gives the shape context that binning alone would hide.
const values = data.map((d) => d[REACTION_TIME]).filter((v) => v != null);
const binWidth = 25;
const binStart = Math.floor(Math.min(...values) / binWidth) * binWidth;
const binEnd = Math.ceil(Math.max(...values) / binWidth) * binWidth;
const binCount = (binEnd - binStart) / binWidth;
const counts = new Array(binCount).fill(0);
values.forEach((v) => {
  const idx = Math.min(binCount - 1, Math.floor((v - binStart) / binWidth));
  counts[idx]++;
});
const histogram = counts.map((count, i) => ({ x: binStart + (i + 0.5) * binWidth, y: count }));

const maxCount = Math.max(...counts);
const yMax = Math.ceil((maxCount * 1.15) / 10) * 10;
const yMin = -Math.ceil(maxCount * 0.22);
const rugY = -Math.ceil(maxCount * 0.11);
const rugPoints = values.map((v) => ({ x: v, y: rugY }));

// --- Mount -------------------------------------------------------------------
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// --- Chart ---------------------------------------------------------------
const title = "Reaction Times in a Cognitive Task · rug-basic · javascript · chartjs · anyplot.ai";
const titleFontSize = Math.round(22 * Math.min(1, 67 / title.length));

new Chart(canvas, {
  data: {
    datasets: [
      {
        type: "bar",
        label: "Trial count (25 ms bins)",
        data: histogram,
        backgroundColor: `${t.inkSoft}40`, // translucent context shape, not a data series
        borderWidth: 0,
        pointStyle: "rect", // filled swatch in the legend, matching the bars
        barThickness: "flex",
        categoryPercentage: 1.0,
        barPercentage: 0.95,
        order: 2,
      },
      {
        type: "scatter",
        label: "Individual trials (rug)",
        data: rugPoints,
        pointStyle: "line",
        rotation: 90,
        pointRadius: 15,
        borderWidth: 2.5,
        borderColor: `${t.palette[0]}B3`, // brand green, semi-transparent for overlap density
        backgroundColor: "transparent",
        order: 1,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    plugins: {
      title: {
        display: true,
        text: title,
        color: t.ink,
        font: { size: titleFontSize },
        padding: { top: 22, bottom: 20 },
      },
      legend: {
        display: true,
        position: "top",
        align: "end",
        labels: { color: t.inkSoft, font: { size: 14 }, usePointStyle: true, pointStyleWidth: 24, boxHeight: 14 },
      },
      tooltip: { enabled: false },
    },
    scales: {
      x: {
        type: "linear",
        title: { display: true, text: REACTION_TIME, color: t.ink, font: { size: 16 } },
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { display: false },
        border: { color: t.inkSoft },
      },
      y: {
        min: yMin,
        max: yMax,
        title: { display: true, text: "Trial Count", color: t.ink, font: { size: 16 } },
        ticks: {
          color: t.inkSoft,
          font: { size: 14 },
          callback: (value) => (value < 0 ? "" : value),
        },
        grid: { color: t.grid, drawTicks: false },
        border: { display: false },
      },
    },
  },
});
