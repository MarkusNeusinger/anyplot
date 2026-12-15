// anyplot.ai
// lift-curve: Model Lift Chart
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// Constants
const DECILE_STEP = 10; // a marker every tenth of the population
// Percentiles called out with an explicit numeric label (spec: "actual values
// at key percentiles"); the first one also gets a larger marker as the focal point.
const KEY_PERCENTILES = [10, 30];

// Columns: set these to your data's column names
const OUTCOME = "Fraud (0/1)"; // role: y_true
const SCORE = "Model score"; // role: y_score

// Data: replace this block with your own records, one object per row
// (a fixed-seed LCG, because the browser has no seeded Math.random())
function makeLcg(seed) {
  let state = seed >>> 0;
  return function lcg() {
    state = (Math.imul(state, 1664525) + 1013904223) >>> 0;
    return state / 4294967296;
  };
}
const rng = makeLcg(42);
const data = Array.from({ length: 3000 }, () => {
  // Latent risk, skewed toward zero: most transactions are low risk.
  const risk = Math.pow(rng(), 3);
  const fraudProbability = Math.min(0.95, risk * 0.9 + 0.02);
  const isFraud = rng() < fraudProbability ? 1 : 0;
  // Model score correlates with risk but includes noise (imperfect model).
  const noise = (rng() - 0.5) * 0.3;
  return { [OUTCOME]: isFraud, [SCORE]: Math.max(0, Math.min(1, risk + noise)) };
});

// Plot: reads only data and the constants above
const rankedByScore = data.slice().sort((a, b) => b[SCORE] - a[SCORE]);
const cumulativeOutcome = new Array(data.length + 1).fill(0);
for (let i = 0; i < data.length; i++) {
  cumulativeOutcome[i + 1] = cumulativeOutcome[i] + rankedByScore[i][OUTCOME];
}
const baselineRate = cumulativeOutcome[data.length] / data.length;

const liftPoints = [];
for (let percent = 1; percent <= 100; percent++) {
  const targeted = Math.max(1, Math.round((percent / 100) * data.length));
  liftPoints.push({ x: percent, y: cumulativeOutcome[targeted] / targeted / baselineRate });
}
const FOCUS_PERCENT = KEY_PERCENTILES[0];

// Mount -------------------------------------------------------------
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// Plugins ---------------------------------------------------------------
// Draws "3.1x at 10%" callouts above the KEY_PERCENTILES markers.
const decileCalloutPlugin = {
  id: "decileCallout",
  afterDatasetsDraw(chart) {
    const meta = chart.getDatasetMeta(0);
    const { ctx, chartArea } = chart;
    ctx.save();
    ctx.font = "bold 15px sans-serif";
    ctx.fillStyle = t.ink;
    ctx.textAlign = "left";
    // Offset up-and-right of the marker: the falling curve approaches from
    // the upper-left and departs to the lower-right, so that quadrant stays clear.
    for (const percent of KEY_PERCENTILES) {
      const point = meta.data[percent - 1];
      if (!point) continue;
      const value = liftPoints[percent - 1].y;
      const labelY = Math.max(point.y - 22, chartArea.top + 14);
      ctx.fillText(`${value.toFixed(1)}x at ${percent}%`, point.x + 14, labelY);
    }
    ctx.restore();
  },
};

// Chart ---------------------------------------------------------------
new Chart(canvas, {
  type: "line",
  plugins: [decileCalloutPlugin],
  data: {
    datasets: [
      {
        label: "Model lift",
        data: liftPoints,
        borderColor: t.palette[0],
        backgroundColor: t.palette[0],
        borderWidth: 3,
        pointBackgroundColor: t.palette[0],
        pointBorderColor: t.pageBg,
        pointBorderWidth: 2,
        pointRadius: (ctx) => {
          const percent = ctx.dataIndex + 1;
          if (percent === FOCUS_PERCENT) return 8;
          return percent % DECILE_STEP === 0 ? 6 : 0;
        },
        pointHoverRadius: 7,
        tension: 0,
        pointStyle: "circle",
        fill: false,
      },
      {
        label: "Random baseline (no lift)",
        data: [
          { x: 0, y: 1 },
          { x: 100, y: 1 },
        ],
        borderColor: t.ink,
        backgroundColor: t.pageBg,
        borderWidth: 2,
        borderDash: [8, 4],
        pointBackgroundColor: t.pageBg,
        pointBorderColor: t.ink,
        pointBorderWidth: 2,
        pointRadius: 0,
        pointStyle: false,
        fill: false,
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
        text: "lift-curve · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
        padding: { bottom: 20 },
      },
      legend: {
        position: "top",
        align: "end",
        labels: { color: t.ink, font: { size: 16 }, boxWidth: 36 },
      },
    },
    scales: {
      x: {
        type: "linear",
        min: 0,
        max: 100,
        title: { display: true, text: "Population Targeted (%)", color: t.ink, font: { size: 18 } },
        ticks: { color: t.inkSoft, font: { size: 14 }, callback: (v) => `${v}%` },
        grid: { display: false },
      },
      y: {
        min: 0.8,
        title: { display: true, text: "Cumulative Lift Ratio", color: t.ink, font: { size: 18 } },
        ticks: { color: t.inkSoft, font: { size: 14 }, stepSize: 0.2, callback: (v) => `${v.toFixed(1)}x` },
        grid: { color: t.grid },
      },
    },
  },
});
