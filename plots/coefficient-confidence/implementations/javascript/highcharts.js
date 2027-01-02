// anyplot.ai
// coefficient-confidence: Coefficient Plot with Confidence Intervals
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14

const t = window.ANYPLOT_TOKENS;
// ANYPLOT_TOKENS has no "muted" field — derive the theme-adaptive muted-ink
// anchor locally (see prompts/default-style-guide.md "Theme-adaptive Chrome").
const inkMuted = window.ANYPLOT_THEME === "dark" ? "#A8A79F" : "#6B6A63";

// Columns: set these to your data's column names
const VARIABLE = "Variable"; // role: variable
const COEFFICIENT = "Coefficient Estimate ($1,000s per unit)"; // role: coefficient
const CI_LOWER = "CI lower (95%)"; // role: ci_lower
const CI_UPPER = "CI upper (95%)"; // role: ci_upper

// Data: replace this block with your own records, one object per row
// (coefficients of a multiple linear regression predicting housing prices)
const data = [
  { [VARIABLE]: "Age of Property (years)", [COEFFICIENT]: -1.3, [CI_LOWER]: -3.2, [CI_UPPER]: 0.6 },
  { [VARIABLE]: "Garage Spaces", [COEFFICIENT]: 1.5, [CI_LOWER]: -0.4, [CI_UPPER]: 3.4 },
  { [VARIABLE]: "Crime Rate Index", [COEFFICIENT]: -2.1, [CI_LOWER]: -4.5, [CI_UPPER]: 0.3 },
  { [VARIABLE]: "Lot Size (1,000 sq ft)", [COEFFICIENT]: 2.8, [CI_LOWER]: 0.9, [CI_UPPER]: 4.7 },
  { [VARIABLE]: "Number of Bedrooms", [COEFFICIENT]: 3.6, [CI_LOWER]: 1.5, [CI_UPPER]: 5.7 },
  { [VARIABLE]: "Distance to City Center (km)", [COEFFICIENT]: -4.2, [CI_LOWER]: -6.0, [CI_UPPER]: -2.4 },
  { [VARIABLE]: "School Rating (1-10)", [COEFFICIENT]: 5.4, [CI_LOWER]: 3.1, [CI_UPPER]: 7.7 },
  { [VARIABLE]: "Renovation Year (decade)", [COEFFICIENT]: 6.1, [CI_LOWER]: 3.8, [CI_UPPER]: 8.4 },
  { [VARIABLE]: "Square Footage (100 sq ft)", [COEFFICIENT]: 8.9, [CI_LOWER]: 6.7, [CI_UPPER]: 11.1 },
];

// Plot: reads only data and the constants above
// Rows ordered by |coefficient| ascending, so the strongest effect sits at the top.
const rows = data
  .filter((d) => d[COEFFICIENT] != null && d[CI_LOWER] != null && d[CI_UPPER] != null)
  .sort((a, b) => Math.abs(a[COEFFICIENT]) - Math.abs(b[COEFFICIENT]))
  .map((d, index) => ({ ...d, index, significant: d[CI_LOWER] > 0 || d[CI_UPPER] < 0 }));

const categories = rows.map((d) => d[VARIABLE]);
const significantRows = rows.filter((d) => d.significant);
const notSignificantRows = rows.filter((d) => !d.significant);

// Highcharts core has no errorbar/columnrange series (highcharts-more is not
// loaded), so each whisker is drawn as a two-point horizontal line segment;
// a null point after every pair breaks the line before the next coefficient.
const whiskerData = (subset) =>
  subset.flatMap((d) => [
    [d[CI_LOWER], d.index],
    [d[CI_UPPER], d.index],
    [null, null],
  ]);

const CI_LABEL = "95% CI";

const pointData = (subset) =>
  subset.map((d) => ({
    x: d[COEFFICIENT],
    y: d.index,
    name: d[VARIABLE],
    ciLower: d[CI_LOWER],
    ciUpper: d[CI_UPPER],
  }));

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "line",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  title: {
    text: "coefficient-confidence · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  xAxis: {
    title: { text: COEFFICIENT, style: { color: t.inkSoft, fontSize: "16px" } },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineWidth: 1,
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    plotLines: [{ value: 0, color: t.inkSoft, width: 2, dashStyle: "ShortDash" }],
  },
  yAxis: {
    categories,
    title: { text: null },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineWidth: 0,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  legend: {
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  plotOptions: {
    series: { animation: false },
    line: { marker: { enabled: false }, enableMouseTracking: false, showInLegend: false, lineWidth: 3 },
    scatter: { marker: { radius: 8, lineColor: t.pageBg, lineWidth: 1.5 } },
  },
  tooltip: {
    useHTML: false,
    headerFormat: "",
    pointFormatter: function () {
      const fmt = (v) => Highcharts.numberFormat(v, 1, ".", "");
      return `<b>${this.name}</b><br/>${fmt(this.x)}, ${CI_LABEL} ${fmt(this.ciLower)} to ${fmt(this.ciUpper)}`;
    },
  },
  // Each scatter series is followed by its interval series, linked to it, so one
  // legend click hides or shows the markers and their intervals together.
  series: [
    {
      type: "scatter",
      name: `Not significant (${CI_LABEL} includes 0)`,
      data: pointData(notSignificantRows),
      color: inkMuted,
      marker: { symbol: "square" },
      zIndex: 2,
    },
    {
      type: "line",
      name: "CI (not significant)",
      data: whiskerData(notSignificantRows),
      color: inkMuted,
      linkedTo: ":previous",
      zIndex: 1,
    },
    {
      type: "scatter",
      name: `Significant (${CI_LABEL} excludes 0)`,
      data: pointData(significantRows),
      color: t.palette[0],
      marker: { symbol: "triangle" },
      zIndex: 2,
    },
    {
      type: "line",
      name: "CI (significant)",
      data: whiskerData(significantRows),
      color: t.palette[0],
      linkedTo: ":previous",
      zIndex: 1,
    },
  ],
});
