// anyplot.ai
// survival-kaplan-meier: Kaplan-Meier Survival Plot
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// Tiny fixed-seed LCG — the browser has no seeded RNG.
function makeLcg(seed) {
  let state = seed;
  return () => {
    state = (state * 1664525 + 1013904223) % 4294967296;
    return state / 4294967296;
  };
}

// Columns: set these to your data's column names
const GROUP = "Treatment arm"; // role: group
const TIME = "Time Since Enrollment (Months)"; // role: time
const EVENT = "Event observed"; // role: event

// Data: replace this block with your own records, one object per patient
// (EVENT is 1 for an observed event, 0 for a censored patient)
const rand = makeLcg(42);
const FOLLOW_UP = 36; // months of follow-up
const data = [
  ["Standard Care", 0.0385], // median ~18 months
  ["New Therapy", 0.0231], // median ~30 months
].flatMap(([arm, hazardRate]) =>
  Array.from({ length: 50 }, () => {
    const trueEventTime = -Math.log(1 - rand()) / hazardRate;
    const dropoutTime = 5 + rand() * 45;
    const observed = Math.min(trueEventTime, dropoutTime, FOLLOW_UP);
    const event = trueEventTime <= dropoutTime && trueEventTime <= FOLLOW_UP ? 1 : 0;
    return { [GROUP]: arm, [TIME]: Math.round(observed * 10) / 10, [EVENT]: event };
  }),
);

// Plot: reads only data and the constants above
// Kaplan-Meier estimator with Greenwood confidence intervals
function kaplanMeier(rows, horizon) {
  const paired = rows.map((r) => ({ time: r[TIME], event: r[EVENT] })).sort((a, b) => a.time - b.time);
  const uniqueTimes = [...new Set(paired.map((p) => p.time))].sort((a, b) => a - b);

  let atRisk = paired.length;
  let survival = 1;
  let cumVarTerm = 0;

  const stepTimes = [0];
  const stepSurvival = [1];
  const ciLower = [1];
  const ciUpper = [1];
  const censorPoints = [];

  for (const time of uniqueTimes) {
    const atT = paired.filter((p) => p.time === time);
    const deaths = atT.filter((p) => p.event === 1).length;
    const censored = atT.filter((p) => p.event === 0).length;

    if (deaths > 0) {
      survival *= 1 - deaths / atRisk;
      cumVarTerm += deaths / (atRisk * (atRisk - deaths));
      const se = survival * Math.sqrt(cumVarTerm);
      stepTimes.push(time);
      stepSurvival.push(survival);
      ciLower.push(Math.max(0, survival - 1.96 * se));
      ciUpper.push(Math.min(1, survival + 1.96 * se));
    }
    if (censored > 0) censorPoints.push({ time, survival });
    atRisk -= atT.length;
  }

  if (stepTimes[stepTimes.length - 1] < horizon) {
    stepTimes.push(horizon);
    stepSurvival.push(survival);
    ciLower.push(ciLower[ciLower.length - 1]);
    ciUpper.push(ciUpper[ciUpper.length - 1]);
  }

  return { stepTimes, stepSurvival, ciLower, ciUpper, censorPoints };
}

// Two-sided p-value of the Mantel-Haenszel log-rank test between two arms
function erf(x) {
  const ax = Math.abs(x);
  const s = 1 / (1 + 0.3275911 * ax);
  const poly = ((((1.061405429 * s - 1.453152027) * s + 1.421413741) * s - 0.284496736) * s + 0.254829592) * s;
  return Math.sign(x) * (1 - poly * Math.exp(-ax * ax));
}

function logRankP(rowsA, rowsB) {
  const records = rowsA
    .map((r) => ({ time: r[TIME], event: r[EVENT], arm: 0 }))
    .concat(rowsB.map((r) => ({ time: r[TIME], event: r[EVENT], arm: 1 })));
  const uniqueTimes = [...new Set(records.map((r) => r.time))].sort((a, b) => a - b);

  let nA = rowsA.length;
  let nB = rowsB.length;
  let observedA = 0;
  let expectedA = 0;
  let variance = 0;

  for (const time of uniqueTimes) {
    const atT = records.filter((r) => r.time === time);
    const dA = atT.filter((r) => r.arm === 0 && r.event === 1).length;
    const d = dA + atT.filter((r) => r.arm === 1 && r.event === 1).length;
    const nTotal = nA + nB;
    if (d > 0 && nTotal > 1) {
      observedA += dA;
      expectedA += (d * nA) / nTotal;
      variance += (d * (nA / nTotal) * (nB / nTotal) * (nTotal - d)) / (nTotal - 1);
    }
    nA -= atT.filter((r) => r.arm === 0).length;
    nB -= atT.length - atT.filter((r) => r.arm === 0).length;
  }

  const z = (observedA - expectedA) / Math.sqrt(variance);
  return 1 - erf(Math.abs(z) / Math.SQRT2);
}

const groups = [...new Set(data.map((d) => d[GROUP]))];
const rowsByGroup = groups.map((g) => data.filter((d) => d[GROUP] === g));
const times = data.map((d) => d[TIME]).filter((v) => v != null);
const horizon = Math.ceil(Math.max(...times) / 6) * 6;
const curves = rowsByGroup.map((rows) => kaplanMeier(rows, horizon));

let subtitle = "Tick marks show censored patients";
if (groups.length === 2) {
  const p = logRankP(rowsByGroup[0], rowsByGroup[1]);
  subtitle = `Log-rank test: ${p < 0.001 ? "p < 0.001" : `p = ${p.toFixed(3)}`} · tick marks show censored patients`;
}

// Each arm contributes 4 datasets: a hidden CI floor, a filled CI ceiling
// (shaded band between the two), the visible step curve, and a tick-mark
// layer at censoring times. Only the step-curve datasets carry a label so
// the legend shows just the arms, not the CI/censor plumbing.
const datasets = curves.flatMap((km, i) => {
  const color = t.palette[i];
  const asPoints = (ys) => km.stepTimes.map((time, k) => ({ x: time, y: ys[k] }));
  return [
    { label: "", data: asPoints(km.ciLower), stepped: true, borderWidth: 0, pointRadius: 0, fill: false },
    {
      label: "",
      data: asPoints(km.ciUpper),
      stepped: true,
      borderWidth: 0,
      pointRadius: 0,
      backgroundColor: `${color}33`, // ~20% opacity
      fill: "-1",
    },
    {
      label: groups[i],
      data: asPoints(km.stepSurvival),
      stepped: true,
      borderColor: color,
      backgroundColor: color,
      borderWidth: 3.5,
      pointRadius: 0,
      fill: false,
    },
    {
      label: "",
      data: km.censorPoints.map((c) => ({ x: c.time, y: c.survival })),
      showLine: false,
      pointStyle: "line",
      pointRotation: 90,
      pointRadius: 9,
      pointBorderWidth: 2,
      borderColor: color,
      backgroundColor: color,
    },
  ];
});

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "line",
  data: { datasets },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    plugins: {
      title: {
        display: true,
        text: "survival-kaplan-meier · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
      },
      subtitle: {
        display: true,
        text: subtitle,
        color: t.inkSoft,
        font: { size: 15 },
        padding: { bottom: 12 },
      },
      legend: {
        labels: {
          color: t.ink,
          font: { size: 16 },
          filter: (item, chartData) => chartData.datasets[item.datasetIndex].label !== "",
        },
      },
    },
    scales: {
      x: {
        type: "linear",
        min: 0,
        max: horizon,
        ticks: { color: t.inkSoft, font: { size: 14 }, stepSize: 6 },
        grid: { color: t.grid },
        title: { display: true, text: TIME, color: t.ink, font: { size: 16 } },
      },
      y: {
        min: 0,
        max: 1.02, // headroom so the 100% curve and its band are not clipped
        // a probability has no tick above 100%
        afterBuildTicks: (axis) => {
          axis.ticks = axis.ticks.filter((tick) => tick.value < 1 - 1e-9).concat({ value: 1 });
        },
        ticks: {
          color: t.inkSoft,
          font: { size: 14 },
          stepSize: 0.2,
          callback: (value) => `${Math.round(value * 100)}%`,
        },
        grid: { color: t.grid },
        title: { display: true, text: "Survival Probability", color: t.ink, font: { size: 16 } },
      },
    },
  },
});
