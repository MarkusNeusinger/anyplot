// anyplot.ai
// roc-curve: ROC Curve with AUC
// Library: chartjs 4.4.7 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-05

//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const MODEL = "Model";  // role: extra
const FPR = "False Positive Rate";  // role: fpr
const TPR = "True Positive Rate";  // role: tpr
const AUC = "AUC";  // role: auc

// Data: replace this block with your own records, one row per ROC point
// Synthetic classifier scores for a tumor-malignancy screen: 220 benign and
// 220 malignant cases, scored by two classifiers with different separability.
const data = (() => {
  const makeLcg = (seed) => {
    let state = seed;
    return () => {
      state = (state * 1664525 + 1013904223) % 4294967296;
      return state / 4294967296;
    };
  };
  const rand = makeLcg(42);
  const sampleNormal = () => {
    const u1 = Math.max(rand(), 1e-9);
    const u2 = rand();
    return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
  };

  const N_PER_CLASS = 220;
  const labels = [];
  const scores = { "Deep Ensemble": [], "Logistic Baseline": [] };
  for (let i = 0; i < N_PER_CLASS; i++) {
    labels.push(0);
    scores["Deep Ensemble"].push(sampleNormal());
    scores["Logistic Baseline"].push(sampleNormal());
  }
  for (let i = 0; i < N_PER_CLASS; i++) {
    labels.push(1);
    scores["Deep Ensemble"].push(sampleNormal() + 2.1);
    scores["Logistic Baseline"].push(sampleNormal() + 1.0);
  }

  // ROC points by sweeping the threshold down the ranked scores, AUC by the trapezoidal rule
  const rows = [];
  for (const [model, s] of Object.entries(scores)) {
    const positives = labels.reduce((sum, l) => sum + l, 0);
    const negatives = labels.length - positives;
    const order = s.map((_, i) => i).sort((a, b) => s[b] - s[a]);
    const points = [{ x: 0, y: 0 }];
    let tp = 0;
    let fp = 0;
    for (const i of order) {
      if (labels[i] === 1) tp++;
      else fp++;
      points.push({ x: fp / negatives, y: tp / positives });
    }
    let auc = 0;
    for (let i = 1; i < points.length; i++) {
      auc += ((points[i].x - points[i - 1].x) * (points[i].y + points[i - 1].y)) / 2;
    }
    for (const p of points) rows.push({ [MODEL]: model, [FPR]: p.x, [TPR]: p.y, [AUC]: auc });
  }
  return rows;
})();

// Plot: reads only data and the constants above
const models = [...new Set(data.map((d) => d[MODEL]))];
const curves = models.map((model) => {
  const rows = data.filter((d) => d[MODEL] === model);
  return { model, auc: rows[0][AUC], points: rows.map((d) => ({ x: d[FPR], y: d[TPR] })) };
});

// --- Mount -------------------------------------------------------------------
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// --- Chart ---------------------------------------------------------------
new Chart(canvas, {
  type: "line",
  data: {
    datasets: [
      ...curves.map((c, i) => ({
        label: `${c.model} (AUC = ${c.auc.toFixed(2)})`,
        data: c.points,
        borderColor: t.palette[i],
        backgroundColor: t.palette[i],
        borderWidth: i === 0 ? 4 : 3,
        borderDash: i === 0 ? [] : [10, 6],
        pointRadius: 0,
        fill: false,
        tension: 0,
      })),
      {
        label: "Random Classifier",
        data: [
          { x: 0, y: 0 },
          { x: 1, y: 1 },
        ],
        borderColor: t.inkSoft,
        backgroundColor: t.inkSoft,
        borderWidth: 2,
        borderDash: [4, 4],
        pointRadius: 0,
        fill: false,
        tension: 0,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    aspectRatio: 1,
    plugins: {
      title: {
        display: true,
        text: "roc-curve · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 26 },
        padding: { bottom: 24 },
      },
      legend: {
        position: "bottom",
        labels: { color: t.ink, font: { size: 18 }, boxWidth: 28, padding: 20 },
      },
    },
    scales: {
      x: {
        type: "linear",
        min: 0,
        max: 1,
        ticks: { color: t.inkSoft, font: { size: 15 }, stepSize: 0.2 },
        grid: { color: t.grid },
        title: { display: true, text: FPR, color: t.ink, font: { size: 18 } },
      },
      y: {
        type: "linear",
        min: 0,
        max: 1,
        ticks: { color: t.inkSoft, font: { size: 15 }, stepSize: 0.2 },
        grid: { color: t.grid },
        title: { display: true, text: TPR, color: t.ink, font: { size: 18 } },
      },
    },
  },
});
