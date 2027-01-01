// anyplot.ai
// learning-curve-basic: Model Learning Curve
// Library: highcharts 13.1.1 | JavaScript 22.24.0
// Quality: pending | Updated: 2026-12-18

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const TRAIN_SIZES = "Training Set Size";  // role: train_sizes
const FOLD = "Fold";  // role: fold
const TRAIN_SCORES = "Training score";  // role: train_scores
const VALIDATION_SCORES = "Validation score";  // role: validation_scores

// Data: replace this block with your own records, one row per size and fold
// Random-forest churn classifier: accuracy (%) vs. training set size, 8-fold CV.
// Training score drifts down as the model can no longer memorize every fold;
// validation score climbs and the fold-to-fold spread narrows.
const data = (() => {
  const sizes = [50, 100, 200, 300, 400, 500, 700, 900, 1200, 1500];
  const trainMean = [99, 98.5, 97.5, 96.8, 96.2, 95.8, 95.1, 94.6, 94.1, 93.8];
  const trainSd = [0.8, 1.0, 0.9, 0.8, 0.7, 0.6, 0.6, 0.5, 0.5, 0.4];
  const valMean = [71, 76, 81, 84.5, 86.5, 87.8, 89.5, 90.5, 91.2, 91.7];
  const valSd = [5.5, 4.8, 3.8, 3.2, 2.8, 2.4, 2.0, 1.7, 1.5, 1.3];
  // Fixed fold offsets with zero mean and unit sample SD, rotated per size
  const raw = [-1.5, -1, -0.5, -0.2, 0.2, 0.5, 1, 1.5];
  const norm = Math.sqrt(raw.reduce((a, v) => a + v * v, 0) / (raw.length - 1));
  const z = raw.map((v) => v / norm);
  return sizes.flatMap((size, i) =>
    z.map((_, f) => ({
      [TRAIN_SIZES]: size,
      [FOLD]: f + 1,
      [TRAIN_SCORES]: trainMean[i] + trainSd[i] * z[(f + i) % z.length],
      [VALIDATION_SCORES]: valMean[i] + valSd[i] * z[(f * 3 + i) % z.length],
    })),
  );
})();

// Plot: mean and sample SD across folds at each training set size
const sizes = [...new Set(data.map((d) => d[TRAIN_SIZES]))].sort((a, b) => a - b);
const stats = (col) =>
  sizes.map((size) => {
    const v = data
      .filter((d) => d[TRAIN_SIZES] === size && d[col] != null)
      .map((d) => d[col]);
    const mean = v.reduce((a, x) => a + x, 0) / v.length;
    const sd =
      v.length > 1
        ? Math.sqrt(v.reduce((a, x) => a + (x - mean) ** 2, 0) / (v.length - 1))
        : 0;
    return { mean, sd };
  });
const trainStats = stats(TRAIN_SCORES);
const validationStats = stats(VALIDATION_SCORES);
const toPairs = (st) => st.map((s, i) => [sizes[i], s.mean]);
const bandLower = (st) => st.map((s, i) => [sizes[i], s.mean - s.sd]);
const bandRange = (st) => st.map((s, i) => [sizes[i], 2 * s.sd]);

const trainColor = t.palette[0];
const validationColor = t.palette[1];

// --- Chart -------------------------------------------------------------------
Highcharts.chart("container", {
  chart: {
    type: "line",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "learning-curve-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: "Validation accuracy converges toward training accuracy as the fold-to-fold variance narrows",
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: {
    type: "linear",
    tickPositions: sizes,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    title: {
      text: TRAIN_SIZES,
      style: { color: t.inkSoft, fontSize: "16px" },
    },
  },
  yAxis: {
    title: {
      text: "Accuracy (%)",
      style: { color: t.inkSoft, fontSize: "16px" },
    },
    labels: {
      format: "{value}%",
      style: { color: t.inkSoft, fontSize: "14px" },
    },
    gridLineColor: t.grid,
    min: 60,
    max: 100,
    // first series stacks first: the transparent base sits under its band
    reversedStacks: false,
  },
  legend: {
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  tooltip: {
    headerFormat: `<span style="font-size: 12px">${TRAIN_SIZES}: {point.key} samples</span><br/>`,
    pointFormat:
      '<span style="color:{point.color}">●</span> {series.name} (mean over folds): <b>{point.y:.2f}%</b><br/>',
  },
  plotOptions: {
    series: { animation: false, marker: { enabled: false } },
  },
  series: [
    // Confidence bands: a transparent base area stacked with a translucent
    // range area — the classic Highcharts-core technique for a min/max band
    // without the arearange series type (which lives in highcharts-more).
    {
      name: "Training band base",
      type: "area",
      data: bandLower(trainStats),
      stacking: "normal",
      stack: "train-band",
      color: "transparent",
      lineWidth: 0,
      fillOpacity: 0,
      enableMouseTracking: false,
      showInLegend: false,
    },
    {
      name: "Training ± 1 SD",
      type: "area",
      data: bandRange(trainStats),
      stacking: "normal",
      stack: "train-band",
      color: Highcharts.color(trainColor).setOpacity(0.3).get(),
      lineWidth: 0,
      enableMouseTracking: false,
      showInLegend: false,
    },
    {
      name: "Validation band base",
      type: "area",
      data: bandLower(validationStats),
      stacking: "normal",
      stack: "validation-band",
      color: "transparent",
      lineWidth: 0,
      fillOpacity: 0,
      enableMouseTracking: false,
      showInLegend: false,
    },
    {
      name: "Validation ± 1 SD",
      type: "area",
      data: bandRange(validationStats),
      stacking: "normal",
      stack: "validation-band",
      color: Highcharts.color(validationColor).setOpacity(0.3).get(),
      lineWidth: 0,
      enableMouseTracking: false,
      showInLegend: false,
    },
    {
      name: TRAIN_SCORES,
      type: "line",
      data: toPairs(trainStats),
      color: trainColor,
      lineWidth: 3,
      marker: { enabled: true, radius: 5 },
    },
    {
      name: VALIDATION_SCORES,
      type: "line",
      data: toPairs(validationStats),
      color: validationColor,
      lineWidth: 3,
      marker: { enabled: true, radius: 5 },
    },
  ],
});
