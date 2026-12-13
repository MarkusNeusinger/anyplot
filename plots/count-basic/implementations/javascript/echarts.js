// anyplot.ai
// count-basic: Basic Count Plot
// Library: echarts 6.1.0 | JavaScript 22.23.1
// Quality: pending | Created: 2026-08-11

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const LANGUAGE = "Primary Language"; // role: category

// Data: raw, uncounted observations, one survey response per row
function lcg(seed) {
  let state = seed;
  return () => {
    state = (state * 1664525 + 1013904223) % 4294967296;
    return state / 4294967296;
  };
}
const rand = lcg(42);
const languages = ["JavaScript", "Python", "Java", "TypeScript", "Go", "Rust", "C++"];
const shares = [0.26, 0.24, 0.16, 0.14, 0.09, 0.07, 0.04];
const data = Array.from({ length: 600 }, () => {
  const r = rand();
  let cumulative = 0;
  const j = shares.findIndex((s) => (cumulative += s) > r);
  return { [LANGUAGE]: languages[j === -1 ? languages.length - 1 : j] };
});

// Plot: count occurrences per category, sorted by descending frequency
const counts = {};
for (const d of data) counts[d[LANGUAGE]] = (counts[d[LANGUAGE]] || 0) + 1;
const ranked = Object.entries(counts).sort((a, b) => b[1] - a[1]);
const categories = ranked.map(([name]) => name);
const frequencies = ranked.map(([, count]) => count);
const total = data.length;

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "count-basic · javascript · echarts · anyplot.ai",
    subtext: `${total} survey responses, ranked by frequency`,
    left: "center",
    textStyle: { color: t.ink, fontSize: 22, fontWeight: 500 },
    subtextStyle: { color: t.inkSoft, fontSize: 14 },
    itemGap: 10,
  },
  tooltip: {
    trigger: "axis",
    axisPointer: { type: "shadow" },
    formatter: (params) => {
      const p = params[0];
      const pct = ((p.value / total) * 100).toFixed(1);
      return `${p.name}<br/>${p.value} responses (${pct}%)`;
    },
  },
  grid: { left: 90, right: 60, top: 130, bottom: 80 },
  xAxis: {
    type: "category",
    data: categories,
    name: LANGUAGE,
    nameLocation: "middle",
    nameGap: 40,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: false },
  },
  yAxis: {
    type: "value",
    name: "Number of Responses",
    nameLocation: "middle",
    nameGap: 55,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { show: false },
    axisTick: { show: false },
    splitLine: { lineStyle: { color: t.grid } },
  },
  series: [
    {
      type: "bar",
      data: frequencies,
      barWidth: "60%",
      itemStyle: { color: t.palette[0], borderRadius: [6, 6, 0, 0] },
      label: {
        show: true,
        position: "top",
        color: t.ink,
        fontSize: 14,
        formatter: (p) => `${p.value} (${((p.value / total) * 100).toFixed(1)}%)`,
      },
    },
  ],
});
