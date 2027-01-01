// anyplot.ai
// bar-diverging: Diverging Bar Chart
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const TOPIC = "Topic"; // role: category
const SCORE = "Net Agreement Score (%)"; // role: value

// Data: replace this block with your own records, one object per row
// Employee engagement survey: net agreement score (% agree − % disagree) per topic.
const data = [
  { [TOPIC]: "Career Growth", [SCORE]: 62 },
  { [TOPIC]: "Work-Life Balance", [SCORE]: 48 },
  { [TOPIC]: "Team Collaboration", [SCORE]: 31 },
  { [TOPIC]: "Remote Flexibility", [SCORE]: 14 },
  { [TOPIC]: "Job Security", [SCORE]: -8 },
  { [TOPIC]: "Training & Development", [SCORE]: -19 },
  { [TOPIC]: "Management Support", [SCORE]: -33 },
  { [TOPIC]: "Compensation", [SCORE]: -45 },
];

// Plot: reads only data and the constants above
const positiveColor = t.palette[0]; // #009E73 brand green — sentiment: agree
const negativeColor = t.palette[4]; // #AE3030 matte red — sentiment: disagree

// Sorted descending by net score so strongest agreement sits on top
const rows = data.filter((d) => d[SCORE] != null).sort((a, b) => b[SCORE] - a[SCORE]);
const scores = rows.map((d) => d[SCORE]);
// Next multiple of 10 strictly above the largest magnitude, so the end label of the longest bar has room
const bound = (Math.floor(Math.max(...scores.map(Math.abs)) / 10) + 1) * 10;
const isDark = window.ANYPLOT_THEME === "dark";

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// Title fontsize scaled against this spec's own mandated-title length
const mandatedTitle = "bar-diverging · javascript · chartjs · anyplot.ai";
const title = `Employee Engagement Survey · ${mandatedTitle}`;
const titleFontSize = Math.round(26 * Math.min(1, (mandatedTitle.length * 1.8) / title.length));

// End-of-bar signed value labels (canvas-drawn plugin)
const valueLabelsPlugin = {
  id: "valueLabels",
  afterDatasetsDraw(chart) {
    const { ctx } = chart;
    const meta = chart.getDatasetMeta(0);
    ctx.save();
    ctx.font = "700 20px sans-serif";
    ctx.textBaseline = "middle";
    meta.data.forEach((bar, i) => {
      const value = scores[i];
      // Dark theme: light ink for contrast; light theme: the bar's own color
      ctx.fillStyle = isDark ? t.ink : value >= 0 ? positiveColor : negativeColor;
      ctx.textAlign = value >= 0 ? "left" : "right";
      ctx.fillText(`${value > 0 ? "+" : ""}${value}`, bar.x + (value >= 0 ? 8 : -8), bar.y);
    });
    ctx.restore();
  },
};

new Chart(canvas, {
  type: "bar",
  data: {
    labels: rows.map((d) => d[TOPIC]),
    datasets: [
      {
        label: SCORE,
        data: scores,
        backgroundColor: scores.map((v) => (v >= 0 ? positiveColor : negativeColor)),
        borderWidth: 0,
        borderRadius: 3,
      },
    ],
  },
  plugins: [valueLabelsPlugin],
  options: {
    indexAxis: "y",
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 20, right: 36, bottom: 16, left: 12 } },
    plugins: {
      title: { display: true, text: title, color: t.ink, font: { size: titleFontSize, weight: "500" } },
      legend: { display: false },
    },
    scales: {
      x: {
        min: -bound,
        max: bound,
        title: { display: true, text: SCORE, color: t.ink, font: { size: 15 } },
        ticks: { color: t.inkSoft, font: { size: 13 } },
        grid: {
          color: (ctx) => (ctx.tick.value === 0 ? t.ink : t.grid),
          lineWidth: (ctx) => (ctx.tick.value === 0 ? 2 : 1),
        },
        border: { display: false },
      },
      y: {
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { display: false },
        border: { display: false },
      },
    },
  },
});
