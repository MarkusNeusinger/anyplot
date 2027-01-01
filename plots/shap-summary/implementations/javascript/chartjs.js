// anyplot.ai
// shap-summary: SHAP Summary Plot
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Constants
const TOP_N = 10; // the spec's Notes: for many features show only the most important
const ROW_SPREAD = 0.72; // vertical jitter, in row units; layout only

// Tiny fixed-seed LCG: the browser has no seeded RNG
function makeLcg(seed) {
  let state = seed >>> 0;
  return function lcg() {
    state = (state * 1664525 + 1013904223) >>> 0;
    return state / 4294967296;
  };
}

// Columns: set these to your data's column names
const FEATURE = "Feature"; // role: feature_names
const SHAP = "SHAP value (impact on model output)"; // role: shap_values
const FEATURE_VALUE = "Feature value"; // role: feature_values

// Data: replace this block with your own records, one object per sample and feature
// Synthetic SHAP output from a gradient-boosted loan-default model. `direction` says whether
// a HIGH raw value pushes risk up (1) or down (-1), `nonlinear` adds a mild kink, `scale` sets the
// typical |SHAP value|.
const rng = makeLcg(20260909);
// `lo`..`hi` is the raw range of the feature value and `digits` its decimals.
const featureDefs = [
    { name: "Credit score", scale: 0.42, direction: -1, nonlinear: false, noise: 0.35, lo: 300, hi: 850, digits: 0 },
    { name: "Debt-to-income ratio", scale: 0.35, direction: 1, nonlinear: false, noise: 0.4, lo: 0.05, hi: 0.6, digits: 2 },
    { name: "Credit utilization", scale: 0.31, direction: 1, nonlinear: true, noise: 0.35, lo: 0, hi: 1, digits: 2 },
    { name: "Late payments", scale: 0.27, direction: 1, nonlinear: true, noise: 0.55, lo: 0, hi: 6, digits: 0 },
    { name: "Loan amount", scale: 0.22, direction: 1, nonlinear: false, noise: 0.45, lo: 2000, hi: 50000, digits: 0 },
    { name: "Annual income", scale: 0.19, direction: -1, nonlinear: false, noise: 0.4, lo: 18000, hi: 180000, digits: 0 },
    { name: "Employment length", scale: 0.16, direction: -1, nonlinear: false, noise: 0.5, lo: 0, hi: 35, digits: 1 },
    { name: "Open credit accounts", scale: 0.13, direction: 1, nonlinear: false, noise: 0.55, lo: 1, hi: 20, digits: 0 },
    { name: "Recent credit inquiries", scale: 0.11, direction: 1, nonlinear: true, noise: 0.5, lo: 0, hi: 8, digits: 0 },
    { name: "Applicant age", scale: 0.08, direction: -1, nonlinear: false, noise: 0.65, lo: 18, hi: 80, digits: 0 },
    { name: "Loan term", scale: 0.06, direction: 1, nonlinear: false, noise: 0.7, lo: 12, hi: 84, digits: 0 },
    { name: "Home ownership score", scale: 0.05, direction: -1, nonlinear: false, noise: 0.7, lo: 0, hi: 1, digits: 2 },
];
const data = featureDefs.flatMap((f) =>
  Array.from({ length: 220 }, () => {
    const fv = rng(); // raw feature value in [0, 1], colors the dot
    const centered = (fv - 0.5) * 2;
    let effect = f.direction * centered * f.scale;
    if (f.nonlinear) {
      // high and low values both push the same way: the spec's non-linear case
      effect += f.direction * Math.sign(centered) * Math.pow(Math.abs(centered), 2) * f.scale * 0.5;
    }
    const noise = (rng() - 0.5) * f.scale * f.noise;
    const raw = Number((f.lo + fv * (f.hi - f.lo)).toFixed(f.digits));
    return { [FEATURE]: f.name, [SHAP]: effect + noise, [FEATURE_VALUE]: raw };
  }),
);

// Plot: reads only data and the constants above
// Rank features by mean |SHAP value| (most important first) and keep the top ones.
const byFeature = new Map();
for (const d of data) {
  if (!byFeature.has(d[FEATURE])) byFeature.set(d[FEATURE], []);
  byFeature.get(d[FEATURE]).push(d);
}
const meanAbs = (rows) => rows.reduce((sum, d) => sum + Math.abs(d[SHAP]), 0) / rows.length;
const topFeatures = [...byFeature.entries()]
  .map(([name, rows]) => ({ name, rows, importance: meanAbs(rows) }))
  .sort((a, b) => b.importance - a.importance)
  .slice(0, TOP_N);
const numFeatures = topFeatures.length;

// Row 0 (bottom) = least important; the top row is the most important. Dots are spread
// vertically inside their own row (layout only; x stays at the SHAP value).
const jitter = makeLcg(7);
const points = [];
topFeatures.forEach((feature, rank) => {
  const baseY = numFeatures - 1 - rank;
  const vals = feature.rows.map((d) => d[FEATURE_VALUE]).filter((v) => v != null);
  const lo = Math.min(...vals);
  const hi = Math.max(...vals);
  feature.rows.forEach((d) => {
    const v = d[FEATURE_VALUE] == null ? NaN : hi > lo ? (d[FEATURE_VALUE] - lo) / (hi - lo) : 0.5;
    points.push({ x: d[SHAP], y: baseY + (jitter() - 0.5) * ROW_SPREAD, v, feature: feature.name, raw: d[FEATURE_VALUE] });
  });
});

// --- Color: Imprint diverging marks ramp (blue = low feature value, red = high) ---
// t.divMarks runs red -> grey midpoint -> blue; a low feature value maps to its blue end.
const rampAt = (stops, v) => {
  if (!Number.isFinite(v)) return "transparent";
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};
const valueToColor = (v) => rampAt(t.divMarks, 1 - v);

// --- Mount -------------------------------------------------------------------
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// --- Plugins: zero-impact reference line + feature-value color legend -------
const zeroLinePlugin = {
  id: "zeroLine",
  beforeDatasetsDraw(chart) {
    const { ctx, chartArea, scales } = chart;
    const xPix = scales.x.getPixelForValue(0);
    ctx.save();
    ctx.strokeStyle = t.inkSoft;
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.moveTo(xPix, chartArea.top);
    ctx.lineTo(xPix, chartArea.bottom);
    ctx.stroke();
    ctx.restore();
  },
};

const colorLegendPlugin = {
  id: "colorLegend",
  afterDraw(chart) {
    const { ctx, chartArea } = chart;
    const barW = 240;
    const barH = 16;
    const x0 = chartArea.right - barW;
    const y0 = chartArea.top - 46;
    const grad = ctx.createLinearGradient(x0, 0, x0 + barW, 0);
    t.divMarks.forEach(([p, hex]) => grad.addColorStop(1 - p, hex));
    ctx.save();
    ctx.fillStyle = grad;
    ctx.fillRect(x0, y0, barW, barH);
    ctx.font = "14px -apple-system, BlinkMacSystemFont, sans-serif";
    ctx.fillStyle = t.inkSoft;
    ctx.textBaseline = "alphabetic";
    ctx.textAlign = "left";
    ctx.fillText("Low", x0, y0 - 6);
    ctx.textAlign = "right";
    ctx.fillText("High", x0 + barW, y0 - 6);
    ctx.textAlign = "center";
    ctx.fillText(FEATURE_VALUE, x0 + barW / 2, y0 + barH + 18);
    ctx.restore();
  },
};

// --- Chart -------------------------------------------------------------------
new Chart(canvas, {
  type: "scatter",
  data: {
    datasets: [
      {
        label: SHAP,
        data: points,
        pointBackgroundColor: (ctx) => (ctx.raw ? valueToColor(ctx.raw.v) : t.palette[0]),
        pointBorderWidth: 0,
        pointRadius: 4,
        pointHoverRadius: 4,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 64, right: 10, bottom: 4, left: 4 } },
    plugins: {
      title: {
        display: true,
        text: "shap-summary · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
        padding: { bottom: 18 },
      },
      legend: { display: false },
      tooltip: {
        callbacks: {
          title: (items) => items[0].raw.feature,
          label: (ctx) => [
            `SHAP value: ${ctx.parsed.x.toFixed(3)}`,
            `${FEATURE_VALUE}: ${ctx.raw.raw.toLocaleString("en-US")}`,
          ],
        },
      },
    },
    scales: {
      x: {
        type: "linear",
        title: { display: true, text: SHAP, color: t.ink, font: { size: 16 } },
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
      },
      y: {
        type: "linear",
        min: -0.75,
        max: numFeatures - 1 + 0.75, // row units, not data units
        afterBuildTicks: (axis) => {
          axis.ticks = Array.from({ length: numFeatures }, (_, i) => ({ value: i }));
        },
        ticks: {
          color: t.inkSoft,
          font: { size: 14 },
          callback: (value) => {
            const row = Math.round(value);
            const feature = topFeatures[numFeatures - 1 - row];
            return feature ? feature.name : "";
          },
        },
        grid: { color: t.grid, drawTicks: false },
      },
    },
  },
  plugins: [zeroLinePlugin, colorLegendPlugin],
});
