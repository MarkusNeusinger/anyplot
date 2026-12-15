// anyplot.ai
// forest-basic: Meta-Analysis Forest Plot
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;
const MUTED = window.ANYPLOT_THEME === "dark" ? "#A8A79F" : "#6B6A63";

// Columns: set these to your data's column names
const STUDY = "Study";  // role: study
const EFFECT = "Odds ratio";  // role: effect_size
const CI_LOWER = "CI lower";  // role: ci_lower
const CI_UPPER = "CI upper";  // role: ci_upper
const WEIGHT = "Weight (%)";  // role: weight

// Constants
const NULL_EFFECT = 1;  // odds ratio of no effect

// Data: replace this block with your own records, one object per row.
// Meta-analysis of 11 randomized controlled trials comparing a new therapy
// against placebo on treatment response (odds ratio > 1 favors the therapy);
// the pooled estimate is computed below from these rows.
const data = [
  { [STUDY]: "Anderson 2014", [EFFECT]: 1.35, [CI_LOWER]: 0.82, [CI_UPPER]: 2.22, [WEIGHT]: 5.4 },
  { [STUDY]: "Bianchi 2015", [EFFECT]: 1.62, [CI_LOWER]: 1.05, [CI_UPPER]: 2.5, [WEIGHT]: 6.8 },
  { [STUDY]: "Castillo 2016", [EFFECT]: 0.95, [CI_LOWER]: 0.58, [CI_UPPER]: 1.56, [WEIGHT]: 5.1 },
  { [STUDY]: "Dubois 2017", [EFFECT]: 1.88, [CI_LOWER]: 1.2, [CI_UPPER]: 2.94, [WEIGHT]: 7.2 },
  { [STUDY]: "Eriksson 2018", [EFFECT]: 1.41, [CI_LOWER]: 1.02, [CI_UPPER]: 1.95, [WEIGHT]: 11.5 },
  { [STUDY]: "Fujimoto 2018", [EFFECT]: 2.05, [CI_LOWER]: 1.18, [CI_UPPER]: 3.56, [WEIGHT]: 4.6 },
  { [STUDY]: "Gupta 2019", [EFFECT]: 1.22, [CI_LOWER]: 0.88, [CI_UPPER]: 1.69, [WEIGHT]: 10.3 },
  { [STUDY]: "Haddad 2020", [EFFECT]: 1.55, [CI_LOWER]: 1.15, [CI_UPPER]: 2.09, [WEIGHT]: 12.7 },
  { [STUDY]: "Ivanov 2021", [EFFECT]: 1.1, [CI_LOWER]: 0.71, [CI_UPPER]: 1.7, [WEIGHT]: 6.9 },
  { [STUDY]: "Jensen 2022", [EFFECT]: 1.78, [CI_LOWER]: 1.28, [CI_UPPER]: 2.48, [WEIGHT]: 9.8 },
  { [STUDY]: "Kowalski 2023", [EFFECT]: 1.48, [CI_LOWER]: 1.18, [CI_UPPER]: 1.86, [WEIGHT]: 19.7 },
];

// Plot: reads only data and the constants above
const studies = data;
// Inverse-variance pooling on the log odds ratio; each standard error comes from its 95 % interval
const logOr = studies.map((d) => Math.log(d[EFFECT]));
const invVar = studies.map((d) => 1 / ((Math.log(d[CI_UPPER]) - Math.log(d[CI_LOWER])) / (2 * 1.96)) ** 2);
const sumInvVar = invVar.reduce((a, b) => a + b, 0);
const pooledLog = invVar.reduce((a, w, i) => a + w * logOr[i], 0) / sumInvVar;
const pooledSe = 1 / Math.sqrt(sumInvVar);
const pooled = {
  [STUDY]: "Pooled Effect",
  [EFFECT]: Math.exp(pooledLog),
  [CI_LOWER]: Math.exp(pooledLog - 1.96 * pooledSe),
  [CI_UPPER]: Math.exp(pooledLog + 1.96 * pooledSe),
};
const labels = [...studies.map((d) => d[STUDY]), pooled[STUDY]];
const pooledRow = labels.length - 1;
const DIAMOND_HALF_HEIGHT = 0.3;
const axisMin = Math.floor(Math.min(...studies.map((d) => d[CI_LOWER])) * 0.69 * 10) / 10;
const axisMax = Math.ceil(Math.max(...studies.map((d) => d[CI_UPPER])) * 1.12 * 10) / 10;

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

const title = "forest-basic · javascript · chartjs · anyplot.ai";

new Chart(canvas, {
  type: "bar",
  data: {
    labels,
    datasets: [
      {
        label: "Null effect (OR = 1)",
        type: "line",
        data: labels.map((label) => ({ x: NULL_EFFECT, y: label })),
        borderColor: MUTED,
        borderDash: [8, 5],
        borderWidth: 2,
        pointRadius: 0,
        fill: false,
        tension: 0,
      },
      {
        label: "95% confidence interval",
        data: [...studies.map((d) => [d[CI_LOWER], d[CI_UPPER]]), null],
        backgroundColor: MUTED,
        barThickness: 4,
        borderSkipped: false,
      },
      {
        label: "Study OR (marker size ∝ weight)",
        type: "scatter",
        data: studies.map((d) => ({ x: d[EFFECT], y: d[STUDY] })),
        pointStyle: "rect",
        pointRadius: studies.map((d) => 5 + d[WEIGHT] * 0.75),
        pointHoverRadius: studies.map((d) => 5 + d[WEIGHT] * 0.75),
        backgroundColor: t.palette[0],
        borderWidth: 0,
      },
      {
        label: "Pooled OR (95% CI)",
        type: "scatter",
        showLine: true,
        yAxisID: "yRows",
        data: [
          { x: pooled[CI_LOWER], y: pooledRow },
          { x: pooled[EFFECT], y: pooledRow - DIAMOND_HALF_HEIGHT },
          { x: pooled[CI_UPPER], y: pooledRow },
          { x: pooled[EFFECT], y: pooledRow + DIAMOND_HALF_HEIGHT },
          { x: pooled[CI_LOWER], y: pooledRow },
        ],
        borderColor: t.ink,
        backgroundColor: t.ink,
        borderWidth: 2,
        pointRadius: 0,
        fill: "shape",
        tension: 0,
      },
    ],
  },
  options: {
    indexAxis: "y",
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 10, right: 40, bottom: 10, left: 10 } },
    plugins: {
      title: { display: true, text: title, color: t.ink, font: { size: 22 } },
      subtitle: {
        display: true,
        text: "Adjunct statin therapy vs. placebo · square markers sized by study weight · diamond = pooled estimate",
        color: t.inkSoft,
        font: { size: 14, style: "italic" },
        padding: { bottom: 12 },
      },
      legend: {
        position: "bottom",
        labels: { color: t.ink, font: { size: 14 }, boxHeight: 10, boxWidth: 10 },
      },
    },
    scales: {
      x: {
        type: "logarithmic",
        min: axisMin,
        max: axisMax,
        ticks: {
          color: t.inkSoft,
          font: { size: 14 },
          callback: (value) => {
            // label only 1, 2, 4 and 5 times a power of ten
            const mantissa = Math.round((value / 10 ** Math.floor(Math.log10(value))) * 100) / 100;
            return [1, 2, 4, 5].includes(mantissa) ? Math.round(value * 100) / 100 : null;
          },
        },
        grid: { color: t.grid },
        title: { display: true, text: "Odds Ratio (log scale)", color: t.ink, font: { size: 16 } },
      },
      y: {
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { display: false },
      },
      yRows: { type: "linear", bounds: "data", offset: false, display: false, reverse: true, ticks: { display: false }, grid: { display: false }, min: -0.5, max: labels.length - 0.5 },
    },
  },
});
