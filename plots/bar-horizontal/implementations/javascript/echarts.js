// anyplot.ai
// bar-horizontal: Horizontal Bar Chart
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const REASON = "Reason for choosing the subscription"; // role: category
const SHARE = "Respondents citing this reason (%)"; // role: value

// Data: survey of reasons customers cited for choosing a software subscription
// (n=500, multi-select, so shares don't sum to 100), sorted descending for ranking
const data = [
  { [REASON]: "Ease of use and onboarding", [SHARE]: 68 },
  { [REASON]: "Price and value for money", [SHARE]: 61 },
  { [REASON]: "Customer support quality", [SHARE]: 54 },
  { [REASON]: "Integration with existing tools", [SHARE]: 47 },
  { [REASON]: "Feature completeness", [SHARE]: 41 },
  { [REASON]: "Data security and compliance", [SHARE]: 35 },
  { [REASON]: "Recommendation from a colleague", [SHARE]: 24 },
  { [REASON]: "Brand reputation", [SHARE]: 18 },
];

// Plot: reads only data and the constants above
const values = data.map((d) => d[SHARE]).filter((v) => v != null);
const topValue = Math.max(...values);

// The top-ranked reason keeps full-strength brand green and a bold value label as
// the focal point; the rest are softened so the ranking reads at a glance.
const barData = data.map((d) => ({
  value: d[SHARE],
  itemStyle: {
    borderRadius: [0, 4, 4, 0],
    color: d[SHARE] === topValue ? t.palette[0] : `${t.palette[0]}99`,
  },
  label: d[SHARE] === topValue ? { fontWeight: 700 } : undefined,
}));

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "bar-horizontal · javascript · echarts · anyplot.ai",
    left: "center",
    textStyle: { color: t.ink, fontSize: 26, fontWeight: 500 },
  },
  grid: { left: 24, right: 90, top: 90, bottom: 70, containLabel: true },
  xAxis: {
    type: "value",
    name: SHARE,
    nameLocation: "middle",
    nameGap: 40,
    nameTextStyle: { color: t.inkSoft, fontSize: 16 },
    max: Math.ceil(topValue / 10) * 10 + 10,
    axisLabel: { color: t.inkSoft, fontSize: 14, formatter: "{value}%" },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { lineStyle: { color: t.grid } },
  },
  yAxis: {
    type: "category",
    data: data.map((d) => d[REASON]),
    inverse: true,
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: false },
  },
  series: [
    {
      type: "bar",
      name: SHARE,
      data: barData,
      barCategoryGap: "35%",
      label: {
        show: true,
        position: "right",
        formatter: "{c}%",
        color: t.ink,
        fontSize: 14,
      },
      // An auto-computed average markLine gives an at-a-glance benchmark.
      markLine: {
        silent: true,
        symbol: "none",
        lineStyle: { color: t.inkSoft, type: "dashed", width: 1.5 },
        label: { formatter: "Avg {c}%", color: t.inkSoft, fontSize: 14, position: "insideEndTop" },
        data: [{ type: "average", name: "Average" }],
      },
    },
  ],
});
