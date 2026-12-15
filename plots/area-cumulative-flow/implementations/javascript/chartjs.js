// anyplot.ai
// area-cumulative-flow: Cumulative Flow Diagram for Workflow Analytics
// Library: chartjs 4.4.7 | JavaScript 22.23.2
// Quality: pending | Created: 2026-08-18
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const DATE = "Date";  // role: date
const STAGE = "Stage";  // role: stage
const COUNT = "Cumulative Items";  // role: count

// Data: replace this block with your own records, one object per row.
// A 90-day Kanban board, Backlog -> In Progress -> Review -> Done. Each count
// is the total of items that have ever reached that stage; downstream stages
// lag behind Backlog, so every stage stays at or above the next one. The
// Review lag widens after day 45 to simulate a bottleneck.
let seed = 42;
const nextRand = () => {
  seed = (seed * 1103515245 + 12345) & 0x7fffffff;
  return seed / 0x7fffffff;
};
const DAYS = 90;
const backlog = [];
let backlogTotal = 0;
for (let day = 0; day < DAYS; day++) {
  backlogTotal += 2 + Math.floor(nextRand() * 4); // 2-5 new items/day
  backlog.push(backlogTotal);
}
const lagged = (day, lag) => backlog[Math.max(0, Math.floor(day - lag))];
const lagReview = (day) => (day < 45 ? 10 : 10 + (day - 45) * 0.6);
const stageCounts = {
  Backlog: (day) => backlog[day],
  "In Progress": (day) => lagged(day, 4),
  Review: (day) => lagged(day, lagReview(day)),
  Done: (day) => lagged(day, lagReview(day) + 6),
};
const data = Object.entries(stageCounts).flatMap(([stage, count]) =>
  backlog.map((_, day) => ({
    [DATE]: new Date(Date.UTC(2024, 2, 1 + day)).toISOString(),
    [STAGE]: stage,
    [COUNT]: count(day),
  }))
);

// Plot: reads only data and the constants above
const dateLabels = [...new Set(data.map((d) => d[DATE].slice(0, 10)))];
const stageNames = [...new Set(data.map((d) => d[STAGE]))]; // workflow order, earliest first

// Stacked top (earliest stage) to bottom (latest). Each band fills to the next
// stage's line, so its visible area is the WIP sitting in that stage.
const stages = stageNames.map((name, i) => ({
  label: name,
  data: dateLabels.map(
    (day) => data.find((d) => d[STAGE] === name && d[DATE].slice(0, 10) === day)?.[COUNT] ?? null
  ),
  fill: i < stageNames.length - 1 ? i + 1 : "origin",
}));

// Day the Review lag starts widening — the onset of the growing WIP bottleneck.
const BOTTLENECK_DAY = Math.min(45, dateLabels.length - 1);

// Thin dashed reference line + label at that onset, via Chart.js's native
// per-chart plugin hook (no external annotation plugin).
const bottleneckMarkerPlugin = {
  id: "bottleneckMarker",
  afterDraw(chart) {
    const { ctx, chartArea, scales } = chart;
    const x = scales.x.getPixelForValue(dateLabels[BOTTLENECK_DAY], BOTTLENECK_DAY);
    ctx.save();
    ctx.strokeStyle = t.inkSoft;
    ctx.lineWidth = 1.5;
    ctx.setLineDash([4, 4]);
    ctx.beginPath();
    ctx.moveTo(x, chartArea.top);
    ctx.lineTo(x, chartArea.bottom);
    ctx.stroke();

    ctx.setLineDash([]);
    ctx.fillStyle = t.inkSoft;
    ctx.font = "13px sans-serif";
    ctx.textAlign = "left";
    ctx.textBaseline = "top";
    ctx.fillText("Bottleneck onset", x + 8, chartArea.top + 6);
    ctx.restore();
  },
};

// --- Mount -------------------------------------------------------------------
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// --- Chart ---------------------------------------------------------------
new Chart(canvas, {
  type: "line",
  data: {
    labels: dateLabels,
    datasets: stages.map((stage, i) => ({
      label: stage.label,
      data: stage.data,
      borderColor: t.palette[i],
      backgroundColor: `${t.palette[i]}E6`,
      fill: stage.fill,
      borderWidth: 2.5,
      pointRadius: 0,
      tension: 0,
    })),
  },
  plugins: [bottleneckMarkerPlugin],
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    interaction: { intersect: false, mode: "index" },
    layout: { padding: { top: 8, right: 24, bottom: 4, left: 4 } },
    plugins: {
      title: {
        display: true,
        text: "area-cumulative-flow · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 25, weight: "bold" },
        padding: { top: 4, bottom: 18 },
      },
      legend: {
        labels: { color: t.ink, font: { size: 16 }, usePointStyle: true, pointStyle: "rectRounded", padding: 18 },
      },
    },
    scales: {
      x: {
        ticks: { color: t.inkSoft, font: { size: 14 }, maxTicksLimit: 10, maxRotation: 0 },
        grid: { display: false },
        title: { display: true, text: DATE, color: t.ink, font: { size: 16 } },
      },
      y: {
        beginAtZero: true,
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
        title: { display: true, text: COUNT, color: t.ink, font: { size: 16 } },
      },
    },
  },
});
