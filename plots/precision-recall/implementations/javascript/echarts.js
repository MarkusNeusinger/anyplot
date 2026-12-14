// anyplot.ai
// precision-recall: Precision-Recall Curve
// Library: echarts 6.1.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-05

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const Y_TRUE = "y_true"; // role: y_true
const Y_SCORES = ["Fraud classifier"]; // role: y_scores
const [CLASSIFIER] = Y_SCORES;

// Data: replace this block with your own records, one object per row
// Fraud-detection scenario: rare positive class (fraud) among transactions.
// A tiny fixed-seed LCG stands in for a classifier's predict_proba() scores.
function lcg(seed) {
  let state = seed;
  return () => {
    state = (state * 1664525 + 1013904223) % 4294967296;
    return state / 4294967296;
  };
}
const rand = lcg(42);
const data = Array.from({ length: 2000 }, () => {
  const isFraud = rand() < 0.08;
  // Fraud scores skew high, legitimate scores skew low, both noisy.
  const base = isFraud ? 0.72 : 0.28;
  const score = Math.min(1, Math.max(0, base + (rand() - 0.5) * 0.7));
  return { [Y_TRUE]: isFraud ? 1 : 0, [CLASSIFIER]: score };
});

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[Y_TRUE] != null && d[CLASSIFIER] != null);
const positiveCount = rows.reduce((sum, d) => sum + d[Y_TRUE], 0);
const baselinePrecision = positiveCount / rows.length;

// Sweep thresholds from the highest score down, accumulating precision and recall.
const ranked = [...rows].sort((a, b) => b[CLASSIFIER] - a[CLASSIFIER]);
const curveData = [[0, 1]];
let truePositives = 0;
let averagePrecision = 0;
ranked.forEach((d, i) => {
  truePositives += d[Y_TRUE];
  const precision = truePositives / (i + 1);
  const recall = truePositives / positiveCount;
  // Average Precision: precision times the change in recall (step function).
  averagePrecision += precision * (recall - curveData[curveData.length - 1][0]);
  curveData.push([recall, precision]);
});

const seriesName = `${CLASSIFIER} (AP = ${averagePrecision.toFixed(2)})`;
const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "precision-recall · javascript · echarts · anyplot.ai",
    left: "center",
    top: 20,
    textStyle: { color: t.ink, fontSize: 22 },
  },
  grid: { left: 90, right: 60, top: 100, bottom: 80 },
  legend: {
    data: [seriesName],
    top: 60,
    textStyle: { color: t.ink, fontSize: 16 },
  },
  xAxis: {
    type: "value",
    name: "Recall",
    nameLocation: "middle",
    nameGap: 36,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    min: 0,
    max: 1,
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { lineStyle: { color: t.grid } },
  },
  yAxis: {
    type: "value",
    name: "Precision",
    nameLocation: "middle",
    nameGap: 60,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    min: 0,
    max: 1,
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { lineStyle: { color: t.grid } },
  },
  series: [
    {
      name: seriesName,
      type: "line",
      step: "start",
      data: curveData,
      showSymbol: false,
      itemStyle: { color: t.palette[0] },
      lineStyle: { width: 3, color: t.palette[0] },
      areaStyle: { color: t.palette[0], opacity: 0.12 },
      // Random-classifier reference: horizontal line at the positive class ratio.
      markLine: {
        silent: true,
        symbol: "none",
        lineStyle: { color: t.ink, type: "dashed", width: 2 },
        label: { formatter: "Random baseline", color: t.inkSoft, fontSize: 14, position: "insideEndTop" },
        data: [{ yAxis: baselinePrecision }],
      },
    },
  ],
});
