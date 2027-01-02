// anyplot.ai
// calibration-curve: Calibration Curve
// Library: highcharts 13.1.1 | JavaScript 22.24.0
// Quality: pending | Updated: 2027-01-01

const t = window.ANYPLOT_TOKENS;

// Constants
const BIN_COUNT = 10; // equal-width probability bins, as the spec's Notes ask

// Columns: set these to your data's column names
const Y_TRUE = "y_true"; // role: y_true
const Y_PROB = ["Logistic Regression", "Naive Bayes"]; // role: y_prob

// Data: replace this block with your own records, one object per row.
// 2,000 simulated diagnostic screenings: a latent true disease risk drives the
// binary outcome, and two classifiers predict probabilities from it — one
// well-calibrated (logistic regression), one overconfident (naive Bayes).
const data = (() => {
  let state = 20260225 >>> 0;
  const rand = () => {
    state = (1664525 * state + 1013904223) >>> 0;
    return state / 4294967296;
  };
  const randNormal = () => {
    const u1 = Math.max(rand(), 1e-9);
    const u2 = rand();
    return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
  };
  const clip = (v) => Math.min(1, Math.max(0, v));
  const rows = [];
  for (let i = 0; i < 2000; i++) {
    const trueRisk = rand();
    const outcome = rand() < trueRisk ? 1 : 0;
    const calibrated = clip(trueRisk + randNormal() * 0.05);
    const overconfident = clip(0.5 + (trueRisk - 0.5) * 1.7 + randNormal() * 0.04);
    rows.push({ [Y_TRUE]: outcome, [Y_PROB[0]]: calibrated, [Y_PROB[1]]: overconfident });
  }
  return rows;
})();

// Plot: reads only data and the constants above
function binCalibration(yTrue, yProb, binCount) {
  const bins = Array.from({ length: binCount }, () => ({ sumProb: 0, sumOutcome: 0, count: 0 }));
  for (let i = 0; i < yProb.length; i++) {
    const idx = Math.min(binCount - 1, Math.floor(yProb[i] * binCount));
    bins[idx].sumProb += yProb[i];
    bins[idx].sumOutcome += yTrue[i];
    bins[idx].count += 1;
  }
  return bins.filter((b) => b.count > 0).map((b) => [b.sumProb / b.count, b.sumOutcome / b.count]);
}

function brierScore(yTrue, yProb) {
  let sum = 0;
  for (let i = 0; i < yProb.length; i++) sum += (yProb[i] - yTrue[i]) ** 2;
  return sum / yProb.length;
}

const yTrue = data.map((d) => d[Y_TRUE]);
const models = Y_PROB.map((name) => {
  const prob = data.map((d) => d[name]);
  return { name, curve: binCalibration(yTrue, prob, BIN_COUNT), brier: brierScore(yTrue, prob) };
});

// Locate the bin with the largest predicted-vs-observed gap over all models so
// the chart can call out exactly where the miscalibration is worst.
let maxGap = 0;
let maxGapX = 0;
let maxGapY = 0;
models.forEach((m) => {
  m.curve.forEach(([predicted, observed]) => {
    const gap = Math.abs(predicted - observed);
    if (gap > maxGap) {
      maxGap = gap;
      maxGapX = predicted;
      maxGapY = observed;
    }
  });
});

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
        // Put the box on the side of the point that faces away from the diagonal
        // (below-right when the curve lies under it), in the empty plot area.
        const away = maxGapY < maxGapX ? 1 : -1;
        const labelX = xAxis.toPixels(maxGapX + 0.02);
        const labelY = yAxis.toPixels(maxGapY - away * 0.08) - (away > 0 ? 0 : 24);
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
          .css({ color: t.ink, fontSize: "14px" })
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
    text: `Brier score — ${models.map((m) => `${m.name}: ${m.brier.toFixed(3)}`).join(" · ")}`,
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
    useHTML: false,
    formatter() {
      return `<b>${this.series.name}</b><br/>Mean predicted probability: ${this.x.toFixed(2)}<br/>Observed frequency: ${this.y.toFixed(2)}`;
    },
  },
  plotOptions: {
    series: { animation: false },
    line: { lineWidth: 3, marker: { enabled: true, radius: 6, lineWidth: 1.5, lineColor: t.pageBg } },
  },
  series: [
    ...models.map((m) => ({
      name: `${m.name} (Brier ${m.brier.toFixed(3)})`,
      data: m.curve,
    })),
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
