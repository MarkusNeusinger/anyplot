// anyplot.ai
// logistic-regression: Logistic Regression Curve Plot
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-01

// Constants
const MIDPOINT = 52; // engagement score at 50% conversion probability
const STEEPNESS = 0.11;
const THRESHOLD = 0.5; // default decision threshold
const X_MIN = 0;
const X_MAX = 100;
const POINT_COUNT = 180;

// Columns: set these to your data's column names
const SCORE = "Customer Engagement Score"; // role: x
const OUTCOME = "Outcome (jittered)"; // role: y
const FITTED = "Fitted probability"; // role: probability
const CI_LOW = "95% CI lower"; // role: ci_lower
const CI_HIGH = "95% CI upper"; // role: ci_upper

// Data: replace this block with your own records, one object per row
// Marketing conversion: probability of converting as a function of an
// engagement score (0-100). A small LCG stands in for a seeded RNG (the
// browser has no seedable Math.random).
function lcg(seed) {
  let state = seed >>> 0;
  return () => {
    state = (Math.imul(state, 1664525) + 1013904223) >>> 0;
    return state / 4294967296;
  };
}
const rand = lcg(42);
const logit = (x) => STEEPNESS * (x - MIDPOINT);
const sigmoid = (z) => 1 / (1 + Math.exp(-z));

// Approximate 95% confidence band on the logit scale (where a logistic fit's
// standard error lives), mapped back through the sigmoid so it stays smooth
// and inside 0-1. The error is smallest at the midpoint and grows with the
// distance from it.
const SE_INTERCEPT = 0.15;
const SE_SLOPE = 0.03;
const logitSe = (x) => Math.hypot(SE_INTERCEPT, SE_SLOPE * (x - MIDPOINT));
const bound = (x, sign) => sigmoid(logit(x) + sign * 1.96 * logitSe(x));

// Observed binary outcomes, jittered on the y-axis so points near 0/1 don't
// stack exactly on top of each other.
const data = [];
for (let i = 0; i < POINT_COUNT; i += 1) {
  const x = X_MIN + rand() * (X_MAX - X_MIN);
  const p = sigmoid(logit(x));
  const outcome = rand() < p ? 1 : 0;
  const jitter = (rand() - 0.5) * 0.09;
  data.push({
    [SCORE]: x,
    [OUTCOME]: outcome + jitter,
    [FITTED]: p,
    [CI_LOW]: bound(x, -1),
    [CI_HIGH]: bound(x, 1),
  });
}
data.sort((a, b) => a[SCORE] - b[SCORE]);

// Plot: reads only data and the constants above
const t = window.ANYPLOT_TOKENS;
const notConverted = data.filter((d) => d[OUTCOME] < 0.5).map((d) => [d[SCORE], d[OUTCOME]]);
const converted = data.filter((d) => d[OUTCOME] >= 0.5).map((d) => [d[SCORE], d[OUTCOME]]);
const curve = data.map((d) => [d[SCORE], d[FITTED]]);
const ciLower = data.map((d) => [d[SCORE], d[CI_LOW]]);
const ciWidth = data.map((d) => [d[SCORE], d[CI_HIGH] - d[CI_LOW]]);

const classColor0 = t.palette[0]; // brand green — always the first series
const classColor1 = t.palette[1];
const curveColor = t.ink;
const bandColor = Highcharts.color(curveColor).setOpacity(0.16).get("rgba");
const markerFill0 = Highcharts.color(classColor0).setOpacity(0.6).get("rgba");
const markerFill1 = Highcharts.color(classColor1).setOpacity(0.6).get("rgba");

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "scatter",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  title: {
    text: "logistic-regression · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  xAxis: {
    title: { text: SCORE, style: { color: t.inkSoft, fontSize: "16px" } },
    min: X_MIN,
    max: X_MAX,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    gridLineWidth: 1,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  yAxis: {
    title: { text: "Probability", style: { color: t.inkSoft, fontSize: "16px" } },
    min: -0.07,
    max: 1.07,
    startOnTick: false,
    endOnTick: false,
    tickPositions: [0, 0.25, 0.5, 0.75, 1],
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    plotLines: [
      {
        value: THRESHOLD,
        color: t.amber,
        width: 2,
        dashStyle: "Dash",
        zIndex: 4,
        label: {
          text: `Decision threshold (p = ${THRESHOLD})`,
          align: "right",
          x: -8,
          y: -6,
          style: { color: t.inkSoft, fontSize: "14px" },
        },
      },
    ],
  },
  legend: {
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  plotOptions: {
    series: { animation: false, enableMouseTracking: true },
    scatter: { marker: { radius: 4.5, lineWidth: 0 } },
  },
  series: [
    // Highcharts stacks area series in reverse order: the last series sits at the
    // bottom, so the width series comes first and the transparent lower bound last.
    {
      name: "95% confidence interval",
      type: "area",
      data: ciWidth,
      color: bandColor,
      fillOpacity: 1,
      lineWidth: 0,
      marker: { enabled: false },
      enableMouseTracking: false,
      showInLegend: true,
      stacking: "normal",
      stack: "ci",
    },
    {
      name: "ci-lower",
      type: "area",
      data: ciLower,
      color: "transparent",
      fillOpacity: 0,
      lineWidth: 0,
      marker: { enabled: false },
      enableMouseTracking: false,
      showInLegend: false,
      stacking: "normal",
      stack: "ci",
    },
    {
      name: "Did not convert (0)",
      type: "scatter",
      data: notConverted,
      color: classColor0,
      marker: { fillColor: markerFill0 },
    },
    {
      name: "Converted (1)",
      type: "scatter",
      data: converted,
      color: classColor1,
      marker: { fillColor: markerFill1, lineColor: t.ink, lineWidth: 1 },
    },
    {
      name: FITTED,
      type: "line",
      data: curve,
      color: curveColor,
      lineWidth: 2.5,
      marker: { enabled: false },
      enableMouseTracking: false,
    },
  ],
});
