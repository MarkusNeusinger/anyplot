// anyplot.ai
// bar-feature-importance: Feature Importance Bar Chart
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-02

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const FEATURE = "Feature"; // role: feature
const IMPORTANCE = "Relative importance"; // role: importance

// Data: feature importances from a gradient-boosted tree model predicting loan
// default risk (like sklearn's `.feature_importances_`, which sums to 1)
const data = [
  { [FEATURE]: "Credit score", [IMPORTANCE]: 0.238 },
  { [FEATURE]: "Debt-to-income ratio", [IMPORTANCE]: 0.164 },
  { [FEATURE]: "Annual income", [IMPORTANCE]: 0.142 },
  { [FEATURE]: "Interest rate", [IMPORTANCE]: 0.098 },
  { [FEATURE]: "Revolving balance", [IMPORTANCE]: 0.081 },
  { [FEATURE]: "Loan amount", [IMPORTANCE]: 0.067 },
  { [FEATURE]: "Credit history (yrs)", [IMPORTANCE]: 0.055 },
  { [FEATURE]: "Open credit accounts", [IMPORTANCE]: 0.043 },
  { [FEATURE]: "Delinquencies (2 yrs)", [IMPORTANCE]: 0.036 },
  { [FEATURE]: "Employment length", [IMPORTANCE]: 0.029 },
  { [FEATURE]: "Home ownership", [IMPORTANCE]: 0.024 },
  { [FEATURE]: "Verification status", [IMPORTANCE]: 0.023 },
];

// Plot: reads only data and the constants above
// Highcharts' core bundle has no colorAxis for bar series (it lives in
// modules/coloraxis.js), so each bar takes its color from the Imprint marks
// ramp at its position between the weakest and the strongest feature.
function hexToRgb(hex) {
  const v = parseInt(hex.slice(1), 16);
  return [(v >> 16) & 0xff, (v >> 8) & 0xff, v & 0xff];
}
function rampColor(stops, ratio) {
  let i = 1;
  while (i < stops.length - 1 && ratio > stops[i][0]) i++;
  const [p0, h0] = stops[i - 1];
  const [p1, h1] = stops[i];
  const k = Math.min(1, Math.max(0, (ratio - p0) / (p1 - p0)));
  const c0 = hexToRgb(h0);
  const c1 = hexToRgb(h1);
  const [r, g, b] = c0.map((v, j) => Math.round(v + (c1[j] - v) * k));
  return `#${((1 << 24) + (r << 16) + (g << 8) + b).toString(16).slice(1)}`;
}

const sorted = [...data].sort((a, b) => b[IMPORTANCE] - a[IMPORTANCE]);
const values = sorted.map((d) => d[IMPORTANCE]);
const lo = Math.min(...values);
const hi = Math.max(...values);
const points = sorted.map((d) => ({
  name: d[FEATURE],
  y: d[IMPORTANCE],
  color: rampColor(t.seqMarks, (d[IMPORTANCE] - lo) / (hi - lo)),
}));
// Call out the dominant feature; ink keeps the label readable on the page
points[0].dataLabels = {
  format: "{point.y:.3f} — top predictor",
  style: { color: t.ink, fontSize: "14px", fontWeight: "700", textOutline: "none" },
};

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "bar",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "bar-feature-importance · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: "Gradient-boosted model · predicting loan default risk",
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: {
    categories: sorted.map((d) => d[FEATURE]),
    lineWidth: 0,
    tickColor: t.inkSoft,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  yAxis: {
    min: 0,
    max: hi * 1.3,
    endOnTick: false,
    title: { text: IMPORTANCE, style: { color: t.inkSoft, fontSize: "16px" } },
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  legend: { enabled: false },
  plotOptions: {
    series: { animation: false },
    bar: {
      borderWidth: 0,
      pointPadding: 0.1,
      groupPadding: 0.1,
      dataLabels: {
        enabled: true,
        format: "{point.y:.3f}",
        style: { color: t.ink, fontSize: "13px", fontWeight: "600", textOutline: "none" },
      },
    },
  },
  tooltip: { enabled: false },
  series: [{ name: IMPORTANCE, data: points }],
});
