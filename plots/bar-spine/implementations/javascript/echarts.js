// anyplot.ai
// bar-spine: Spine Plot for Two-Variable Proportions
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;

// Constants
// Status colors by meaning (Imprint semantic exception: red = bad, amber =
// warning, green = good); any other fill category falls back to the palette.
const SEMANTIC_COLOR = { Churned: t.palette[4], "At Risk": t.amber, Retained: t.palette[0] };
// Segment labels sit on fills that never change between themes, so their colors
// are fixed too (t.ink / t.pageBg flip per theme and would invert the contrast).
const LABEL_LIGHT = "#FAF8F1";
const LABEL_DARK = "#1A1A17";

// Columns: set these to your data's column names
const TIER = "Subscription tier"; // role: x_category
const STATUS = "Customer status"; // role: fill_category
const CUSTOMERS = "Customers"; // role: count

// Data: replace this block with your own records, one object per row.
// Customer counts by subscription tier and churn status. Bar width encodes
// each tier's share of all customers; segment height encodes the status share
// within that tier.
const data = [
  { [TIER]: "Free", [STATUS]: "Churned", [CUSTOMERS]: 320 },
  { [TIER]: "Free", [STATUS]: "At Risk", [CUSTOMERS]: 200 },
  { [TIER]: "Free", [STATUS]: "Retained", [CUSTOMERS]: 280 },
  { [TIER]: "Basic", [STATUS]: "Churned", [CUSTOMERS]: 100 },
  { [TIER]: "Basic", [STATUS]: "At Risk", [CUSTOMERS]: 150 },
  { [TIER]: "Basic", [STATUS]: "Retained", [CUSTOMERS]: 250 },
  { [TIER]: "Premium", [STATUS]: "Churned", [CUSTOMERS]: 30 },
  { [TIER]: "Premium", [STATUS]: "At Risk", [CUSTOMERS]: 60 },
  { [TIER]: "Premium", [STATUS]: "Retained", [CUSTOMERS]: 210 },
  { [TIER]: "Enterprise", [STATUS]: "Churned", [CUSTOMERS]: 8 },
  { [TIER]: "Enterprise", [STATUS]: "At Risk", [CUSTOMERS]: 22 },
  { [TIER]: "Enterprise", [STATUS]: "Retained", [CUSTOMERS]: 120 },
];

// Plot: reads only data and the constants above
// Tier and status order is the data's order of appearance.
const rows = data.filter((d) => d[CUSTOMERS] != null && d[CUSTOMERS] > 0);
const tiers = [...new Set(rows.map((d) => d[TIER]))];
const statuses = [...new Set(rows.map((d) => d[STATUS]))];
const statusColor = Object.fromEntries(statuses.map((s, i) => [s, SEMANTIC_COLOR[s] ?? t.palette[i]]));

// Relative luminance picks the label color per fill; the mid-tone green gets a
// heavier weight so its light label stays clear (~3:1 contrast).
const luminance = (hex) => {
  const lin = (k) => {
    const c = parseInt(hex.slice(1 + 2 * k, 3 + 2 * k), 16) / 255;
    return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
  };
  return 0.2126 * lin(0) + 0.7152 * lin(1) + 0.0722 * lin(2);
};
const statusTextColor = Object.fromEntries(statuses.map((s) => [s, luminance(statusColor[s]) > 0.4 ? LABEL_DARK : LABEL_LIGHT]));
const statusLabelWeight = Object.fromEntries(
  statuses.map((s) => [s, statusTextColor[s] === LABEL_LIGHT && luminance(statusColor[s]) > 0.2 ? 700 : 500])
);

const totals = tiers.map((tier) => rows.filter((d) => d[TIER] === tier).reduce((sum, d) => sum + d[CUSTOMERS], 0));
const grandTotal = totals.reduce((sum, total) => sum + total, 0);

let cursorX = 0;
const tierMeta = [];
const segments = [];
tiers.forEach((tier, i) => {
  const width = (totals[i] / grandTotal) * 100;
  const x0 = cursorX;
  const x1 = cursorX + width;
  cursorX = x1;
  tierMeta.push({ name: tier, x0, x1 });

  let cursorY = 0;
  statuses.forEach((status) => {
    const count = rows.filter((d) => d[TIER] === tier && d[STATUS] === status).reduce((sum, d) => sum + d[CUSTOMERS], 0);
    if (count === 0) return;
    const pct = (count / totals[i]) * 100;
    const y0 = cursorY;
    const y1 = cursorY + pct;
    cursorY = y1;
    segments.push({ x0, x1, y0, y1, count, pct, tier, status });
  });
});

// Custom-series renderer for variable-width stacked segments
function segmentRenderItem(params, api) {
  const seg = segments[api.value(0)];
  const p1 = api.coord([seg.x0, seg.y0]);
  const p2 = api.coord([seg.x1, seg.y1]);
  const rectShape = echarts.graphic.clipRectByRect(
    { x: p1[0], y: p2[1], width: p2[0] - p1[0], height: p1[1] - p2[1] },
    { x: params.coordSys.x, y: params.coordSys.y, width: params.coordSys.width, height: params.coordSys.height }
  );
  if (!rectShape) return;
  const children = [
    // Thin seam: definition between segments without competing with the
    // gap-free, continuous-proportion-axis emphasis.
    { type: "rect", shape: rectShape, style: { fill: statusColor[seg.status], stroke: t.pageBg, lineWidth: 1 } },
  ];
  if (rectShape.width > 70 && rectShape.height > 40) {
    children.push({
      type: "text",
      x: rectShape.x + rectShape.width / 2,
      y: rectShape.y + rectShape.height / 2,
      style: {
        text: `${Math.round(seg.pct)}%`,
        fill: statusTextColor[seg.status],
        fontSize: 14,
        fontWeight: statusLabelWeight[seg.status],
        align: "center",
        verticalAlign: "middle",
      },
    });
  }
  return { type: "group", children };
}

// Custom-series renderer for centered tier labels below the axis
function tierLabelRenderItem(params, api) {
  const meta = tierMeta[params.dataIndex];
  const p = api.coord([(meta.x0 + meta.x1) / 2, 0]);
  return {
    type: "text",
    x: p[0],
    y: p[1] + 30,
    style: { text: meta.name, fill: t.inkSoft, fontSize: 14, align: "center", verticalAlign: "middle" },
  };
}

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: "bar-spine · javascript · echarts · anyplot.ai",
    subtext: "Bar width = tier size, segment height = churn-status share within tier",
    left: "center",
    top: 24,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: 500 },
    subtextStyle: { color: t.inkSoft, fontSize: 14 },
  },
  legend: {
    data: statuses,
    top: 96,
    left: "center",
    itemWidth: 16,
    itemHeight: 16,
    itemGap: 28,
    icon: "rect",
    textStyle: { color: t.inkSoft, fontSize: 14 },
  },
  grid: { left: 90, right: 50, top: 150, bottom: 110 },
  // Axis line, ticks and labels are hidden: the tier labels are drawn centered
  // under each variable-width bar by the custom series below.
  xAxis: {
    type: "value",
    min: 0,
    max: 100,
    name: TIER,
    nameLocation: "middle",
    nameGap: 60,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLine: { show: false },
    axisTick: { show: false },
    axisLabel: { show: false },
    splitLine: { show: false },
  },
  yAxis: {
    type: "value",
    min: 0,
    max: 100,
    name: "Share within tier (%)",
    nameLocation: "center",
    nameGap: 55,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14, formatter: "{value}%" },
    axisLine: { show: false },
    axisTick: { show: false },
    splitLine: { lineStyle: { color: t.grid } },
  },
  tooltip: {
    trigger: "item",
    formatter: (params) => {
      if (!statuses.includes(params.seriesName)) return "";
      const seg = segments[params.value[0]];
      return `${seg.tier} — ${seg.status}<br/>${seg.count} ${CUSTOMERS.toLowerCase()} (${seg.pct.toFixed(1)}%)`;
    },
  },
  series: [
    // One custom series per status, so the native legend names it.
    ...statuses.map((status) => ({
      type: "custom",
      name: status,
      renderItem: segmentRenderItem,
      itemStyle: { color: statusColor[status] },
      data: segments.flatMap((seg, i) => (seg.status === status ? [[i, seg.count]] : [])),
      z: 2,
    })),
    {
      type: "custom",
      name: "__tier_labels",
      silent: true,
      renderItem: tierLabelRenderItem,
      data: tierMeta.map(() => 0),
      z: 3,
    },
  ],
});
