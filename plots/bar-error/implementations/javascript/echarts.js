// anyplot.ai
// bar-error: Bar Chart with Error Bars
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const TREATMENT = "Treatment"; // role: category
const YIELD = "Yield (kg per plot)"; // role: value
const SD = "Standard deviation (kg)"; // role: error

// Data: mean crop yield by fertilizer treatment (n = 30 plots each), ±1 standard deviation
const data = [
  { [TREATMENT]: "Control", [YIELD]: 18.4, [SD]: 2.1 },
  { [TREATMENT]: "Nitrogen", [YIELD]: 24.7, [SD]: 2.8 },
  { [TREATMENT]: "Phosphorus", [YIELD]: 21.3, [SD]: 2.4 },
  { [TREATMENT]: "Potassium", [YIELD]: 22.9, [SD]: 2.5 },
  { [TREATMENT]: "N+P+K", [YIELD]: 29.6, [SD]: 3.1 },
  { [TREATMENT]: "Compost", [YIELD]: 26.1, [SD]: 2.7 },
];

// Plot: reads only data and the constants above
const categories = data.map((d) => d[TREATMENT]);
const values = data.map((d) => d[YIELD]);
const whiskers = data.map((d, idx) => [idx, d[YIELD] - d[SD], d[YIELD] + d[SD]]);
const maxWithError = Math.max(...whiskers.map((w) => w[2]));

// Custom-series renderer for vertical error-bar whiskers with caps
function whiskerRenderItem(params, api) {
  const categoryIndex = api.value(0);
  const low = api.coord([categoryIndex, api.value(1)]);
  const high = api.coord([categoryIndex, api.value(2)]);
  const capHalf = 16;
  const style = { stroke: t.ink, lineWidth: 2.5 };
  return {
    type: "group",
    children: [
      { type: "line", shape: { x1: low[0] - capHalf, y1: low[1], x2: low[0] + capHalf, y2: low[1] }, style },
      { type: "line", shape: { x1: high[0] - capHalf, y1: high[1], x2: high[0] + capHalf, y2: high[1] }, style },
      { type: "line", shape: { x1: low[0], y1: low[1], x2: high[0], y2: high[1] }, style },
    ],
  };
}

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "bar-error · javascript · echarts · anyplot.ai",
    subtext: "Error bars represent ±1 standard deviation (n = 30 plots per treatment)",
    left: "center",
    top: 30,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: 500 },
    subtextStyle: { color: t.inkSoft, fontSize: 15 },
  },
  grid: { left: 90, right: 60, top: 160, bottom: 90, containLabel: true },
  xAxis: {
    type: "category",
    data: categories,
    name: TREATMENT,
    nameLocation: "center",
    nameGap: 48,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: false },
  },
  yAxis: {
    type: "value",
    min: 0,
    max: Math.ceil((maxWithError * 1.1) / 10) * 10,
    name: YIELD,
    nameLocation: "center",
    nameGap: 60,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { show: false },
    axisTick: { show: false },
    splitLine: { lineStyle: { color: t.grid } },
  },
  series: [
    {
      type: "bar",
      name: YIELD,
      barWidth: "48%",
      itemStyle: { color: t.palette[0] },
      data: values,
      z: 2,
      markLine: {
        symbol: "none",
        silent: true,
        label: {
          formatter: "Average: {c} kg",
          color: t.inkSoft,
          fontSize: 13,
          position: "insideStartTop",
        },
        lineStyle: { color: t.inkSoft, type: "dashed", width: 1.5 },
        data: [{ type: "average", name: "Average yield" }],
      },
    },
    {
      type: "custom",
      name: "__error_bars",
      silent: true,
      renderItem: whiskerRenderItem,
      encode: { x: 0, y: [1, 2] },
      data: whiskers,
      z: 3,
    },
  ],
});
