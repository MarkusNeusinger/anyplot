// anyplot.ai
// rose-basic: Basic Rose Chart
// Library: chartjs 4.4.7 | JavaScript 22.23.1
// Quality: pending | Created: 2026-07-25

//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const DIRECTION = "Wind direction"; // role: category
const FREQUENCY = "Frequency (%)"; // role: value

// Data: replace this block with your own records, one object per row
// Annual wind direction frequency at a coastal station. N and NW, the two
// wedges touching the top radial axis, stay in the same tick band so an
// opaque wedge does not cover half of a tick label there.
const data = [
  { [DIRECTION]: "N", [FREQUENCY]: 8 },
  { [DIRECTION]: "NE", [FREQUENCY]: 11 },
  { [DIRECTION]: "E", [FREQUENCY]: 9 },
  { [DIRECTION]: "SE", [FREQUENCY]: 6 },
  { [DIRECTION]: "S", [FREQUENCY]: 15 },
  { [DIRECTION]: "SW", [FREQUENCY]: 19 },
  { [DIRECTION]: "W", [FREQUENCY]: 24 },
  { [DIRECTION]: "NW", [FREQUENCY]: 8 },
];

// Plot: reads only data and the constants above
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// Chart.js puts point labels on a wedge's start edge; this plugin writes each
// label at its wedge's middle angle, just outside the outer ring.
const wedgeLabels = {
  id: "wedgeLabels",
  afterDatasetsDraw(chart) {
    const { ctx, scales } = chart;
    const r = scales.r;
    const radius = r.drawingArea + 28;
    ctx.save();
    ctx.fillStyle = t.ink;
    ctx.font = "16px sans-serif";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    chart.getDatasetMeta(0).data.forEach((arc, i) => {
      const mid = (arc.startAngle + arc.endAngle) / 2;
      ctx.fillText(
        chart.data.labels[i],
        r.xCenter + Math.cos(mid) * radius,
        r.yCenter + Math.sin(mid) * radius,
      );
    });
    ctx.restore();
  },
};

new Chart(canvas, {
  type: "polarArea",
  plugins: [wedgeLabels],
  data: {
    labels: data.map((d) => d[DIRECTION]),
    datasets: [
      {
        label: FREQUENCY,
        data: data.map((d) => d[FREQUENCY]),
        backgroundColor: data.map((_, i) => t.palette[i]),
        borderColor: t.pageBg,
        borderWidth: 2,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    startAngle: 0,
    layout: { padding: 24 },
    plugins: {
      title: {
        display: true,
        text: "rose-basic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 24, weight: "bold" },
        padding: { bottom: 16 },
      },
      legend: { display: false },
    },
    scales: {
      r: {
        beginAtZero: true,
        ticks: {
          color: t.inkSoft,
          backdropColor: "transparent",
          font: { size: 14 },
          callback: (value) => `${value}%`,
        },
        grid: { color: t.grid, lineWidth: 1, circular: true },
        angleLines: { color: t.grid, lineWidth: 1 },
        pointLabels: { display: false },
      },
    },
  },
});
