// anyplot.ai
// shap-summary: SHAP Summary Plot
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;
const clip = (v, lo, hi) => Math.min(hi, Math.max(lo, v));

// Columns: set these to your data's column names
const FEATURE = "Feature"; // role: feature_names
const SHAP = "SHAP value (impact on predicted price, USD)"; // role: shap_values
const FEATURE_VALUE = "Feature value"; // role: feature_values

// Data: SHAP explanations for a house-price model, one row per sample and feature
// Each feature has a raw generator and a shap() function of its own
// min-max-normalized value (0=low, 1=high) that defines its effect on the
// predicted price. Floor Level is deliberately non-linear: both very low and
// very high floors hurt the price, mid floors help it.
let seed = 42;
const rand = () => {
  seed = (seed * 1103515245 + 12345) & 0x7fffffff;
  return seed / 0x7fffffff;
};
const randNormal = () => {
  const u1 = Math.max(rand(), 1e-9);
  const u2 = rand();
  return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
};
const N_SAMPLES = 260;

const featureDefs = [
  { label: "Living Area (sqm)", gen: () => clip(100 + randNormal() * 32, 32, 210), shap: (n) => 42000 * (n - 0.5) * 2 },
  { label: "School Rating", gen: () => clip(5.5 + randNormal() * 2.2, 1, 10), shap: (n) => 27000 * (n - 0.5) * 2 },
  { label: "Distance to Center (km)", gen: () => clip(8 + randNormal() * 4.5, 0.4, 26), shap: (n) => -22000 * (n - 0.5) * 2 },
  { label: "Property Age (yrs)", gen: () => clip(30 + randNormal() * 22, 0, 90), shap: (n) => -16000 * (n - 0.5) * 2 },
  { label: "Floor Level", gen: () => Math.round(clip(9 + randNormal() * 5.5, 0, 19)), shap: (n) => 11500 * (1 - 4 * (n - 0.5) * (n - 0.5)) - 5750 },
  { label: "Crime Rate Index", gen: () => clip(48 + randNormal() * 19, 2, 98), shap: (n) => -8800 * (n - 0.5) * 2 },
  { label: "Bathrooms", gen: () => Math.round(clip(1.8 + randNormal() * 0.9, 1, 4)), shap: (n) => 6200 * (n - 0.5) * 2 },
  { label: "Energy Rating", gen: () => Math.round(clip(4 + randNormal() * 1.8, 1, 7)), shap: (n) => 4600 * (n - 0.5) * 2 },
  { label: "Has Balcony", gen: () => (rand() < 0.55 ? 1 : 0), shap: (n) => 2100 * (n - 0.5) * 2 },
];

const rawValues = featureDefs.map((f) => Array.from({ length: N_SAMPLES }, f.gen));

const data = featureDefs.flatMap((f, fi) => {
  const vals = rawValues[fi];
  const lo = Math.min(...vals);
  const span = Math.max(...vals) - lo || 1;
  return vals.map((v) => {
    const n = (v - lo) / span;
    return { [FEATURE]: f.label, [FEATURE_VALUE]: v, [SHAP]: f.shap(n) + randNormal() * (Math.abs(f.shap(n)) * 0.4 + 900) };
  });
});

// Plot: reads only data and the constants above
const featureNames = [...new Set(data.map((d) => d[FEATURE]))];
const rowsByFeature = featureNames.map((name) => data.filter((d) => d[FEATURE] === name));
const meanAbsShap = rowsByFeature.map((rows) => rows.reduce((a, d) => a + Math.abs(d[SHAP]), 0) / rows.length);

// Most important feature at the top: rank descending, then reverse so index 0
// (bottom of the value-axis) is the least important feature.
const displayOrder = featureNames
  .map((_, i) => i)
  .sort((a, b) => meanAbsShap[b] - meanAbsShap[a])
  .reverse();
const featureLabels = displayOrder.map((i) => featureNames[i]);
const rowIndices = featureLabels.map((_, i) => i);

// Vertical jitter (binned beeswarm approximation): layout only, within the row
const jitter = (vals, rowHalfWidth) => {
  const nBins = 50;
  const lo = Math.min(...vals);
  const binWidth = (Math.max(...vals) - lo) / nBins || 1;
  const counts = new Array(nBins).fill(0);
  const step = 0.035;
  return vals.map((v) => {
    const b = clip(Math.floor((v - lo) / binWidth), 0, nBins - 1);
    const k = counts[b]++;
    const dir = k % 2 === 0 ? 1 : -1;
    const mag = Math.ceil(k / 2);
    return clip(dir * mag * step, -rowHalfWidth, rowHalfWidth);
  });
};

const points = [];
displayOrder.forEach((fi, row) => {
  const rows = rowsByFeature[fi];
  const offsets = jitter(rows.map((d) => d[SHAP]), 0.42);
  const fvals = rows.map((d) => d[FEATURE_VALUE]);
  const fLo = Math.min(...fvals);
  const fSpan = Math.max(...fvals) - fLo || 1;
  rows.forEach((d, si) => {
    points.push([d[SHAP], row + offsets[si], (d[FEATURE_VALUE] - fLo) / fSpan]);
  });
});

// Imprint diverging marks ramp, flipped so low feature value = blue, high = red
const rampAt = (stops, v) => {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};
const lowToHigh = t.divMarks.map(([p, c]) => [1 - p, c]).reverse();
const ramp = Array.from({ length: 256 }, (_, k) => rampAt(lowToHigh, k / 255));

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: "shap-summary · javascript · echarts · anyplot.ai",
    left: "center",
    textStyle: { color: t.ink, fontSize: 22 },
  },
  grid: { left: 24, right: 150, top: 90, bottom: 70, containLabel: true },
  xAxis: {
    type: "value",
    name: SHAP,
    nameLocation: "middle",
    nameGap: 36,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { onZero: false, lineStyle: { color: t.inkSoft } },
    splitLine: { lineStyle: { color: t.grid } },
  },
  yAxis: {
    type: "value",
    min: -0.5,
    max: featureLabels.length - 0.5,
    axisLabel: {
      color: t.inkSoft,
      fontSize: 14,
      customValues: rowIndices,
      // Bold label draws the eye to the most impactful feature (topmost row).
      formatter: (v) => (v === rowIndices.length - 1 ? `{top|${featureLabels[v]}}` : featureLabels[v]),
      rich: { top: { color: t.ink, fontWeight: "bold", fontSize: 15 } },
    },
    axisTick: { show: false, customValues: rowIndices },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { customValues: rowIndices, lineStyle: { color: t.grid } },
  },
  visualMap: {
    type: "continuous",
    dimension: 2,
    min: 0,
    max: 1,
    calculable: false,
    right: 16,
    top: 320,
    itemWidth: 18,
    itemHeight: 260,
    text: ["High", "Low"],
    textGap: 10,
    textStyle: { color: t.inkSoft, fontSize: 14 },
    inRange: { color: ramp },
  },
  graphic: {
    elements: [
      {
        type: "text",
        right: 4,
        top: 288,
        style: { text: FEATURE_VALUE, fill: t.inkSoft, fontSize: 12, fontWeight: 500, align: "right" },
      },
    ],
  },
  series: [
    {
      type: "scatter",
      data: points,
      symbolSize: 6,
      itemStyle: { opacity: 0.58 },
      markLine: {
        silent: true,
        symbol: "none",
        label: { show: false },
        lineStyle: { color: t.inkSoft, type: "dashed", width: 1.5 },
        data: [{ xAxis: 0 }],
      },
    },
  ],
});
