// anyplot.ai
// radar-basic: Basic Radar Chart
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const ATTRIBUTE = "Attribute"; // role: category
const PLAYERS = ["Kova (Forward)", "Renn (Forward)"]; // role: value

// Data: sports player statistics, two forwards compared across six attributes
const data = [
  { [ATTRIBUTE]: "Speed", "Kova (Forward)": 88, "Renn (Forward)": 65 },
  { [ATTRIBUTE]: "Strength", "Kova (Forward)": 62, "Renn (Forward)": 84 },
  { [ATTRIBUTE]: "Accuracy", "Kova (Forward)": 79, "Renn (Forward)": 88 },
  { [ATTRIBUTE]: "Stamina", "Kova (Forward)": 70, "Renn (Forward)": 75 },
  { [ATTRIBUTE]: "Agility", "Kova (Forward)": 91, "Renn (Forward)": 60 },
  { [ATTRIBUTE]: "Vision", "Kova (Forward)": 68, "Renn (Forward)": 82 },
];

// Plot: reads only data and the constants above
const pointStyles = ["circle", "triangle", "rect", "rectRot"];
const datasets = PLAYERS.map((player, i) => ({
  label: player,
  data: data.map((d) => d[player] ?? null),
  borderColor: t.palette[i],
  backgroundColor: `${t.palette[i]}40`,
  borderWidth: 3,
  pointBackgroundColor: t.palette[i],
  pointBorderColor: t.pageBg,
  pointBorderWidth: 2,
  pointRadius: 6,
  pointStyle: pointStyles[i % pointStyles.length],
}));

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "radar",
  data: { labels: data.map((d) => d[ATTRIBUTE]), datasets },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    plugins: {
      title: {
        display: true,
        text: "radar-basic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
        padding: { bottom: 20 },
      },
      legend: {
        position: "bottom",
        labels: {
          color: t.ink,
          font: { size: 16 },
          padding: 20,
          usePointStyle: true,
        },
      },
    },
    scales: {
      r: {
        min: 0,
        max: 100,
        ticks: {
          stepSize: 20,
          color: t.inkSoft,
          font: { size: 14 },
          backdropColor: "transparent",
        },
        grid: { color: t.grid },
        angleLines: { color: t.grid },
        pointLabels: { color: t.ink, font: { size: 15 } },
      },
    },
  },
});
