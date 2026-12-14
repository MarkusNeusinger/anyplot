// anyplot.ai
// shap-waterfall: SHAP Waterfall Plot for Feature Attribution
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const FEATURE = "Feature"; // role: feature
const SHAP_VALUE = "SHAP value"; // role: shap_value
const BASE_VALUE = "Base value"; // role: base_value

// Data: replace this block with your own records, one object per row
// Credit-scoring model explaining one applicant's predicted default probability.
const data = [
  { [FEATURE]: "Credit Score", [SHAP_VALUE]: -0.22, [BASE_VALUE]: 0.32 },
  { [FEATURE]: "Recent Late Payments", [SHAP_VALUE]: 0.15, [BASE_VALUE]: 0.32 },
  { [FEATURE]: "Debt-to-Income Ratio", [SHAP_VALUE]: 0.11, [BASE_VALUE]: 0.32 },
  { [FEATURE]: "Credit Utilization", [SHAP_VALUE]: 0.08, [BASE_VALUE]: 0.32 },
  { [FEATURE]: "Income", [SHAP_VALUE]: -0.06, [BASE_VALUE]: 0.32 },
  { [FEATURE]: "Employment Length", [SHAP_VALUE]: -0.04, [BASE_VALUE]: 0.32 },
  { [FEATURE]: "Loan Amount", [SHAP_VALUE]: 0.03, [BASE_VALUE]: 0.32 },
  { [FEATURE]: "Number of Open Accounts", [SHAP_VALUE]: 0.02, [BASE_VALUE]: 0.32 },
  { [FEATURE]: "Age", [SHAP_VALUE]: -0.015, [BASE_VALUE]: 0.32 },
  { [FEATURE]: "Existing Loans", [SHAP_VALUE]: 0.01, [BASE_VALUE]: 0.32 },
];

// Plot: reads only data and the constants above
const baseValue = data[0][BASE_VALUE];
const finalValue = baseValue + data.reduce((sum, d) => sum + d[SHAP_VALUE], 0);

// Smallest |SHAP| first so the largest contribution sits nearest the top,
// right below the final-prediction bar (categories plot bottom-to-top).
const orderedFeatures = [...data].sort((a, b) => Math.abs(a[SHAP_VALUE]) - Math.abs(b[SHAP_VALUE]));

// Build the cumulative waterfall: each row knows the invisible "placeholder"
// offset it stacks on top of, its own visible bar length, and the running
// total once it has been applied (used to draw the connecting flow line).
const rows = [
  {
    name: BASE_VALUE,
    placeholder: 0,
    value: baseValue,
    after: baseValue,
    kind: "anchor",
    label: `Base: ${baseValue.toFixed(3)}`,
  },
];
let running = baseValue;
orderedFeatures.forEach((d) => {
  const shap = d[SHAP_VALUE];
  const start = running;
  const end = running + shap;
  rows.push({
    name: d[FEATURE],
    placeholder: Math.min(start, end),
    value: Math.abs(shap),
    after: end,
    kind: shap >= 0 ? "increase" : "decrease",
    label: `${shap >= 0 ? "+" : "−"}${Math.abs(shap).toFixed(3)}`,
  });
  running = end;
});
rows.push({
  name: "Final prediction",
  placeholder: 0,
  value: finalValue,
  after: finalValue,
  kind: "anchor",
  label: `Final: ${finalValue.toFixed(3)}`,
});

const categories = rows.map((r) => r.name);
const placeholderData = rows.map((r) => r.placeholder);
const increaseData = rows.map((r) => (r.kind === "increase" ? r.value : "-"));
const decreaseData = rows.map((r) => (r.kind === "decrease" ? r.value : "-"));
const anchorData = rows.map((r) => (r.kind === "anchor" ? r.value : "-"));
// Connector segments: one vertical dash per gap between neighbouring bars, at the running total.
const flowData = rows.slice(0, -1).map((r, i) => [r.after, i]);
const BAR_WIDTH = 34;

// Headroom right of the longest bar keeps its value label inside the axis.
const peak = Math.max(...rows.map((r) => r.placeholder + r.value));
const axisMax = Math.ceil((peak + 0.05) / 0.1) * 0.1;

const barLabel = {
  show: true,
  position: "right",
  color: t.inkSoft,
  fontSize: 14,
  formatter: (params) => rows[params.dataIndex].label,
};

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: "shap-waterfall · javascript · echarts · anyplot.ai",
    left: "center",
    top: 18,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: 500 },
  },
  legend: {
    data: ["Increases prediction", "Decreases prediction", "Base / final value"],
    top: 60,
    left: "center",
    itemWidth: 16,
    itemHeight: 16,
    textStyle: { color: t.ink, fontSize: 15 },
  },
  grid: { left: 40, right: 60, top: 125, bottom: 70, containLabel: true },
  xAxis: {
    type: "value",
    max: axisMax,
    name: "Predicted default probability",
    nameLocation: "middle",
    nameGap: 40,
    nameTextStyle: { color: t.inkSoft, fontSize: 14 },
    axisLabel: { color: t.inkSoft, fontSize: 14, formatter: (v) => v.toFixed(2) },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { lineStyle: { color: t.grid } },
  },
  yAxis: {
    type: "category",
    data: categories,
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: false },
  },
  series: [
    {
      name: "placeholder",
      type: "bar",
      stack: "flow",
      silent: true,
      barWidth: BAR_WIDTH,
      itemStyle: { color: "transparent" },
      data: placeholderData,
      tooltip: { show: false },
    },
    {
      name: "Increases prediction",
      type: "bar",
      stack: "flow",
      barWidth: BAR_WIDTH,
      itemStyle: { color: t.palette[4] },
      label: barLabel,
      data: increaseData,
    },
    {
      name: "Decreases prediction",
      type: "bar",
      stack: "flow",
      barWidth: BAR_WIDTH,
      itemStyle: { color: t.palette[2] },
      label: barLabel,
      data: decreaseData,
    },
    {
      name: "Base / final value",
      type: "bar",
      stack: "flow",
      barWidth: BAR_WIDTH,
      itemStyle: { color: t.ink, opacity: 0.85 },
      label: barLabel,
      data: anchorData,
    },
    {
      name: "flow",
      type: "custom",
      data: flowData,
      silent: true,
      z: 3,
      tooltip: { show: false },
      renderItem: (params, api) => {
        const from = api.coord([api.value(0), api.value(1)]);
        const to = api.coord([api.value(0), api.value(1) + 1]);
        return {
          type: "line",
          shape: { x1: from[0], y1: from[1] - BAR_WIDTH / 2, x2: to[0], y2: to[1] + BAR_WIDTH / 2 },
          style: { stroke: t.inkSoft, lineWidth: 1.5, lineDash: [5, 4], opacity: 0.7 },
        };
      },
    },
  ],
});
