// anyplot.ai
// silhouette-basic: Silhouette Plot
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const PETAL_LENGTH = "Petal length (cm)"; // role: samples
const PETAL_WIDTH = "Petal width (cm)"; // role: extra
const CLUSTER = "Cluster"; // role: cluster_labels
const SILHOUETTE = "Silhouette Coefficient"; // role: silhouette_values

// Data: replace this block with your own records, one object per sample
const makeLcg = (seed) => {
  let state = seed >>> 0;
  return () => {
    state = (state * 1664525 + 1013904223) >>> 0;
    return state / 4294967296;
  };
};
const gaussian = (rng, mean, std) => {
  const u1 = Math.max(rng(), 1e-9);
  const u2 = rng();
  return mean + Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2) * std;
};
const rng = makeLcg(42);
const clusterSpecs = [
  { center: [1.5, 0.3], spread: [0.18, 0.1], count: 50 },
  { center: [4.3, 1.3], spread: [0.55, 0.24], count: 50 },
  { center: [5.4, 1.9], spread: [0.6, 0.3], count: 50 },
];
const samples = [];
clusterSpecs.forEach((spec, clusterIndex) => {
  for (let i = 0; i < spec.count; i++) {
    samples.push({
      [PETAL_LENGTH]: gaussian(rng, spec.center[0], spec.spread[0]),
      [PETAL_WIDTH]: gaussian(rng, spec.center[1], spec.spread[1]),
      [CLUSTER]: clusterIndex,
    });
  }
});
// Silhouette per sample: (b - a) / max(a, b), Euclidean distances
const data = samples.map((s, i) => {
  let cohesionSum = 0;
  let cohesionCount = 0;
  const separationSums = {};
  const separationCounts = {};
  samples.forEach((o, j) => {
    if (i === j) return;
    const d = Math.hypot(s[PETAL_LENGTH] - o[PETAL_LENGTH], s[PETAL_WIDTH] - o[PETAL_WIDTH]);
    if (o[CLUSTER] === s[CLUSTER]) {
      cohesionSum += d;
      cohesionCount++;
    } else {
      separationSums[o[CLUSTER]] = (separationSums[o[CLUSTER]] || 0) + d;
      separationCounts[o[CLUSTER]] = (separationCounts[o[CLUSTER]] || 0) + 1;
    }
  });
  const a = cohesionCount > 0 ? cohesionSum / cohesionCount : 0;
  const b = Math.min(...Object.keys(separationSums).map((k) => separationSums[k] / separationCounts[k]));
  return { ...s, [SILHOUETTE]: cohesionCount > 0 ? (b - a) / Math.max(a, b) : 0 };
});

// Plot: reads only data and the constants above
const GAP_ROWS = 4;
const clusters = [...new Set(data.map((d) => d[CLUSTER]))];
const values = data.map((d) => d[SILHOUETTE]).filter((v) => v != null);
const barValues = [];
const barColors = [];
const barClusters = [];
const clusterBounds = [];
clusters.forEach((cluster, clusterIndex) => {
  const members = data
    .filter((d) => d[CLUSTER] === cluster && d[SILHOUETTE] != null)
    .sort((p, q) => q[SILHOUETTE] - p[SILHOUETTE]);
  const startIndex = barValues.length;
  members.forEach((d) => {
    barValues.push(d[SILHOUETTE]);
    barColors.push(t.palette[clusterIndex]);
    barClusters.push(cluster);
  });
  const avg = members.reduce((sum, d) => sum + d[SILHOUETTE], 0) / members.length;
  clusterBounds.push({ cluster, clusterIndex, startIndex, endIndex: barValues.length - 1, avg });
  if (clusterIndex < clusters.length - 1) {
    for (let g = 0; g < GAP_ROWS; g++) {
      barValues.push(null);
      barColors.push("transparent");
      barClusters.push(null);
    }
  }
});
const overallAvg = values.reduce((sum, v) => sum + v, 0) / values.length;
const minValue = Math.round(Math.floor(Math.min(...values) / 0.2) * 0.2 * 10) / 10;

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// --- Custom plugin: overall-average reference line + per-cluster averages --
const silhouetteAnnotations = {
  id: "silhouetteAnnotations",
  afterDatasetsDraw(chart) {
    const { ctx, chartArea, scales } = chart;
    ctx.save();

    const avgX = scales.x.getPixelForValue(overallAvg);
    ctx.strokeStyle = t.ink;
    ctx.lineWidth = 2;
    ctx.setLineDash([8, 5]);
    ctx.beginPath();
    ctx.moveTo(avgX, chartArea.top);
    ctx.lineTo(avgX, chartArea.bottom);
    ctx.stroke();
    ctx.setLineDash([]);

    const avgLabel = `Overall avg ${overallAvg.toFixed(2)}`;
    ctx.font = "600 15px sans-serif";
    ctx.fillStyle = t.ink;
    ctx.textBaseline = "alphabetic";
    ctx.textAlign = "center";
    ctx.fillText(avgLabel, avgX, chartArea.top - 8);

    ctx.font = "600 15px sans-serif";
    ctx.textBaseline = "middle";
    ctx.textAlign = "left";
    clusterBounds.forEach(({ cluster, clusterIndex, startIndex, endIndex, avg }) => {
      const yTop = scales.y.getPixelForValue(startIndex);
      const yBottom = scales.y.getPixelForValue(endIndex);
      ctx.fillStyle = t.palette[clusterIndex];
      ctx.fillText(`${CLUSTER} ${cluster} · avg ${avg.toFixed(2)}`, chartArea.left + 14, (yTop + yBottom) / 2);
    });

    ctx.restore();
  },
};

// --- Chart -------------------------------------------------------------------
new Chart(canvas, {
  type: "bar",
  data: {
    labels: barValues.map((_, i) => i),
    datasets: [
      {
        data: barValues,
        backgroundColor: barColors,
        borderWidth: 0,
        barPercentage: 1.0,
        categoryPercentage: 1.0,
      },
    ],
  },
  options: {
    indexAxis: "y",
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    plugins: {
      title: {
        display: true,
        text: "silhouette-basic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 25 },
        padding: { top: 10, bottom: 36 },
      },
      legend: { display: false },
      tooltip: {
        filter: (item) => barClusters[item.dataIndex] !== null,
        callbacks: {
          title: (items) => `${CLUSTER} ${barClusters[items[0].dataIndex]}`,
          label: (item) => `${SILHOUETTE}: ${item.parsed.x.toFixed(3)}`,
        },
      },
    },
    interaction: { mode: "nearest", axis: "y", intersect: true },
    scales: {
      x: {
        min: minValue,
        max: 1,
        title: { display: true, text: SILHOUETTE, color: t.ink, font: { size: 16 } },
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
      },
      y: {
        display: false,
        grid: { display: false },
      },
    },
  },
  plugins: [silhouetteAnnotations],
});
