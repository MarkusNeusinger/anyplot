// anyplot.ai
// bullet-basic: Basic Bullet Chart
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;
const isDark = window.ANYPLOT_THEME === "dark";

// Columns: set these to your data's column names
const LABEL = "Metric";  // role: label
const ACTUAL = "Actual (attainment score, %)";  // role: actual
const TARGET = "Target (attainment score, %)";  // role: target
const RANGES = ["Poor up to", "Satisfactory up to", "Good up to"];  // role: range_
const [RANGE_1, RANGE_2, RANGE_3] = RANGES;

// Data: replace this block with your own records, one object per row
// Quarterly KPI dashboard, every metric expressed as an attainment score (%)
// so the bullets share one common scale.
const data = [
  { [LABEL]: "Revenue Growth", [ACTUAL]: 82, [TARGET]: 90, [RANGE_1]: 50, [RANGE_2]: 75, [RANGE_3]: 100 },
  { [LABEL]: "Customer Retention", [ACTUAL]: 91, [TARGET]: 85, [RANGE_1]: 50, [RANGE_2]: 75, [RANGE_3]: 100 },
  { [LABEL]: "NPS Score", [ACTUAL]: 68, [TARGET]: 75, [RANGE_1]: 50, [RANGE_2]: 75, [RANGE_3]: 100 },
  { [LABEL]: "On-Time Delivery", [ACTUAL]: 95, [TARGET]: 90, [RANGE_1]: 50, [RANGE_2]: 75, [RANGE_3]: 100 },
];

// Plot: reads only data and the constants above
const labels = data.map((d) => d[LABEL]);
const scaleMax = Math.max(...data.flatMap((d) => [d[RANGE_3], d[ACTUAL], d[TARGET]]).filter((v) => v != null));
const bands = [
  { name: RANGE_1, values: data.map((d) => d[RANGE_1]) },
  { name: RANGE_2, values: data.map((d) => d[RANGE_2] - d[RANGE_1]) },
  { name: RANGE_3, values: data.map((d) => d[RANGE_3] - d[RANGE_2]) },
];

// Grayscale bands need a higher opacity floor in dark theme, or the lightest
// band nearly disappears against the near-black page background.
const bandOpacity = isDark ? [0.3, 0.2, 0.14] : [0.22, 0.13, 0.06];
const bandLabels = ["Poor", "Satisfactory", "Good"];

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: "Quarterly KPI Dashboard · bullet-basic · javascript · echarts · anyplot.ai",
    left: "center",
    top: 24,
    textStyle: { color: t.ink, fontSize: 30, fontWeight: 500 },
  },
  legend: {
    top: 84,
    left: "center",
    data: [...bandLabels, "Actual", "Target"],
    itemWidth: 16,
    itemHeight: 16,
    textStyle: { color: t.inkSoft, fontSize: 16 },
  },
  grid: { left: 210, right: 90, top: 150, bottom: 110 },
  xAxis: {
    type: "value",
    min: 0,
    max: scaleMax,
    name: "Attainment score (%)",
    nameLocation: "middle",
    nameGap: 40,
    nameTextStyle: { color: t.ink, fontSize: 18 },
    axisLabel: { color: t.inkSoft, fontSize: 16, formatter: "{value}%" },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { lineStyle: { color: t.grid } },
  },
  yAxis: [
    {
      type: "category",
      data: labels,
      inverse: true,
      axisLabel: { color: t.ink, fontSize: 16 },
      axisLine: { lineStyle: { color: t.inkSoft } },
      axisTick: { show: false },
      splitLine: { show: false },
    },
    // Hidden twin axis: puts the narrow Actual bar on its own slot, centered in the bands
    { type: "category", data: labels, inverse: true, show: false },
  ],
  series: [
    ...bands.map((band, i) => ({
      name: bandLabels[i],
      type: "bar",
      stack: "range",
      barWidth: "55%",
      silent: true,
      data: band.values,
      itemStyle: { color: t.ink, opacity: bandOpacity[i] },
      z: 1,
    })),
    {
      name: "Actual",
      type: "bar",
      barWidth: "22%",
      yAxisIndex: 1,
      data: data.map((d) => d[ACTUAL]),
      itemStyle: { color: t.palette[0] },
      label: {
        show: true,
        position: "right",
        color: t.ink,
        fontSize: 16,
        formatter: (p) => `${p.value}%`,
      },
      z: 2,
    },
    {
      name: "Target",
      type: "scatter",
      symbol: "rect",
      symbolSize: [6, 95],
      data: data.map((d, i) => [d[TARGET], i]),
      itemStyle: { color: t.ink },
      z: 3,
    },
  ],
});
