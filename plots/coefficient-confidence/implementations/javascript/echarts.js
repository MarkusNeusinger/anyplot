// anyplot.ai
// coefficient-confidence: Coefficient Plot with Confidence Intervals
// Library: echarts 6.1.0 | JavaScript 22.24.0
// Quality: pending | Updated: 2027-01-02

const t = window.ANYPLOT_TOKENS;

// Constants
const NULL_VALUE = 0; // the null hypothesis: an interval that spans it is not significant
const SIGNIFICANT_LABEL = "Significant";
const NOT_SIGNIFICANT_LABEL = "Not significant";

// Columns: set these to your data's column names
const VARIABLE = "Variable"; // role: variable
const COEFFICIENT = "Coefficient Estimate (percentage points)"; // role: coefficient
const CI_LOWER = "CI lower"; // role: ci_lower
const CI_UPPER = "CI upper"; // role: ci_upper
const SIGNIFICANT = "Significant"; // role: significant

// Data: replace this block with your own records, one object per row
// Predictors of weekly e-commerce conversion rate (percentage-point effect),
// ordered by absolute coefficient magnitude, descending.
const data = [
  { [VARIABLE]: "Mobile Optimization Score", [COEFFICIENT]: 4.8, [CI_LOWER]: 2.1, [CI_UPPER]: 7.5, [SIGNIFICANT]: true },
  { [VARIABLE]: "Checkout Steps", [COEFFICIENT]: -3.9, [CI_LOWER]: -6.4, [CI_UPPER]: -1.4, [SIGNIFICANT]: true },
  { [VARIABLE]: "Free Shipping Offer", [COEFFICIENT]: 3.2, [CI_LOWER]: 0.9, [CI_UPPER]: 5.5, [SIGNIFICANT]: true },
  { [VARIABLE]: "Page Load Time (seconds)", [COEFFICIENT]: -2.7, [CI_LOWER]: -5.0, [CI_UPPER]: -0.4, [SIGNIFICANT]: true },
  { [VARIABLE]: "Popup Ads", [COEFFICIENT]: -2.1, [CI_LOWER]: -4.6, [CI_UPPER]: 0.4, [SIGNIFICANT]: false },
  { [VARIABLE]: "Product Reviews (per 100)", [COEFFICIENT]: 1.8, [CI_LOWER]: -0.3, [CI_UPPER]: 3.9, [SIGNIFICANT]: false },
  { [VARIABLE]: "Live Chat Support", [COEFFICIENT]: 1.5, [CI_LOWER]: -0.8, [CI_UPPER]: 3.8, [SIGNIFICANT]: false },
  { [VARIABLE]: "Email Campaign Frequency", [COEFFICIENT]: 1.1, [CI_LOWER]: -1.2, [CI_UPPER]: 3.4, [SIGNIFICANT]: false },
  { [VARIABLE]: "Search Bar Prominence", [COEFFICIENT]: 0.6, [CI_LOWER]: -1.7, [CI_UPPER]: 2.9, [SIGNIFICANT]: false },
  { [VARIABLE]: "Loyalty Points Program", [COEFFICIENT]: 0.3, [CI_LOWER]: -2.0, [CI_UPPER]: 2.6, [SIGNIFICANT]: false },
];

// Plot: reads only data and the constants above
const rows = data
  .map((d, i) => ({ idx: i, estimate: d[COEFFICIENT], lower: d[CI_LOWER], upper: d[CI_UPPER], significant: d[SIGNIFICANT] }))
  .filter((r) => r.estimate != null && r.lower != null && r.upper != null);
const categories = data.map((d) => d[VARIABLE]);
const significantRows = rows.filter((r) => r.significant);
const notSignificantRows = rows.filter((r) => !r.significant);
// Fixed symmetric axis in steps of 3, so hiding a group never rescales it or moves the zero line
const axisBound = Math.ceil(Math.max(...rows.map((r) => Math.max(Math.abs(r.lower), Math.abs(r.upper)))) / 3) * 3;

// Custom-series renderer for horizontal confidence-interval whiskers
function whiskerRenderItem(color, lineWidth) {
  return function (params, api) {
    const categoryIndex = api.value(0);
    const low = api.coord([api.value(1), categoryIndex]);
    const high = api.coord([api.value(2), categoryIndex]);
    const capHalf = 9;
    const style = { stroke: color, lineWidth };
    return {
      type: "group",
      children: [
        { type: "line", shape: { x1: low[0], y1: low[1] - capHalf, x2: low[0], y2: low[1] + capHalf }, style },
        { type: "line", shape: { x1: high[0], y1: high[1] - capHalf, x2: high[0], y2: high[1] + capHalf }, style },
        { type: "line", shape: { x1: low[0], y1: low[1], x2: high[0], y2: high[1] }, style },
      ],
    };
  };
}

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "Website Conversion Drivers · coefficient-confidence · javascript · echarts · anyplot.ai",
    left: "center",
    top: 30,
    textStyle: { color: t.ink, fontSize: 17, fontWeight: 500 },
  },
  tooltip: {
    trigger: "item",
    formatter: (p) => {
      const d = data[p.value[1]];
      return `${d[VARIABLE]}<br/>${COEFFICIENT}: ${d[COEFFICIENT]}<br/>95% CI: ${d[CI_LOWER]} to ${d[CI_UPPER]}`;
    },
  },
  legend: {
    data: [SIGNIFICANT_LABEL, NOT_SIGNIFICANT_LABEL],
    icon: "circle",
    top: 90,
    itemWidth: 16,
    itemHeight: 16,
    textStyle: { color: t.inkSoft, fontSize: 15 },
  },
  grid: { left: 60, right: 90, top: 150, bottom: 100, containLabel: true },
  xAxis: {
    type: "value",
    min: -axisBound,
    max: axisBound,
    interval: 3,
    name: COEFFICIENT,
    nameLocation: "center",
    nameGap: 42,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { lineStyle: { color: t.grid } },
  },
  yAxis: {
    type: "category",
    data: categories,
    inverse: true,
    axisLabel: { color: t.inkSoft, fontSize: 15 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: false },
  },
  // Whisker series share their group's name, so one legend click toggles points and intervals together.
  // The scatter comes first in each pair so the legend key takes its color.
  series: [
    {
      name: SIGNIFICANT_LABEL,
      type: "scatter",
      symbolSize: 18,
      itemStyle: { color: t.palette[0], opacity: 1 },
      data: significantRows.map((r) => [r.estimate, r.idx]),
      z: 3,
    },
    {
      name: SIGNIFICANT_LABEL,
      type: "custom",
      silent: true,
      renderItem: whiskerRenderItem(t.palette[0], 2.5),
      encode: { x: [1, 2], y: 0 },
      data: significantRows.map((r) => [r.idx, r.lower, r.upper]),
      z: 2,
    },
    {
      name: NOT_SIGNIFICANT_LABEL,
      type: "scatter",
      symbolSize: 18,
      itemStyle: { color: t.inkSoft, opacity: 1 },
      data: notSignificantRows.map((r) => [r.estimate, r.idx]),
      z: 3,
    },
    {
      name: NOT_SIGNIFICANT_LABEL,
      type: "custom",
      silent: true,
      renderItem: whiskerRenderItem(t.inkSoft, 1.5),
      encode: { x: [1, 2], y: 0 },
      data: notSignificantRows.map((r) => [r.idx, r.lower, r.upper]),
      z: 2,
    },
    {
      // Unnamed and outside the legend, so the zero line stays whatever the legend hides
      type: "scatter",
      silent: true,
      data: [],
      markLine: {
        silent: true,
        symbol: "none",
        label: { show: false },
        lineStyle: { color: t.ink, type: "dashed", width: 1.5 },
        data: [{ xAxis: NULL_VALUE }],
      },
    },
  ],
});
