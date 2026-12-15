// anyplot.ai
// histogram-stacked: Stacked Histogram
// Library: chartjs 4.4.7 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-05

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const DEPARTMENT = "Department";  // role: group
const DISTANCE = "Commute Distance (km)";  // role: values

// Data: replace this block with your own records, one object per row
const data = (() => {
  // Seeded LCG + Box-Muller: the browser has no seeded RNG.
  let state = 42;
  const rand = () => {
    state = (state * 1103515245 + 12345) % 2147483648;
    return state / 2147483648;
  };
  const rows = [];
  [["Engineering", 13, 4.5, 380], ["Sales", 21, 5, 420], ["Support", 29, 4.5, 360]].forEach(([name, mean, sd, n]) => {
    for (let i = 0; i < n; i++) {
      const u1 = Math.max(rand(), 1e-9);
      const u2 = rand();
      const z = Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
      rows.push({ [DEPARTMENT]: name, [DISTANCE]: mean + z * sd });
    }
  });
  return rows;
})();

// Plot: reads only data and the constants above
const groups = [...new Set(data.map((d) => d[DEPARTMENT]))];
const valuesOf = (g) => data.filter((d) => d[DEPARTMENT] === g && d[DISTANCE] != null).map((d) => d[DISTANCE]);

// Shared bin edges across all groups, 3 units wide, from 0 up to the data's end.
const BIN_WIDTH = 3;
const BIN_COUNT = Math.max(1, Math.ceil(Math.max(...data.map((d) => d[DISTANCE]).filter((v) => v != null)) / BIN_WIDTH));
const binEdges = Array.from({ length: BIN_COUNT + 1 }, (_, i) => i * BIN_WIDTH);
const binLabels = Array.from({ length: BIN_COUNT }, (_, i) => `${binEdges[i]}–${binEdges[i + 1]}`);

function toCounts(values) {
  const counts = new Array(BIN_COUNT).fill(0);
  values.forEach((v) => {
    const idx = Math.min(Math.max(Math.floor(v / BIN_WIDTH), 0), BIN_COUNT - 1);
    counts[idx] += 1;
  });
  return counts;
}

const counts = groups.map((g) => toCounts(valuesOf(g)));
const stackTotals = binLabels.map((_, binIdx) => counts.reduce((sum, c) => sum + c[binIdx], 0));
const maxTotal = Math.max(...stackTotals);

// --- Mount -------------------------------------------------------------------
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// --- Storytelling annotations (Chart.js inline plugin API) -------------------
// Calls out the shortest-/longest-commute groups directly on the canvas,
// anchored to each group's own peak bin, using the plugin's `afterDatasetsDraw`
// hook rather than a static caption.
function mean(values) {
  return values.reduce((sum, v) => sum + v, 0) / values.length;
}
function peakBinIndex(values) {
  return Math.min(Math.max(Math.round(mean(values) / BIN_WIDTH), 0), BIN_COUNT - 1);
}

// Callout targets follow a rule: the group with the lowest mean and the one with the highest.
const groupMeans = groups.map((g) => mean(valuesOf(g)));
const lowIdx = groupMeans.indexOf(Math.min(...groupMeans));
const highIdx = groupMeans.indexOf(Math.max(...groupMeans));
const insightCallouts = [
  { datasetIndex: lowIdx, binIndex: peakBinIndex(valuesOf(groups[lowIdx])), text: `${groups[lowIdx]}: shortest commutes` },
  { datasetIndex: highIdx, binIndex: peakBinIndex(valuesOf(groups[highIdx])), text: `${groups[highIdx]}: longest commutes` },
];

const insightCalloutPlugin = {
  id: "insightCallouts",
  afterDatasetsDraw(chart) {
    const { ctx, chartArea } = chart;
    ctx.save();
    ctx.font = "600 13px system-ui, sans-serif";
    ctx.textAlign = "center";
    insightCallouts.forEach(({ datasetIndex, binIndex, text }) => {
      const bar = chart.getDatasetMeta(datasetIndex).data[binIndex];
      if (!bar) return;
      const labelY = chartArea.top + 14;
      ctx.strokeStyle = t.ink;
      ctx.fillStyle = t.ink;
      ctx.lineWidth = 1;
      ctx.beginPath();
      ctx.moveTo(bar.x, bar.y);
      ctx.lineTo(bar.x, labelY + 8);
      ctx.stroke();
      ctx.beginPath();
      ctx.arc(bar.x, bar.y, 2.5, 0, Math.PI * 2);
      ctx.fill();
      ctx.fillText(text, bar.x, labelY);
    });
    ctx.restore();
  },
};

// --- Chart -------------------------------------------------------------------
new Chart(canvas, {
  type: "bar",
  data: {
    labels: binLabels,
    datasets: groups.map((group, i) => ({
      label: group,
      data: counts[i],
      backgroundColor: t.palette[i],
      borderColor: t.ink,
      borderWidth: 1,
      barPercentage: 1.0,
      categoryPercentage: 1.0,
    })),
  },
  plugins: [insightCalloutPlugin],
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: {
      padding: { top: 28 },
    },
    plugins: {
      title: {
        display: true,
        text: "histogram-stacked · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
      },
      legend: {
        display: true,
        position: "top",
        labels: { color: t.ink, font: { size: 16 } },
      },
    },
    scales: {
      x: {
        stacked: true,
        ticks: { color: t.inkSoft, font: { size: 14 }, maxRotation: 0, autoSkip: true, maxTicksLimit: 10 },
        grid: { display: false },
        title: { display: true, text: DISTANCE, color: t.ink, font: { size: 16 } },
      },
      y: {
        stacked: true,
        beginAtZero: true,
        suggestedMax: Math.ceil(maxTotal * 1.25),
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
        title: { display: true, text: "Number of Employees", color: t.ink, font: { size: 16 } },
      },
    },
  },
});
