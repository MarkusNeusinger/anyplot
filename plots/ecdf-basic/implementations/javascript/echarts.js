// anyplot.ai
// ecdf-basic: Basic ECDF Plot
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Seeded LCG for reproducible in-browser data generation (no Math.random())
function lcg(seed) {
  let s = seed >>> 0;
  return () => {
    s = (s * 1664525 + 1013904223) >>> 0;
    return s / 0x100000000;
  };
}

// Columns: set these to your data's column names
const SCORE = "Exam Score";  // role: values

// Data: exam scores of 200 students in a university statistics course
const rng = lcg(42);
const data = Array.from({ length: 200 }, () => {
  // Box-Muller transform for a normal sample (mean 75, std 12)
  const u1 = Math.max(rng(), 1e-10);
  const u2 = rng();
  const z = Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
  // an exam score cannot exceed the 100-point maximum
  return { [SCORE]: +Math.min(100, 75 + 12 * z).toFixed(2) };
});

// Plot: reads only data and the constants above
const sorted = data.map((d) => d[SCORE]).filter((v) => v != null).sort((a, b) => a - b);
const n = sorted.length;
// The curve leaves 0 at the smallest observation and steps up by 1/n at each value
const points = [[sorted[0], 0], ...sorted.map((x, i) => [x, (i + 1) / n])];

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "ecdf-basic · javascript · echarts · anyplot.ai",
    left: "center",
    top: 20,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: "bold" },
  },
  tooltip: {
    trigger: "axis",
    formatter: (params) => `${SCORE}: ${params[0].value[0].toFixed(1)}<br/>Proportion: ${(params[0].value[1] * 100).toFixed(1)}%`,
  },
  grid: { left: 100, right: 80, top: 90, bottom: 85 },
  xAxis: {
    type: "value",
    name: SCORE,
    nameLocation: "center",
    nameGap: 48,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { lineStyle: { color: t.grid } },
    // limits on multiples of the tick interval, so the ticks are evenly spaced
    interval: 10,
    min: Math.floor(sorted[0] / 10) * 10,
    max: Math.ceil(sorted[n - 1] / 10) * 10,
  },
  yAxis: {
    type: "value",
    name: "Cumulative Proportion",
    nameLocation: "center",
    nameGap: 60,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14, formatter: (v) => v.toFixed(1) },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { lineStyle: { color: t.grid } },
    min: 0,
    max: 1,
  },
  series: [
    {
      type: "line",
      step: "end",
      data: points,
      lineStyle: { color: t.palette[0], width: 3 },
      itemStyle: { color: t.palette[0] },
      showSymbol: false,
    },
  ],
});
