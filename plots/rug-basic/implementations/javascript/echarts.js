// anyplot.ai
// rug-basic: Basic Rug Plot
// Library: echarts 6.1.0 | JavaScript 22.23.1
// Quality: pending | Created: 2026-07-25

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const TIER = "Cache tier";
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
const rows = (tier, n, mean, std) =>
  Array.from({ length: n }, () => ({
    [TIER]: tier,
    [LATENCY]: randNormal(mean, std),
  }));
const data = [
  ...rows("Edge Cache Hit", 140, 18, 3),
  ...rows("Regional Cache", 70, 42, 6),
  ...rows("Regional Cache", 70, 88, 8),
  ...rows("Cold Start", 90, 230, 55),
];

// Plot: reads only data and the constants above
const tiers = [...new Set(data.map((d) => d[TIER]))];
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
  grid: { left: 190, right: 60, top: 110, bottom: 90 },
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
  yAxis: {
    type: "category",
    data: tiers,
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { show: true, lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: false },
  },
  series: tiers.map((tier, i) => ({
    name: tier,
    type: "scatter",
    data: data.filter((d) => d[TIER] === tier).map((d) => [d[LATENCY], i]),
    symbol: "rect",
    symbolSize: [3, 130],
    itemStyle: { color: t.palette[i], opacity: 0.5 },
  })),
});
