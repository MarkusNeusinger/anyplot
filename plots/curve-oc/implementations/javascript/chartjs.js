// anyplot.ai
// curve-oc: Operating Characteristic (OC) Curve
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// Constants: quality thresholds of the inspection standard
const AQL = 0.02;   // Acceptable Quality Level (2%)
const LTPD = 0.08;  // Lot Tolerance Percent Defective (8%)

// Columns: set these to your data's column names
const FRACTION = "Fraction Defective (p)";  // role: fraction_defective
const PROB = "Probability of Acceptance";  // role: probability_acceptance
const PLAN = "Sampling plan";  // role: sample_plan

// Data: replace this block with your own records, one object per row
const data = [[50, 2], [100, 3], [200, 5]].flatMap(([n, c]) =>
  Array.from({ length: 151 }, (_, i) => {
    const p = (i / 150) * 0.15;
    // Binomial CDF P(X <= c | n, p), summed in log space for stability
    let prob = 0;
    for (let k = 0; k <= c; k++) {
      let logBinom = 0;
      for (let j = 0; j < k; j++) logBinom += Math.log(n - j) - Math.log(j + 1);
      prob += p === 0 ? (k === 0 ? 1 : 0) : Math.exp(logBinom + k * Math.log(p) + (n - k) * Math.log(1 - p));
    }
    return { [FRACTION]: p, [PROB]: Math.min(1, prob), [PLAN]: `n=${n}, c=${c}` };
  })
);

// Plot: reads only data and the constants above
const plans = [...new Set(data.map((d) => d[PLAN]))];
const xMax = Math.max(...data.map((d) => d[FRACTION]));

// One OC curve per sampling plan, Imprint palette positions in order
const datasets = plans.map((plan, i) => ({
  label: plan,
  data: data.filter((d) => d[PLAN] === plan).map((d) => ({ x: d[FRACTION], y: d[PROB] })),
  showLine: true,
  fill: false,
  borderColor: t.palette[i],
  backgroundColor: "transparent",
  borderWidth: 3,
  pointRadius: 0,
  tension: 0,
}));

// Vertical reference lines: AQL in amber (warning anchor), LTPD in matte red (rejection)
const refLine = (label, x, color) => ({
  label,
  data: [{ x, y: 0 }, { x, y: 1 }],
  showLine: true,
  fill: false,
  borderColor: color,
  backgroundColor: "transparent",
  borderWidth: 2,
  borderDash: [10, 5],
  pointRadius: 0,
  tension: 0,
});
datasets.push(refLine(`AQL (${(AQL * 100).toFixed(0)}%)`, AQL, t.amber));
datasets.push(refLine(`LTPD (${(LTPD * 100).toFixed(0)}%)`, LTPD, t.palette[4]));

// Acceptance probability of the first plan at a quality level, read off its curve
const firstCurve = data.filter((d) => d[PLAN] === plans[0]);
const paAt = (x) => firstCurve.reduce((a, b) => (Math.abs(b[FRACTION] - x) < Math.abs(a[FRACTION] - x) ? b : a))[PROB];

// Risk points: where the first plan's curve meets AQL (producer's risk) and LTPD (consumer's risk)
datasets.push({
  label: "Risk points",
  data: [AQL, LTPD].map((x) => ({ x, y: paAt(x) })),
  showLine: false,
  borderColor: t.ink,
  backgroundColor: t.pageBg,
  borderWidth: 3,
  pointRadius: 8,
  pointHoverRadius: 8,
});

// Mount
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// Inline plugin: annotate α (producer's risk) and β (consumer's risk) from the first plan
const riskLabels = {
  id: "riskLabels",
  afterDraw(chart) {
    const ctx = chart.ctx;
    const xsc = chart.scales.x;
    const ysc = chart.scales.y;

    ctx.save();
    ctx.textBaseline = "middle";
    ctx.font = "bold 16px sans-serif";

    // α = producer's risk (probability of rejecting a good lot) at AQL
    const paAql = paAt(AQL);
    ctx.fillStyle = t.ink;
    ctx.fillText(
      `α = ${(1 - paAql).toFixed(2)}`,
      xsc.getPixelForValue(AQL) + 10,
      ysc.getPixelForValue(paAql) - 14
    );

    // β = consumer's risk (probability of accepting a bad lot) at LTPD
    const paLtpd = paAt(LTPD);
    ctx.fillStyle = t.palette[4];
    ctx.fillText(
      `β = ${paLtpd.toFixed(2)}`,
      xsc.getPixelForValue(LTPD) + 10,
      ysc.getPixelForValue(paLtpd) - 22
    );

    ctx.restore();
  },
};

// Chart
new Chart(canvas, {
  type: "scatter",
  plugins: [riskLabels],
  data: { datasets },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    plugins: {
      title: {
        display: true,
        text: "curve-oc · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
        padding: { top: 12, bottom: 8 },
      },
      legend: {
        labels: {
          filter: (item) => item.text !== "Risk points",
          color: t.ink,
          font: { size: 16 },
          boxWidth: 30,
          padding: 20,
        },
      },
    },
    scales: {
      x: {
        type: "linear",
        min: 0,
        max: xMax,
        title: {
          display: true,
          text: FRACTION,
          color: t.ink,
          font: { size: 18 },
        },
        ticks: {
          color: t.inkSoft,
          font: { size: 14 },
          callback: (v) => (v * 100).toFixed(0) + "%",
          maxTicksLimit: 9,
        },
        grid: { color: t.grid },
        border: { display: false },
      },
      y: {
        type: "linear",
        min: 0,
        max: 1,
        title: {
          display: true,
          text: PROB,
          color: t.ink,
          font: { size: 18 },
        },
        ticks: {
          color: t.inkSoft,
          font: { size: 14 },
          callback: (v) => (v * 100).toFixed(0) + "%",
          maxTicksLimit: 6,
        },
        grid: { color: t.grid },
        border: { display: false },
      },
    },
  },
});
