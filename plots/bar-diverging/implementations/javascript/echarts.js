// anyplot.ai
// bar-diverging: Diverging Bar Chart
// Library: echarts 6.1.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-08-18

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const FEATURE = "Product feature";  // role: category
const SCORE = "Net Promoter Score";  // role: value

// Data: Net Promoter Score by product feature
const data = [
  { [FEATURE]: "Technical Reliability", [SCORE]: -41 },
  { [FEATURE]: "Shipping & Delivery", [SCORE]: -26 },
  { [FEATURE]: "Return Policy", [SCORE]: -18 },
  { [FEATURE]: "Packaging", [SCORE]: -11 },
  { [FEATURE]: "Price Value", [SCORE]: -4 },
  { [FEATURE]: "Checkout Experience", [SCORE]: 8 },
  { [FEATURE]: "Customer Support", [SCORE]: 15 },
  { [FEATURE]: "Website Navigation", [SCORE]: 21 },
  { [FEATURE]: "Loyalty Program", [SCORE]: 38 },
  { [FEATURE]: "Product Quality", [SCORE]: 44 },
  { [FEATURE]: "Mobile App Experience", [SCORE]: 52 },
];

// Plot: sorted ascending so the highest score renders at the top
// (echarts draws category index 0 at the bottom).
const rows = [...data].sort((a, b) => a[SCORE] - b[SCORE]);
const features = rows.map((d) => d[FEATURE]);
const positiveData = rows.map((d) => (d[SCORE] >= 0 ? d[SCORE] : null));
const negativeData = rows.map((d) => (d[SCORE] < 0 ? d[SCORE] : null));
const limit = Math.ceil(Math.max(...rows.map((d) => Math.abs(d[SCORE]))) / 20) * 20;

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: "bar-diverging · javascript · echarts · anyplot.ai",
    left: "center",
    textStyle: { color: t.ink, fontSize: 22 },
  },
  legend: {
    data: ["Positive", "Negative"],
    top: 74,
    left: "center",
    textStyle: { color: t.ink, fontSize: 16 },
    itemWidth: 20,
    itemHeight: 12,
  },
  grid: { left: 40, right: 70, top: 150, bottom: 90, containLabel: true },
  xAxis: {
    type: "value",
    min: -limit,
    max: limit,
    name: SCORE,
    nameLocation: "middle",
    nameGap: 44,
    nameTextStyle: { color: t.inkSoft, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { lineStyle: { color: t.grid } },
  },
  yAxis: {
    type: "category",
    data: features,
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { show: false },
  },
  series: [
    {
      name: "Positive",
      type: "bar",
      stack: "score",
      barCategoryGap: "35%",
      itemStyle: { color: t.palette[0] },
      label: {
        show: true,
        position: "right",
        color: t.ink,
        fontSize: 14,
        formatter: (params) => `+${params.value}`,
      },
      markLine: {
        symbol: "none",
        silent: true,
        animation: false,
        lineStyle: { color: t.ink, width: 1.5, type: "solid" },
        label: { show: false },
        data: [{ xAxis: 0 }],
      },
      data: positiveData,
    },
    {
      name: "Negative",
      type: "bar",
      stack: "score",
      itemStyle: { color: t.palette[4] },
      label: {
        show: true,
        position: "left",
        color: t.ink,
        fontSize: 14,
        formatter: (params) => `${params.value}`,
      },
      data: negativeData,
    },
  ],
});
