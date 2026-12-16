// anyplot.ai
// precision-recall: Precision-Recall Curve
// Library: echarts 6.1.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-05

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const Y_TRUE = "Fraud label (1 = fraud)"; // role: y_true
const Y_SCORES = ["Fraud score"]; // role: y_scores

// Data: replace this block with your own records, one object per transaction
// Fraud-detection scenario: rare positive class among 2000 transactions.
// A seeded generator stands in for a classifier's predict_proba() scores.
const data = (() => {
  let state = 42;
  const rand = () => {
    state = (state * 1664525 + 1013904223) % 4294967296;
    return state / 4294967296;
  };
  // Approximately normal draw: sum of four uniforms, centred on 0 with sd ~ 1.
  const normal = () => (rand() + rand() + rand() + rand() - 2) * Math.sqrt(3);
  return Array.from({ length: 2000 }, () => {
    const isFraud = rand() < 0.08;
    // Overlapping score distributions: fraud skews high, legitimate low.
    const score = isFraud ? 0.66 + 0.2 * normal() : 0.3 + 0.17 * normal();
    return { [Y_TRUE]: isFraud ? 1 : 0, [Y_SCORES[0]]: Math.min(1, Math.max(0, score)) };
  });
})();

// Plot: reads only data and the constants above
const positiveCount = data.filter((d) => d[Y_TRUE] === 1).length;
const baselinePrecision = positiveCount / data.length;

// Sort by descending score, then sweep thresholds accumulating precision/recall.
const ranked = [...data].sort((a, b) => b[Y_SCORES[0]] - a[Y_SCORES[0]]);

const points = [{ recall: 0, precision: 1 }];
let truePositives = 0;
let falsePositives = 0;
for (const d of ranked) {
  if (d[Y_TRUE] === 1) {
    truePositives += 1;
  } else {
    falsePositives += 1;
  }
  points.push({
    recall: truePositives / positiveCount,
    precision: truePositives / (truePositives + falsePositives),
  });
}

// Average Precision: sum of precision * change in recall (step function).
let averagePrecision = 0;
for (let i = 1; i < points.length; i++) {
  averagePrecision += points[i].precision * (points[i].recall - points[i - 1].recall);
}

const curveData = points.map((p) => [p.recall, p.precision]);

// --- Init -------------------------------------------------------------------
const chart = echarts.init(document.getElementById("container"));

// --- Option -----------------------------------------------------------------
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
    data: [`Fraud classifier (AP = ${averagePrecision.toFixed(2)})`],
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
      name: `Fraud classifier (AP = ${averagePrecision.toFixed(2)})`,
      type: "line",
      step: "start",
      data: curveData,
      showSymbol: false,
      itemStyle: { color: t.palette[0] },
      lineStyle: { width: 3, color: t.palette[0] },
      areaStyle: { color: t.palette[0], opacity: 0.12 },
      // Shade the region up to the AP level so the summary metric reads
      // directly off the chart, not just from the legend.
      markArea: {
        silent: true,
        itemStyle: { color: t.ink, opacity: 0.05 },
        label: { position: "insideTopLeft", color: t.inkSoft, fontSize: 14 },
        data: [
          [
            { xAxis: 0, yAxis: 0, label: { formatter: `AP = ${averagePrecision.toFixed(2)}` } },
            { xAxis: 1, yAxis: averagePrecision },
          ],
        ],
      },
      // Imprint "neutral" semantic anchor (random-classifier reference) —
      // theme-adaptive ink, idiomatic markLine instead of a second series.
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
