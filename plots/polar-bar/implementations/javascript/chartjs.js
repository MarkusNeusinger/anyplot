// anyplot.ai
// polar-bar: Polar Bar Chart (Wind Rose)
// Library: chartjs 4.4.7 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-05

//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const DIRECTION = "Direction";  // role: direction
const FREQUENCY = "Frequency (% of hours)";  // role: frequency

// Data: share of observed hours the wind blew from each compass direction at a
// coastal weather station over one year. Replace this block with your own records.
const data = [
  { [DIRECTION]: "N", [FREQUENCY]: 8 },
  { [DIRECTION]: "NE", [FREQUENCY]: 12 },
  { [DIRECTION]: "E", [FREQUENCY]: 15 },
  { [DIRECTION]: "SE", [FREQUENCY]: 10 },
  { [DIRECTION]: "S", [FREQUENCY]: 14 },
  { [DIRECTION]: "SW", [FREQUENCY]: 20 },
  { [DIRECTION]: "W", [FREQUENCY]: 13 },
  { [DIRECTION]: "NW", [FREQUENCY]: 8 },
];

// Plot: reads only data and the constants above
const directions = data.map((d) => d[DIRECTION]);
const frequency = data.map((d) => d[FREQUENCY]);
const dominantIndex = frequency.indexOf(Math.max(...frequency));

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "polarArea",
  data: {
    labels: directions,
    datasets: [
      {
        label: FREQUENCY,
        data: frequency,
        backgroundColor: directions.map((_, i) => t.palette[i]),
        borderColor: t.pageBg,
        borderWidth: directions.map((_, i) => (i === dominantIndex ? 5 : 3)),
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: 8 },
    plugins: {
      title: {
        display: true,
        text: "Wind Rose · polar-bar · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
      },
      subtitle: {
        display: true,
        text: `Radial axis: ${FREQUENCY}`,
        color: t.inkSoft,
        font: { size: 14 },
        padding: { bottom: 12 },
      },
      legend: {
        position: "bottom",
        align: "center",
        labels: { color: t.ink, font: { size: 14 }, boxWidth: 16, padding: 12 },
      },
    },
    scales: {
      r: {
        beginAtZero: true,
        ticks: {
          color: t.inkSoft,
          backdropColor: "transparent",
          font: { size: 14 },
        },
        grid: { color: t.grid },
        angleLines: { color: t.grid },
      },
    },
  },
});
