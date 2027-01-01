// anyplot.ai
// bump-basic: Basic Bump Chart
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const WEEK = "Week"; // role: period
const PLATFORM = "Platform"; // role: entity
const RANK = "Rank"; // role: rank

// Data: replace this block with your own records, one object per row
// Weekly top-6 podcast chart (invented shows, 1 = most popular).
const weeklyRanks = {
  "Biscuit Atlas": [1, 1, 2, 1, 1, 1, 2, 2],
  "Paper Comet": [2, 3, 1, 2, 2, 3, 3, 3],
  "Attic Weather": [3, 2, 3, 3, 4, 4, 4, 4],
  "Tide Almanac": [4, 4, 4, 5, 5, 5, 5, 5],
  "Slow Orchard": [6, 6, 5, 4, 3, 2, 1, 1],
  "Velvet Gravel": [5, 5, 6, 6, 6, 6, 6, 6],
};
const data = Object.entries(weeklyRanks).flatMap(([platform, ranks]) =>
  ranks.map((rank, w) => ({ [WEEK]: `Wk ${w + 1}`, [PLATFORM]: platform, [RANK]: rank })),
);

// Plot: reads only data and the constants above
const weeks = [...new Set(data.map((d) => d[WEEK]))];
const platforms = [...new Set(data.map((d) => d[PLATFORM]))];
const ranks = data.map((d) => d[RANK]).filter((v) => v != null);

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// Direct labels: right of each line's last point, level with it
const LABEL_FONT = "16px sans-serif";
const LABEL_GAP = 14;
const measure = canvas.getContext("2d");
measure.font = LABEL_FONT;
const labelWidth = Math.max(...platforms.map((p) => measure.measureText(p).width));
const endLabels = {
  id: "endLabels",
  afterDatasetsDraw(chart) {
    const { ctx } = chart;
    ctx.save();
    ctx.font = LABEL_FONT;
    ctx.fillStyle = t.ink;
    ctx.textAlign = "left";
    ctx.textBaseline = "middle";
    chart.data.datasets.forEach((ds, i) => {
      const pts = chart.getDatasetMeta(i).data;
      const last = pts[pts.length - 1];
      ctx.fillText(ds.label, last.x + LABEL_GAP, last.y);
    });
    ctx.restore();
  },
};

new Chart(canvas, {
  type: "line",
  data: {
    labels: weeks,
    datasets: platforms.map((platform, i) => ({
      label: platform,
      data: weeks.map((w) => data.find((d) => d[WEEK] === w && d[PLATFORM] === platform)?.[RANK] ?? null),
      borderColor: t.palette[i],
      backgroundColor: t.palette[i],
      borderWidth: 3,
      pointRadius: 7,
      pointHoverRadius: 7,
      pointBackgroundColor: t.palette[i],
      pointBorderColor: t.pageBg,
      pointBorderWidth: 2,
      tension: 0,
      fill: false,
      clip: false,
    })),
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 8, right: Math.ceil(labelWidth) + LABEL_GAP + 16, bottom: 8, left: 8 } },
    plugins: {
      title: {
        display: true,
        text: "bump-basic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "500" },
        padding: { bottom: 20 },
      },
      legend: { display: false },
    },
    scales: {
      x: {
        title: { display: true, text: WEEK, color: t.ink, font: { size: 16 } },
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { display: false },
      },
      y: {
        reverse: true,
        min: Math.min(...ranks),
        max: Math.max(...ranks),
        ticks: {
          stepSize: 1,
          color: t.inkSoft,
          font: { size: 14 },
          callback: (value) => `#${value}`,
        },
        title: { display: true, text: RANK, color: t.ink, font: { size: 16 } },
        grid: { color: t.grid },
      },
    },
  },
  plugins: [endLabels],
});
