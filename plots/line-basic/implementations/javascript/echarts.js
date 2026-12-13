// anyplot.ai
// line-basic: Basic Line Plot
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-06
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const DAY = "Date (2026)"; // role: x
const VISITORS = "Daily Unique Visitors"; // role: y

// Data: replace this block with your own records, one object per row (dates as ISO strings)
let seed = 42;
const rand = () => {
  seed = (seed * 1664525 + 1013904223) >>> 0;
  return seed / 4294967296;
};
let base = 1800;
const data = Array.from({ length: 90 }, (_, i) => {
  base += (rand() - 0.45) * 60 + 12;
  const weekly = 90 * Math.sin((i / 7) * 2 * Math.PI);
  return {
    [DAY]: new Date(Date.UTC(2026, 0, 1 + i)).toISOString().slice(0, 10),
    [VISITORS]: Math.round(base + weekly + (rand() - 0.5) * 80),
  };
});

// Plot: reads only data and the constants above
const chart = echarts.init(document.getElementById("container"));

// Option
chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  textStyle: { color: t.inkSoft, fontFamily: "Helvetica, Arial, sans-serif" },
  title: {
    text: "line-basic · javascript · echarts · anyplot.ai",
    left: "center",
    top: 28,
    textStyle: { color: t.ink, fontSize: 28, fontWeight: 500 },
  },
  grid: { left: 110, right: 80, top: 130, bottom: 100, containLabel: true },
  xAxis: {
    type: "category",
    data: data.map((d) => d[DAY]),
    boundaryGap: false,
    name: DAY,
    nameLocation: "middle",
    nameGap: 50,
    nameTextStyle: { color: t.ink, fontSize: 20 },
    axisLabel: {
      color: t.inkSoft,
      fontSize: 16,
      interval: 13,
      margin: 16,
      formatter: (v) => v.slice(5),
    },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: false },
  },
  yAxis: {
    type: "value",
    name: VISITORS,
    nameLocation: "middle",
    nameGap: 80,
    nameTextStyle: { color: t.ink, fontSize: 20 },
    scale: true,
    axisLabel: {
      color: t.inkSoft,
      fontSize: 16,
      margin: 16,
      formatter: (v) => v.toLocaleString("en-US"),
    },
    axisLine: { show: false },
    axisTick: { show: false },
    splitLine: { lineStyle: { color: t.grid, width: 1 } },
  },
  series: [
    {
      type: "line",
      data: data.map((d) => d[VISITORS]),
      showSymbol: false,
      lineStyle: { color: t.palette[0], width: 3.5 },
      itemStyle: { color: t.palette[0] },
      emphasis: { focus: "series" },
    },
  ],
});

chart.on("finished", () => {
  window.__anyplotReady = true;
});
