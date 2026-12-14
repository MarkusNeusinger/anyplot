// anyplot.ai
// rug-basic: Basic Rug Plot
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const LATENCY = "Response Time (ms)"; // role: values

// Data: replace this block with your own records, one object per row
let seed = 42;
function lcg() {
  seed = (seed * 1103515245 + 12345) & 0x7fffffff;
  return seed / 0x7fffffff;
}
function randNormal(mean, std) {
  const u1 = lcg() || 1e-9;
  const u2 = lcg();
  const z = Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
  return mean + z * std;
}
const rows = (n, mean, std) =>
  Array.from({ length: n }, () => ({ [LATENCY]: randNormal(mean, std) }));
const data = [
  ...rows(140, 18, 3),
  ...rows(70, 42, 6),
  ...rows(70, 88, 8),
  ...rows(90, 230, 55),
];

// Plot: reads only data and the constants above
const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "rug-basic · javascript · echarts · anyplot.ai",
    left: "center",
    textStyle: { color: t.ink, fontSize: 28, fontWeight: 500 },
  },
  grid: { left: 80, right: 60, top: 110, bottom: 90 },
  xAxis: {
    type: "value",
    name: LATENCY,
    nameLocation: "middle",
    nameGap: 45,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    min: 0,
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { show: true, onZero: false, lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { lineStyle: { color: t.grid } },
  },
  yAxis: { type: "value", min: 0, max: 1, show: false, splitLine: { show: false } },
  series: [
    {
      type: "scatter",
      data: data.map((d) => [d[LATENCY], 0]),
      symbol: "rect",
      symbolSize: [3, 60],
      symbolOffset: [0, -30],
      itemStyle: { color: t.palette[0], opacity: 0.6 },
    },
  ],
});
