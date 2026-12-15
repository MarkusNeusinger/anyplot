// anyplot.ai
// volcano-basic: Volcano Plot for Statistical Significance
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;
const INK_MUTED = window.ANYPLOT_THEME === "dark" ? "#A8A79F" : "#6B6A63";

// Seeded generator: the browser has no seedable RNG
function makeLcg(seed) {
  let state = seed >>> 0;
  return () => {
    state = (state * 1664525 + 1013904223) >>> 0;
    return state / 4294967296;
  };
}
const rand = makeLcg(42);

function randNormal() {
  const u1 = Math.max(rand(), 1e-12);
  const u2 = rand();
  return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
}

// Columns: set these to your data's column names
const LOG2_FC = "log2(Fold Change)"; // role: log2_fold_change
const NEG_LOG10_P = "-log10(p-value)"; // role: neg_log10_pvalue
const PROTEIN = "Protein ID"; // role: label

const PVAL_THRESHOLD = 1.3; // -log10(0.05)
const FC_THRESHOLD = 1; // log2(2)

// Data: replace this block with your own records, one object per protein
// (differential abundance, tumor vs. healthy tissue, mass-spec proteomics)
const N_PROTEINS = 1400;
const data = Array.from({ length: N_PROTEINS }, (_, i) => {
  const log2FoldChange = randNormal() * 1.6;
  const signalBoost = Math.abs(log2FoldChange) / 2.4;
  const rawPValue = Math.exp(-rand() * 7 - signalBoost * 6);
  const negLog10Pvalue = Math.min(-Math.log10(Math.max(rawPValue, 1e-30)), 26);
  return {
    [PROTEIN]: `P${String(i + 1).padStart(4, "0")}`,
    [LOG2_FC]: log2FoldChange,
    [NEG_LOG10_P]: negLog10Pvalue,
  };
});

// Plot: reads only data and the constants above
const nonSigPoints = [];
const downPoints = [];
const upPoints = [];
for (const d of data) {
  const point = { x: d[LOG2_FC], y: d[NEG_LOG10_P], name: d[PROTEIN] };
  const isSignificant = point.y > PVAL_THRESHOLD && Math.abs(point.x) > FC_THRESHOLD;
  if (!isSignificant) {
    nonSigPoints.push(point);
  } else if (point.x > 0) {
    upPoints.push(point);
  } else {
    downPoints.push(point);
  }
}

const allY = data.map((d) => d[NEG_LOG10_P]);
const allX = data.map((d) => d[LOG2_FC]);
const X_TICK_STEP = 2;
const xLimit = Math.ceil(Math.max(...allX.map(Math.abs)) / X_TICK_STEP) * X_TICK_STEP;
const yLimit = Math.ceil(Math.max(...allY) * 1.08);

const horizontalThreshold = [
  { x: -xLimit, y: PVAL_THRESHOLD },
  { x: xLimit, y: PVAL_THRESHOLD },
];
const verticalThresholdDown = [
  { x: -FC_THRESHOLD, y: 0 },
  { x: -FC_THRESHOLD, y: yLimit },
];
const verticalThresholdUp = [
  { x: FC_THRESHOLD, y: 0 },
  { x: FC_THRESHOLD, y: yLimit },
];

// --- Top-hit labels (spec's "consider labeling top significant features") --
const topUp = [...upPoints].sort((a, b) => b.y - a.y).slice(0, 3);
const topDown = [...downPoints].sort((a, b) => b.y - a.y).slice(0, 2);
const topFeatures = [...topUp, ...topDown];

const topFeatureLabels = {
  id: "topFeatureLabels",
  afterDatasetsDraw(chart) {
    const { ctx, scales } = chart;
    ctx.save();
    ctx.font = "600 13px sans-serif";
    ctx.fillStyle = t.ink;
    ctx.textBaseline = "bottom";
    for (const feature of topFeatures) {
      const px = scales.x.getPixelForValue(feature.x);
      const py = scales.y.getPixelForValue(feature.y);
      ctx.fillText(feature.name, px + 7, py - 3);
    }
    ctx.restore();
  },
};

function withAlpha(hex, alpha) {
  const r = parseInt(hex.slice(1, 3), 16);
  const g = parseInt(hex.slice(3, 5), 16);
  const b = parseInt(hex.slice(5, 7), 16);
  return `rgba(${r}, ${g}, ${b}, ${alpha})`;
}

// --- Mount -------------------------------------------------------------
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// --- Chart ---------------------------------------------------------------
new Chart(canvas, {
  type: "scatter",
  plugins: [topFeatureLabels],
  data: {
    datasets: [
      {
        type: "line",
        label: "p = 0.05 cutoff",
        data: horizontalThreshold,
        borderColor: t.ink,
        borderDash: [8, 5],
        borderWidth: 1.5,
        pointRadius: 0,
        fill: false,
      },
      {
        type: "line",
        label: "±2-fold cutoff",
        data: verticalThresholdDown,
        borderColor: t.ink,
        borderDash: [8, 5],
        borderWidth: 1.5,
        pointRadius: 0,
        fill: false,
      },
      {
        type: "line",
        label: "±2-fold cutoff",
        data: verticalThresholdUp,
        borderColor: t.ink,
        borderDash: [8, 5],
        borderWidth: 1.5,
        pointRadius: 0,
        fill: false,
      },
      {
        label: "Not significant",
        data: nonSigPoints,
        backgroundColor: withAlpha(INK_MUTED, 0.4),
        pointRadius: 2.5,
        pointHoverRadius: 2.5,
      },
      {
        label: "Down-regulated",
        data: downPoints,
        backgroundColor: withAlpha(t.palette[2], 0.65),
        pointRadius: 3.5,
        pointHoverRadius: 3.5,
      },
      {
        label: "Up-regulated",
        data: upPoints,
        backgroundColor: withAlpha(t.palette[4], 0.65),
        pointRadius: 3.5,
        pointHoverRadius: 3.5,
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
        text: "volcano-basic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
      },
      legend: {
        position: "top",
        labels: {
          color: t.ink,
          font: { size: 16 },
          usePointStyle: true,
          pointStyle: "circle",
          filter: (item) => item.datasetIndex >= 3,
        },
      },
    },
    scales: {
      x: {
        min: -xLimit,
        max: xLimit,
        ticks: { color: t.inkSoft, font: { size: 14 }, stepSize: X_TICK_STEP },
        grid: { display: false },
        title: {
          display: true,
          text: LOG2_FC,
          color: t.ink,
          font: { size: 18 },
        },
      },
      y: {
        min: 0,
        max: yLimit,
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
        title: {
          display: true,
          text: NEG_LOG10_P,
          color: t.ink,
          font: { size: 18 },
        },
      },
    },
  },
});
