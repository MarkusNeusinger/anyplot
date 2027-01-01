// anyplot.ai
// forest-basic: Meta-Analysis Forest Plot
// Library: chartjs 4.6.1 | JavaScript 22.24.0
// Quality: pending | Updated: 2026-12-26

const t = window.ANYPLOT_TOKENS;
const MUTED = window.ANYPLOT_THEME === "dark" ? "#A8A79F" : "#6B6A63";

// Columns: set these to your data's column names
const STUDY = "Trial";  // role: study
const EFFECT = "Precipitation ratio";  // role: effect_size
const CI_LOWER = "CI lower";  // role: ci_lower
const CI_UPPER = "CI upper";  // role: ci_upper

// Constants
const NULL_EFFECT = 1;  // ratio of no effect
const TICKS = [0.5, 0.75, 1, 1.5, 2];  // plain ratios on the log axis
const POOLED_LABEL = "Pooled estimate";

// Data: replace this block with your own records, one object per row.
// Ten invented cloud seeding trials, in order of year: the ratio of precipitation
// from seeded to unseeded clouds with its 95 % interval. The pooled estimate and
// the weights are computed below from these rows.
const data = [
  { [STUDY]: "Kestrel Ridge 1974", [EFFECT]: 1.31, [CI_LOWER]: 0.82, [CI_UPPER]: 2.1 },
  { [STUDY]: "Mesa Verde 1977", [EFFECT]: 0.8, [CI_LOWER]: 0.55, [CI_UPPER]: 1.16 },
  { [STUDY]: "Oak Basin 1981", [EFFECT]: 1.12, [CI_LOWER]: 0.86, [CI_UPPER]: 1.46 },
  { [STUDY]: "Tern Valley 1985", [EFFECT]: 0.94, [CI_LOWER]: 0.7, [CI_UPPER]: 1.26 },
  { [STUDY]: "Salt Flats 1989", [EFFECT]: 1.4, [CI_LOWER]: 0.98, [CI_UPPER]: 2.0 },
  { [STUDY]: "Pine Hollow 1994", [EFFECT]: 1.06, [CI_LOWER]: 0.88, [CI_UPPER]: 1.28 },
  { [STUDY]: "Coyote Mesa 1998", [EFFECT]: 0.97, [CI_LOWER]: 0.8, [CI_UPPER]: 1.18 },
  { [STUDY]: "Ember Plateau 2003", [EFFECT]: 1.22, [CI_LOWER]: 0.95, [CI_UPPER]: 1.57 },
  { [STUDY]: "Falcon Range 2008", [EFFECT]: 1.07, [CI_LOWER]: 0.93, [CI_UPPER]: 1.23 },
  { [STUDY]: "Juniper Rim 2014", [EFFECT]: 1.1, [CI_LOWER]: 0.92, [CI_UPPER]: 1.32 },
];

// Plot: reads only data and the constants above
// Inverse-variance pooling on the log ratio; each standard error comes from its 95 % interval
const logRatio = data.map((d) => Math.log(d[EFFECT]));
const invVar = data.map((d) => 1 / ((Math.log(d[CI_UPPER]) - Math.log(d[CI_LOWER])) / (2 * 1.96)) ** 2);
const sumInvVar = invVar.reduce((a, b) => a + b, 0);
const pooledLog = invVar.reduce((a, w, i) => a + w * logRatio[i], 0) / sumInvVar;
const pooledSe = 1 / Math.sqrt(sumInvVar);
const pooled = {
  [STUDY]: POOLED_LABEL,
  [EFFECT]: Math.exp(pooledLog),
  [CI_LOWER]: Math.exp(pooledLog - 1.96 * pooledSe),
  [CI_UPPER]: Math.exp(pooledLog + 1.96 * pooledSe),
};
const labels = [...data.map((d) => d[STUDY]), pooled[STUDY]];
const pooledRow = labels.length - 1;
const DIAMOND_HALF_HEIGHT = 0.3;
// Marker area follows the weight, so the side grows with its square root
const weights = invVar.map((w) => w / Math.max(...invVar));
const MAX_RADIUS = 24;
const MIN_RADIUS = 6;
const radii = weights.map((w) => Math.max(MIN_RADIUS, MAX_RADIUS * Math.sqrt(w)));
const axisMin = Math.min(Math.min(...TICKS), ...data.map((d) => d[CI_LOWER] / 1.05));
const axisMax = Math.max(Math.max(...TICKS), ...data.map((d) => d[CI_UPPER] * 1.05));

// The legend key of each dataset has the shape of its marks
const KEY_STYLES = [
  { pointStyle: "line", lineDash: [6, 4], lineWidth: 2, strokeStyle: MUTED },
  { pointStyle: "line", lineDash: [], lineWidth: 4, strokeStyle: MUTED },
  { pointStyle: "rect", lineDash: [], lineWidth: 0 },
  { pointStyle: "rectRot", lineDash: [], lineWidth: 0 },
];

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

const title = "Cloud Seeding and Precipitation · forest-basic · javascript · chartjs · anyplot.ai";
const fmt = (v) => v.toFixed(2);

new Chart(canvas, {
  type: "bar",
  data: {
    labels,
    datasets: [
      {
        label: "No effect (ratio = 1)",
        type: "line",
        order: 1,
        data: labels.map((label) => ({ x: NULL_EFFECT, y: label })),
        borderColor: MUTED,
        borderDash: [8, 5],
        borderWidth: 2,
        pointRadius: 0,
        pointHoverRadius: 0,
        fill: false,
        tension: 0,
      },
      {
        label: "95% confidence interval",
        order: 3,
        data: [...data.map((d) => [d[CI_LOWER], d[CI_UPPER]]), null],
        backgroundColor: MUTED,
        barThickness: 4,
        borderSkipped: false,
      },
      {
        label: "Trial ratio (square area ∝ weight)",
        type: "scatter",
        order: 0,
        data: data.map((d) => ({ x: d[EFFECT], y: d[STUDY] })),
        pointStyle: "rect",
        pointRadius: radii,
        pointHoverRadius: radii,
        backgroundColor: t.palette[0],
        borderWidth: 0,
      },
      {
        label: "Pooled ratio (95% CI)",
        type: "scatter",
        order: 2,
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
        pointHoverRadius: 0,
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
    interaction: { mode: "nearest", axis: "y", intersect: false },
    plugins: {
      title: { display: true, text: title, color: t.ink, font: { size: 22 }, padding: { bottom: 14 } },
      legend: {
        position: "bottom",
        // a click on a key changes nothing
        onClick: () => {},
        labels: {
          color: t.ink,
          font: { size: 14 },
          usePointStyle: true,
          boxWidth: 22,
          boxHeight: 14,
          generateLabels: (chart) =>
            Chart.defaults.plugins.legend.labels.generateLabels(chart).map((item) => ({
              ...item,
              ...KEY_STYLES[item.datasetIndex],
              hidden: false,
            })),
        },
      },
      tooltip: {
        // one tooltip per row: its name and the ratio with its interval
        filter: (item, i) => i === 0,
        callbacks: {
          title: (items) => labels[items[0].dataset.yAxisID === "yRows" ? pooledRow : items[0].dataIndex],
          label: (item) => {
            // the diamond's points and the last row of the null line belong to the pooled row
            const row = item.dataset.yAxisID === "yRows" || item.dataIndex >= data.length ? pooled : data[item.dataIndex];
            return `${fmt(row[EFFECT])} (${fmt(row[CI_LOWER])} to ${fmt(row[CI_UPPER])})`;
          },
        },
      },
    },
    scales: {
      x: {
        type: "logarithmic",
        min: axisMin,
        max: axisMax,
        afterBuildTicks: (scale) => {
          scale.ticks = TICKS.filter((v) => v >= scale.min && v <= scale.max).map((value) => ({ value }));
        },
        ticks: {
          color: t.inkSoft,
          font: { size: 14 },
          callback: (value) => `${value}`,
        },
        grid: { color: t.grid },
        title: { display: true, text: "Precipitation ratio, seeded to unseeded clouds (95% CI, log scale)", color: t.ink, font: { size: 16 } },
      },
      y: {
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { display: false },
      },
      yRows: { type: "linear", bounds: "data", offset: false, display: false, reverse: true, ticks: { display: false }, grid: { display: false }, min: -0.5, max: labels.length - 0.5 },
    },
  },
});
