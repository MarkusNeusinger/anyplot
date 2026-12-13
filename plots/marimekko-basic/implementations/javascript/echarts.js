// anyplot.ai
// marimekko-basic: Basic Marimekko Chart
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const REGION = "Region"; // role: x_category
const PRODUCT = "Product line"; // role: y_category
const REVENUE = "Revenue ($M)"; // role: value

// Data: quarterly revenue ($M) by region (column width) and product line
// (stacked segment height)
const data = [
  { [REGION]: "North America", [PRODUCT]: "Software", [REVENUE]: 420 },
  { [REGION]: "North America", [PRODUCT]: "Hardware", [REVENUE]: 180 },
  { [REGION]: "North America", [PRODUCT]: "Services", [REVENUE]: 260 },
  { [REGION]: "North America", [PRODUCT]: "Consulting", [REVENUE]: 90 },
  { [REGION]: "Europe", [PRODUCT]: "Software", [REVENUE]: 310 },
  { [REGION]: "Europe", [PRODUCT]: "Hardware", [REVENUE]: 140 },
  { [REGION]: "Europe", [PRODUCT]: "Services", [REVENUE]: 200 },
  { [REGION]: "Europe", [PRODUCT]: "Consulting", [REVENUE]: 70 },
  { [REGION]: "Asia Pacific", [PRODUCT]: "Software", [REVENUE]: 260 },
  { [REGION]: "Asia Pacific", [PRODUCT]: "Hardware", [REVENUE]: 310 },
  { [REGION]: "Asia Pacific", [PRODUCT]: "Services", [REVENUE]: 150 },
  { [REGION]: "Asia Pacific", [PRODUCT]: "Consulting", [REVENUE]: 40 },
  { [REGION]: "Latin America", [PRODUCT]: "Software", [REVENUE]: 90 },
  { [REGION]: "Latin America", [PRODUCT]: "Hardware", [REVENUE]: 60 },
  { [REGION]: "Latin America", [PRODUCT]: "Services", [REVENUE]: 70 },
  { [REGION]: "Latin America", [PRODUCT]: "Consulting", [REVENUE]: 20 },
  { [REGION]: "Middle East & Africa", [PRODUCT]: "Software", [REVENUE]: 60 },
  { [REGION]: "Middle East & Africa", [PRODUCT]: "Hardware", [REVENUE]: 40 },
  { [REGION]: "Middle East & Africa", [PRODUCT]: "Services", [REVENUE]: 50 },
  { [REGION]: "Middle East & Africa", [PRODUCT]: "Consulting", [REVENUE]: 15 },
];

// Plot: reads only data and the constants above
const regionNames = [...new Set(data.map((d) => d[REGION]))];
const products = [...new Set(data.map((d) => d[PRODUCT]))];
const regions = regionNames.map((name) => ({
  name,
  values: products.map((p) => data.find((d) => d[REGION] === name && d[PRODUCT] === p)?.[REVENUE] ?? 0),
}));
// Segment label ink: white reads well on the brand green and blue slots, but
// the lighter lavender and ochre slots fall below 3:1 against white, so those
// get a fixed dark ink (fill colors are identical across themes).
const labelTextColor = products.map((_, i) => (i % 2 === 0 ? "#FFFFFF" : "#1A1A17"));

const regionTotals = regions.map((r) => r.values.reduce((a, b) => a + b, 0));
const grandTotal = regionTotals.reduce((a, b) => a + b, 0);

// Column x-extents on a 0..grandTotal axis, so column width is proportional to its total
const regionStarts = regionTotals.map((_, i) => regionTotals.slice(0, i).reduce((a, b) => a + b, 0));

// One custom series per product line: [x0, x1, y0, y1, value, share]
const productSeries = products.map((product, pi) => ({
  type: "custom",
  name: product,
  clip: false,
  renderItem: (params, api) => {
    const [x0, x1, y0, y1] = [0, 1, 2, 3].map((k) => api.value(k));
    const topLeft = api.coord([x0, y1]);
    const bottomRight = api.coord([x1, y0]);
    const gap = 4;
    const width = bottomRight[0] - topLeft[0] - 2 * gap;
    const height = bottomRight[1] - topLeft[1];
    const children = [
      {
        type: "rect",
        shape: { x: topLeft[0] + gap, y: topLeft[1], width, height },
        style: api.style({ stroke: t.pageBg, lineWidth: 2 }),
      },
    ];
    if (height > 58) {
      children.push({
        type: "text",
        style: {
          text: `$${api.value(4)}M`,
          x: topLeft[0] + gap + width / 2,
          y: topLeft[1] + height / 2,
          fill: labelTextColor[pi],
          fontSize: 16,
          fontWeight: "bold",
          align: "center",
          verticalAlign: "middle",
        },
      });
    }
    return { type: "group", children };
  },
  data: regions.map((region, ri) => {
    const below = region.values.slice(0, pi).reduce((a, b) => a + b, 0);
    const value = region.values[pi];
    const total = regionTotals[ri];
    return [
      regionStarts[ri],
      regionStarts[ri] + total,
      (below / total) * 100,
      ((below + value) / total) * 100,
      value,
      value / total,
    ];
  }),
}));

// Column captions (region name under each column, bold total above it), kept out of the legend
const captionSeries = {
  type: "custom",
  name: "Region totals",
  silent: true,
  clip: false,
  renderItem: (params, api) => {
    const xMid = api.value(0);
    const bottom = api.coord([xMid, 0]);
    const top = api.coord([xMid, 100]);
    return {
      type: "group",
      children: [
        {
          type: "text",
          x: bottom[0],
          y: bottom[1] + 16,
          rotation: Math.PI / 7,
          style: { text: regionNames[params.dataIndex], fill: t.inkSoft, fontSize: 15, align: "right", verticalAlign: "top" },
        },
        {
          type: "text",
          x: top[0],
          y: top[1] - 12,
          style: {
            text: `$${api.value(1)}M`,
            fill: t.ink,
            fontSize: 15,
            fontWeight: "bold",
            align: "center",
            verticalAlign: "bottom",
          },
        },
      ],
    };
  },
  data: regions.map((region, ri) => [regionStarts[ri] + regionTotals[ri] / 2, regionTotals[ri]]),
};

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  color: t.palette,
  title: {
    text: "marimekko-basic · javascript · echarts · anyplot.ai",
    left: "center",
    top: 20,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: "medium" },
  },
  legend: {
    data: products,
    top: 80,
    itemWidth: 22,
    itemHeight: 16,
    itemGap: 36,
    textStyle: { color: t.ink, fontSize: 16 },
  },
  grid: { left: 110, right: 50, top: 160, bottom: 110 },
  xAxis: { type: "value", min: 0, max: grandTotal, show: false },
  yAxis: {
    type: "value",
    min: 0,
    max: 100,
    interval: 25,
    name: "Share of Column Revenue",
    nameLocation: "middle",
    nameGap: 62,
    nameTextStyle: { color: t.inkSoft, fontSize: 15 },
    axisLabel: { color: t.inkSoft, fontSize: 14, formatter: "{value}%" },
    axisLine: { show: true, lineStyle: { color: t.inkSoft, width: 1.5 } },
    axisTick: { show: true, lineStyle: { color: t.inkSoft, width: 1.5 } },
    splitLine: { show: false },
  },
  tooltip: {
    trigger: "item",
    backgroundColor: t.elevatedBg,
    borderColor: t.inkSoft,
    textStyle: { color: t.ink },
    formatter: (params) => {
      const [, , , , value, share] = params.value;
      const regionName = regionNames[params.dataIndex];
      return `<b>${regionName} · ${params.seriesName}</b><br/>$${value}M &middot; ${(share * 100).toFixed(1)}% of column`;
    },
  },
  series: [...productSeries, captionSeries],
});
