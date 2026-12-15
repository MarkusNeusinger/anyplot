// anyplot.ai
// polar-basic: Basic Polar Chart
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const DIRECTION = "Compass direction"; // role: theta
const WIND_SPEED = "Average wind speed (km/h)"; // role: radius

// Data: replace this block with your own records, one object per row
const data = [
  { [DIRECTION]: "N", [WIND_SPEED]: 8.2 },
  { [DIRECTION]: "NE", [WIND_SPEED]: 6.5 },
  { [DIRECTION]: "E", [WIND_SPEED]: 5.1 },
  { [DIRECTION]: "SE", [WIND_SPEED]: 7.8 },
  { [DIRECTION]: "S", [WIND_SPEED]: 11.4 },
  { [DIRECTION]: "SW", [WIND_SPEED]: 14.2 },
  { [DIRECTION]: "W", [WIND_SPEED]: 12.6 },
  { [DIRECTION]: "NW", [WIND_SPEED]: 9.3 },
];

// Plot: reads only data and the constants above
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "polarArea",
  data: {
    labels: data.map((d) => d[DIRECTION]),
    datasets: [
      {
        label: WIND_SPEED,
        data: data.map((d) => d[WIND_SPEED]),
        backgroundColor: t.palette[0],
        borderColor: t.pageBg,
        borderWidth: 2,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    plugins: {
      title: {
        display: true,
        text: "polar-basic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "600" },
      },
      subtitle: {
        display: true,
        text: `${WIND_SPEED} by ${DIRECTION.toLowerCase()}`,
        color: t.inkSoft,
        font: { size: 14, style: "italic" },
        padding: { bottom: 12 },
      },
      legend: { display: false },
    },
    scales: {
      r: {
        beginAtZero: true,
        ticks: {
          z: 1,
          color: t.ink,
          backdropColor: t.pageBg,
          backdropPadding: 2,
          font: { size: 14 },
        },
        grid: { color: t.grid },
        angleLines: { color: t.grid },
        pointLabels: { display: true, color: t.ink, font: { size: 16 } },
      },
    },
  },
});
