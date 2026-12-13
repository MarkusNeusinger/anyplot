// anyplot.ai
// marimekko-basic: Basic Marimekko Chart
// Library: echarts 6.1.0 | JavaScript 22.23.1
// Quality: pending | Created: 2026-07-24
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;
const size = window.ANYPLOT_SIZE;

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
// Segment label text color: white reads well on the brand green and blue
// slots, but the lighter lavender and ochre slots fall below the WCAG AA
// large-text 3:1 minimum against white — those get a fixed dark ink label
// (the fill colors are identical across themes, so it does not follow t.ink).
const labelTextColor = products.map((_, i) => (i % 2 === 0 ? "#FFFFFF" : "#1A1A17"));

const regionTotals = regions.map((r) => r.values.reduce((a, b) => a + b, 0));
const grandTotal = regionTotals.reduce((a, b) => a + b, 0);

// --- Layout geometry (CSS px within the mount) -------------------------------
const marginLeft = 110;
const marginRight = 50;
const marginTop = 160;
const marginBottom = 110;
const plotWidth = size.width - marginLeft - marginRight;
const plotHeight = size.height - marginTop - marginBottom;
const columnGap = 8;

const measureCtx = document.createElement("canvas").getContext("2d");
function textWidth(text, font) {
  measureCtx.font = font;
  return measureCtx.measureText(text).width;
}

// --- Build segment rectangles + per-column metadata --------------------------
const rects = [];
const columns = [];
let xCursor = marginLeft;

regions.forEach((region, ri) => {
  const total = regionTotals[ri];
  const columnWidth = (total / grandTotal) * plotWidth;
  const innerWidth = Math.max(columnWidth - columnGap, 1);
  let yCursor = marginTop + plotHeight;

  region.values.forEach((value, pi) => {
    const share = value / total;
    const segHeight = share * plotHeight;
    const rectY = yCursor - segHeight;
    rects.push({
      // [x, y, w, h, labelText, showLabel, labelColor, regionName, productName, value, share]
      value: [
        xCursor,
        rectY,
        innerWidth,
        segHeight,
        `$${value}M`,
        segHeight > 58 ? 1 : 0,
        labelTextColor[pi],
        region.name,
        products[pi],
        value,
        share,
      ],
      itemStyle: { color: t.palette[pi] },
    });
    yCursor = rectY;
  });

  columns.push({ x: xCursor + innerWidth / 2, name: region.name, total });
  xCursor += columnWidth;
});

// --- Graphic overlay: left percentage scale, legend, column labels ----------
const graphicElements = [];

// Vertical axis line + percentage ticks/labels
graphicElements.push({
  type: "line",
  shape: { x1: marginLeft, y1: marginTop, x2: marginLeft, y2: marginTop + plotHeight },
  style: { stroke: t.inkSoft, lineWidth: 1.5 },
  silent: true,
});
[0, 25, 50, 75, 100].forEach((pct) => {
  const y = marginTop + plotHeight * (1 - pct / 100);
  graphicElements.push({
    type: "line",
    shape: { x1: marginLeft - 8, y1: y, x2: marginLeft, y2: y },
    style: { stroke: t.inkSoft, lineWidth: 1.5 },
    silent: true,
  });
  graphicElements.push({
    type: "text",
    x: marginLeft - 14,
    y,
    style: { text: `${pct}%`, fill: t.inkSoft, fontSize: 14, align: "right", verticalAlign: "middle" },
    silent: true,
  });
});
graphicElements.push({
  type: "text",
  x: 34,
  y: marginTop + plotHeight / 2,
  rotation: -Math.PI / 2,
  style: { text: "Share of Column Revenue", fill: t.inkSoft, fontSize: 15, align: "center" },
  silent: true,
});

// Column labels (region name, rotated to fit narrow columns) + total above bar
columns.forEach((c) => {
  graphicElements.push({
    type: "text",
    x: c.x,
    y: marginTop + plotHeight + 16,
    rotation: Math.PI / 7,
    style: { text: c.name, fill: t.inkSoft, fontSize: 15, align: "right", verticalAlign: "top" },
    silent: true,
  });
  graphicElements.push({
    type: "text",
    x: c.x,
    y: marginTop - 18,
    style: {
      text: `$${c.total}M`,
      fill: t.ink,
      fontSize: 15,
      fontWeight: "bold",
      align: "center",
      verticalAlign: "bottom",
    },
    silent: true,
  });
});

// Manual legend (one swatch per stacked product line, above the plot area)
const legendFont = "13px sans-serif";
const swatchSize = 16;
const swatchGap = 8;
const itemGap = 36;
const legendItemWidths = products.map((name) => swatchSize + swatchGap + textWidth(name, legendFont) + itemGap);
const legendTotalWidth = legendItemWidths.reduce((a, b) => a + b, 0) - itemGap;
let legendX = size.width / 2 - legendTotalWidth / 2;
const legendY = 100;

products.forEach((name, pi) => {
  graphicElements.push({
    type: "rect",
    x: legendX,
    y: legendY,
    shape: { x: 0, y: 0, width: swatchSize, height: swatchSize, r: 3 },
    style: { fill: t.palette[pi] },
    silent: true,
  });
  graphicElements.push({
    type: "text",
    x: legendX + swatchSize + swatchGap,
    y: legendY + swatchSize / 2,
    style: { text: name, fill: t.ink, fontSize: 16, align: "left", verticalAlign: "middle" },
    silent: true,
  });
  legendX += legendItemWidths[pi];
});

// --- Chart ------------------------------------------------------------------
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
  graphic: graphicElements,
  tooltip: {
    trigger: "item",
    backgroundColor: t.elevatedBg,
    borderColor: t.inkSoft,
    textStyle: { color: t.ink },
    formatter: (params) => {
      const [, , , , , , , regionName, productName, value, share] = params.value;
      return `<b>${regionName} · ${productName}</b><br/>$${value}M &middot; ${(share * 100).toFixed(1)}% of column`;
    },
  },
  series: [
    {
      type: "custom",
      coordinateSystem: null,
      clip: false,
      renderItem: (params, api) => {
        const x = api.value(0);
        const y = api.value(1);
        const w = api.value(2);
        const h = api.value(3);
        const labelText = api.value(4);
        const showLabel = api.value(5) === 1;
        const labelColor = api.value(6);
        const children = [
          {
            type: "rect",
            shape: { x, y, width: w, height: h },
            style: api.style({ stroke: t.pageBg, lineWidth: 2 }),
          },
        ];
        if (showLabel) {
          children.push({
            type: "text",
            style: {
              text: labelText,
              x: x + w / 2,
              y: y + h / 2,
              fill: labelColor,
              fontSize: 16,
              fontWeight: "bold",
              align: "center",
              verticalAlign: "middle",
            },
          });
        }
        return { type: "group", children };
      },
      data: rects,
    },
  ],
});
