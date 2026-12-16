// anyplot.ai
// rose-basic: Basic Rose Chart
// Library: chartjs 4.4.7 | JavaScript 22.23.1
// Quality: pending | Created: 2026-07-25

//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const DIRECTION = "Wind direction"; // role: category
const FREQUENCY = "Frequency (%)"; // role: value

// Data: annual wind direction frequency at a coastal station, clockwise from north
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

// Equal wedges, centered on their bearings: N is centered at the top
const wedgeDeg = 360 / data.length;

new Chart(canvas, {
  type: "polarArea",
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
        startAngle: -wedgeDeg / 2,
        ticks: {
          color: t.inkSoft,
          backdropColor: "transparent",
          font: { size: 14 },
          callback: (value) => `${value}%`,
        },
        grid: { color: t.grid, lineWidth: 1, circular: true },
        angleLines: { color: t.grid, lineWidth: 1 },
        pointLabels: {
          display: true,
          centerPointLabels: true,
          color: t.ink,
          font: { size: 16 },
        },
      },
    },
  },
});
