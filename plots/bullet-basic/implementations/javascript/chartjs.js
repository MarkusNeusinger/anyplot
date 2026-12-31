// anyplot.ai
// bullet-basic: Basic Bullet Chart
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;
const theme = window.ANYPLOT_THEME || "light";

// Grayscale bands read as chrome (structural, not data): built from the ink
// token so they stay theme-adaptive while staying strictly grayscale.
const inkRGB = theme === "light" ? "26,26,23" : "240,239,232";
const bandColors = [`rgba(${inkRGB},0.14)`, `rgba(${inkRGB},0.26)`, `rgba(${inkRGB},0.40)`];

// Constants
const BAND_NAMES = ["Poor", "Satisfactory", "Good"]; // qualitative range names, low to high

// Columns: set these to your data's column names
const LABEL = "Metric"; // role: label
const ACTUAL = "Actual"; // role: actual
const TARGET = "Target"; // role: target
const RANGES = ["Poor limit", "Satisfactory limit", "Good limit"]; // role: range_

// Data: replace this block with your own records, one object per row.
// Quarterly KPIs normalized to a common "% of target" scale so the bullets
// stay comparable at a glance. Market Share lands in the "Poor" band so the
// example covers all three qualitative outcomes.
const data = [
  { [LABEL]: "Revenue Growth", [ACTUAL]: 92, [TARGET]: 100, [RANGES[0]]: 60, [RANGES[1]]: 85, [RANGES[2]]: 140 },
  { [LABEL]: "Customer Retention", [ACTUAL]: 105, [TARGET]: 100, [RANGES[0]]: 60, [RANGES[1]]: 85, [RANGES[2]]: 140 },
  { [LABEL]: "Market Share", [ACTUAL]: 45, [TARGET]: 100, [RANGES[0]]: 60, [RANGES[1]]: 85, [RANGES[2]]: 140 },
  { [LABEL]: "Net Promoter Score", [ACTUAL]: 130, [TARGET]: 100, [RANGES[0]]: 60, [RANGES[1]]: 85, [RANGES[2]]: 140 },
];

// Plot: reads only data and the constants above
const topValue = Math.max(
  ...data.flatMap((d) => [d[ACTUAL], d[TARGET], ...RANGES.map((r) => d[r])]).filter((v) => v != null),
);
// The axis ends on a tick of the step, so the last interval is a full one
const TICK_STEP = 20;
const axisMax = Math.ceil((topValue * 1.05) / TICK_STEP) * TICK_STEP;

// --- Mount -------------------------------------------------------------------
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// --- Custom draw: qualitative bands + target ticks + value labels -----------
// Core Chart.js plugin API (beforeDatasetsDraw / afterDatasetsDraw hooks) — no
// external plugin package. Chart.js's `grouped: false` does not actually
// overlay multiple bar datasets on the same row in this version (each dataset
// still gets its own lane), so bands, target ticks, and labels are all drawn
// manually here off the single "Actual" bar's own row geometry — guaranteeing
// every visual element for a row shares one y-center and never drifts apart.
// Band height: most of the category lane, so bands fill the row
const bulletBandHeight = (chart) => (chart.chartArea.bottom - chart.chartArea.top) / data.length * 0.8;

const bulletExtrasPlugin = {
  id: "bulletExtras",
  beforeDatasetsDraw(chart) {
    const { ctx, scales } = chart;
    const meta = chart.getDatasetMeta(0);
    const bandThickness = bulletBandHeight(chart);
    const half = bandThickness / 2;
    ctx.save();
    data.forEach((d, i) => {
      const row = meta.data[i];
      const bounds = [0, ...RANGES.map((r) => d[r])];
      bounds.slice(1).forEach((hi, bandIdx) => {
        const x0 = scales.x.getPixelForValue(bounds[bandIdx]);
        const x1 = scales.x.getPixelForValue(hi);
        ctx.fillStyle = bandColors[bandIdx];
        ctx.fillRect(x0, row.y - half, x1 - x0, bandThickness);
      });
    });
    ctx.restore();
  },
  afterDatasetsDraw(chart) {
    const { ctx, scales } = chart;
    const meta = chart.getDatasetMeta(0);
    const half = (bulletBandHeight(chart) / 2) * 1.2;
    ctx.save();
    data.forEach((d, i) => {
      const row = meta.data[i];
      const targetX = scales.x.getPixelForValue(d[TARGET]);
      ctx.strokeStyle = t.ink;
      ctx.lineWidth = 4;
      ctx.beginPath();
      ctx.moveTo(targetX, row.y - half);
      ctx.lineTo(targetX, row.y + half);
      ctx.stroke();

      ctx.fillStyle = t.ink;
      ctx.font = "600 16px sans-serif";
      ctx.textBaseline = "middle";
      ctx.textAlign = "left";
      ctx.fillText(`${d[ACTUAL]}%`, row.x + 10, row.y);
    });
    ctx.restore();
  },
};

// --- Chart ---------------------------------------------------------------------
new Chart(canvas, {
  type: "bar",
  data: {
    labels: data.map((d) => d[LABEL]),
    datasets: [
      {
        label: ACTUAL,
        data: data.map((d) => [0, d[ACTUAL]]),
        backgroundColor: t.palette[0],
        barPercentage: 0.3,
        categoryPercentage: 0.8,
        borderWidth: 0,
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
        text: "Quarterly KPI Dashboard · bullet-basic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
      },
      // Hover box (interactive page only): metric name, then Actual and Target lines
      tooltip: {
        backgroundColor: t.elevatedBg,
        titleColor: t.ink,
        bodyColor: t.ink,
        borderColor: t.grid,
        borderWidth: 1,
        displayColors: false,
        callbacks: {
          title: (items) => items[0].label,
          label: (item) => [`${ACTUAL}: ${data[item.dataIndex][ACTUAL]}%`, `${TARGET}: ${data[item.dataIndex][TARGET]}%`],
        },
      },
      legend: {
        position: "bottom",
        labels: {
          color: t.ink,
          font: { size: 16 },
          generateLabels: () => [
            ...BAND_NAMES.map((text, i) => ({ text, fillStyle: bandColors[i], strokeStyle: bandColors[i], lineWidth: 0, fontColor: t.ink })),
            { text: ACTUAL, fillStyle: t.palette[0], strokeStyle: t.palette[0], lineWidth: 0, fontColor: t.ink },
            { text: TARGET, fillStyle: t.ink, strokeStyle: t.ink, lineWidth: 0, fontColor: t.ink },
          ],
        },
      },
    },
    scales: {
      x: {
        min: 0,
        max: axisMax,
        ticks: { color: t.inkSoft, font: { size: 14 }, stepSize: TICK_STEP, callback: (v) => `${v}%` },
        grid: { color: t.grid },
        title: { display: true, text: "Percent of Quarterly Target", color: t.ink, font: { size: 16 } },
      },
      y: {
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { display: false },
      },
    },
  },
  plugins: [bulletExtrasPlugin],
});
