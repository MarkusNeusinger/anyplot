// anyplot.ai
// volcano-basic: Volcano Plot for Statistical Significance
// Library: chartjs 4.6.1 | JavaScript 22.24.0
// Quality: pending | Updated: 2027-01-01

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
const LOG2_FC = "log2 fold change (after vs. before training)"; // role: log2_fold_change
const NEG_LOG10_P = "-log10 p-value"; // role: neg_log10_pvalue
const PROTEIN = "Protein code"; // role: label

const PVAL_THRESHOLD = 1.3; // -log10(0.05)
const FC_THRESHOLD = 0.58; // log2(1.5)

// Data: replace this block with your own records, one object per protein
// (invented muscle proteins, after vs. before twelve weeks of training)
const N_PROTEINS = 3200;
const N_UP = 78;
const N_DOWN = 28;
const N_MODERATE = 260;
const usedCodes = new Set();
function newCode() {
  const letters = "ABCDEFGHIJKLMNOPRSTUVWXYZ";
  let code;
  do {
    code = "";
    for (let k = 0; k < 3; k++) code += letters[Math.floor(rand() * letters.length)];
    code += Math.floor(rand() * 9) + 1;
  } while (usedCodes.has(code));
  usedCodes.add(code);
  return code;
}
const data = Array.from({ length: N_PROTEINS }, (_, i) => {
  let fc;
  let negLogP;
  if (i < N_UP + N_DOWN) {
    // responders: larger changes are more significant, but only loosely
    const sign = i < N_UP ? 1 : -1;
    fc = sign * Math.min(0.62 + Math.abs(randNormal()) * 0.85, 2.95);
    negLogP = 1.5 + 3.6 * (Math.abs(fc) - 0.5) + -Math.log(Math.max(rand(), 1e-12)) * 1.3;
  } else if (i < N_UP + N_DOWN + N_MODERATE) {
    // a loose shoulder of modest changes that rises toward the arms
    fc = randNormal() * 0.3;
    negLogP = Math.abs(fc) * 2.2 + -Math.log(Math.max(rand(), 1e-12)) * 0.7;
  } else {
    // unchanged proteins: raw p-values spread evenly from 0 to 1
    fc = randNormal() * 0.27;
    negLogP = -Math.log10(Math.max(rand(), 1e-12));
  }
  return {
    [PROTEIN]: newCode(),
    [LOG2_FC]: Math.max(-3, Math.min(3, fc)),
    [NEG_LOG10_P]: Math.min(negLogP, 12.4),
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

const allY = [...nonSigPoints, ...downPoints, ...upPoints].map((p) => p.y);
const allX = data.map((d) => d[LOG2_FC]);
const X_TICK_STEP = 1;
const Y_TICK_STEP = 2;
const xLimit = Math.ceil(Math.max(...allX.map(Math.abs)) / X_TICK_STEP) * X_TICK_STEP;
// one extra tick of headroom keeps the two cutoff labels above every point
const yLimit = (Math.ceil(Math.max(...allY) / Y_TICK_STEP) + 1) * Y_TICK_STEP;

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

// --- Top-hit labels ------------------------------------------------------
const topUp = [...upPoints].sort((a, b) => b.y - a.y).slice(0, 3);
const topDown = [...downPoints].sort((a, b) => b.y - a.y).slice(0, 2);
const topFeatures = [...topUp, ...topDown];

const annotationLabels = {
  id: "annotationLabels",
  afterDatasetsDraw(chart) {
    const { ctx, scales } = chart;
    ctx.save();
    ctx.fillStyle = t.ink;
    ctx.font = "600 13px sans-serif";
    ctx.textBaseline = "bottom";
    ctx.textAlign = "left";
    for (const feature of topFeatures) {
      const px = scales.x.getPixelForValue(feature.x);
      const py = scales.y.getPixelForValue(feature.y);
      ctx.fillText(feature.name, px + 7, py - 3);
    }
    // cutoff labels sit at the top, in the empty space beside each line
    ctx.font = "600 15px sans-serif";
    ctx.textBaseline = "middle";
    const labelY = scales.y.top + 18;
    ctx.textAlign = "right";
    ctx.fillText("1.5-fold down", scales.x.getPixelForValue(-FC_THRESHOLD) - 8, labelY);
    ctx.textAlign = "left";
    ctx.fillText("1.5-fold up", scales.x.getPixelForValue(FC_THRESHOLD) + 8, labelY);
    // significance cutoff label at the right end of the horizontal line
    ctx.textAlign = "right";
    ctx.textBaseline = "bottom";
    ctx.fillText(
      `p = ${Math.pow(10, -PVAL_THRESHOLD).toFixed(2)}`,
      scales.x.right - 8,
      scales.y.getPixelForValue(PVAL_THRESHOLD) - 6,
    );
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
  plugins: [annotationLabels],
  data: {
    datasets: [
      {
        type: "line",
        label: `p = ${Math.pow(10, -PVAL_THRESHOLD).toFixed(2)} cutoff`,
        data: horizontalThreshold,
        borderColor: t.ink,
        borderDash: [8, 5],
        borderWidth: 1.5,
        pointRadius: 0,
        pointHoverRadius: 0,
        fill: false,
      },
      {
        type: "line",
        label: "1.5-fold down cutoff",
        data: verticalThresholdDown,
        borderColor: t.ink,
        borderDash: [8, 5],
        borderWidth: 1.5,
        pointRadius: 0,
        pointHoverRadius: 0,
        fill: false,
      },
      {
        type: "line",
        label: "1.5-fold up cutoff",
        data: verticalThresholdUp,
        borderColor: t.ink,
        borderDash: [8, 5],
        borderWidth: 1.5,
        pointRadius: 0,
        pointHoverRadius: 0,
        fill: false,
      },
      {
        label: "Not significant",
        data: nonSigPoints,
        backgroundColor: withAlpha(INK_MUTED, 0.35),
        pointRadius: 2.5,
        pointHoverRadius: 2.5,
      },
      {
        label: "Down-regulated",
        data: downPoints,
        backgroundColor: withAlpha(t.palette[2], 0.9),
        pointRadius: 3.5,
        pointHoverRadius: 3.5,
      },
      {
        label: "Up-regulated",
        data: upPoints,
        backgroundColor: withAlpha(t.palette[4], 0.9),
        pointRadius: 3.5,
        pointHoverRadius: 3.5,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    interaction: { mode: "nearest", intersect: false },
    plugins: {
      title: {
        display: true,
        text: "Muscle After Twelve Weeks of Training · volcano-basic · javascript · chartjs · anyplot.ai",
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
      tooltip: {
        filter: (item) => item.datasetIndex >= 3,
        backgroundColor: t.elevatedBg,
        titleColor: t.ink,
        bodyColor: t.ink,
        borderColor: t.inkSoft,
        borderWidth: 1,
        displayColors: false,
        callbacks: {
          // the filter can leave no items (pointer nearest a cutoff line), so guard every read
          title: (items) => (items.length && items[0].raw ? items[0].raw.name : ""),
          label: (item) =>
            item.raw
              ? [`log2 fold change: ${item.raw.x.toFixed(2)}`, `-log10 p: ${item.raw.y.toFixed(2)}`]
              : "",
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
        ticks: { color: t.inkSoft, font: { size: 14 }, stepSize: Y_TICK_STEP },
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
