// anyplot.ai
// histogram-density: Density Histogram
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const REACTION_TIME = "Reaction Time (ms)"; // role: values

// Data: replace this block with your own records, one object per row.
// Simulated reaction times from a cognitive-task experiment, n=600 (seeded LCG).
const data = (() => {
  let state = 42;
  const rand = () => {
    state = (state * 1664525 + 1013904223) % 4294967296;
    return state / 4294967296;
  };
  return Array.from({ length: 600 }, () => {
    const u1 = Math.max(rand(), 1e-12);
    const u2 = rand();
    const z = Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
    return { [REACTION_TIME]: 620 + 85 * z };
  });
})();

// Plot: reads only data and the constants above
const reactionTimes = data.map((d) => d[REACTION_TIME]).filter((v) => v != null);
const sampleCount = reactionTimes.length;

// Sample statistics feed the theoretical PDF overlay (goodness-of-fit check).
const sampleMean = reactionTimes.reduce((a, b) => a + b, 0) / sampleCount;
const variance =
  reactionTimes.reduce((a, b) => a + (b - sampleMean) ** 2, 0) / sampleCount;
const sampleStd = Math.sqrt(variance);

// Binning: normalize so total bar area == 1 (density, not raw count)
const binCount = 20;
const minValue = Math.min(...reactionTimes);
const maxValue = Math.max(...reactionTimes);
const binWidth = (maxValue - minValue) / binCount;
const counts = new Array(binCount).fill(0);
reactionTimes.forEach((value) => {
  const idx = Math.min(binCount - 1, Math.floor((value - minValue) / binWidth));
  counts[idx] += 1;
});

const binCenters = counts.map((_, i) => minValue + (i + 0.5) * binWidth);
const binLabels = binCenters.map((c) => Math.round(c).toString());
const densities = counts.map((count) => count / (sampleCount * binWidth));

// Theoretical normal PDF fit to the sample, evaluated at the same bin centers.
const normalPdf = binCenters.map((x) => {
  const z = (x - sampleMean) / sampleStd;
  return Math.exp(-0.5 * z * z) / (sampleStd * Math.sqrt(2 * Math.PI));
});

// Nearest-bin lookups drive the mean/±1σ annotations below.
const nearestBinIndex = (target) =>
  binCenters.reduce(
    (best, c, i) =>
      Math.abs(c - target) < Math.abs(binCenters[best] - target) ? i : best,
    0,
  );
const meanBinLabel = binLabels[nearestBinIndex(sampleMean)];
const lowStdBinLabel = binLabels[nearestBinIndex(sampleMean - sampleStd)];
const highStdBinLabel = binLabels[nearestBinIndex(sampleMean + sampleStd)];

// --- Init -------------------------------------------------------------------
const chart = echarts.init(document.getElementById("container"));

// --- Option -----------------------------------------------------------------
chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "histogram-density · javascript · echarts · anyplot.ai",
    left: "center",
    top: 20,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: 500 },
  },
  legend: {
    data: ["Observed density", { name: "Normal fit", icon: "path://M0,4 L8,4 L8,8 L0,8 Z M12,4 L20,4 L20,8 L12,8 Z M24,4 L32,4 L32,8 L24,8 Z" }],
    top: 62,
    itemWidth: 36,
    textStyle: { color: t.inkSoft, fontSize: 16 },
  },
  grid: { left: 100, right: 60, top: 120, bottom: 90 },
  xAxis: {
    type: "category",
    data: binLabels,
    name: REACTION_TIME,
    nameLocation: "center",
    nameGap: 45,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: false },
  },
  yAxis: {
    type: "value",
    name: "Density",
    nameLocation: "center",
    nameGap: 65,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: {
      color: t.inkSoft,
      fontSize: 14,
      formatter: (value) => value.toFixed(3),
    },
    axisLine: { show: false },
    splitLine: { lineStyle: { color: t.grid } },
    // Headroom above the tallest bar/curve keeps the "Mean" markLine label clear of the data.
    max: (value) => value.max * 1.18,
  },
  series: [
    {
      name: "Observed density",
      type: "bar",
      data: densities,
      barCategoryGap: "0%",
      itemStyle: { color: t.palette[0] },
      z: 2,
      markArea: {
        silent: true,
        itemStyle: { color: t.palette[0], opacity: 0.12 },
        label: {
          show: true,
          formatter: "±1σ band",
          position: "insideTopLeft",
          color: t.inkSoft,
          fontSize: 14,
        },
        data: [[{ xAxis: lowStdBinLabel }, { xAxis: highStdBinLabel }]],
      },
      markLine: {
        silent: true,
        symbol: "none",
        lineStyle: { color: t.inkSoft, type: "dotted", width: 1.5 },
        label: {
          formatter: "Mean",
          color: t.inkSoft,
          fontSize: 13,
          rotate: 0,
          position: "end",
          distance: 8,
        },
        data: [{ xAxis: meanBinLabel }],
      },
    },
    {
      name: "Normal fit",
      type: "line",
      data: normalPdf,
      smooth: true,
      symbol: "none",
      itemStyle: { color: t.ink },
      lineStyle: { color: t.ink, width: 3, type: "dashed" },
      z: 3,
    },
  ],
});
