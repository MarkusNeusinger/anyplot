// anyplot.ai
// line-stepwise: Step Line Plot
// Library: chartjs 4.4.7 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-05

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const HOUR = "Time of Day";  // role: x
const IN_SERVICE = "Elevators in Service";  // role: y

// Data: replace this block with your own records, one object per row
const data = [
  { [HOUR]: "06:00", [IN_SERVICE]: 2 },
  { [HOUR]: "07:00", [IN_SERVICE]: 2 },
  { [HOUR]: "08:00", [IN_SERVICE]: 4 },
  { [HOUR]: "09:00", [IN_SERVICE]: 4 },
  { [HOUR]: "10:00", [IN_SERVICE]: 4 },
  { [HOUR]: "11:00", [IN_SERVICE]: 3 },
  { [HOUR]: "12:00", [IN_SERVICE]: 3 },
  { [HOUR]: "13:00", [IN_SERVICE]: 3 },
  { [HOUR]: "14:00", [IN_SERVICE]: 3 },
  { [HOUR]: "15:00", [IN_SERVICE]: 3 },
  { [HOUR]: "16:00", [IN_SERVICE]: 4 },
  { [HOUR]: "17:00", [IN_SERVICE]: 5 },
  { [HOUR]: "18:00", [IN_SERVICE]: 5 },
  { [HOUR]: "19:00", [IN_SERVICE]: 4 },
  { [HOUR]: "20:00", [IN_SERVICE]: 3 },
  { [HOUR]: "21:00", [IN_SERVICE]: 2 },
];

// Plot: reads only data and the constants above
const values = data.map((d) => d[IN_SERVICE]);
const peak = Math.max(...values.filter((v) => v != null));
// Peak coverage window gets a larger point marker
const peakRadius = values.map((v) => (v === peak ? 7 : 4));

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "line",
  data: {
    labels: data.map((d) => d[HOUR]),
    datasets: [
      {
        label: IN_SERVICE,
        data: values,
        stepped: "before",
        borderColor: t.palette[0],
        backgroundColor: t.palette[0],
        borderWidth: 3.5,
        pointRadius: peakRadius,
        pointHoverRadius: peakRadius,
        pointBackgroundColor: t.palette[0],
        pointBorderColor: t.pageBg,
        pointBorderWidth: 1.5,
        fill: false,
        tension: 0,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 8, right: 24, bottom: 4, left: 4 } },
    plugins: {
      title: {
        display: true,
        text: "line-stepwise · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 24, weight: "500" },
        padding: { bottom: 20 },
      },
      legend: { display: false },
    },
    scales: {
      x: {
        ticks: { color: t.inkSoft, font: { size: 14 }, maxRotation: 0, autoSkip: true, maxTicksLimit: 10 },
        grid: { display: false },
        title: { display: true, text: HOUR, color: t.ink, font: { size: 16 } },
      },
      y: {
        ticks: { color: t.inkSoft, font: { size: 14 }, stepSize: 1 },
        grid: { color: t.grid },
        title: { display: true, text: IN_SERVICE, color: t.ink, font: { size: 16 } },
        beginAtZero: true,
        suggestedMax: peak + 1,
      },
    },
  },
});
