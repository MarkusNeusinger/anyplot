// anyplot.ai
// logistic-regression: Logistic Regression Curve Plot
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;

// Constants
const THRESHOLD = 0.5; // default decision threshold of a binary classifier
const CI_Z = 1.96; // 95% confidence interval
const JITTER = 0.08; // total vertical spread of the 0/1 outcomes

// A tiny fixed-seed LCG stands in for a seeded RNG (the browser has none).
const makeLcg = (seed) => {
  let state = seed >>> 0;
  return () => {
    state = (state * 1664525 + 1013904223) >>> 0;
    return state / 4294967296;
  };
};

// Columns: set these to your data's column names
const X = "Ad Exposures per Week"; // role: x
const Y = "Converted"; // role: y
const PROB = "Probability"; // role: probability
const CI_LOWER = "CI lower"; // role: ci_lower
const CI_UPPER = "CI upper"; // role: ci_upper

// Data: replace this block with your own records, one object per row (y is 0 or 1)
const rand = makeLcg(42);
const sampleX = Array.from({ length: 180 }, () => rand() * 30);
const data = sampleX.map((x) => ({
  [X]: x,
  [Y]: rand() < 1 / (1 + Math.exp(-(-3.5 + 0.35 * x))) ? 1 : 0,
}));

// Plot: reads only data and the constants above
const sigmoid = (z) => 1 / (1 + Math.exp(-z));
const jitterRand = makeLcg(7);
const N = data.length;
const adExposures = data.map((d) => d[X]);
const converted = data.map((d) => d[Y]);

// Jitter the binary outcome around 0/1 so overlapping points stay visible.
const notConvertedPoints = [];
const convertedPoints = [];
data.forEach((d) => {
  const point = [d[X], d[Y] + (jitterRand() - 0.5) * JITTER];
  (d[Y] === 1 ? convertedPoints : notConvertedPoints).push(point);
});
const classNames = ["Not " + Y, Y];
const curveName = "Fitted " + PROB;
const bandName = "95% CI";

// --- Fit a logistic regression via full-batch gradient descent -------------
const xMean = adExposures.reduce((a, b) => a + b, 0) / N;
const xStd = Math.sqrt(adExposures.reduce((a, x) => a + (x - xMean) ** 2, 0) / N);
const xNorm = adExposures.map((x) => (x - xMean) / xStd);

let w0 = 0;
let w1 = 0;
const LEARNING_RATE = 0.5;
for (let iter = 0; iter < 4000; iter++) {
  let grad0 = 0;
  let grad1 = 0;
  for (let i = 0; i < N; i++) {
    const p = sigmoid(w0 + w1 * xNorm[i]);
    const err = p - converted[i];
    grad0 += err;
    grad1 += err * xNorm[i];
  }
  w0 -= (LEARNING_RATE * grad0) / N;
  w1 -= (LEARNING_RATE * grad1) / N;
}

// Fisher information (Hessian of the log-likelihood) at the fitted weights,
// inverted analytically to get the asymptotic covariance of (w0, w1).
let h00 = 0;
let h01 = 0;
let h11 = 0;
for (let i = 0; i < N; i++) {
  const p = sigmoid(w0 + w1 * xNorm[i]);
  const wgt = p * (1 - p);
  h00 += wgt;
  h01 += wgt * xNorm[i];
  h11 += wgt * xNorm[i] * xNorm[i];
}
const det = h00 * h11 - h01 * h01;
const cov00 = h11 / det;
const cov01 = -h01 / det;
const cov11 = h00 / det;

// Real-scale coefficients (undo the x-normalization) for the annotation.
const realBeta1 = w1 / xStd;
const realBeta0 = w0 - (w1 * xMean) / xStd;
const accuracy =
  adExposures.reduce((correct, x, i) => {
    const predicted = sigmoid(realBeta0 + realBeta1 * x) > 0.5 ? 1 : 0;
    return correct + (predicted === converted[i] ? 1 : 0);
  }, 0) / N;

// --- Fitted curve + 95% confidence band (logit-scale, mapped back to prob) --
const CURVE_POINTS = 100;
const xMin = Math.min(...adExposures);
const xMax = Math.max(...adExposures);
const curve = Array.from({ length: CURVE_POINTS }, (_, i) => {
  const x = xMin + ((xMax - xMin) * i) / (CURVE_POINTS - 1);
  const xn = (x - xMean) / xStd;
  const eta = w0 + w1 * xn;
  const varEta = cov00 + 2 * xn * cov01 + xn * xn * cov11;
  const se = Math.sqrt(Math.max(varEta, 0));
  return {
    [X]: x,
    [PROB]: sigmoid(eta),
    [CI_LOWER]: sigmoid(eta - CI_Z * se),
    [CI_UPPER]: sigmoid(eta + CI_Z * se),
  };
});
const curveFit = curve.map((r) => [r[X], r[PROB]]);
const curveLower = curve.map((r) => [r[X], r[CI_LOWER]]);
const curveBandHeight = curve.map((r) => [r[X], r[CI_UPPER] - r[CI_LOWER]]);

// x-value where the fitted curve crosses the decision threshold.
const xThreshold = (Math.log(THRESHOLD / (1 - THRESHOLD)) - realBeta0) / realBeta1;

// --- Title (mandated format, fontsize scaled to the descriptive prefix) ----
const titleText = "Marketing Conversion · logistic-regression · javascript · echarts · anyplot.ai";
const titleRatio = titleText.length > 67 ? 67 / titleText.length : 1.0;
const titleFontSize = Math.max(14, Math.round(22 * titleRatio));
const subtext = `Fitted: p = σ(${realBeta0.toFixed(2)} + ${realBeta1.toFixed(2)}·x) · Accuracy: ${Math.round(accuracy * 100)}%`;

// --- Init ---------------------------------------------------------------
const chart = echarts.init(document.getElementById("container"));

// --- Option ---------------------------------------------------------------
chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  color: t.palette,
  title: {
    text: titleText,
    subtext,
    left: "center",
    top: 20,
    textStyle: { color: t.ink, fontSize: titleFontSize, fontWeight: 500 },
    subtextStyle: { color: t.inkSoft, fontSize: 16 },
  },
  legend: {
    data: [...classNames, curveName, { name: bandName, icon: "rect", itemStyle: { color: t.palette[2], opacity: 0.35 } }],
    top: 96,
    left: "center",
    textStyle: { color: t.ink, fontSize: 16 },
    itemWidth: 22,
    itemHeight: 14,
  },
  grid: { left: 110, right: 90, top: 190, bottom: 110 },
  xAxis: {
    type: "value",
    name: X,
    nameLocation: "middle",
    nameGap: 45,
    nameTextStyle: { color: t.ink, fontSize: 18 },
    min: Math.floor(xMin),
    max: Math.ceil(xMax),
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { onZero: false, lineStyle: { color: t.inkSoft } },
    splitLine: { lineStyle: { color: t.grid } },
  },
  yAxis: {
    type: "value",
    name: PROB,
    nameLocation: "middle",
    nameGap: 60,
    nameTextStyle: { color: t.ink, fontSize: 18 },
    min: -0.1,
    max: 1.1,
    axisLabel: {
      color: t.inkSoft,
      fontSize: 14,
      // The axis is padded past 0 and 1 for the jitter; a probability has no tick outside [0, 1].
      formatter: (v) => (v < -1e-9 || v > 1 + 1e-9 ? "" : String(Math.round(v * 10) / 10)),
    },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { lineStyle: { color: t.grid } },
  },
  series: [
    {
      name: "ci-lower",
      type: "line",
      data: curveLower,
      stack: "confidence",
      symbol: "none",
      lineStyle: { opacity: 0 },
      areaStyle: { opacity: 0 },
      silent: true,
      tooltip: { show: false },
      z: 1,
    },
    {
      name: bandName,
      type: "line",
      data: curveBandHeight,
      stack: "confidence",
      symbol: "none",
      lineStyle: { opacity: 0 },
      areaStyle: { color: t.palette[2], opacity: 0.24 },
      silent: true,
      tooltip: { show: false },
      z: 1,
    },
    {
      name: classNames[0],
      type: "scatter",
      data: notConvertedPoints,
      symbolSize: 10,
      itemStyle: { color: t.palette[0], opacity: 0.6, borderColor: t.pageBg, borderWidth: 1 },
      z: 3,
    },
    {
      name: classNames[1],
      type: "scatter",
      data: convertedPoints,
      symbolSize: 10,
      itemStyle: { color: t.palette[1], opacity: 0.6, borderColor: t.pageBg, borderWidth: 1 },
      z: 3,
    },
    {
      name: curveName,
      type: "line",
      data: curveFit,
      symbol: "none",
      lineStyle: { color: t.palette[2], width: 3 },
      z: 2,
      markLine: {
        silent: true,
        symbol: "none",
        lineStyle: { type: "dashed", color: t.inkSoft, width: 2 },
        label: { formatter: `p = ${THRESHOLD}`, color: t.inkSoft, fontSize: 14, position: "insideEndTop" },
        data: [{ yAxis: THRESHOLD }],
      },
      markPoint: {
        silent: true,
        symbol: "circle",
        symbolSize: 14,
        itemStyle: { color: t.palette[2], borderColor: t.pageBg, borderWidth: 2 },
        label: {
          formatter: `x ≈ ${xThreshold.toFixed(1)}`,
          color: t.ink,
          fontSize: 13,
          position: "top",
          distance: 10,
        },
        data: [{ coord: [xThreshold, THRESHOLD] }],
      },
    },
  ],
});
