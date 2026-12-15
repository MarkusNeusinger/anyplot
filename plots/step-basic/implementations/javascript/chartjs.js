// anyplot.ai
// step-basic: Basic Step Plot
// Library: chartjs 4.4.7 | JavaScript 22.23.1
// Quality: pending | Created: 2026-07-25

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const HOUR = "Time of Day"; // role: x
const INSTANCES = "Active Instances"; // role: y

// Data: replace this block with your own records, one object per row.
// Auto-scaling group size for a web service over a 24h day. Each row marks
// a scaling event; the instance count holds constant until the next event.
const data = [
  { [HOUR]: 0, [INSTANCES]: 4 },
  { [HOUR]: 2.5, [INSTANCES]: 8 },
  { [HOUR]: 5, [INSTANCES]: 14 },
  { [HOUR]: 7, [INSTANCES]: 22 },
  { [HOUR]: 9.5, [INSTANCES]: 30 },
  { [HOUR]: 12, [INSTANCES]: 26 },
  { [HOUR]: 14.5, [INSTANCES]: 20 },
  { [HOUR]: 17, [INSTANCES]: 24 },
  { [HOUR]: 19, [INSTANCES]: 16 },
  { [HOUR]: 21.5, [INSTANCES]: 10 },
  { [HOUR]: 24, [INSTANCES]: 4 },
];

// Plot: reads only data and the constants above
const points = data.filter((d) => d[HOUR] != null && d[INSTANCES] != null).map((d) => ({ x: d[HOUR], y: d[INSTANCES] }));
const xMax = Math.max(...points.map((p) => p.x));

const formatHour = (hour) => {
  const h = Math.floor(hour) % 24;
  const m = Math.round((hour - Math.floor(hour)) * 60);
  return `${String(h).padStart(2, "0")}:${String(m).padStart(2, "0")}`;
};

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "line",
  data: {
    datasets: [
      {
        label: INSTANCES,
        data: points,
        stepped: "before",
        borderColor: t.palette[0],
        backgroundColor: t.palette[0],
        fill: false,
        borderWidth: 3.5,
        pointRadius: 5,
        pointHoverRadius: 6,
        pointBackgroundColor: t.palette[0],
        pointBorderColor: t.pageBg,
        pointBorderWidth: 1.5,
        tension: 0,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 8, right: 40, bottom: 4, left: 4 } },
    plugins: {
      title: {
        display: true,
        text: "step-basic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "500" },
        padding: { bottom: 20 },
      },
      legend: { display: false },
    },
    scales: {
      x: {
        type: "linear",
        min: 0,
        max: xMax,
        ticks: {
          color: t.inkSoft,
          font: { size: 14 },
          stepSize: 3,
          callback: (value) => formatHour(value),
        },
        grid: { display: false },
        title: { display: true, text: HOUR, color: t.ink, font: { size: 16 } },
      },
      y: {
        beginAtZero: true,
        grace: "10%",
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
        title: { display: true, text: INSTANCES, color: t.ink, font: { size: 16 } },
      },
    },
  },
});
