// anyplot.ai
// funnel-meta-analysis: Meta-Analysis Funnel Plot for Publication Bias
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const EFFECT = "Log Odds Ratio";  // role: effect_size
const SE = "Standard Error";  // role: std_error

// Data: 15 RCTs comparing drug vs placebo — log odds ratios and standard errors
const data = [
  { [EFFECT]: 0.52, [SE]: 0.18 },
  { [EFFECT]: 0.41, [SE]: 0.22 },
  { [EFFECT]: 0.28, [SE]: 0.31 },
  { [EFFECT]: 0.35, [SE]: 0.14 },
  { [EFFECT]: 0.18, [SE]: 0.25 },
  { [EFFECT]: 0.60, [SE]: 0.38 },
  { [EFFECT]: 0.45, [SE]: 0.12 },
  { [EFFECT]: 0.22, [SE]: 0.28 },
  { [EFFECT]: -0.05, [SE]: 0.42 },
  { [EFFECT]: 0.38, [SE]: 0.16 },
  { [EFFECT]: 0.55, [SE]: 0.34 },
  { [EFFECT]: 0.30, [SE]: 0.20 },
  { [EFFECT]: 0.48, [SE]: 0.45 },
  { [EFFECT]: 0.15, [SE]: 0.37 },
  { [EFFECT]: 0.62, [SE]: 0.11 },
];

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[EFFECT] != null && d[SE] != null);

// Inverse-variance weighted pooled effect
const weights = rows.map((d) => 1 / (d[SE] * d[SE]));
const totalWeight = weights.reduce((a, b) => a + b, 0);
const summaryEffect = rows.reduce((sum, d, i) => sum + weights[i] * d[EFFECT], 0) / totalWeight;
const maxWeight = Math.max(...weights);
const minWeight = Math.min(...weights);

const maxSE = Math.max(...rows.map((d) => d[SE])) * 1.15;
const axisMax = Math.ceil(maxSE * 10) / 10;  // round up to avoid duplicate boundary tick

// Funnel boundaries: apex at (summaryEffect, 0), base at SE=maxSE
const funnelLeft  = [{ x: summaryEffect, y: 0 }, { x: summaryEffect - 1.96 * maxSE, y: maxSE }];
const funnelRight = [{ x: summaryEffect, y: 0 }, { x: summaryEffect + 1.96 * maxSE, y: maxSE }];

// Mount canvas
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "scatter",
  data: {
    datasets: [
      // Funnel left boundary — in legend as "95% CI"
      {
        type: "line",
        label: "95% Confidence Interval",
        data: funnelLeft,
        borderColor: t.palette[1],
        backgroundColor: "transparent",
        borderWidth: 2,
        borderDash: [8, 5],
        pointRadius: 0,
        pointStyle: "line",
        tension: 0,
        fill: false,
      },
      // Funnel right boundary — hidden from legend
      {
        type: "line",
        label: "_funnel_right",
        data: funnelRight,
        borderColor: t.palette[1],
        backgroundColor: "transparent",
        borderWidth: 2,
        borderDash: [8, 5],
        pointRadius: 0,
        pointStyle: "line",
        tension: 0,
        fill: false,
      },
      // Pooled effect vertical line
      {
        type: "line",
        label: `Pooled effect (${summaryEffect.toFixed(2)})`,
        data: [{ x: summaryEffect, y: 0 }, { x: summaryEffect, y: maxSE }],
        borderColor: t.palette[0],
        backgroundColor: "transparent",
        borderWidth: 2.5,
        pointRadius: 0,
        pointStyle: "line",
        tension: 0,
      },
      // Null effect reference line
      {
        type: "line",
        label: "Null effect (0)",
        data: [{ x: 0, y: 0 }, { x: 0, y: maxSE }],
        borderColor: t.inkSoft,
        backgroundColor: "transparent",
        borderWidth: 1.5,
        borderDash: [4, 4],
        pointRadius: 0,
        pointStyle: "line",
        tension: 0,
      },
      // Individual study points — Imprint palette position 1 as first series
      {
        type: "scatter",
        label: "Studies",
        data: rows.map((d) => ({ x: d[EFFECT], y: d[SE] })),
        backgroundColor: t.palette[0] + "CC",
        borderColor: t.pageBg,
        borderWidth: 2,
        // marker area grows with study weight (inverse variance)
        pointRadius: weights.map((w) => 6 + 8 * (w - minWeight) / (maxWeight - minWeight || 1)),
        pointHoverRadius: 14,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 10, right: 40, bottom: 10, left: 10 } },
    plugins: {
      title: {
        display: true,
        text: "funnel-meta-analysis · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "600" },
        padding: { top: 16, bottom: 20 },
      },
      legend: {
        display: true,
        position: "bottom",
        labels: {
          color: t.inkSoft,
          font: { size: 14 },
          padding: 24,
          usePointStyle: true,
          filter: item => !item.text.startsWith("_"),
        },
      },
    },
    scales: {
      x: {
        title: {
          display: true,
          text: EFFECT,
          color: t.ink,
          font: { size: 16, weight: "500" },
          padding: { top: 10 },
        },
        ticks: { color: t.inkSoft, font: { size: 13 } },
        grid: { color: t.grid },
        border: { display: false },
      },
      y: {
        reverse: true,
        min: 0,
        max: axisMax,
        title: {
          display: true,
          text: SE,
          color: t.ink,
          font: { size: 16, weight: "500" },
        },
        ticks: { color: t.inkSoft, font: { size: 13 } },
        grid: { color: t.grid },
        border: { display: false },
      },
    },
  },
});
