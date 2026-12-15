// anyplot.ai
// slope-basic: Basic Slope Chart (Slopegraph)
// Library: chartjs 4.4.7 | JavaScript 22.23.1
// Quality: pending | Created: 2026-07-25

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const ENTITY = "Student";  // role: entity
const PRE = "Pre-Test";  // role: value_start
const POST = "Post-Test";  // role: value_end

// Data: reading tutoring program, student scores (out of 100) before and after
const data = [
  { [ENTITY]: "Ava", [PRE]: 62, [POST]: 78 },
  { [ENTITY]: "Liam", [PRE]: 58, [POST]: 65 },
  { [ENTITY]: "Sophia", [PRE]: 71, [POST]: 74 },
  { [ENTITY]: "Mason", [PRE]: 45, [POST]: 52 },
  { [ENTITY]: "Isabella", [PRE]: 80, [POST]: 88 },
  { [ENTITY]: "Ethan", [PRE]: 55, [POST]: 70 },
  { [ENTITY]: "Mia", [PRE]: 67, [POST]: 66 },
  { [ENTITY]: "Noah", [PRE]: 73, [POST]: 90 },
  { [ENTITY]: "Amelia", [PRE]: 49, [POST]: 61 },
  { [ENTITY]: "Lucas", [PRE]: 61, [POST]: 59 },
];

// Plot: reads only data and the constants above
const INCREASE = t.palette[0]; // #009E73 brand green, up/gain (semantic exception)
const DECREASE = t.palette[4]; // #AE3030 matte red, down/loss (semantic anchor)

const datasets = data.map((d) => {
  const color = d[POST] >= d[PRE] ? INCREASE : DECREASE;
  return {
    label: d[ENTITY],
    data: [d[PRE], d[POST]],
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

// --- Mount -------------------------------------------------------------------
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// --- Endpoint label plugin (native Chart.js plugin API, no external deps) ---
// Draws entity name + value at both ends of each line, matching the spec's
// "labels at both endpoints" requirement while keeping the legend uncluttered.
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

// --- Chart ---------------------------------------------------------------
new Chart(canvas, {
  type: "line",
  data: {
    labels: [PRE, POST],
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
        grace: "6%",
      },
    },
  },
});
