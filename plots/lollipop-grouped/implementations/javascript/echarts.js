// anyplot.ai
// lollipop-grouped: Grouped Lollipop Chart
// Library: echarts 6.1.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-02

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const REGION = "Region"; // role: category
const PRODUCT = "Product line"; // role: series
const REVENUE = "Revenue ($M)"; // role: value

// Data: replace this block with your own records, one row per category and series
const data = [
  { [REGION]: "North America", [PRODUCT]: "Hardware", [REVENUE]: 42 },
  { [REGION]: "North America", [PRODUCT]: "Software", [REVENUE]: 68 },
  { [REGION]: "North America", [PRODUCT]: "Services", [REVENUE]: 35 },
  { [REGION]: "Asia Pacific", [PRODUCT]: "Hardware", [REVENUE]: 38 },
  { [REGION]: "Asia Pacific", [PRODUCT]: "Software", [REVENUE]: 61 },
  { [REGION]: "Asia Pacific", [PRODUCT]: "Services", [REVENUE]: 22 },
  { [REGION]: "Europe", [PRODUCT]: "Hardware", [REVENUE]: 31 },
  { [REGION]: "Europe", [PRODUCT]: "Software", [REVENUE]: 54 },
  { [REGION]: "Europe", [PRODUCT]: "Services", [REVENUE]: 29 },
  { [REGION]: "Latin America", [PRODUCT]: "Hardware", [REVENUE]: 18 },
  { [REGION]: "Latin America", [PRODUCT]: "Software", [REVENUE]: 24 },
  { [REGION]: "Latin America", [PRODUCT]: "Services", [REVENUE]: 12 },
  { [REGION]: "Middle East & Africa", [PRODUCT]: "Hardware", [REVENUE]: 14 },
  { [REGION]: "Middle East & Africa", [PRODUCT]: "Software", [REVENUE]: 19 },
  { [REGION]: "Middle East & Africa", [PRODUCT]: "Services", [REVENUE]: 9 },
];

// Plot: reads only data and the constants above
const seriesNames = [...new Set(data.map((d) => d[PRODUCT]))];
const totalOf = (region) =>
  data.filter((d) => d[REGION] === region).reduce((sum, d) => sum + (d[REVENUE] ?? 0), 0);
// Categories sorted by total revenue, largest first
const categories = [...new Set(data.map((d) => d[REGION]))].sort((a, b) => totalOf(b) - totalOf(a));

// ECharts has no built-in lollipop series; a "custom" series drawing a thin
// stem + circular head per point is the native way to build one. Each series
// gets a small offset within its category band so a group sits side by side.
const GROUP_RATIO = 0.62;
const DOT_RADIUS = 15;
const STEM_WIDTH = 4;

function renderLollipop(params, api) {
  const seriesIndex = params.seriesIndex;
  const value = api.value(1);
  if (value == null) return null;
  const start = api.coord([0, api.value(0)]);
  const end = api.coord([value, api.value(0)]);
  const step = (api.size([0, 1])[1] * GROUP_RATIO) / seriesNames.length;
  const offset = (seriesIndex - (seriesNames.length - 1) / 2) * step;
  const color = t.palette[seriesIndex];
  return {
    type: "group",
    children: [
      {
        type: "line",
        shape: { x1: start[0], y1: start[1] + offset, x2: end[0], y2: end[1] + offset },
        style: { stroke: color, lineWidth: STEM_WIDTH },
      },
      {
        type: "circle",
        shape: { cx: end[0], cy: end[1] + offset, r: DOT_RADIUS },
        style: { fill: color, stroke: t.pageBg, lineWidth: 2 },
      },
    ],
  };
}

const series = seriesNames.map((name) => ({
  name,
  type: "custom",
  renderItem: renderLollipop,
  encode: { x: 1, y: 0 },
  data: categories.map((region, categoryIndex) => [
    categoryIndex,
    data.find((d) => d[REGION] === region && d[PRODUCT] === name)?.[REVENUE] ?? null,
  ]),
  z: 2,
}));

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "lollipop-grouped · javascript · echarts · anyplot.ai",
    left: "center",
    top: 20,
    textStyle: { color: t.ink, fontSize: 22 },
  },
  legend: {
    data: seriesNames,
    top: 74,
    left: "center",
    itemWidth: 18,
    itemHeight: 12,
    textStyle: { color: t.ink, fontSize: 16 },
  },
  tooltip: {
    trigger: "item",
    backgroundColor: t.elevatedBg,
    borderColor: t.grid,
    textStyle: { color: t.ink },
    formatter: (p) => `${p.seriesName} — ${categories[p.value[0]]}<br/>$${p.value[1]}M`,
  },
  grid: { left: 280, right: 90, top: 150, bottom: 80 },
  xAxis: {
    type: "value",
    name: REVENUE,
    nameLocation: "center",
    nameGap: 40,
    nameTextStyle: { color: t.inkSoft, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { lineStyle: { color: t.grid } },
  },
  yAxis: {
    type: "category",
    data: categories,
    inverse: true,
    axisLabel: { color: t.inkSoft, fontSize: 16 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: false },
  },
  series,
});
