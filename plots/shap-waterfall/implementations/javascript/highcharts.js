// anyplot.ai
// shap-waterfall: SHAP Waterfall Plot for Feature Attribution
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const FEATURE = "Feature"; // role: feature
const SHAP = "SHAP value"; // role: shap_value
const BASE = "Base value"; // role: base_value

// Data: credit-risk model, SHAP contributions to one applicant's predicted default
// probability, ordered by absolute magnitude. base_value is E[f(x)], the mean
// prediction across the training data, repeated on each row.
const data = [
  { [FEATURE]: "Credit Score", [SHAP]: -0.086, [BASE]: 0.18 },
  { [FEATURE]: "Debt-to-Income Ratio", [SHAP]: 0.052, [BASE]: 0.18 },
  { [FEATURE]: "Payment History", [SHAP]: -0.041, [BASE]: 0.18 },
  { [FEATURE]: "Credit Utilization", [SHAP]: 0.033, [BASE]: 0.18 },
  { [FEATURE]: "Annual Income", [SHAP]: -0.027, [BASE]: 0.18 },
  { [FEATURE]: "Recent Credit Inquiries", [SHAP]: 0.021, [BASE]: 0.18 },
  { [FEATURE]: "Loan Amount", [SHAP]: 0.018, [BASE]: 0.18 },
  { [FEATURE]: "Employment Length", [SHAP]: -0.014, [BASE]: 0.18 },
  { [FEATURE]: "Number of Open Accounts", [SHAP]: 0.011, [BASE]: 0.18 },
  { [FEATURE]: "Age of Credit History", [SHAP]: -0.009, [BASE]: 0.18 },
];

// Plot: reads only data and the constants above
const baseValue = data[0][BASE];
const features = data.map((d) => d[FEATURE]);
let running = baseValue;
const segments = data.map((d) => {
  const start = running;
  const end = start + d[SHAP];
  running = end;
  return { low: Math.min(start, end), high: Math.max(start, end), start, end, shap: d[SHAP] };
});
const finalValue = running;

const positiveColor = t.palette[4]; // matte red — pushes predicted risk up
const negativeColor = t.palette[2]; // blue — pushes predicted risk down
const pointPadding = 0.15;

// --- Chart -------------------------------------------------------------------
const chart = Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "bar",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    spacingRight: 40,
  },
  credits: { enabled: false },
  title: {
    text: "shap-waterfall · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  xAxis: {
    categories: features,
    reversed: true,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineWidth: 0,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  yAxis: {
    title: {
      text: "Predicted Default Probability (model output)",
      style: { color: t.inkSoft, fontSize: "16px" },
    },
    gridLineColor: t.grid,
    labels: {
      style: { color: t.inkSoft, fontSize: "14px" },
      formatter() {
        return `${Math.round(this.value * 100)}%`;
      },
    },
    min: Math.floor(Math.min(...segments.map((s) => s.low)) * 100 - 1) / 100,
    tickInterval: 0.01,
    plotLines: [
      {
        value: baseValue,
        color: t.inkSoft,
        width: 1.5,
        dashStyle: "Dash",
        zIndex: 5,
        label: {
          text: `Base value: ${(baseValue * 100).toFixed(1)}%`,
          style: { color: t.inkSoft, fontSize: "14px" },
          rotation: 0,
          y: -8,
          align: "right",
          x: -6,
        },
      },
      {
        value: finalValue,
        color: t.ink,
        width: 2,
        dashStyle: "Solid",
        zIndex: 5,
        label: {
          text: `Prediction: ${(finalValue * 100).toFixed(1)}%`,
          style: { color: t.ink, fontSize: "14px", fontWeight: "600" },
          rotation: 0,
          y: -8,
          align: "right",
        },
      },
    ],
  },
  legend: {
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  tooltip: {
    headerFormat: '<span style="font-size: 12px">{point.key}</span><br/>',
    pointFormat: "SHAP contribution: <b>{point.custom.shap:.3f}</b> (predicted default probability)",
  },
  plotOptions: {
    series: { animation: false, pointPadding, groupPadding: 0, stacking: "normal" },
    bar: { borderWidth: 0 },
  },
  series: [
    {
      // Highcharts stacks bar/column series in reverse declaration order (the
      // first series lands on TOP of the stack) — declare the visible segment
      // first so it occupies [low, high], and the invisible spacer last so it
      // occupies [0, low] and pushes the visible segment into position.
      name: "SHAP contribution",
      data: segments.map((s) => ({
        y: s.high - s.low,
        color: s.shap >= 0 ? positiveColor : negativeColor,
        custom: { shap: s.shap },
      })),
      showInLegend: false,
      dataLabels: {
        enabled: true,
        inside: false,
        crop: false,
        overflow: "allow",
        backgroundColor: t.pageBg,
        padding: 2,
        zIndex: 6,
        style: { color: t.ink, fontSize: "14px", fontWeight: "500", textOutline: "none" },
        formatter() {
          const pp = this.point.custom.shap * 100;
          return `${pp >= 0 ? "+" : ""}${pp.toFixed(1)} pp`;
        },
      },
    },
    {
      name: "base",
      data: segments.map((s) => s.low),
      color: "rgba(0,0,0,0)",
      enableMouseTracking: false,
      showInLegend: false,
      dataLabels: { enabled: false },
    },
    {
      name: "Increases risk",
      data: [],
      color: positiveColor,
      showInLegend: true,
    },
    {
      name: "Decreases risk",
      data: [],
      color: negativeColor,
      showInLegend: true,
    },
  ],
});

// --- Connector lines between cumulative segments -----------------------------
const catAxis = chart.xAxis[0];
const valAxis = chart.yAxis[0];
const half = 0.5 - pointPadding;
segments.slice(0, -1).forEach((seg, i) => {
  const xPixel = valAxis.toPixels(seg.end, false);
  const y1 = catAxis.toPixels(i + half, false);
  const y2 = catAxis.toPixels(i + 1 - half, false);
  chart.renderer
    .path(["M", xPixel, y1, "L", xPixel, y2])
    .attr({ stroke: t.inkSoft, "stroke-width": 1, dashstyle: "Dash", zIndex: 4 })
    .add();
});
