// anyplot.ai
// box-basic: Basic Box Plot
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-12

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const CLASS = "Course"; // role: category
const SCORE = "Test Score (%)"; // role: value

// Seeded generator: the browser has no seedable RNG
function makeLcg(seed) {
  let state = seed % 2147483647;
  if (state <= 0) state += 2147483646;
  return function uniform() {
    state = (state * 16807) % 2147483647;
    return (state - 1) / 2147483646;
  };
}

// Data: replace this block with your own records, one object per row
const rand = makeLcg(42);
const groups = [
  { name: "7A Mathematics", n: 65, mean: 76, std: 9, extra: [32, 99] },
  { name: "7B Biology", n: 72, mean: 83, std: 6, extra: [] },
  { name: "8A Physics", n: 60, mean: 71, std: 11, extra: [28] },
  { name: "8B History", n: 88, mean: 85, std: 5.5, extra: [58, 99.5] },
  { name: "9A Chemistry", n: 68, mean: 79, std: 8.5, extra: [] },
];
const data = groups.flatMap((g) => {
  const scores = Array.from({ length: g.n }, () => {
    const z = Math.sqrt(-2 * Math.log(rand())) * Math.cos(2 * Math.PI * rand());
    return Math.round(Math.min(100, Math.max(0, g.mean + z * g.std)) * 10) / 10;
  });
  return [...scores, ...g.extra].map((v) => ({ [CLASS]: g.name, [SCORE]: v }));
});

// Plot: reads only data and the constants above
function percentile(sorted, p) {
  const idx = (sorted.length - 1) * p;
  const lo = Math.floor(idx);
  const hi = Math.ceil(idx);
  return sorted[lo] + (sorted[hi] - sorted[lo]) * (idx - lo);
}

const categories = [...new Set(data.map((d) => d[CLASS]))];
const boxData = [];
const outlierData = [];
categories.forEach((cat, i) => {
  const scores = data
    .filter((d) => d[CLASS] === cat && d[SCORE] != null)
    .map((d) => d[SCORE])
    .sort((a, b) => a - b);
  const q1 = percentile(scores, 0.25);
  const q3 = percentile(scores, 0.75);
  const lowerFence = q1 - 1.5 * (q3 - q1);
  const upperFence = q3 + 1.5 * (q3 - q1);
  const inliers = scores.filter((v) => v >= lowerFence && v <= upperFence);
  const color = t.palette[i % t.palette.length];
  boxData.push({
    value: [inliers[0], q1, percentile(scores, 0.5), q3, inliers[inliers.length - 1]],
    itemStyle: { color: t.elevatedBg, borderColor: color, borderWidth: 3 },
  });
  scores
    .filter((v) => v < lowerFence || v > upperFence)
    .forEach((v) => outlierData.push({ value: [i, v], itemStyle: { color: color, opacity: 1, borderColor: t.pageBg, borderWidth: 1 } }));
});

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "box-basic · javascript · echarts · anyplot.ai",
    left: "center",
    textStyle: { color: t.ink, fontSize: 24, fontWeight: 500 },
  },
  grid: { left: 90, right: 60, top: 100, bottom: 80 },
  xAxis: {
    type: "category",
    data: categories,
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { show: false },
    axisTick: { show: false },
    splitLine: { show: false },
  },
  yAxis: {
    type: "value",
    scale: true,
    name: SCORE,
    nameLocation: "middle",
    nameGap: 55,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { show: false },
    splitLine: { lineStyle: { color: t.grid } },
  },
  series: [
    { name: "Score distribution", type: "boxplot", data: boxData, boxWidth: [24, 60] },
    { name: "Outliers", type: "scatter", data: outlierData, symbolSize: 11 },
  ],
});
