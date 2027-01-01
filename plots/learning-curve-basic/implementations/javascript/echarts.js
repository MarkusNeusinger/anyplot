// anyplot.ai
// learning-curve-basic: Model Learning Curve
// Library: echarts 6.1.0 | JavaScript 22.24.0
// Quality: pending | Updated: 2026-12-18

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const TRAIN_SIZES = "Training Set Size (samples)"; // role: train_sizes
const FOLD = "Fold"; // role: fold
const TRAIN_SCORES = "Training score"; // role: train_scores
const VALIDATION_SCORES = "Validation score"; // role: validation_scores
const METRIC = "Accuracy";

// Data: replace this block with your own records, one row per size and fold.
// Simulated 10-fold cross-validation of a random-forest churn classifier.
const data = (() => {
  let lcgState = 42;
  const lcgRandom = () => {
    lcgState = (lcgState * 1664525 + 1013904223) % 4294967296;
    return lcgState / 4294967296;
  };
  const gaussianNoise = (std) => {
    const u1 = lcgRandom() || 1e-9;
    const u2 = lcgRandom();
    return std * Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
  };
  const sizes = [200, 400, 800, 1200, 1600, 2000, 2400, 2800, 3200];
  const folds = 10;
  // Training accuracy eases down from near-perfect; validation climbs toward it.
  const simulate = (meanOf, baseStd, decayScale) =>
    Array.from({ length: folds }, () =>
      sizes.map((n) => {
        const std = baseStd * Math.exp(-n / decayScale) + baseStd * 0.25;
        return Math.min(1, Math.max(0, meanOf(n) + gaussianNoise(std)));
      })
    );
  const train = simulate((n) => 0.975 - 0.05 * (1 - Math.exp(-n / 900)), 0.02, 1800);
  const validation = simulate((n) => 0.72 + 0.205 * (1 - Math.exp(-n / 1100)), 0.06, 1400);
  return train.flatMap((row, f) =>
    sizes.map((n, i) => ({
      [TRAIN_SIZES]: n,
      [FOLD]: f + 1,
      [TRAIN_SCORES]: row[i],
      [VALIDATION_SCORES]: validation[f][i],
    }))
  );
})();

// Plot: mean and ±1 std across folds at each training size
const sizes = [...new Set(data.map((d) => d[TRAIN_SIZES]))].sort((a, b) => a - b);
function meanAndStd(column) {
  const mean = [];
  const std = [];
  for (const size of sizes) {
    const values = data.filter((d) => d[TRAIN_SIZES] === size && d[column] != null).map((d) => d[column]);
    const m = values.reduce((a, b) => a + b, 0) / values.length;
    mean.push(m);
    std.push(Math.sqrt(values.reduce((a, b) => a + (b - m) ** 2, 0) / values.length));
  }
  return { mean, std };
}
const train = meanAndStd(TRAIN_SCORES);
const validation = meanAndStd(VALIDATION_SCORES);
const lowest = Math.min(...train.mean.map((m, i) => m - train.std[i]), ...validation.mean.map((m, i) => m - validation.std[i]));
const axisMin = Math.floor(lowest * 20 + 0.1) / 20;
const axisMax = Math.min(1, Math.ceil(Math.max(...train.mean.map((m, i) => m + train.std[i])) * 20) / 20);

// --- Init -------------------------------------------------------------------
const chart = echarts.init(document.getElementById("container"));

// --- Option -----------------------------------------------------------------
const trainColor = t.palette[0]; // brand green — always first series
const validationColor = t.palette[1]; // lavender — second categorical series

// A ±1 std confidence band, drawn with the standard ECharts stacked-area
// trick: an invisible line at (mean - std), then a filled band of height
// (2 * std) stacked on top of it, so the visible area spans mean ± std.
function confidenceBand(name, mean, std, color) {
  const lowerBound = mean.map((m, i) => [sizes[i], m - std[i]]);
  const bandHeight = mean.map((_, i) => [sizes[i], 2 * std[i]]);
  return [
    {
      name: `${name} lower bound`,
      type: "line",
      data: lowerBound,
      stack: `${name}-band`,
      symbol: "none",
      lineStyle: { opacity: 0 },
      areaStyle: { opacity: 0 },
      silent: true,
      tooltip: { show: false },
    },
    {
      name: `${name} band`,
      type: "line",
      data: bandHeight,
      stack: `${name}-band`,
      symbol: "none",
      lineStyle: { opacity: 0 },
      areaStyle: { color, opacity: 0.15 },
      silent: true,
      tooltip: { show: false },
    },
  ];
}

chart.setOption({
  animation: false,
  color: [trainColor, validationColor],
  backgroundColor: "transparent",
  title: {
    text: "learning-curve-basic · javascript · echarts · anyplot.ai",
    left: "center",
    textStyle: { color: t.ink, fontSize: 22 },
  },
  legend: {
    data: [TRAIN_SCORES, VALIDATION_SCORES],
    top: 56,
    textStyle: { color: t.ink, fontSize: 16 },
  },
  tooltip: {
    trigger: "axis",
    // Points are [size, score] pairs, so the default box prints raw numbers; name and round them.
    formatter: (params) => {
      const rows = params.filter((p) => Array.isArray(p.value) && p.value[1] != null);
      if (rows.length === 0) return "";
      const size = Math.round(rows[0].value[0]).toLocaleString("en-US");
      const lines = rows.map((p) => `${p.marker} ${p.seriesName}: <b>${p.value[1].toFixed(2)}</b>`);
      return [`${TRAIN_SIZES}: <b>${size}</b>`, ...lines].join("<br/>");
    },
  },
  grid: { left: 100, right: 60, top: 130, bottom: 90 },
  xAxis: {
    type: "value",
    min: 0,
    max: Math.ceil(Math.max(...sizes) / 400) * 400,
    interval: 400,
    name: TRAIN_SIZES,
    nameLocation: "middle",
    nameGap: 40,
    nameTextStyle: { color: t.inkSoft, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: false },
  },
  yAxis: {
    type: "value",
    name: METRIC,
    min: axisMin,
    max: axisMax,
    nameTextStyle: { color: t.inkSoft, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { lineStyle: { color: t.grid } },
  },
  series: [
    ...confidenceBand(TRAIN_SCORES, train.mean, train.std, trainColor),
    {
      name: TRAIN_SCORES,
      type: "line",
      data: train.mean.map((m, i) => [sizes[i], m]),
      symbol: "circle",
      symbolSize: 10,
      lineStyle: { width: 3.5, color: trainColor },
      itemStyle: { color: trainColor },
    },
    ...confidenceBand(VALIDATION_SCORES, validation.mean, validation.std, validationColor),
    {
      name: VALIDATION_SCORES,
      type: "line",
      data: validation.mean.map((m, i) => [sizes[i], m]),
      symbol: "circle",
      symbolSize: 10,
      lineStyle: { width: 3.5, color: validationColor },
      itemStyle: { color: validationColor },
    },
  ],
});
