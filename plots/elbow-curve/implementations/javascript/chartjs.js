// anyplot.ai
// elbow-curve: Elbow Curve for K-Means Clustering
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const K = "Number of Clusters (k)"; // role: k_values
const INERTIA = "Inertia (Within-Cluster Sum of Squares)"; // role: inertia

// Data: customer segmentation, K-means inertia across k=1..10 on behavioral
// features (purchase frequency, average order value, recency)
const inertiaValues = [980, 560, 340, 230, 205, 188, 174, 163, 154, 147];
const data = inertiaValues.map((v, i) => ({ [K]: i + 1, [INERTIA]: v }));

// Plot: reads only data and the constants above
// Elbow = the point farthest below the straight line from the first to the last point (both axes scaled 0..1)
const ks = data.map((d) => d[K]);
const ys = data.map((d) => d[INERTIA]);
const [kLo, kHi, yLo, yHi] = [Math.min(...ks), Math.max(...ks), Math.min(...ys), Math.max(...ys)];
const gap = data.map((d) => 1 - (d[K] - kLo) / (kHi - kLo) - (d[INERTIA] - yLo) / (yHi - yLo));
const optimalK = ks[gap.indexOf(Math.max(...gap))];

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "line",
  data: {
    labels: ks,
    datasets: [
      {
        label: "Inertia",
        data: ys,
        borderColor: t.palette[0],
        backgroundColor: t.palette[0],
        pointBackgroundColor: t.palette[0],
        pointBorderColor: t.pageBg,
        pointBorderWidth: 2,
        pointRadius: 7,
        pointHoverRadius: 9,
        borderWidth: 3,
        cubicInterpolationMode: "monotone",
        tension: 0.3,
        fill: false,
        segment: {
          // De-emphasize the post-elbow segments (dashed + muted) to visually
          // reinforce the "diminishing returns" story beyond the highlighted marker.
          borderDash: (ctx) => (ks[ctx.p0DataIndex] >= optimalK ? [8, 4] : undefined),
          borderColor: (ctx) => (ks[ctx.p0DataIndex] >= optimalK ? `${t.palette[0]}80` : t.palette[0]),
        },
      },
      {
        label: `Optimal k = ${optimalK}`,
        data: data.map((d) => (d[K] === optimalK ? d[INERTIA] : null)),
        showLine: false,
        // Hollow ring drawn around the k marker; the legend glyph reuses these styles, so glyph and mark match
        pointBackgroundColor: "transparent",
        pointBorderColor: t.palette[1],
        pointBorderWidth: 4,
        pointRadius: 13,
        pointHoverRadius: 15,
        order: 0,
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
        text: "elbow-curve · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "500" },
        padding: { bottom: 20 },
      },
      legend: {
        labels: { color: t.ink, font: { size: 16 }, usePointStyle: true, pointStyle: "circle" },
      },
    },
    scales: {
      x: {
        title: { display: true, text: K, color: t.ink, font: { size: 16 } },
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { display: false },
      },
      y: {
        title: { display: true, text: INERTIA, color: t.ink, font: { size: 16 } },
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
        beginAtZero: true,
      },
    },
  },
});
