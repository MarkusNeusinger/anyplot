// anyplot.ai
// probability-weibull: Weibull Probability Plot for Reliability Analysis
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-08-24

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const CYCLES = "Cycles to failure"; // role: time_to_failure
const CENSORED = "Suspended"; // role: is_censored

// Data: turbine blade fatigue-life test, one row per unit. Sorted ascending;
// a handful of units were pulled from test before failing (right-censored /
// "suspended"), which is common in reliability testing.
const data = [
  { [CYCLES]: 38000, [CENSORED]: false },
  { [CYCLES]: 45000, [CENSORED]: false },
  { [CYCLES]: 52000, [CENSORED]: false },
  { [CYCLES]: 55000, [CENSORED]: true },
  { [CYCLES]: 58000, [CENSORED]: false },
  { [CYCLES]: 63000, [CENSORED]: false },
  { [CYCLES]: 67000, [CENSORED]: false },
  { [CYCLES]: 71000, [CENSORED]: false },
  { [CYCLES]: 76000, [CENSORED]: false },
  { [CYCLES]: 80000, [CENSORED]: false },
  { [CYCLES]: 85000, [CENSORED]: false },
  { [CYCLES]: 90000, [CENSORED]: false },
  { [CYCLES]: 96000, [CENSORED]: false },
  { [CYCLES]: 98000, [CENSORED]: true },
  { [CYCLES]: 103000, [CENSORED]: false },
  { [CYCLES]: 111000, [CENSORED]: false },
  { [CYCLES]: 120000, [CENSORED]: false },
  { [CYCLES]: 125000, [CENSORED]: true },
  { [CYCLES]: 132000, [CENSORED]: false },
  { [CYCLES]: 148000, [CENSORED]: false },
  { [CYCLES]: 160000, [CENSORED]: true },
  { [CYCLES]: 170000, [CENSORED]: false },
];

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[CYCLES] != null);
const n = rows.length;

// Median-rank regression with rank adjustment for suspensions. Johnson's
// rank-increment method: each suspension leaves the pool of "at-risk" units
// without resolving a rank, so later failures inherit a larger increment.
// Suspended units are drawn at the prevailing rank so the censoring pattern
// is visible, but only failures feed the line fit.
let previousAdjustedRank = 0;
const points = rows.map((d, i) => {
  const reverseRank = n - i;
  if (d[CENSORED]) {
    return { ...d, probability: (previousAdjustedRank - 0.3) / (n + 0.4) };
  }
  previousAdjustedRank += (n + 1 - previousAdjustedRank) / (1 + reverseRank);
  return { ...d, probability: (previousAdjustedRank - 0.3) / (n + 0.4) };
});

// Weibull linearization: y = ln(-ln(1 - F)), plotted against ln(time).
const weibullY = (f) => Math.log(-Math.log(1 - f));

const failurePoints = points.filter((p) => !p[CENSORED]).map((p) => [p[CYCLES], weibullY(p.probability)]);
const suspensionPoints = points.filter((p) => p[CENSORED]).map((p) => [p[CYCLES], weibullY(p.probability)]);

// Least-squares fit on failures only: y = beta * ln(t) + intercept
const logT = failurePoints.map((p) => Math.log(p[0]));
const yVals = failurePoints.map((p) => p[1]);
const meanLogT = logT.reduce((a, b) => a + b, 0) / logT.length;
const meanY = yVals.reduce((a, b) => a + b, 0) / yVals.length;
let covariance = 0;
let variance = 0;
for (let i = 0; i < logT.length; i++) {
  covariance += (logT[i] - meanLogT) * (yVals[i] - meanY);
  variance += (logT[i] - meanLogT) ** 2;
}
const beta = covariance / variance; // shape parameter
const intercept = meanY - beta * meanLogT;
const eta = Math.exp(-intercept / beta); // scale parameter (characteristic life)

const allCycles = rows.map((d) => d[CYCLES]);
const tMin = Math.min(...allCycles) * 0.9;
const tMax = Math.max(...allCycles) * 1.1;
const fitLine = [
  [tMin, beta * Math.log(tMin) + intercept],
  [tMax, beta * Math.log(tMax) + intercept],
];

// Y axis: linear in the linearized value, labeled as probability
const probabilityTicks = [1, 5, 10, 20, 30, 40, 50, 63.2, 70, 80, 90, 95, 99];
const weibullTicks = probabilityTicks.map((p) => ({ p, y: weibullY(p / 100) }));

// X axis: sparse 1-1.5-2-3-4-6-8 ticks per decade inside the data range, so
// the labels stay apart (Highcharts' logarithmic axis takes log10 positions).
const decades = [];
for (let e = Math.floor(Math.log10(tMin)); e <= Math.ceil(Math.log10(tMax)); e++) decades.push(10 ** e);
const xTickValues = decades
  .flatMap((d) => [1, 1.5, 2, 3, 4, 6, 8].map((m) => m * d))
  .filter((v) => v >= tMin && v <= tMax);
const xAxisTickPositions = xTickValues.map((v) => Math.log10(v));

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "probability-weibull · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: `β (shape) = ${beta.toFixed(2)} · η (scale) = ${Math.round(eta).toLocaleString("en-US")} cycles — characteristic life at 63.2% cumulative probability`,
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: {
    type: "logarithmic",
    title: {
      text: `${CYCLES} (log scale)`,
      style: { color: t.inkSoft, fontSize: "16px" },
    },
    tickPositions: xAxisTickPositions,
    startOnTick: false,
    endOnTick: false,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    gridLineWidth: 1,
    labels: {
      style: { color: t.inkSoft, fontSize: "14px" },
      formatter() {
        return `${Math.round(this.value / 1000)}k`;
      },
    },
  },
  yAxis: {
    title: {
      text: "Cumulative failure probability",
      style: { color: t.inkSoft, fontSize: "16px" },
    },
    tickPositions: weibullTicks.map((wt) => wt.y),
    gridLineColor: t.grid,
    lineColor: t.inkSoft,
    labels: {
      style: { color: t.inkSoft, fontSize: "14px" },
      formatter() {
        const match = weibullTicks.find((wt) => Math.abs(wt.y - this.value) < 1e-6);
        return match ? `${match.p}%` : "";
      },
    },
    plotLines: [
      {
        value: weibullY(0.632),
        color: t.inkSoft,
        dashStyle: "ShortDash",
        width: 1.5,
        zIndex: 4,
        label: {
          text: "63.2% · η",
          style: { color: t.inkSoft, fontSize: "13px" },
          align: "left",
          x: 6,
        },
      },
    ],
  },
  legend: {
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  tooltip: {
    pointFormatter() {
      const probability = (1 - Math.exp(-Math.exp(this.y))) * 100;
      return `Cycles: ${this.x.toLocaleString("en-US")}<br/>Probability: ${probability.toFixed(1)}%`;
    },
  },
  plotOptions: {
    series: { animation: false },
    scatter: { marker: { radius: 7, lineWidth: 2 } },
  },
  series: [
    {
      type: "scatter",
      name: "Failures",
      data: failurePoints,
      marker: {
        symbol: "circle",
        fillColor: t.palette[0],
        lineColor: t.palette[0],
        lineWidth: 0,
      },
      color: t.palette[0],
    },
    {
      type: "scatter",
      name: "Suspensions (censored)",
      data: suspensionPoints,
      marker: {
        symbol: "circle",
        fillColor: t.pageBg,
        lineColor: t.palette[0],
        lineWidth: 2,
      },
      color: t.palette[0],
    },
    {
      type: "line",
      name: "Weibull fit",
      data: fitLine,
      color: t.ink,
      lineWidth: 2.5,
      dashStyle: "ShortDash",
      marker: { enabled: false },
      enableMouseTracking: false,
    },
  ],
});
