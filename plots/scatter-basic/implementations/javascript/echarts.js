// anyplot.ai
// scatter-basic: Basic Scatter Plot
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14

//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const HEIGHT = "Height (cm)"; // role: x
const WEIGHT = "Weight (kg)"; // role: y

// Data: replace this block with your own records, one object per row
// Health study: height vs weight, 120 participants, r ≈ 0.7 (deterministic LCG)
const data = (() => {
  let seed = 42;
  const rng = () => { seed = (seed * 1664525 + 1013904223) >>> 0; return seed / 4294967296; };
  const randn = () => {
    const u = rng() + 1e-10;
    const v = rng();
    return Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * v);
  };
  const heightMean = 170, heightStd = 10;
  const weightMean = 70, weightStd = 12, r = 0.7;
  return Array.from({ length: 120 }, () => {
    const h = heightMean + randn() * heightStd;
    const noise = randn() * weightStd * Math.sqrt(1 - r * r);
    const w = weightMean + r * (weightStd / heightStd) * (h - heightMean) + noise;
    return { [HEIGHT]: +h.toFixed(1), [WEIGHT]: +w.toFixed(1) };
  });
})();

// Plot: reads only data and the constants above
const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "scatter-basic · javascript · echarts · anyplot.ai",
    left: "center",
    top: 24,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: "bold" },
  },
  tooltip: {
    trigger: "item",
    formatter: (p) => `${HEIGHT}: ${p.value[HEIGHT]}<br/>${WEIGHT}: ${p.value[WEIGHT]}`,
    backgroundColor: t.elevatedBg,
    borderColor: t.grid,
    textStyle: { color: t.ink, fontSize: 14 },
  },
  // borderWidth: 0 removes the default 1px grid box — leaves only L-shaped axes
  grid: { left: 110, right: 70, top: 90, bottom: 90, borderWidth: 0 },
  xAxis: {
    type: "value",
    scale: true,
    name: HEIGHT,
    nameLocation: "middle",
    nameGap: 52,
    nameTextStyle: { color: t.inkSoft, fontSize: 16, fontWeight: "normal" },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { lineStyle: { color: t.inkSoft } },
    splitLine: { lineStyle: { color: t.grid } },
  },
  yAxis: {
    type: "value",
    scale: true,
    name: WEIGHT,
    nameLocation: "middle",
    nameRotate: 90,
    nameGap: 68,
    nameTextStyle: { color: t.inkSoft, fontSize: 16, fontWeight: "normal" },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { lineStyle: { color: t.inkSoft } },
    splitLine: { lineStyle: { color: t.grid } },
  },
  dataset: { source: data },
  series: [
    {
      type: "scatter",
      encode: { x: HEIGHT, y: WEIGHT },
      symbolSize: 14,
      itemStyle: {
        color: t.palette[0],
        opacity: 0.65,
        borderColor: t.pageBg,
        borderWidth: 1,
      },
      emphasis: { scale: 1.4, itemStyle: { opacity: 1, borderWidth: 2 } },
      blur: { itemStyle: { opacity: 0.25 } },
    },
  ],
});
