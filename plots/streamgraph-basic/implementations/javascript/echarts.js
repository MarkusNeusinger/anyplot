// anyplot.ai
// streamgraph-basic: Basic Stream Graph
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const MONTH = "Month"; // role: time
const GENRE = "Genre"; // role: category
const HOURS = "Streaming hours (thousands)"; // role: value

// Data: monthly streaming hours by music genre, Jan 2024 - Dec 2025
// (per-genre seasonal wave plus a linear trend, deterministic)
const waves = {
  Pop: { base: 42, amp: 8, period: 12, phase: 0, trend: -0.3 },
  "Hip-Hop": { base: 28, amp: 10, period: 8, phase: 3, trend: 0.5 },
  Rock: { base: 35, amp: 6, period: 12, phase: 6, trend: -0.05 },
  Electronic: { base: 18, amp: 9, period: 6, phase: 1, trend: 0.6 },
  Jazz: { base: 12, amp: 4, period: 12, phase: 9, trend: 0.05 },
};
const data = Array.from({ length: 24 }, (_, i) => i).flatMap((i) =>
  Object.entries(waves).map(([genre, p]) => {
    const month = `${2024 + Math.floor(i / 12)}-${String((i % 12) + 1).padStart(2, "0")}-01`;
    const seasonal = p.amp * Math.sin((2 * Math.PI * (i + p.phase)) / p.period);
    return { [MONTH]: month, [GENRE]: genre, [HOURS]: Math.max(2, Math.round(p.base + seasonal + p.trend * i)) };
  }),
);

// Plot: reads only data and the constants above
const genres = [...new Set(data.map((d) => d[GENRE]))];
const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  useUTC: true,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "streamgraph-basic · javascript · echarts · anyplot.ai",
    left: "center",
    top: 30,
    textStyle: { color: t.ink, fontSize: 22 },
    subtext: `Layer thickness: ${HOURS}`,
    subtextStyle: { color: t.ink, fontSize: 16 },
    itemGap: 10,
  },
  tooltip: {
    trigger: "item",
    confine: true,
    formatter: (p) => `${p.value[2]}<br/>${HOURS}: ${p.value[1]}`,
  },
  legend: {
    data: genres,
    top: 115,
    textStyle: { color: t.ink, fontSize: 16 },
    itemWidth: 22,
    itemHeight: 14,
  },
  singleAxis: {
    type: "time",
    top: 170,
    bottom: 120,
    left: 90,
    right: 90,
    name: MONTH,
    nameLocation: "middle",
    nameGap: 55,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { lineStyle: { color: t.inkSoft } },
    splitLine: { show: true, lineStyle: { color: t.grid } },
  },
  series: [
    {
      type: "themeRiver",
      emphasis: { disabled: true },
      label: { show: false },
      data: data
        .filter((d) => d[MONTH] != null)
        .map((d) => [new Date(d[MONTH]).getTime(), d[HOURS], d[GENRE]]),
    },
  ],
});
