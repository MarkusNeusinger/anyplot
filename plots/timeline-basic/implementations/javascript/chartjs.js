// anyplot.ai
// timeline-basic: Event Timeline
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const DATE = "Date"; // role: date
const EVENT = "Event"; // role: event
const CATEGORY = "Category"; // role: category

// Data: cloud platform product roadmap, one object per event
const data = [
  { [DATE]: "2024-01-15", [EVENT]: "Public API v2 Launch", [CATEGORY]: "API" },
  { [DATE]: "2024-03-10", [EVENT]: "Multi-Region Deployment", [CATEGORY]: "Platform" },
  { [DATE]: "2024-04-25", [EVENT]: "Android Widget Support", [CATEGORY]: "Mobile" },
  { [DATE]: "2024-06-05", [EVENT]: "GraphQL Endpoint", [CATEGORY]: "API" },
  { [DATE]: "2024-07-18", [EVENT]: "Zero-Downtime Migrations", [CATEGORY]: "Platform" },
  { [DATE]: "2024-09-02", [EVENT]: "Offline Mode", [CATEGORY]: "Mobile" },
  { [DATE]: "2024-10-14", [EVENT]: "Rate Limiting v2", [CATEGORY]: "API" },
  { [DATE]: "2024-12-01", [EVENT]: "Auto-Scaling Clusters", [CATEGORY]: "Platform" },
  { [DATE]: "2025-01-20", [EVENT]: "Dark Mode Rollout", [CATEGORY]: "Mobile" },
  { [DATE]: "2025-03-08", [EVENT]: "Webhooks GA", [CATEGORY]: "API" },
  { [DATE]: "2025-05-15", [EVENT]: "Edge Caching Layer", [CATEGORY]: "Platform" },
  { [DATE]: "2025-07-10", [EVENT]: "Cross-Platform Sync", [CATEGORY]: "Mobile" },
];

// Plot: reads only data and the constants above
const MS_PER_DAY = 86_400_000;
const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const dated = data.filter((d) => d[DATE] != null);
const baseDate = Math.min(...dated.map((d) => new Date(d[DATE]).getTime()));
const dayOffset = (isoDate) => Math.round((new Date(isoDate).getTime() - baseDate) / MS_PER_DAY);
const formatDate = (days) => {
  const d = new Date(baseDate + days * MS_PER_DAY);
  return `${MONTHS[d.getUTCMonth()]} ${d.getUTCFullYear()}`;
};

const categories = [...new Set(dated.map((d) => d[CATEGORY]))];
const points = dated.map((row, i) => ({
  x: dayOffset(row[DATE]),
  y: i % 2 === 0 ? 1 : -1,
  event: row[EVENT],
  dateLabel: formatDate(dayOffset(row[DATE])),
  category: row[CATEGORY],
}));

const lastDay = Math.max(...points.map((p) => p.x));
const xPadding = Math.round(lastDay * 0.08);

const datasets = categories.map((category, i) => ({
  label: category,
  data: points.filter((p) => p.category === category),
  backgroundColor: t.palette[i],
  borderColor: t.pageBg,
  borderWidth: 2,
  pointRadius: 11,
  pointHoverRadius: 11,
  showLine: false,
}));

// --- Mount -------------------------------------------------------------------
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// --- Custom plugin: spine + stems (behind markers), labels (above markers) --
const timelineDecorations = {
  id: "timelineDecorations",
  beforeDatasetsDraw(chart) {
    const { ctx, chartArea, scales } = chart;
    const spineY = scales.y.getPixelForValue(0);

    ctx.save();
    ctx.strokeStyle = t.grid;
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.moveTo(chartArea.left, spineY);
    ctx.lineTo(chartArea.right, spineY);
    ctx.stroke();

    ctx.strokeStyle = t.inkSoft;
    ctx.lineWidth = 1.5;
    for (const dataset of chart.data.datasets) {
      for (const point of dataset.data) {
        const px = scales.x.getPixelForValue(point.x);
        const py = scales.y.getPixelForValue(point.y);
        ctx.beginPath();
        ctx.moveTo(px, spineY);
        ctx.lineTo(px, py);
        ctx.stroke();
      }
    }
    ctx.restore();
  },
  afterDatasetsDraw(chart) {
    const { ctx, scales } = chart;

    ctx.save();
    for (const dataset of chart.data.datasets) {
      for (const point of dataset.data) {
        const px = scales.x.getPixelForValue(point.x);
        const py = scales.y.getPixelForValue(point.y);
        const above = point.y > 0;

        ctx.textAlign = "center";
        ctx.textBaseline = above ? "bottom" : "top";

        const labelY = above ? py - 14 : py + 14;
        ctx.fillStyle = t.ink;
        ctx.font = "600 15px sans-serif";
        ctx.fillText(point.event, px, labelY);

        const dateY = above ? labelY - 19 : labelY + 19;
        ctx.fillStyle = t.inkSoft;
        ctx.font = "13px sans-serif";
        ctx.fillText(point.dateLabel, px, dateY);
      }
    }
    ctx.restore();
  },
};

// --- Chart --------------------------------------------------------------------
new Chart(canvas, {
  type: "scatter",
  data: { datasets },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 60, bottom: 10, left: 20, right: 20 } },
    plugins: {
      title: {
        display: true,
        text: "timeline-basic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
        padding: { bottom: 24 },
      },
      legend: {
        position: "bottom",
        labels: { color: t.ink, font: { size: 16 }, usePointStyle: true, boxWidth: 10 },
      },
      tooltip: { enabled: false },
    },
    scales: {
      x: {
        type: "linear",
        min: -xPadding,
        max: lastDay + xPadding,
        afterBuildTicks(axis) {
          // Ticks on UTC quarter starts so each label sits on the first of its month
          const first = new Date(baseDate + axis.min * MS_PER_DAY);
          const quarterStarts = [];
          let year = first.getUTCFullYear();
          let month = Math.floor(first.getUTCMonth() / 3) * 3;
          for (;;) {
            const day = (Date.UTC(year, month, 1) - baseDate) / MS_PER_DAY;
            if (day > axis.max) break;
            if (day >= axis.min) quarterStarts.push({ value: day });
            month += 3;
            if (month > 11) {
              month = 0;
              year += 1;
            }
          }
          axis.ticks = quarterStarts;
        },
        ticks: {
          color: t.inkSoft,
          font: { size: 14 },
          callback: (value) => formatDate(value),
        },
        grid: { display: false },
        border: { color: t.inkSoft },
        title: { display: true, text: DATE, color: t.ink, font: { size: 16 } },
      },
      y: {
        display: false,
        min: -1.8,
        max: 1.8,
      },
    },
  },
  plugins: [timelineDecorations],
});
