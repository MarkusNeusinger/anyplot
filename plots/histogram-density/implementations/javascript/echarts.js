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

const binEdges = counts.map((_, i) => minValue + i * binWidth);
const densities = counts.map((count) => count / (sampleCount * binWidth));
// One row per bar: left edge, right edge, density (value x axis, bars span their edges).
const barRows = densities.map((d, i) => [binEdges[i], binEdges[i] + binWidth, d]);

// Theoretical normal PDF fit to the sample, on a fine grid that includes the mean.
const normalPdf = (x) => {
  const z = (x - sampleMean) / sampleStd;
  return Math.exp(-0.5 * z * z) / (sampleStd * Math.sqrt(2 * Math.PI));
};
const gridSteps = 240;
const gridX = Array.from(
  { length: gridSteps + 1 },
  (_, i) => minValue + (i * (maxValue - minValue)) / gridSteps,
);
gridX.push(sampleMean);
gridX.sort((a, b) => a - b);
const curveRows = gridX.map((x) => [x, normalPdf(x)]);

// Density axis: evenly spaced ticks, top of the axis leaves headroom for the "Mean" label.
const densityStep = 0.001;
const peakDensity = Math.max(...densities, normalPdf(sampleMean));
const densityMax = Math.ceil((peakDensity * 1.12) / densityStep) * densityStep;
const xTickStep = 50;
const xTicks = Array.from(
  { length: Math.floor(maxValue / xTickStep) - Math.ceil(minValue / xTickStep) + 1 },
  (_, i) => (Math.ceil(minValue / xTickStep) + i) * xTickStep,
);
const isMultiple = (value, step) =>
  Math.abs(value / step - Math.round(value / step)) < 1e-6;

// --- Init -------------------------------------------------------------------
const chart = echarts.init(document.getElementById("container"));

// --- Option -----------------------------------------------------------------
chart.setOption({
  animation: false,
  tooltip: {
    trigger: "item",
    formatter: (p) =>
      p.seriesType === "custom"
        ? `${p.value[0].toFixed(0)}–${p.value[1].toFixed(0)} ms<br/>Density: ${p.value[2].toFixed(5)}`
        : `${p.value[0].toFixed(0)} ms<br/>Normal fit: ${p.value[1].toFixed(5)}`,
  },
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
    type: "value",
    min: minValue,
    max: maxValue,
    name: REACTION_TIME,
    nameLocation: "center",
    nameGap: 45,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: {
      color: t.inkSoft,
      fontSize: 14,
      customValues: xTicks,
      formatter: (value) => String(Math.round(value)),
    },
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
      formatter: (value) => (isMultiple(value, densityStep) ? value.toFixed(3) : ""),
    },
    axisLine: { show: false },
    splitLine: { lineStyle: { color: t.grid } },
    min: 0,
    max: densityMax,
    interval: densityStep,
  },
  series: [
    {
      name: "Observed density",
      type: "custom",
      data: barRows,
      encode: { x: [0, 1], y: 2 },
      renderItem: (params, api) => {
        const topLeft = api.coord([api.value(0), api.value(2)]);
        const bottomRight = api.coord([api.value(1), 0]);
        return {
          type: "rect",
          shape: {
            x: topLeft[0],
            y: topLeft[1],
            width: bottomRight[0] - topLeft[0],
            height: bottomRight[1] - topLeft[1],
          },
          style: api.style({ stroke: t.palette[0], lineWidth: 1 }),
        };
      },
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
        data: [[{ xAxis: sampleMean - sampleStd }, { xAxis: sampleMean + sampleStd }]],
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
        data: [{ xAxis: sampleMean }],
      },
    },
    {
      name: "Normal fit",
      type: "line",
      data: curveRows,
      smooth: false,
      symbol: "none",
      itemStyle: { color: t.ink },
      lineStyle: { color: t.ink, width: 3, type: "dashed" },
      z: 3,
    },
  ],
});
