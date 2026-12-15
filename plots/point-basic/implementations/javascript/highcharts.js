// anyplot.ai
// point-basic: Point Estimate Plot
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-09-05

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const CATEGORY = "Intervention"; // role: category
const ESTIMATE = "Estimate"; // role: estimate
const LOWER = "Lower bound"; // role: lower_bound
const UPPER = "Upper bound"; // role: upper_bound
const AXIS_TITLE = "Effect on Exam Score (points)";

// Data: replace this block with your own records, one object per row.
// Effect of study interventions on exam score (points vs. no intervention),
// with 95% confidence intervals.
const data = [
  { [CATEGORY]: "Tutoring", [ESTIMATE]: 6.8, [LOWER]: 5.4, [UPPER]: 8.2 },
  { [CATEGORY]: "Study Group", [ESTIMATE]: 4.1, [LOWER]: 2.2, [UPPER]: 6.0 },
  { [CATEGORY]: "Practice Tests", [ESTIMATE]: 5.6, [LOWER]: 4.5, [UPPER]: 6.7 },
  { [CATEGORY]: "Flashcards", [ESTIMATE]: 2.3, [LOWER]: 0.7, [UPPER]: 3.9 },
  { [CATEGORY]: "Online Course", [ESTIMATE]: 3.4, [LOWER]: 2.1, [UPPER]: 4.7 },
  { [CATEGORY]: "Peer Review", [ESTIMATE]: 1.2, [LOWER]: -0.6, [UPPER]: 3.0 },
  { [CATEGORY]: "Sleep Coaching", [ESTIMATE]: -0.6, [LOWER]: -2.1, [UPPER]: 0.9 },
];

// Plot: reads only data and the constants above
// Strongest effect on top.
const rows = [...data].sort((a, b) => b[ESTIMATE] - a[ESTIMATE]);
const categories = rows.map((d) => d[CATEGORY]);
// An interval crossing zero is not statistically significant: same hue, lower
// opacity, so the eye separates the two groups beyond the reference line.
const isSignificant = rows.map((d) => d[LOWER] > 0 || d[UPPER] < 0);
const green = Highcharts.color(t.palette[0]);
const intervalColor = green.setOpacity(0.55).get();
const intervalColorMuted = green.setOpacity(0.3).get();
const markerColorMuted = green.setOpacity(0.5).get();

// Interval end cap: a short stroke across the interval (inverted chart, so the
// cap is vertical in pixel space), drawn as the line series' endpoint marker.
Highcharts.SVGRenderer.prototype.symbols.cap = (x, y, w, h) => [
  "M",
  x + w / 2,
  y - h / 2,
  "L",
  x + w / 2,
  y + h * 1.5,
];

// Each interval is lower, upper, then a null gap; solid and muted intervals
// are two line series.
const intervalPoints = (significant) =>
  rows.flatMap((d, i) =>
    isSignificant[i] === significant
      ? [{ x: i, y: d[LOWER] }, { x: i, y: d[UPPER] }, null]
      : [],
  );
const intervalSeries = (name, significant, color) => ({
  type: "line",
  name,
  data: intervalPoints(significant),
  color,
  lineWidth: 3,
  marker: { enabled: true, symbol: "cap", radius: 5, lineColor: color, lineWidth: 3 },
  states: { hover: { lineWidthPlus: 0 }, inactive: { opacity: 1 } },
  enableMouseTracking: false,
  zIndex: 4,
});

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "scatter",
    inverted: true,
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "point-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  xAxis: {
    categories,
    minPadding: 0.08,
    maxPadding: 0.08,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  yAxis: {
    title: {
      text: AXIS_TITLE,
      style: { color: t.inkSoft, fontSize: "16px" },
    },
    minPadding: 0.06,
    maxPadding: 0.06,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    plotLines: [
      {
        value: 0,
        color: t.inkSoft,
        width: 1.5,
        dashStyle: "ShortDash",
        zIndex: 3,
      },
    ],
  },
  legend: { enabled: false },
  tooltip: {
    formatter() {
      const d = rows[this.point.x];
      return (
        `<b>${d[CATEGORY]}</b><br/>` +
        `Estimate: ${d[ESTIMATE].toFixed(1)}<br/>` +
        `95% CI: [${d[LOWER].toFixed(1)}, ${d[UPPER].toFixed(1)}]`
      );
    },
  },
  plotOptions: {
    series: { animation: false },
    scatter: {
      marker: { radius: 8, symbol: "circle", lineWidth: 0 },
    },
  },
  series: [
    intervalSeries("95% CI", true, intervalColor),
    intervalSeries("95% CI (crosses zero)", false, intervalColorMuted),
    {
      type: "scatter",
      name: ESTIMATE,
      color: t.palette[0],
      data: rows.map((d, i) => ({
        x: i,
        y: d[ESTIMATE],
        marker: isSignificant[i] ? undefined : { fillColor: markerColorMuted },
      })),
      zIndex: 5,
    },
  ],
});
