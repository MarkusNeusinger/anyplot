// anyplot.ai
// line-pca-variance-cumulative: Cumulative Explained Variance for PCA Component Selection
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// Seeded generator (fixed-seed LCG): the browser has no seeded RNG
function lcg(seed) {
  let state = seed;
  return () => {
    state = (state * 1103515245 + 12345) & 0x7fffffff;
    return state / 0x7fffffff;
  };
}

// Constants
const THRESHOLDS = [90, 95]; // reference lines named by the spec (percent)

// Columns: set these to your data's column names
const N_COMPONENTS = "n_components"; // role: n_components
const VARIANCE_RATIO = "explained_variance_ratio"; // role: explained_variance_ratio

// Data: replace this block with your own records, one object per row
// 13 standardized chemical-composition features from a wine-cultivar dataset,
// a classic PCA example. Variance ratios decay geometrically with a small
// deterministic wobble, then are normalized so they sum to 1.0.
const rand = lcg(42);
const rawRatios = Array.from({ length: 13 }, (_, i) => Math.exp(-0.34 * i) * (1 + (rand() - 0.5) * 0.12));
const rawTotal = rawRatios.reduce((a, b) => a + b, 0);
const data = rawRatios.map((v, i) => ({ [N_COMPONENTS]: i + 1, [VARIANCE_RATIO]: v / rawTotal }));

// Plot: reads only data and the constants above
const componentLabels = data.map((d) => String(d[N_COMPONENTS]));
const individualPct = data.map((d) => d[VARIANCE_RATIO] * 100);
const cumulativePct = [];
individualPct.reduce((acc, v, i) => {
  cumulativePct[i] = acc + v;
  return acc + v;
}, 0);

// Elbow detection (kneedle-style): the point on the cumulative curve with the
// largest perpendicular distance from the line connecting the first and last
// points, the classic scree-plot "knee".
function findElbowIndex(xs, ys) {
  const x1 = xs[0], y1 = ys[0];
  const xN = xs[xs.length - 1], yN = ys[ys.length - 1];
  const denom = Math.hypot(xN - x1, yN - y1);
  let bestIdx = 0;
  let bestDist = -1;
  xs.forEach((x, i) => {
    const dist = Math.abs((yN - y1) * x - (xN - x1) * ys[i] + xN * y1 - yN * x1) / denom;
    if (dist > bestDist) {
      bestDist = dist;
      bestIdx = i;
    }
  });
  return bestIdx;
}
const elbowIdx = findElbowIndex(data.map((d) => d[N_COMPONENTS]), cumulativePct);

// --- Mount -------------------------------------------------------------------
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// --- Elbow callout (custom Chart.js plugin, no external deps) ----------------
// Labels the elbow marker with the component count + cumulative variance so
// the recommendation is self-explanatory without cross-referencing the legend.
const elbowCalloutPlugin = {
  id: "elbowCallout",
  afterDatasetsDraw(chart) {
    const meta = chart.getDatasetMeta(4);
    const point = meta.data[elbowIdx];
    if (!point) return;

    const { ctx } = chart;
    const { x, y } = point.getProps(["x", "y"], true);
    const label = `${elbowIdx + 1} components · ${cumulativePct[elbowIdx].toFixed(1)}%`;

    ctx.save();
    ctx.font = "600 15px sans-serif";
    const textWidth = ctx.measureText(label).width;
    const boxWidth = textWidth + 22;
    const boxHeight = 30;
    // Below-right of the marker: the curve rises to the right and the bars are
    // short here, so the box clears the curve and the threshold lines.
    const boxX = x + 16;
    const boxY = y + 40;

    ctx.fillStyle = t.ink;
    ctx.beginPath();
    ctx.roundRect(boxX, boxY, boxWidth, boxHeight, 6);
    ctx.moveTo(boxX + 6, boxY);
    ctx.lineTo(boxX + 26, boxY);
    ctx.lineTo(x + 5, y + 14);
    ctx.closePath();
    ctx.fill();

    ctx.fillStyle = t.pageBg;
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText(label, boxX + boxWidth / 2, boxY + boxHeight / 2);
    ctx.restore();
  },
};

// --- Chart ---------------------------------------------------------------
new Chart(canvas, {
  type: "bar",
  data: {
    labels: componentLabels,
    datasets: [
      {
        type: "bar",
        label: "Individual variance",
        data: individualPct,
        backgroundColor: `${t.palette[1]}8c`,
        borderWidth: 0,
        yAxisID: "y1",
        order: 3,
      },
      {
        type: "line",
        label: "Cumulative variance",
        data: cumulativePct,
        borderColor: t.palette[0],
        backgroundColor: t.palette[0],
        pointBackgroundColor: t.palette[0],
        pointBorderColor: t.pageBg,
        pointRadius: 7,
        pointBorderWidth: 2,
        borderWidth: 4,
        tension: 0,
        yAxisID: "y",
        order: 1,
      },
      {
        type: "line",
        label: `${THRESHOLDS[0]}% threshold`,
        data: componentLabels.map(() => THRESHOLDS[0]),
        borderColor: t.ink,
        borderDash: [10, 6],
        borderWidth: 2,
        pointRadius: 0,
        yAxisID: "y",
        order: 2,
      },
      {
        type: "line",
        label: `${THRESHOLDS[1]}% threshold`,
        data: componentLabels.map(() => THRESHOLDS[1]),
        borderColor: t.ink,
        borderDash: [3, 5],
        borderWidth: 2,
        pointRadius: 0,
        yAxisID: "y",
        order: 2,
      },
      {
        type: "line",
        label: "Elbow point",
        data: componentLabels.map((_, i) => (i === elbowIdx ? cumulativePct[i] : null)),
        showLine: false,
        backgroundColor: t.ink,
        borderColor: t.ink,
        pointRadius: 11,
        pointBackgroundColor: t.ink,
        pointBorderColor: t.pageBg,
        pointBorderWidth: 3,
        yAxisID: "y",
        order: 0,
      },
    ],
  },
  plugins: [elbowCalloutPlugin],
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 46, right: 10, bottom: 4, left: 4 } },
    plugins: {
      title: {
        display: true,
        text: "line-pca-variance-cumulative · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "500" },
        padding: { bottom: 20 },
      },
      legend: {
        position: "bottom",
        labels: { color: t.ink, font: { size: 14 }, boxWidth: 22, padding: 18 },
      },
    },
    scales: {
      x: {
        title: { display: true, text: "Number of Principal Components", color: t.ink, font: { size: 16 } },
        ticks: { color: t.inkSoft, font: { size: 13 } },
        grid: { display: false },
      },
      y: {
        position: "left",
        min: 0,
        max: Math.ceil(Math.max(...cumulativePct) * 1.05),
        title: { display: true, text: "Cumulative Explained Variance (%)", color: t.ink, font: { size: 16 } },
        ticks: { color: t.inkSoft, font: { size: 13 }, stepSize: 20 },
        grid: { color: t.grid },
      },
      y1: {
        position: "right",
        min: 0,
        max: Math.ceil(Math.max(...individualPct) * 1.55 / 5) * 5,
        title: { display: true, text: "Individual Component Variance (%)", color: t.inkSoft, font: { size: 16 } },
        ticks: { color: t.inkSoft, font: { size: 13 } },
        grid: { display: false },
      },
    },
  },
});
