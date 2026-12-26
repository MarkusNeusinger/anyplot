// anyplot.ai
// swimmer-clinical-timeline: Swimmer Plot for Clinical Trial Timelines
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const PATIENT = "Patient ID";  // role: patient_id
const DURATION = "Time on Study (Weeks)";  // role: duration
const EVENT_TIME = "Event time (weeks)";  // role: event_time
const EVENT_TYPE = "Event type";  // role: event_type
const GROUP = "Treatment arm";  // role: group

// Data: replace this block with your own records, one object per row (one row per event)
const data = [
  { [PATIENT]: "PT-01", [DURATION]: 52, [EVENT_TIME]: 8, [EVENT_TYPE]: "partial_response", [GROUP]: "Arm A — Experimental" },
  { [PATIENT]: "PT-01", [DURATION]: 52, [EVENT_TIME]: 18, [EVENT_TYPE]: "complete_response", [GROUP]: "Arm A — Experimental" },
  { [PATIENT]: "PT-01", [DURATION]: 52, [EVENT_TIME]: 52, [EVENT_TYPE]: "ongoing", [GROUP]: "Arm A — Experimental" },
  { [PATIENT]: "PT-02", [DURATION]: 48, [EVENT_TIME]: 6, [EVENT_TYPE]: "partial_response", [GROUP]: "Arm A — Experimental" },
  { [PATIENT]: "PT-02", [DURATION]: 48, [EVENT_TIME]: 36, [EVENT_TYPE]: "progressive_disease", [GROUP]: "Arm A — Experimental" },
  { [PATIENT]: "PT-03", [DURATION]: 45, [EVENT_TIME]: 10, [EVENT_TYPE]: "partial_response", [GROUP]: "Arm A — Experimental" },
  { [PATIENT]: "PT-03", [DURATION]: 45, [EVENT_TIME]: 45, [EVENT_TYPE]: "ongoing", [GROUP]: "Arm A — Experimental" },
  { [PATIENT]: "PT-04", [DURATION]: 41, [EVENT_TIME]: 8, [EVENT_TYPE]: "partial_response", [GROUP]: "Arm A — Experimental" },
  { [PATIENT]: "PT-04", [DURATION]: 41, [EVENT_TIME]: 16, [EVENT_TYPE]: "complete_response", [GROUP]: "Arm A — Experimental" },
  { [PATIENT]: "PT-04", [DURATION]: 41, [EVENT_TIME]: 38, [EVENT_TYPE]: "adverse_event", [GROUP]: "Arm A — Experimental" },
  { [PATIENT]: "PT-05", [DURATION]: 38, [EVENT_TIME]: 12, [EVENT_TYPE]: "partial_response", [GROUP]: "Arm A — Experimental" },
  { [PATIENT]: "PT-05", [DURATION]: 38, [EVENT_TIME]: 30, [EVENT_TYPE]: "progressive_disease", [GROUP]: "Arm A — Experimental" },
  { [PATIENT]: "PT-06", [DURATION]: 35, [EVENT_TIME]: 6, [EVENT_TYPE]: "adverse_event", [GROUP]: "Arm A — Experimental" },
  { [PATIENT]: "PT-06", [DURATION]: 35, [EVENT_TIME]: 20, [EVENT_TYPE]: "partial_response", [GROUP]: "Arm A — Experimental" },
  { [PATIENT]: "PT-07", [DURATION]: 28, [EVENT_TIME]: 10, [EVENT_TYPE]: "progressive_disease", [GROUP]: "Arm A — Experimental" },
  { [PATIENT]: "PT-08", [DURATION]: 24, [EVENT_TIME]: 8, [EVENT_TYPE]: "partial_response", [GROUP]: "Arm A — Experimental" },
  { [PATIENT]: "PT-08", [DURATION]: 24, [EVENT_TIME]: 20, [EVENT_TYPE]: "progressive_disease", [GROUP]: "Arm A — Experimental" },
  { [PATIENT]: "PT-09", [DURATION]: 20, [EVENT_TIME]: 6, [EVENT_TYPE]: "adverse_event", [GROUP]: "Arm A — Experimental" },
  { [PATIENT]: "PT-09", [DURATION]: 20, [EVENT_TIME]: 14, [EVENT_TYPE]: "progressive_disease", [GROUP]: "Arm A — Experimental" },
  { [PATIENT]: "PT-10", [DURATION]: 18, [EVENT_TIME]: 4, [EVENT_TYPE]: "progressive_disease", [GROUP]: "Arm A — Experimental" },
  { [PATIENT]: "PT-11", [DURATION]: 14, [EVENT_TIME]: 8, [EVENT_TYPE]: "adverse_event", [GROUP]: "Arm A — Experimental" },
  { [PATIENT]: "PT-11", [DURATION]: 14, [EVENT_TIME]: 12, [EVENT_TYPE]: "progressive_disease", [GROUP]: "Arm A — Experimental" },
  { [PATIENT]: "PT-12", [DURATION]: 10, [EVENT_TIME]: 6, [EVENT_TYPE]: "progressive_disease", [GROUP]: "Arm A — Experimental" },
  { [PATIENT]: "PT-13", [DURATION]: 50, [EVENT_TIME]: 6, [EVENT_TYPE]: "partial_response", [GROUP]: "Arm B — Control" },
  { [PATIENT]: "PT-13", [DURATION]: 50, [EVENT_TIME]: 14, [EVENT_TYPE]: "complete_response", [GROUP]: "Arm B — Control" },
  { [PATIENT]: "PT-13", [DURATION]: 50, [EVENT_TIME]: 50, [EVENT_TYPE]: "ongoing", [GROUP]: "Arm B — Control" },
  { [PATIENT]: "PT-14", [DURATION]: 46, [EVENT_TIME]: 8, [EVENT_TYPE]: "partial_response", [GROUP]: "Arm B — Control" },
  { [PATIENT]: "PT-14", [DURATION]: 46, [EVENT_TIME]: 22, [EVENT_TYPE]: "complete_response", [GROUP]: "Arm B — Control" },
  { [PATIENT]: "PT-14", [DURATION]: 46, [EVENT_TIME]: 46, [EVENT_TYPE]: "ongoing", [GROUP]: "Arm B — Control" },
  { [PATIENT]: "PT-15", [DURATION]: 43, [EVENT_TIME]: 10, [EVENT_TYPE]: "partial_response", [GROUP]: "Arm B — Control" },
  { [PATIENT]: "PT-15", [DURATION]: 43, [EVENT_TIME]: 20, [EVENT_TYPE]: "complete_response", [GROUP]: "Arm B — Control" },
  { [PATIENT]: "PT-15", [DURATION]: 43, [EVENT_TIME]: 40, [EVENT_TYPE]: "progressive_disease", [GROUP]: "Arm B — Control" },
  { [PATIENT]: "PT-16", [DURATION]: 39, [EVENT_TIME]: 8, [EVENT_TYPE]: "partial_response", [GROUP]: "Arm B — Control" },
  { [PATIENT]: "PT-16", [DURATION]: 39, [EVENT_TIME]: 32, [EVENT_TYPE]: "progressive_disease", [GROUP]: "Arm B — Control" },
  { [PATIENT]: "PT-17", [DURATION]: 36, [EVENT_TIME]: 6, [EVENT_TYPE]: "adverse_event", [GROUP]: "Arm B — Control" },
  { [PATIENT]: "PT-17", [DURATION]: 36, [EVENT_TIME]: 16, [EVENT_TYPE]: "partial_response", [GROUP]: "Arm B — Control" },
  { [PATIENT]: "PT-18", [DURATION]: 32, [EVENT_TIME]: 10, [EVENT_TYPE]: "partial_response", [GROUP]: "Arm B — Control" },
  { [PATIENT]: "PT-18", [DURATION]: 32, [EVENT_TIME]: 26, [EVENT_TYPE]: "progressive_disease", [GROUP]: "Arm B — Control" },
  { [PATIENT]: "PT-19", [DURATION]: 26, [EVENT_TIME]: 6, [EVENT_TYPE]: "adverse_event", [GROUP]: "Arm B — Control" },
  { [PATIENT]: "PT-20", [DURATION]: 22, [EVENT_TIME]: 8, [EVENT_TYPE]: "partial_response", [GROUP]: "Arm B — Control" },
  { [PATIENT]: "PT-20", [DURATION]: 22, [EVENT_TIME]: 18, [EVENT_TYPE]: "progressive_disease", [GROUP]: "Arm B — Control" },
  { [PATIENT]: "PT-21", [DURATION]: 18, [EVENT_TIME]: 4, [EVENT_TYPE]: "progressive_disease", [GROUP]: "Arm B — Control" },
  { [PATIENT]: "PT-22", [DURATION]: 16, [EVENT_TIME]: 6, [EVENT_TYPE]: "adverse_event", [GROUP]: "Arm B — Control" },
  { [PATIENT]: "PT-22", [DURATION]: 16, [EVENT_TIME]: 12, [EVENT_TYPE]: "progressive_disease", [GROUP]: "Arm B — Control" },
  { [PATIENT]: "PT-23", [DURATION]: 12, [EVENT_TIME]: 4, [EVENT_TYPE]: "partial_response", [GROUP]: "Arm B — Control" },
  { [PATIENT]: "PT-23", [DURATION]: 12, [EVENT_TIME]: 10, [EVENT_TYPE]: "progressive_disease", [GROUP]: "Arm B — Control" },
  { [PATIENT]: "PT-24", [DURATION]: 8, [EVENT_TIME]: 4, [EVENT_TYPE]: "progressive_disease", [GROUP]: "Arm B — Control" },
  { [PATIENT]: "PT-25", [DURATION]: 6, [EVENT_TIME]: 4, [EVENT_TYPE]: "adverse_event", [GROUP]: "Arm B — Control" },];

// Plot: reads only data and the constants above
// Event styling per type: palette position, legend label, marker shape
const EVENTS = {
  partial_response: { label: "Partial Response", color: 2, style: "triangle", radius: 10 },
  complete_response: { label: "Complete Response", color: 3, style: "star", radius: 14 },
  progressive_disease: { label: "Progressive Disease", color: 4, style: "rectRot", radius: 8 },
  adverse_event: { label: "Adverse Event", color: 5, style: "circle", radius: 7 },
};

// One entry per patient, sorted by duration with the longest at the top
const patients = [...new Map(data.map((d) => [d[PATIENT], d])).values()].sort(
  (a, b) => b[DURATION] - a[DURATION],
);
const labels = patients.map((p) => p[PATIENT]);
const arms = [...new Set(data.map((d) => d[GROUP]))].sort();
const maxWeek = Math.max(...data.map((d) => d[DURATION]));
const axisMax = Math.ceil((maxWeek * 1.15) / 10) * 10;

const pointsOf = (type) =>
  data
    .filter((d) => d[EVENT_TYPE] === type)
    .map((d) => ({ x: d[EVENT_TIME], y: d[PATIENT] }));

const barDatasets = arms.map((arm, i) => ({
  type: "bar",
  label: arm,
  data: patients.map((p) => (p[GROUP] === arm ? p[DURATION] : null)),
  backgroundColor: t.palette[i] + "99",
  borderColor: t.palette[i],
  borderWidth: 1.5,
  borderRadius: 4,
  yAxisID: "y",
  xAxisID: "x",
  grouped: false,
  order: 1,
  barPercentage: 0.7,
  categoryPercentage: 0.9,
}));
const eventDatasets = Object.entries(EVENTS).map(([type, e]) => ({
  type: "scatter",
  indexAxis: "x",
  label: e.label,
  data: pointsOf(type),
  yAxisID: "y",
  order: 0,
  xAxisID: "x",
  backgroundColor: t.palette[e.color],
  // a star is stroke-only in Chart.js, so it takes its colour from the border
  borderColor: e.style === "star" ? t.palette[e.color] : t.pageBg,
  borderWidth: e.style === "star" ? 3.5 : 1.5,
  pointStyle: e.style,
  pointRadius: e.radius,
  pointHoverRadius: e.radius + 2,
}));
const ongoingDataset = {
  type: "scatter",
  indexAxis: "x",
  label: "Ongoing at Cutoff",
  data: pointsOf("ongoing"),
  yAxisID: "y",
  order: 0,
  xAxisID: "x",
  backgroundColor: t.ink,
  borderColor: t.pageBg,
  borderWidth: 1,
  pointStyle: "triangle",
  rotation: 90,
  pointRadius: 9,
  pointHoverRadius: 11,
};

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "bar",
  data: { labels, datasets: [...barDatasets, ...eventDatasets, ongoingDataset] },
  options: {
    indexAxis: "y",
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    interaction: { mode: "nearest", intersect: true },
    plugins: {
      title: {
        display: true,
        text: "swimmer-clinical-timeline · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "600" },
        padding: { top: 12, bottom: 20 },
      },
      legend: {
        display: true,
        position: "bottom",
        labels: {
          color: t.ink,
          font: { size: 16 },
          padding: 22,
          sort: (a, b) => a.datasetIndex - b.datasetIndex,
          usePointStyle: true,
          // arms as small bars (an image point style), every event mark in its own undistorted shape
          generateLabels: (chart) =>
            Chart.defaults.plugins.legend.labels.generateLabels(chart).map((item) => {
              if (item.datasetIndex >= arms.length) return item;
              const swatch = document.createElement("canvas");
              swatch.width = 26;
              swatch.height = 14;
              const g = swatch.getContext("2d");
              g.fillStyle = t.palette[item.datasetIndex] + "99";
              g.strokeStyle = t.palette[item.datasetIndex];
              g.lineWidth = 1.5;
              g.beginPath();
              g.roundRect(1, 1, 24, 12, 3);
              g.fill();
              g.stroke();
              return { ...item, pointStyle: swatch };
            }),
        },
      },
      tooltip: {
        backgroundColor: t.elevatedBg,
        titleColor: t.ink,
        bodyColor: t.ink,
        borderColor: t.grid,
        borderWidth: 1,
        titleFont: { size: 16, weight: "600" },
        bodyFont: { size: 14 },
        callbacks: {
          title: (items) => (items[0].dataset.type === "scatter" ? items[0].raw.y : items[0].label),
          label: (item) =>
            item.dataset.type === "scatter"
              ? `${item.dataset.label}: week ${item.raw.x}`
              : `${item.dataset.label}: ${item.parsed.x} weeks`,
        },
      },
    },
    layout: { padding: { top: 10, right: 50, bottom: 10, left: 10 } },
    scales: {
      x: {
        type: "linear",
        position: "bottom",
        min: 0,
        max: axisMax,
        title: { display: true, text: DURATION, color: t.ink, font: { size: 18, weight: "500" }, padding: { top: 10 } },
        ticks: { color: t.inkSoft, font: { size: 14 }, stepSize: 10 },
        grid: { color: t.grid },
        border: { color: t.grid },
      },
      y: {
        type: "category",
        position: "left",
        title: { display: true, text: PATIENT, color: t.ink, font: { size: 18, weight: "500" } },
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { display: false },
        border: { display: false },
      },
    },
  },
  plugins: [
    {
      id: "bgfill",
      beforeDraw(chart) {
        const ctx = chart.canvas.getContext("2d");
        ctx.save();
        ctx.fillStyle = t.pageBg;
        ctx.fillRect(0, 0, chart.width, chart.height);
        ctx.restore();
      },
    },
  ],
});
