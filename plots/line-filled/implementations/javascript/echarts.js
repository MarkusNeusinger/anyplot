// anyplot.ai
// line-filled: Filled Line Plot
// Library: echarts 6.1.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-05

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const MONTH = "Month"; // role: x
const SESSIONS = "Sessions (thousands)"; // role: y

// Data: monthly website traffic over two years (seeded, deterministic)
const monthNames = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const makeLcg = (seed) => {
  let state = seed;
  return () => {
    state = (state * 1664525 + 1013904223) % 4294967296;
    return state / 4294967296;
  };
};
const rand = makeLcg(42);
const data = Array.from({ length: 24 }, (_, i) => {
  const seasonal = 12 * Math.sin((i / 12) * Math.PI * 2 - Math.PI / 2);
  const trend = i * 0.9;
  const noise = (rand() - 0.5) * 6;
  return {
    [MONTH]: monthNames[i % 12],
    [SESSIONS]: Math.round(Math.max(40 + trend + seasonal + noise, 5) * 10) / 10,
  };
});

// Plot
const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "Website Traffic · line-filled · javascript · echarts · anyplot.ai",
    left: "center",
    top: 30,
    textStyle: { color: t.ink, fontSize: 28, fontWeight: 500 },
  },
  grid: { left: 90, right: 60, top: 110, bottom: 80 },
  xAxis: {
    type: "category",
    data: data.map((d) => d[MONTH]),
    boundaryGap: false,
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: false },
  },
  yAxis: {
    type: "value",
    name: SESSIONS,
    nameLocation: "middle",
    nameGap: 60,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { show: false },
    axisTick: { show: false },
    splitLine: { lineStyle: { color: t.grid } },
  },
  series: [
    {
      type: "line",
      data: data.map((d) => d[SESSIONS]),
      showSymbol: false,
      lineStyle: { width: 3.5, color: t.palette[0] },
      areaStyle: {
        color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
          { offset: 0, color: "rgba(0, 158, 115, 0.4)" },
          { offset: 1, color: "rgba(0, 158, 115, 0.02)" },
        ]),
      },
      markPoint: {
        symbolSize: 50,
        itemStyle: { color: t.palette[0] },
        label: { color: t.pageBg, fontSize: 12, fontWeight: 600 },
        data: [{ type: "max", name: "Peak" }],
      },
    },
  ],
});
