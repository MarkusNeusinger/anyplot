// anyplot.ai
// parallel-basic: Basic Parallel Coordinates Plot
// Library: echarts 6.1.0 | JavaScript 22.24.0
// Quality: pending | Updated: 2027-01-02

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const OPTIMIZER = "Optimizer"; // role: category
const DIMENSIONS = ["Learning Rate", "Batch Size", "Dropout Rate", "Hidden Units", "Val Accuracy (%)"]; // role: dimension_
const [LEARNING_RATE, BATCH_SIZE, DROPOUT, HIDDEN, ACCURACY] = DIMENSIONS;

// Tiny fixed-seed LCG — the browser has no seeded RNG.
function lcg(seed) {
  let state = seed >>> 0;
  return function () {
    state = (state * 1664525 + 1013904223) >>> 0;
    return state / 4294967296;
  };
}

// Data: ML hyperparameter search runs, grouped by optimizer
const rand = lcg(42);
const data = [["Adam", 4.5], ["RMSprop", 2], ["SGD", 0]].flatMap(([optimizer, bonus]) =>
  Array.from({ length: 16 }, () => {
    const learningRate = Math.pow(10, -4 + rand() * 3);
    const batchSize = [16, 32, 64, 128, 256][Math.floor(rand() * 5)];
    const dropout = rand() * 0.5;
    const hiddenUnits = 32 + rand() * 468;
    const accuracy =
      75 + bonus -
      Math.abs(Math.log10(learningRate) + 2.5) * 5 -
      Math.abs(dropout - 0.25) * 8 +
      (hiddenUnits / 500) * 5 -
      (Math.abs(batchSize - 64) / 256) * 3 +
      (rand() - 0.5) * 6;
    return {
      [OPTIMIZER]: optimizer,
      [LEARNING_RATE]: learningRate,
      [BATCH_SIZE]: batchSize,
      [DROPOUT]: dropout,
      [HIDDEN]: hiddenUnits,
      [ACCURACY]: Math.max(55, Math.min(99, accuracy)),
    };
  }),
);

// Plot: reads only data and the constants above
const optimizers = [...new Set(data.map((d) => d[OPTIMIZER]))];
const column = (name) => data.map((d) => d[name]).filter((v) => v != null);
const axisNameStyle = { color: t.ink, fontSize: 16 };
const axisLabelStyle = { color: t.inkSoft, fontSize: 14, textBorderColor: t.pageBg, textBorderWidth: 5 };
const axisLineStyle = { lineStyle: { color: t.inkSoft } };

// A dimension spanning two or more decades gets a log axis; the others fit their own data
const axisFor = (name) => {
  const values = column(name);
  const lo = Math.min(...values);
  const hi = Math.max(...values);
  if (lo > 0 && hi / lo >= 100) {
    return {
      type: "log",
      min: Math.pow(10, Math.floor(Math.log10(lo))),
      max: Math.pow(10, Math.ceil(Math.log10(hi))),
      axisLabel: { ...axisLabelStyle, formatter: (v) => v.toExponential(0) },
    };
  }
  return { scale: true, axisLabel: axisLabelStyle };
};

// Tooltip values: rounded per dimension, accuracy with its unit
const formatValue = (name, v) => {
  if (name === LEARNING_RATE) return v.toPrecision(2);
  if (name === DROPOUT) return v.toFixed(2);
  if (name === ACCURACY) return `${v.toFixed(1)} %`;
  return Math.round(v).toString();
};

// --- Chart -------------------------------------------------------------------
const chart = echarts.init(document.getElementById("container"));
chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "parallel-basic · javascript · echarts · anyplot.ai",
    left: "center",
    top: 32,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: "500" },
  },
  legend: {
    top: 92,
    data: optimizers,
    textStyle: { color: t.ink, fontSize: 16 },
    itemGap: 28,
    itemWidth: 26,
    itemHeight: 4,
  },
  parallelAxis: DIMENSIONS.map((name, dim) => ({
    dim,
    name,
    nameTextStyle: axisNameStyle,
    axisLine: axisLineStyle,
    ...axisFor(name),
  })),
  parallel: {
    left: 110,
    right: 110,
    top: 200,
    bottom: 70,
    parallelAxisDefault: {
      axisLine: axisLineStyle,
      axisTick: { lineStyle: { color: t.inkSoft } },
      splitLine: { show: false },
    },
  },
  tooltip: {
    trigger: "item",
    formatter: (p) => {
      const rows = DIMENSIONS.map((name, i) => `${name.replace(/\s*\(.*\)$/, "")}: ${formatValue(name, p.data[i])}`);
      return [`<b>${p.seriesName}</b>`, ...rows].join("<br/>");
    },
    backgroundColor: t.elevatedBg,
    borderColor: t.grid,
    textStyle: { color: t.ink, fontSize: 14 },
  },
  series: optimizers.map((optimizer, idx) => ({
    name: optimizer,
    type: "parallel",
    smooth: false,
    itemStyle: { color: t.palette[idx] },
    lineStyle: { color: t.palette[idx], width: 1.8, opacity: 0.4 },
    emphasis: { lineStyle: { opacity: 0.9, width: 2.8 } },
    data: data.filter((d) => d[OPTIMIZER] === optimizer).map((d) => DIMENSIONS.map((k) => d[k])),
  })),
});
