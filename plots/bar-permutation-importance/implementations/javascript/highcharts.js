// anyplot.ai
// bar-permutation-importance: Permutation Feature Importance Plot
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const FEATURE = "Feature"; // role: feature
const MEAN = "Decrease in model score"; // role: importance_mean
const STD = "Standard deviation across repeats"; // role: importance_std

// Data: permutation importance of a random-forest loan-default classifier
// (n_repeats = 30), one record per feature
const data = [
  { [FEATURE]: "Credit Score", [MEAN]: 0.182, [STD]: 0.021 },
  { [FEATURE]: "Debt-to-Income Ratio", [MEAN]: 0.146, [STD]: 0.018 },
  { [FEATURE]: "Previous Defaults", [MEAN]: 0.121, [STD]: 0.024 },
  { [FEATURE]: "Annual Income", [MEAN]: 0.098, [STD]: 0.015 },
  { [FEATURE]: "Credit Utilization", [MEAN]: 0.084, [STD]: 0.013 },
  { [FEATURE]: "Loan Amount", [MEAN]: 0.067, [STD]: 0.011 },
  { [FEATURE]: "Num. Late Payments", [MEAN]: 0.055, [STD]: 0.014 },
  { [FEATURE]: "Employment Years", [MEAN]: 0.041, [STD]: 0.009 },
  { [FEATURE]: "Recent Credit Inquiries", [MEAN]: 0.033, [STD]: 0.01 },
  { [FEATURE]: "Num. Credit Lines", [MEAN]: 0.024, [STD]: 0.008 },
  { [FEATURE]: "Savings Balance", [MEAN]: 0.018, [STD]: 0.007 },
  { [FEATURE]: "Age", [MEAN]: 0.012, [STD]: 0.006 },
  { [FEATURE]: "Loan Purpose Score", [MEAN]: 0.007, [STD]: 0.005 },
  { [FEATURE]: "Home Ownership", [MEAN]: 0.003, [STD]: 0.004 },
  { [FEATURE]: "Num. Dependents", [MEAN]: -0.002, [STD]: 0.003 },
];

// Plot: bars sorted by importance, highest first
const rows = [...data].sort((a, b) => b[MEAN] - a[MEAN]);
const means = rows.map((d) => d[MEAN]);
const minMean = Math.min(...means);
const span = Math.max(...means) - minMean || 1;

// The color axis is an add-on module that is not loaded, so the bar colors
// come from the Imprint sequential ramp for marks: value position -> interpolated stop color
function rampColor(frac) {
  const stops = t.seqMarks;
  const hi = stops.findIndex(([pos]) => pos >= frac);
  if (hi <= 0) return stops[Math.max(hi, 0)][1];
  const [p0, c0] = stops[hi - 1];
  const [p1, c1] = stops[hi];
  const k = (frac - p0) / (p1 - p0 || 1);
  const rgb = [1, 3, 5].map((i) => {
    const a = parseInt(c0.slice(i, i + 2), 16);
    const b = parseInt(c1.slice(i, i + 2), 16);
    return Math.round(a + (b - a) * k);
  });
  return `rgb(${rgb.join(",")})`;
}

// The core bundle has no errorbar series, so the whiskers are drawn with the
// SVG renderer at each point's axis position; a page-colored halo keeps them
// readable where they cross a dark bar.
let whiskers = null;
function drawErrorBars(chart) {
  if (whiskers) whiskers.destroy();
  whiskers = chart.renderer.g("error-bars").attr({ zIndex: 10 }).add();
  const xAxis = chart.xAxis[0];
  const yAxis = chart.yAxis[0];
  const cap = 9;
  rows.forEach((d, i) => {
    const row = xAxis.toPixels(i, false);
    const lo = yAxis.toPixels(d[MEAN] - d[STD], false);
    const hi = yAxis.toPixels(d[MEAN] + d[STD], false);
    const path = ["M", lo, row, "L", hi, row, "M", lo, row - cap, "L", lo, row + cap, "M", hi, row - cap, "L", hi, row + cap];
    chart.renderer.path(path).attr({ "stroke-width": 5, stroke: t.pageBg, zIndex: 6 }).add(whiskers);
    chart.renderer.path(path).attr({ "stroke-width": 2, stroke: t.ink, zIndex: 7 }).add(whiskers);
  });
}

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "bar",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    events: {
      render: function () {
        drawErrorBars(this);
      },
    },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "bar-permutation-importance · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: "Random-forest loan-default classifier · error bars = ±1 SD across 30 permutation repeats",
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: {
    categories: rows.map((d) => d[FEATURE]),
    reversed: true,
    title: { text: FEATURE, style: { color: t.inkSoft, fontSize: "16px" } },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  yAxis: {
    title: { text: MEAN, style: { color: t.inkSoft, fontSize: "16px" } },
    gridLineColor: t.grid,
    min: Math.floor(Math.min(...rows.map((d) => d[MEAN] - d[STD])) * 100) / 100,
    max: Math.ceil(Math.max(...rows.map((d) => d[MEAN] + d[STD])) * 100) / 100,
    startOnTick: false,
    endOnTick: false,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    plotLines: [{ value: 0, color: t.inkSoft, width: 1.5, dashStyle: "Dash", zIndex: 5 }],
  },
  legend: { enabled: false },
  plotOptions: {
    series: { animation: false },
    bar: { borderWidth: 0, pointPadding: 0.08, groupPadding: 0.1 },
  },
  series: [
    {
      name: MEAN,
      data: rows.map((d) => ({ name: d[FEATURE], y: d[MEAN], color: rampColor((d[MEAN] - minMean) / span) })),
    },
  ],
});
