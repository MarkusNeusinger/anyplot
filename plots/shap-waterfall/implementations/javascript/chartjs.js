// anyplot.ai
// shap-waterfall: SHAP Waterfall Plot for Feature Attribution
// Library: chartjs 4.4.7 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-09

const t = window.ANYPLOT_TOKENS;
const POSITIVE_COLOR = t.palette[4]; // #AE3030 matte red (Imprint) — SHAP convention: pushes prediction up
const NEGATIVE_COLOR = t.palette[2]; // #4467A3 blue (Imprint) — SHAP convention: pushes prediction down
const TOTAL_COLOR = t.ink; // neutral — theme-adaptive baseline/total anchor

// Columns: set these to your data's column names
const FEATURE = "Feature"; // role: feature
const SHAP = "SHAP value (probability points)"; // role: shap_value
const BASE = "Base value (%)"; // role: base_value
const OUTCOME = "Predicted Approval Probability (%)"; // role: extra

// Data: loan-approval model, SHAP attribution for one applicant (replace with your own records)
const data = [
  { [FEATURE]: "Income", [SHAP]: 18.5, [BASE]: 45.0 },
  { [FEATURE]: "Missed Payments (12mo)", [SHAP]: -14.2, [BASE]: 45.0 },
  { [FEATURE]: "Credit Score", [SHAP]: 12.8, [BASE]: 45.0 },
  { [FEATURE]: "Debt-to-Income Ratio", [SHAP]: -9.6, [BASE]: 45.0 },
  { [FEATURE]: "Credit History Length", [SHAP]: 7.3, [BASE]: 45.0 },
  { [FEATURE]: "Recent Credit Inquiries", [SHAP]: -6.1, [BASE]: 45.0 },
  { [FEATURE]: "Employment Length", [SHAP]: 5.4, [BASE]: 45.0 },
  { [FEATURE]: "Existing Loans", [SHAP]: -4.2, [BASE]: 45.0 },
  { [FEATURE]: "Savings Balance", [SHAP]: 3.1, [BASE]: 45.0 },
  { [FEATURE]: "Loan Amount", [SHAP]: -2.5, [BASE]: 45.0 },
  { [FEATURE]: "Open Accounts", [SHAP]: -1.8, [BASE]: 45.0 },
  { [FEATURE]: "Age", [SHAP]: 0.9, [BASE]: 45.0 },
];

// Plot: reads only data and the constants above
// Cumulative waterfall rows: a leading "Base value" total, one floating segment
// per feature ordered by |shap| descending, a trailing "Final prediction" total.
const contributions = data
  .filter((d) => d[SHAP] != null)
  .sort((a, b) => Math.abs(b[SHAP]) - Math.abs(a[SHAP]));
const BASE_VALUE = data.find((d) => d[BASE] != null)?.[BASE] ?? 0;
const FINAL_VALUE = contributions.reduce((sum, d) => sum + d[SHAP], BASE_VALUE);

let running = BASE_VALUE;
const rows = [{ label: "Base value", start: 0, end: BASE_VALUE, kind: "total", displayValue: BASE_VALUE }];
for (const d of contributions) {
  const start = running;
  running += d[SHAP];
  rows.push({
    label: d[FEATURE],
    start,
    end: running,
    kind: d[SHAP] >= 0 ? "positive" : "negative",
    displayValue: d[SHAP],
  });
}
rows.push({ label: "Final prediction", start: 0, end: FINAL_VALUE, kind: "total", displayValue: FINAL_VALUE });

const rowColor = (row) =>
  row.kind === "total" ? TOTAL_COLOR : row.kind === "positive" ? POSITIVE_COLOR : NEGATIVE_COLOR;
const lowest = Math.min(...rows.map((r) => Math.min(r.start, r.end)));
const highest = Math.max(...rows.map((r) => Math.max(r.start, r.end)));

// --- Mount -------------------------------------------------------------------
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// --- Custom plugin: cumulative-flow connectors + per-bar value labels --------
// (native Chart.js plugin API — plain canvas drawing, no external package)
const waterfallAnnotations = {
  id: "shapWaterfallAnnotations",
  afterDatasetsDraw(chart) {
    const { ctx, scales } = chart;
    const meta = chart.getDatasetMeta(0);
    const xScale = scales.x;

    ctx.save();
    ctx.setLineDash([5, 4]);
    ctx.strokeStyle = t.grid;
    ctx.lineWidth = 1.5;
    for (let i = 0; i < rows.length - 1; i++) {
      const barA = meta.data[i].getProps(["y", "height"], true);
      const barB = meta.data[i + 1].getProps(["y", "height"], true);
      const xPix = xScale.getPixelForValue(rows[i].end);
      ctx.beginPath();
      ctx.moveTo(xPix, barA.y + barA.height / 2);
      ctx.lineTo(xPix, barB.y - barB.height / 2);
      ctx.stroke();
    }
    ctx.setLineDash([]);

    ctx.font = `600 15px ${Chart.defaults.font.family}`;
    ctx.textBaseline = "middle";
    ctx.textAlign = "left";
    rows.forEach((row, i) => {
      const bar = meta.data[i].getProps(["y"], true);
      const rightEdge = Math.max(xScale.getPixelForValue(row.start), xScale.getPixelForValue(row.end));
      if (row.kind === "total") {
        ctx.fillStyle = t.ink;
        ctx.fillText(`${row.displayValue.toFixed(1)}%`, rightEdge + 10, bar.y);
      } else {
        const sign = row.displayValue > 0 ? "+" : "−";
        ctx.fillStyle = t.inkSoft;
        ctx.fillText(`${sign}${Math.abs(row.displayValue).toFixed(1)}`, rightEdge + 10, bar.y);
      }
    });
    ctx.restore();
  },
};

// --- Chart ---------------------------------------------------------------
new Chart(canvas, {
  type: "bar",
  data: {
    labels: rows.map((r) => r.label),
    datasets: [
      {
        data: rows.map((r) => [r.start, r.end]),
        backgroundColor: rows.map(rowColor),
        borderRadius: 4,
        borderSkipped: false,
        barPercentage: 0.6,
        categoryPercentage: 0.85,
      },
    ],
  },
  options: {
    indexAxis: "y",
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { left: 16, right: 60 } },
    plugins: {
      title: {
        display: true,
        text: "shap-waterfall · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
      },
      legend: {
        position: "top",
        onClick: () => {},
        labels: {
          color: t.ink,
          font: { size: 16 },
          generateLabels: () =>
            [
              ["Positive contribution", POSITIVE_COLOR],
              ["Negative contribution", NEGATIVE_COLOR],
              ["Base value / prediction", TOTAL_COLOR],
            ].map(([text, color], index) => ({ text, fillStyle: color, strokeStyle: color, fontColor: t.ink, index })),
        },
      },
      tooltip: {
        callbacks: {
          title: () => "",
          label: (ctx) => {
            const row = rows[ctx.dataIndex];
            if (row.kind === "total") return `${row.label}: ${row.displayValue.toFixed(1)}%`;
            const sign = row.displayValue > 0 ? "+" : "";
            return `${row.label}: ${sign}${row.displayValue.toFixed(1)} pts`;
          },
        },
      },
    },
    scales: {
      x: {
        suggestedMin: Math.min(0, lowest),
        suggestedMax: highest * 1.1,
        ticks: { color: t.inkSoft, font: { size: 14 }, callback: (v) => `${v}%` },
        grid: { color: t.grid },
        title: { display: true, text: OUTCOME, color: t.ink, font: { size: 16 } },
      },
      y: {
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { display: false },
      },
    },
  },
  plugins: [waterfallAnnotations],
});
