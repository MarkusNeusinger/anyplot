// anyplot.ai
// calibration-curve: Calibration Curve
// Library: Highcharts | Node
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-09-02

const t = window.ANYPLOT_TOKENS;

// Seeded generator and normal draw for the simulated data
function lcg(seed) {
  let state = seed >>> 0;
  return () => {
    state = (1664525 * state + 1013904223) >>> 0;
    return state / 4294967296;
  };
}

function randNormal() {
  const u1 = Math.max(rand(), 1e-9);
  const u2 = rand();
  return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
}

// Columns: set these to your data's column names
const OUTCOME = "Actual outcome";  // role: y_true
const LOGREG = "Logistic Regression";  // role: y_prob
const FOREST = "Random Forest";  // role: y_prob

// Data
// Replace this block with your own records, one object per row.
// 2,000 simulated diagnostic screenings: a latent true disease risk drives the
// binary outcome, and two classifiers predict probabilities from it, one
// well-calibrated (logistic regression), one overconfident (random forest).
const rand = lcg(20260225);
const data = Array.from({ length: 2000 }, () => {
  const trueRisk = rand();
  const outcome = rand() < trueRisk ? 1 : 0;
  const calibrated = trueRisk + randNormal() * 0.05;
  const sharpened = 0.5 + (trueRisk - 0.5) * 1.7 + randNormal() * 0.04;
  return {
    [OUTCOME]: outcome,
    [LOGREG]: Math.min(1, Math.max(0, calibrated)),
    [FOREST]: Math.min(1, Math.max(0, sharpened)),
  };
});

// Plot
// --- Calibration statistics --------------------------------------------------
const BIN_COUNT = 10;
const modelNames = [LOGREG, FOREST];

function binCalibration(name) {
  const bins = Array.from({ length: BIN_COUNT }, () => ({ sumProb: 0, sumOutcome: 0, count: 0 }));
  for (const d of data) {
    const idx = Math.min(BIN_COUNT - 1, Math.floor(d[name] * BIN_COUNT));
    bins[idx].sumProb += d[name];
    bins[idx].sumOutcome += d[OUTCOME];
    bins[idx].count += 1;
  }
  return bins.filter((b) => b.count > 0).map((b) => [b.sumProb / b.count, b.sumOutcome / b.count]);
}

function brierScore(name) {
  return data.reduce((sum, d) => sum + (d[name] - d[OUTCOME]) ** 2, 0) / data.length;
}

const curves = modelNames.map((name) => ({ name, points: binCalibration(name), brier: brierScore(name) }));

// Locate the bin with the largest predicted-vs-observed gap (across models) so
// the chart can call out exactly where the miscalibration is worst.
let maxGap = 0;
let maxGapX = 0;
let maxGapY = 0;
for (const c of curves) {
  for (const [predicted, observed] of c.points) {
    if (Math.abs(predicted - observed) > maxGap) {
      maxGap = Math.abs(predicted - observed);
      [maxGapX, maxGapY] = [predicted, observed];
    }
  }
}

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "line",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    events: {
      // Highcharts-specific: draw a native SVG callout (renderer.label with the
      // built-in "callout" symbol) anchored to a data point via axis-pixel
      // conversion — not a portable Chart.js/ECharts pattern.
      load() {
        const chart = this;
        const xAxis = chart.xAxis[0];
        const yAxis = chart.yAxis[0];
        const anchorX = xAxis.toPixels(maxGapX);
        const anchorY = yAxis.toPixels(maxGapY);
        const labelX = anchorX + (maxGapX < 0.5 ? 16 : -176);
        const labelY = anchorY + (maxGapY > 0.5 ? -56 : 24);
        chart.renderer
          .label(`Largest gap: ${maxGap.toFixed(2)}`, labelX, labelY, "callout", anchorX, anchorY)
          .attr({
            fill: t.elevatedBg,
            stroke: t.inkSoft,
            "stroke-width": 1,
            r: 4,
            padding: 6,
            zIndex: 8,
          })
          .css({ color: t.ink, fontSize: "13px" })
          .add();
      },
    },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "calibration-curve · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: `Brier score — ${curves.map((c) => `${c.name}: ${c.brier.toFixed(3)}`).join(" · ")}`,
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: {
    title: { text: "Mean Predicted Probability", style: { color: t.inkSoft, fontSize: "16px" } },
    min: 0,
    max: 1,
    tickInterval: 0.1,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    gridLineWidth: 1,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  yAxis: {
    title: { text: "Observed Frequency (Fraction Positive)", style: { color: t.inkSoft, fontSize: "16px" } },
    min: 0,
    max: 1,
    tickInterval: 0.2,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    gridLineWidth: 1,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  legend: {
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  tooltip: {
    enabled: true,
    backgroundColor: t.elevatedBg,
    borderColor: t.inkSoft,
    style: { color: t.ink, fontSize: "13px" },
    valueDecimals: 3,
  },
  plotOptions: {
    series: { animation: false },
    line: { lineWidth: 3, marker: { enabled: true, radius: 6, lineWidth: 1.5, lineColor: t.pageBg } },
  },
  series: [
    ...curves.map((c) => ({ name: `${c.name} (Brier ${c.brier.toFixed(3)})`, data: c.points })),
    {
      name: "Perfect calibration",
      data: [
        [0, 0],
        [1, 1],
      ],
      color: t.ink,
      dashStyle: "Dash",
      lineWidth: 2,
      marker: { enabled: false },
      enableMouseTracking: false,
    },
  ],
});
