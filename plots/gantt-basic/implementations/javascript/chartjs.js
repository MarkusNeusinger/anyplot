// anyplot.ai
// gantt-basic: Basic Gantt Chart
// Library: chartjs 4.4.7 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-05

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const TASK = "Task"; // role: task
const START = "Start"; // role: start
const END = "End"; // role: end
const CATEGORY = "Category"; // role: category

// Current-date marker (ISO date)
const TODAY = "2026-03-02";

// Data: replace this block with your own records, one object per row
const data = [
  { [TASK]: "Requirements Gathering", [START]: "2026-01-05", [END]: "2026-01-16", [CATEGORY]: "Planning" },
  { [TASK]: "Stakeholder Review", [START]: "2026-01-12", [END]: "2026-01-19", [CATEGORY]: "Planning" },
  { [TASK]: "Wireframes", [START]: "2026-01-19", [END]: "2026-02-02", [CATEGORY]: "Design" },
  { [TASK]: "UI Design", [START]: "2026-01-26", [END]: "2026-02-13", [CATEGORY]: "Design" },
  { [TASK]: "Design Review", [START]: "2026-02-09", [END]: "2026-02-16", [CATEGORY]: "Design" },
  { [TASK]: "Backend API", [START]: "2026-02-16", [END]: "2026-03-20", [CATEGORY]: "Development" },
  { [TASK]: "Frontend Build", [START]: "2026-02-23", [END]: "2026-03-27", [CATEGORY]: "Development" },
  { [TASK]: "Integration", [START]: "2026-03-20", [END]: "2026-04-03", [CATEGORY]: "Development" },
  { [TASK]: "QA Testing", [START]: "2026-04-03", [END]: "2026-04-17", [CATEGORY]: "Testing" },
  { [TASK]: "Bug Fixes", [START]: "2026-04-10", [END]: "2026-04-21", [CATEGORY]: "Testing" },
  { [TASK]: "Launch Prep", [START]: "2026-04-21", [END]: "2026-04-28", [CATEGORY]: "Launch" },
  { [TASK]: "Go Live", [START]: "2026-04-28", [END]: "2026-05-01", [CATEGORY]: "Launch" },
];

// Plot: reads only data and the constants above.
// Chart.js has no date adapter here, so dates become day offsets on a linear
// axis and the tick callback writes them back as UTC calendar dates.
const DAY_MS = 86400000;
const toMs = (iso) => new Date(iso).getTime();
const origin = Math.min(...data.map((d) => toMs(d[START])));
const dayOffset = (iso) => Math.round((toMs(iso) - origin) / DAY_MS);

const categories = [...new Set(data.map((d) => d[CATEGORY]))];
const todayOffset = dayOffset(TODAY);
const lastDay = Math.max(...data.map((d) => dayOffset(d[END])));
const durations = data.map((d) => dayOffset(d[END]) - dayOffset(d[START]));

const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const formatDay = (offset) => {
  const d = new Date(origin + Math.round(offset) * DAY_MS);
  return `${MONTHS[d.getUTCMonth()]} ${d.getUTCDate()}`;
};
const timelineTitle = `Timeline (${new Date(origin).getUTCFullYear()})`;

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// Subtle alternating row bands behind the bars, to trace a row across the timeline.
const rowBandPlugin = {
  id: "rowBands",
  beforeDraw(chart) {
    const { ctx, chartArea, scales } = chart;
    const rowHeight = chartArea.height / data.length;
    ctx.save();
    ctx.fillStyle = t.elevatedBg;
    data.forEach((_, i) => {
      if (i % 2 !== 0) return;
      const center = scales.y.getPixelForValue(i);
      ctx.fillRect(chartArea.left, center - rowHeight / 2, chartArea.width, rowHeight);
    });
    ctx.restore();
  },
};

// Compact "Nd" duration label beside each bar.
const durationLabelPlugin = {
  id: "durationLabels",
  afterDatasetsDraw(chart) {
    const { ctx, chartArea } = chart;
    ctx.save();
    ctx.textBaseline = "middle";
    ctx.font = "13px -apple-system, BlinkMacSystemFont, sans-serif";
    ctx.fillStyle = t.inkSoft;
    chart.getDatasetMeta(0).data.forEach((bar, i) => {
      const label = `${durations[i]}d`;
      const labelWidth = ctx.measureText(label).width;
      if (bar.x + 6 + labelWidth <= chartArea.right) {
        ctx.textAlign = "left";
        ctx.fillText(label, bar.x + 6, bar.y);
      } else {
        ctx.textAlign = "right";
        ctx.fillText(label, bar.base - 6, bar.y);
      }
    });
    ctx.restore();
  },
};

// Dashed current-date line in the theme's ink color.
const referenceLinePlugin = {
  id: "referenceLine",
  afterDraw(chart) {
    const { x: xScale, y: yScale } = chart.scales;
    const refX = xScale.getPixelForValue(todayOffset);
    if (refX < xScale.left || refX > xScale.right) return;
    const { ctx } = chart;
    ctx.save();
    ctx.strokeStyle = t.ink;
    ctx.setLineDash([6, 4]);
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.moveTo(refX, yScale.top);
    ctx.lineTo(refX, yScale.bottom);
    ctx.stroke();
    ctx.setLineDash([]);
    ctx.fillStyle = t.ink;
    ctx.font = "14px -apple-system, BlinkMacSystemFont, sans-serif";
    ctx.textAlign = "left";
    ctx.textBaseline = "bottom";
    ctx.fillText("Today", refX + 8, yScale.bottom - 6);
    ctx.restore();
  },
};

new Chart(canvas, {
  type: "bar",
  data: {
    labels: data.map((d) => d[TASK]),
    datasets: [
      {
        label: "Tasks",
        data: data.map((d) => [dayOffset(d[START]), dayOffset(d[END])]),
        backgroundColor: data.map((d) => t.palette[categories.indexOf(d[CATEGORY])]),
        borderWidth: 0,
        borderRadius: 4,
        borderSkipped: false,
        barPercentage: 0.6,
        categoryPercentage: 0.7,
      },
    ],
  },
  options: {
    indexAxis: "y",
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 24 } },
    plugins: {
      title: {
        display: true,
        text: "gantt-basic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
      },
      legend: {
        labels: {
          color: t.ink,
          font: { size: 16 },
          generateLabels: () =>
            categories.map((category, i) => ({
              text: category,
              fillStyle: t.palette[i],
              strokeStyle: t.palette[i],
              lineWidth: 0,
              fontColor: t.ink,
            })),
        },
        onClick: () => {},
      },
      tooltip: { enabled: false },
    },
    scales: {
      x: {
        type: "linear",
        min: 0,
        max: lastDay + 5,
        ticks: {
          stepSize: 14,
          color: t.inkSoft,
          font: { size: 14 },
          callback: formatDay,
        },
        grid: { color: t.grid },
        title: { display: true, text: timelineTitle, color: t.ink, font: { size: 16 } },
      },
      y: {
        ticks: { color: t.inkSoft, font: { size: 15 } },
        grid: { display: false },
      },
    },
  },
  plugins: [rowBandPlugin, durationLabelPlugin, referenceLinePlugin],
});
