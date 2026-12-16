// anyplot.ai
// slope-basic: Basic Slope Chart (Slopegraph)
// Library: chartjs 4.4.7 | JavaScript 22.23.1
// Quality: pending | Created: 2026-07-25

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const ENTITY = "Student"; // role: entity
const START = "Pre-Test"; // role: value_start
const END = "Post-Test"; // role: value_end

// Data: reading tutoring program, student scores (out of 100) before and after
const data = [
  { [ENTITY]: "Ava", [START]: 62, [END]: 78 },
  { [ENTITY]: "Liam", [START]: 58, [END]: 65 },
  { [ENTITY]: "Sophia", [START]: 71, [END]: 74 },
  { [ENTITY]: "Mason", [START]: 45, [END]: 52 },
  { [ENTITY]: "Isabella", [START]: 80, [END]: 88 },
  { [ENTITY]: "Ethan", [START]: 55, [END]: 70 },
  { [ENTITY]: "Mia", [START]: 67, [END]: 66 },
  { [ENTITY]: "Noah", [START]: 73, [END]: 90 },
  { [ENTITY]: "Amelia", [START]: 49, [END]: 61 },
  { [ENTITY]: "Lucas", [START]: 61, [END]: 59 },
];

// Plot: reads only data and the constants above
const INCREASE = t.palette[0]; // Imprint #009E73, gain (semantic exception)
const DECREASE = "#AE3030"; // Imprint matte red, loss (semantic anchor)

const datasets = data.map((d) => {
  const color = d[END] >= d[START] ? INCREASE : DECREASE;
  return {
    label: d[ENTITY],
    data: [d[START], d[END]],
    borderColor: color,
    backgroundColor: color,
    pointBackgroundColor: color,
    pointBorderColor: color,
    pointRadius: 6,
    pointHoverRadius: 6,
    borderWidth: 3,
    tension: 0,
  };
});

// Small headroom so the extreme ends clear the plot border and the tick labels
const values = data.flatMap((d) => [d[START], d[END]]).filter((v) => v != null);
const yMin = Math.min(...values) - 2;
const yMax = Math.max(...values) + 2;

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// Endpoint label plugin: entity name + value at both ends of each line
const endpointLabels = {
  id: "slopeEndpointLabels",
  afterDatasetsDraw(chart) {
    const { ctx } = chart;
    ctx.save();
    ctx.font = "600 15px sans-serif";
    ctx.textBaseline = "middle";
    chart.data.datasets.forEach((ds, i) => {
      const meta = chart.getDatasetMeta(i);
      if (meta.hidden) return;
      const [p0, p1] = meta.data;
      ctx.fillStyle = ds.borderColor;
      ctx.textAlign = "right";
      ctx.fillText(`${ds.label}  ${ds.data[0]}`, p0.x - 14, p0.y);
      ctx.textAlign = "left";
      ctx.fillText(`${ds.data[1]}  ${ds.label}`, p1.x + 14, p1.y);
    });
    ctx.restore();
  },
};
Chart.register(endpointLabels);

new Chart(canvas, {
  type: "line",
  data: {
    labels: [START, END],
    datasets,
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: {
      padding: { left: 190, right: 190, top: 20, bottom: 10 },
    },
    plugins: {
      title: {
        display: true,
        text: "slope-basic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
      },
      legend: {
        labels: {
          color: t.ink,
          font: { size: 16 },
          generateLabels: () => [
            { text: "Increase", fontColor: t.ink, fillStyle: INCREASE, strokeStyle: INCREASE, lineWidth: 0 },
            { text: "Decrease", fontColor: t.ink, fillStyle: DECREASE, strokeStyle: DECREASE, lineWidth: 0 },
          ],
        },
        onClick: () => {},
      },
      tooltip: { enabled: false },
    },
    scales: {
      x: {
        type: "category",
        offset: false,
        ticks: { color: t.inkSoft, font: { size: 18, weight: "600" } },
        grid: { color: t.grid, drawTicks: false },
        border: { color: t.grid },
      },
      y: {
        display: false,
        min: yMin,
        max: yMax,
      },
    },
  },
});
