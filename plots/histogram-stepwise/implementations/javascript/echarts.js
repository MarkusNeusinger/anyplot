// anyplot.ai
// histogram-stepwise: Step Histogram
// Library: echarts 6.1.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-05

const t = window.ANYPLOT_TOKENS;

// Seeded generator and its two draws: short helpers above the Data block
function lcg(seed) {
  let state = seed;
  return () => {
    state = (state * 1664525 + 1013904223) % 4294967296;
    return state / 4294967296;
  };
}
const rand = lcg(42);
const randNormal = (mean, std) => {
  const u1 = rand() || 1e-9;
  const u2 = rand();
  return mean + std * Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
};
const randExponential = (mean) => -mean * Math.log(1 - rand());

// Columns: set these to your data's column names
const VALUES = ["Reaction Time (ms)"]; // role: values
const REACTION = VALUES[0];

// Data
// Reaction times (ms) from a simulated cognitive test, n=1500. Modeled as an
// ex-Gaussian (normal + exponential tail), the standard shape of human
// reaction times: a sharp rise near the mode and a long right tail.
const data = Array.from({ length: 1500 }, () => ({
  [REACTION]: randNormal(230, 28) + randExponential(55),
}));

// Plot
const values = data.map((d) => d[REACTION]).filter((v) => v != null);
const binCount = 24;
const minVal = Math.min(...values);
const maxVal = Math.max(...values);
const binWidth = (maxVal - minVal) / binCount;

const counts = new Array(binCount).fill(0);
for (const v of values) {
  counts[Math.min(binCount - 1, Math.floor((v - minVal) / binWidth))]++;
}

const binLeftEdges = Array.from({ length: binCount }, (_, i) => minVal + i * binWidth);
const peakIdx = counts.indexOf(Math.max(...counts));
const peakCenter = binLeftEdges[peakIdx] + binWidth / 2;

// ECharts' native `step: "end"` draws the horizontal segment across each bin
// and the vertical one between bins; closing the ends to zero makes the
// outline a step function.
const stepData = [
  [minVal, 0],
  ...binLeftEdges.map((x, i) => [x, counts[i]]),
  [maxVal, 0],
];

// --- Init ---------------------------------------------------------------
const chart = echarts.init(document.getElementById("container"));

// --- Option -----------------------------------------------------------------
chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "histogram-stepwise · javascript · echarts · anyplot.ai",
    left: "center",
    textStyle: { color: t.ink, fontSize: 22, fontWeight: 500 },
  },
  grid: { left: 90, right: 60, top: 90, bottom: 90 },
  xAxis: {
    type: "value",
    name: REACTION,
    nameLocation: "middle",
    nameGap: 40,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    min: Math.floor(minVal / 10) * 10,
    max: Math.ceil(maxVal / 10) * 10,
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: false },
  },
  yAxis: {
    type: "value",
    name: "Count",
    nameLocation: "middle",
    nameGap: 60,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    min: 0,
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { show: false },
    axisTick: { show: false },
    splitLine: { lineStyle: { color: t.grid } },
  },
  series: [
    {
      type: "line",
      step: "end",
      data: stepData,
      showSymbol: false,
      lineStyle: { color: t.palette[0], width: 3 },
      emphasis: { disabled: true },
      markLine: {
        symbol: "none",
        silent: true,
        lineStyle: { color: t.inkSoft, type: "dashed", width: 1.5 },
        label: {
          formatter: `Peak: ${Math.round(peakCenter)} ms`,
          color: t.ink,
          fontSize: 13,
          position: "insideEndTop",
        },
        data: [{ xAxis: peakCenter }],
      },
    },
  ],
});
