// anyplot.ai
// calibration-curve: Calibration Curve
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;
const MUTED = t.theme === "light" ? "#6B6A63" : "#A8A79F";

// Constants
const BIN_COUNT = 10; // equal-width probability bins the spec asks for

// Columns: set these to your data's column names
const Y_TRUE = "Actual outcome"; // role: y_true
const Y_PROB = ["Predicted probability"]; // role: y_prob

// Data: replace this block with your own records, one object per row
// A deliberately overconfident fraud-detection classifier: the latent risk
// score z sets the true positive rate via a mild sigmoid, but the model
// reports a steeper sigmoid, pushing predicted probabilities toward 0/1
// further than reality warrants.
let seed = 42;
function rand() {
  seed = (seed * 1103515245 + 12345) & 0x7fffffff;
  return seed / 0x7fffffff;
}
function randNormal() {
  const u1 = Math.max(rand(), 1e-9);
  const u2 = rand();
  return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
}
function sigmoid(x) {
  return 1 / (1 + Math.exp(-x));
}
const data = Array.from({ length: 3000 }, () => {
  const z = randNormal() * 1.2;
  return {
    [Y_TRUE]: rand() < sigmoid(z) ? 1 : 0,
    [Y_PROB[0]]: sigmoid(1.8 * z), // overconfident: steeper than the true relationship
  };
});

// Plot: reads only data and the constants above
const PROB = Y_PROB[0];
const rows = data.filter((d) => d[Y_TRUE] != null && d[PROB] != null);
const sampleCount = rows.length;

// Bin into equal-width probability intervals.
const binSumProb = new Array(BIN_COUNT).fill(0);
const binSumPos = new Array(BIN_COUNT).fill(0);
const binN = new Array(BIN_COUNT).fill(0);
for (const d of rows) {
  const bin = Math.max(0, Math.min(BIN_COUNT - 1, Math.floor(d[PROB] * BIN_COUNT)));
  binSumProb[bin] += d[PROB];
  binSumPos[bin] += d[Y_TRUE];
  binN[bin] += 1;
}

const calibrationPoints = [];
const bubbleSizes = [];
const pointCounts = [];
const histCounts = [];
let worstGapIndex = -1;
let worstGap = 0;
for (let b = 0; b < BIN_COUNT; b++) {
  histCounts.push(binN[b]);
  if (binN[b] > 0) {
    const meanPred = binSumProb[b] / binN[b];
    const fracPos = binSumPos[b] / binN[b];
    calibrationPoints.push([meanPred, fracPos]);
    pointCounts.push(binN[b]);
    bubbleSizes.push(Math.round(8 + 22 * Math.sqrt(binN[b] / sampleCount)));
    const gap = fracPos - meanPred;
    if (Math.abs(gap) > Math.abs(worstGap)) {
      worstGap = gap;
      worstGapIndex = calibrationPoints.length - 1;
    }
  }
}

// Summary metrics.
const brierScore = rows.reduce((sum, d) => sum + (d[PROB] - d[Y_TRUE]) ** 2, 0) / sampleCount;
let ece = 0;
for (let b = 0; b < BIN_COUNT; b++) {
  if (binN[b] > 0) {
    ece += (binN[b] / sampleCount) * Math.abs(binSumPos[b] / binN[b] - binSumProb[b] / binN[b]);
  }
}

// --- Init ---------------------------------------------------------------
const chart = echarts.init(document.getElementById("container"));

// --- Option ---------------------------------------------------------------
chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "calibration-curve · javascript · echarts · anyplot.ai",
    subtext: `Fraud-detection classifier · Brier score ${brierScore.toFixed(3)} · ECE ${ece.toFixed(3)}`,
    left: "center",
    top: 22,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: 500 },
    subtextStyle: { color: t.inkSoft, fontSize: 15 },
  },
  legend: {
    data: [
      { name: "Model calibration", icon: "circle" },
      { name: "Perfect calibration", icon: "path://M0,5h7v2h-7z M11,5h7v2h-7z M22,5h7v2h-7z" },
    ],
    top: 70,
    right: 140,
    itemWidth: 30,
    itemHeight: 12,
    textStyle: { color: t.inkSoft, fontSize: 14 },
  },
  tooltip: {
    trigger: "item",
    formatter: (p) => {
      if (p.seriesName === "Model calibration") {
        return (
          `Predicted probability: ${p.value[0].toFixed(3)}<br/>` +
          `Fraction of positives: ${p.value[1].toFixed(3)}<br/>` +
          `Count: ${pointCounts[p.dataIndex]}`
        );
      }
      if (p.seriesName === "Predicted probability distribution") {
        return `Bin ${p.value[0].toFixed(1)}–${p.value[1].toFixed(1)}<br/>Count: ${p.value[2]}`;
      }
      return "Perfect calibration";
    },
  },
  grid: [
    { left: 140, right: 110, top: 130, height: 480 },
    { left: 140, right: 110, top: 650, height: 140 },
  ],
  xAxis: [
    {
      gridIndex: 0,
      type: "value",
      min: 0,
      max: 1,
      axisLabel: { color: t.inkSoft, fontSize: 14 },
      axisLine: { lineStyle: { color: t.inkSoft } },
      axisTick: { show: false },
      splitLine: { show: true, lineStyle: { color: t.grid } },
    },
    {
      gridIndex: 1,
      type: "value",
      min: 0,
      max: 1,
      boundaryGap: [0, 0],
      name: "Mean Predicted Probability",
      nameLocation: "middle",
      nameGap: 46,
      nameTextStyle: { color: t.ink, fontSize: 16 },
      axisLabel: { color: t.inkSoft, fontSize: 14 },
      axisLine: { lineStyle: { color: t.inkSoft } },
      axisTick: { show: false },
      splitLine: { show: false },
    },
  ],
  yAxis: [
    {
      gridIndex: 0,
      type: "value",
      min: 0,
      max: 1,
      name: "Fraction of Positives",
      nameLocation: "middle",
      nameGap: 55,
      nameTextStyle: { color: t.ink, fontSize: 16 },
      axisLabel: { color: t.inkSoft, fontSize: 14 },
      axisLine: { show: false },
      axisTick: { show: false },
      splitLine: { show: true, lineStyle: { color: t.grid } },
    },
    {
      gridIndex: 1,
      type: "value",
      name: "Count",
      nameLocation: "middle",
      nameGap: 45,
      nameTextStyle: { color: t.ink, fontSize: 14 },
      axisLabel: { color: t.inkSoft, fontSize: 14 },
      axisLine: { show: false },
      axisTick: { show: false },
      splitLine: { show: false },
    },
  ],
  series: [
    {
      name: "Perfect calibration",
      type: "line",
      xAxisIndex: 0,
      yAxisIndex: 0,
      data: [
        [0, 0],
        [1, 1],
      ],
      symbol: "none",
      itemStyle: { color: t.ink },
      lineStyle: { color: t.ink, width: 2, type: "dashed" },
      z: 1,
    },
    {
      name: "Model calibration",
      type: "line",
      xAxisIndex: 0,
      yAxisIndex: 0,
      data: calibrationPoints,
      symbol: "circle",
      symbolSize: (val, params) => bubbleSizes[params.dataIndex],
      lineStyle: { color: t.palette[0], width: 3 },
      itemStyle: { color: t.palette[0], borderColor: t.pageBg, borderWidth: 1.5 },
      markPoint: {
        symbol: "circle",
        symbolSize: 1,
        itemStyle: { color: "transparent" },
        label: {
          show: true,
          position: "bottom",
          distance: 16,
          color: t.ink,
          fontSize: 14,
          fontWeight: 500,
          formatter: () => "largest gap " + (worstGap >= 0 ? "+" : "−") + Math.abs(worstGap).toFixed(2),
        },
        tooltip: { show: false },
        data:
          worstGapIndex >= 0
            ? [{ name: "Largest gap", coord: calibrationPoints[worstGapIndex], value: worstGap }]
            : [],
      },
      z: 2,
    },
    {
      name: "Predicted probability distribution",
      type: "custom",
      xAxisIndex: 1,
      yAxisIndex: 1,
      data: histCounts.map((n, b) => [b / BIN_COUNT, (b + 1) / BIN_COUNT, n]),
      encode: { x: [0, 1], y: 2 },
      renderItem: (params, api) => {
        const lo = api.coord([api.value(0), api.value(2)]);
        const hi = api.coord([api.value(1), 0]);
        const pad = 0.14 * (hi[0] - lo[0]);
        return {
          type: "rect",
          shape: { x: lo[0] + pad, y: lo[1], width: hi[0] - lo[0] - 2 * pad, height: hi[1] - lo[1] },
          style: { fill: MUTED },
        };
      },
    },
  ],
});
