// anyplot.ai
// bar-feature-importance: Feature Importance Bar Chart
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const FEATURE = "Feature";  // role: feature
const IMPORTANCE = "Relative importance";  // role: importance
const STD = "Std across trees";  // role: std

// Data: replace this block with your own records, one object per row
// Gradient-boosting churn model — feature_importances_ + per-tree std
const data = [
  { [FEATURE]: "Contract Length", [IMPORTANCE]: 0.272, [STD]: 0.031 },
  { [FEATURE]: "Tenure Months", [IMPORTANCE]: 0.208, [STD]: 0.028 },
  { [FEATURE]: "Monthly Charges", [IMPORTANCE]: 0.134, [STD]: 0.022 },
  { [FEATURE]: "Support Tickets", [IMPORTANCE]: 0.099, [STD]: 0.019 },
  { [FEATURE]: "Payment Delay Days", [IMPORTANCE]: 0.076, [STD]: 0.016 },
  { [FEATURE]: "Total Charges", [IMPORTANCE]: 0.058, [STD]: 0.014 },
  { [FEATURE]: "Tech Support Access", [IMPORTANCE]: 0.042, [STD]: 0.011 },
  { [FEATURE]: "Internet Service Type", [IMPORTANCE]: 0.034, [STD]: 0.010 },
  { [FEATURE]: "Paperless Billing", [IMPORTANCE]: 0.027, [STD]: 0.009 },
  { [FEATURE]: "Dependents Count", [IMPORTANCE]: 0.020, [STD]: 0.008 },
  { [FEATURE]: "Senior Citizen", [IMPORTANCE]: 0.017, [STD]: 0.007 },
  { [FEATURE]: "Partner Status", [IMPORTANCE]: 0.013, [STD]: 0.006 },
];

// Plot: reads only data and the constants above
// Ascending order so the category axis (bottom-to-top) puts the top driver on top.
const rows = [...data].sort((a, b) => a[IMPORTANCE] - b[IMPORTANCE]);
const features = rows.map((d) => d[FEATURE]);
const importance = rows.map((d) => d[IMPORTANCE]);
const errorBarData = rows.map((d) => [d[FEATURE], d[IMPORTANCE] - d[STD], d[IMPORTANCE] + d[STD]]);

// Imprint sequential ramp (marks stops), sampled at 256 even steps for visualMap
const rampAt = (stops, v) => {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};
const ramp = Array.from({ length: 256 }, (_, k) => rampAt(t.seqMarks, k / 255));

// --- Init ---------------------------------------------------------------------
const chart = echarts.init(document.getElementById("container"));

// --- Error bar renderer (ECharts has no built-in error-bar series) ----------
// The precision label lives here, anchored past the high cap, so its position
// always clears the error bar regardless of how wide the std interval is.
function renderErrorBar(params, api) {
  const category = api.value(0);
  const centerValue = importance[params.dataIndex];
  const lowPoint = api.coord([api.value(1), category]);
  const highPoint = api.coord([api.value(2), category]);
  const capHalf = 7;
  const style = api.style({ stroke: t.ink, fill: undefined, lineWidth: 1.5 });
  // A page-colored halo under each stroke keeps the whisker visible on every bar color
  const halo = { stroke: t.pageBg, fill: undefined, lineWidth: 5 };
  const shapes = [
    { x1: lowPoint[0], y1: lowPoint[1], x2: highPoint[0], y2: highPoint[1] },
    { x1: lowPoint[0], y1: lowPoint[1] - capHalf, x2: lowPoint[0], y2: lowPoint[1] + capHalf },
    { x1: highPoint[0], y1: highPoint[1] - capHalf, x2: highPoint[0], y2: highPoint[1] + capHalf },
  ];
  return {
    type: "group",
    children: [
      ...shapes.map((shape) => ({ type: "line", shape, style: halo })),
      ...shapes.map((shape) => ({ type: "line", shape, style })),
      {
        type: "text",
        style: {
          x: highPoint[0] + 12,
          y: highPoint[1],
          text: `${(centerValue * 100).toFixed(1)}%`,
          fill: t.inkSoft,
          fontSize: 14,
          verticalAlign: "middle",
          align: "left",
        },
      },
    ],
  };
}

// --- Option -------------------------------------------------------------------
chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: "bar-feature-importance · javascript · echarts · anyplot.ai",
    left: "center",
    textStyle: { color: t.ink, fontSize: 22 },
  },
  tooltip: {
    trigger: "item",
    formatter: (p) => {
      const row = rows[p.dataIndex];
      return `${row[FEATURE]}<br/>${IMPORTANCE}: ${(row[IMPORTANCE] * 100).toFixed(1)}%<br/>${STD}: ${(row[STD] * 100).toFixed(1)}%`;
    },
  },
  grid: { left: 24, right: 150, top: 100, bottom: 130, containLabel: true },
  xAxis: {
    type: "value",
    name: IMPORTANCE,
    nameLocation: "middle",
    nameGap: 36,
    nameTextStyle: { color: t.inkSoft, fontSize: 14 },
    axisLabel: { color: t.inkSoft, fontSize: 14, formatter: (v) => `${Math.round(v * 100)}%` },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { lineStyle: { color: t.grid } },
  },
  yAxis: {
    type: "category",
    data: features,
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: false },
  },
  visualMap: {
    type: "continuous",
    dimension: 0,
    min: 0,
    max: Math.max(...importance) * 1.05,
    calculable: false,
    orient: "horizontal",
    left: "center",
    bottom: 24,
    // Under orient:"horizontal" ECharts swaps the usual meaning: itemHeight is
    // the bar's length, itemWidth its thickness — the reverse of "vertical".
    itemWidth: 14,
    itemHeight: 260,
    text: ["High", "Low"],
    formatter: (v) => `${(v * 100).toFixed(1)}%`,
    textStyle: { color: t.inkSoft, fontSize: 14 },
    inRange: { color: ramp },
  },
  series: [
    {
      type: "bar",
      data: importance,
      barWidth: "62%",
    },
    {
      type: "custom",
      renderItem: renderErrorBar,
      encode: { x: [1, 2], y: 0 },
      data: errorBarData,
      z: 10,
      silent: true,
    },
  ],
});

chart.on("finished", () => {
  window.__anyplotReady = true;
});
