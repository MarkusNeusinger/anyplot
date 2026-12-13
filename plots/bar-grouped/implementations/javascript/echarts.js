// anyplot.ai
// bar-grouped: Grouped Bar Chart
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const REGION = "Region"; // role: category
const PRODUCT_LINE = "Product line"; // role: group
const REVENUE = "Revenue ($K)"; // role: value

// Data: quarterly revenue ($K) by product line across regions.
// West flips the usual Electronics-leads rank order: an in-store apparel
// campaign put Apparel ahead of Electronics that quarter.
const data = [
  { [REGION]: "North", [PRODUCT_LINE]: "Electronics", [REVENUE]: 420 },
  { [REGION]: "South", [PRODUCT_LINE]: "Electronics", [REVENUE]: 380 },
  { [REGION]: "East", [PRODUCT_LINE]: "Electronics", [REVENUE]: 510 },
  { [REGION]: "West", [PRODUCT_LINE]: "Electronics", [REVENUE]: 340 },
  { [REGION]: "Central", [PRODUCT_LINE]: "Electronics", [REVENUE]: 390 },
  { [REGION]: "North", [PRODUCT_LINE]: "Apparel", [REVENUE]: 310 },
  { [REGION]: "South", [PRODUCT_LINE]: "Apparel", [REVENUE]: 340 },
  { [REGION]: "East", [PRODUCT_LINE]: "Apparel", [REVENUE]: 280 },
  { [REGION]: "West", [PRODUCT_LINE]: "Apparel", [REVENUE]: 460 },
  { [REGION]: "Central", [PRODUCT_LINE]: "Apparel", [REVENUE]: 260 },
  { [REGION]: "North", [PRODUCT_LINE]: "Home Goods", [REVENUE]: 180 },
  { [REGION]: "South", [PRODUCT_LINE]: "Home Goods", [REVENUE]: 210 },
  { [REGION]: "East", [PRODUCT_LINE]: "Home Goods", [REVENUE]: 195 },
  { [REGION]: "West", [PRODUCT_LINE]: "Home Goods", [REVENUE]: 220 },
  { [REGION]: "Central", [PRODUCT_LINE]: "Home Goods", [REVENUE]: 175 },
];

// Plot: reads only data and the constants above
const regionTotal = (r) => data.filter((d) => d[REGION] === r).reduce((sum, d) => sum + (d[REVENUE] ?? 0), 0);
const regions = [...new Set(data.map((d) => d[REGION]))].sort((a, b) => regionTotal(b) - regionTotal(a));
const productLines = [...new Set(data.map((d) => d[PRODUCT_LINE]))];
const values = data.map((d) => d[REVENUE]).filter((v) => v != null);
const overallAverage = values.reduce((sum, v) => sum + v, 0) / values.length;

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "bar-grouped · javascript · echarts · anyplot.ai",
    left: "center",
    top: 30,
    textStyle: { color: t.ink, fontSize: 22 },
  },
  legend: {
    data: productLines,
    top: 90,
    textStyle: { color: t.ink, fontSize: 16 },
    itemWidth: 18,
    itemHeight: 12,
  },
  tooltip: {
    trigger: "axis",
    axisPointer: { type: "shadow" },
    valueFormatter: (v) => `$${v}K`,
  },
  grid: { left: 110, right: 60, top: 160, bottom: 80 },
  xAxis: {
    type: "category",
    data: regions,
    name: REGION,
    nameLocation: "middle",
    nameGap: 45,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: false },
  },
  yAxis: {
    type: "value",
    name: REVENUE,
    nameLocation: "middle",
    nameGap: 70,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { show: false },
    axisTick: { show: false },
    splitLine: { lineStyle: { color: t.grid } },
  },
  series: productLines.map((name, i) => ({
    name,
    type: "bar",
    data: regions.map(
      (r) => data.find((d) => d[REGION] === r && d[PRODUCT_LINE] === name)?.[REVENUE] ?? null,
    ),
    itemStyle: {
      color: t.palette[i % t.palette.length],
      borderRadius: [4, 4, 0, 0],
      shadowBlur: 6,
      shadowColor: "rgba(0, 0, 0, 0.12)",
    },
    emphasis: { focus: "series" },
    barGap: "12%",
    barCategoryGap: "32%",
    ...(i === 0
      ? {
          markPoint: {
            symbol: "pin",
            symbolSize: 72,
            itemStyle: { color: t.palette[0] },
            label: { color: "#fff", fontSize: 11, fontWeight: 600, formatter: "${c}K" },
            data: [{ type: "max", name: "Peak" }],
          },
          markLine: {
            symbol: "none",
            lineStyle: { color: t.inkSoft, type: "dashed", width: 1.5 },
            label: {
              color: t.inkSoft,
              fontSize: 12,
              formatter: `Avg ${overallAverage.toFixed(0)}K`,
              position: "insideEndTop",
            },
            data: [{ yAxis: overallAverage, name: "Overall average" }],
          },
        }
      : {}),
  })),
});
