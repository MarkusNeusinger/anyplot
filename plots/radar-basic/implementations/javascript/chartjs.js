// anyplot.ai
// radar-basic: Basic Radar Chart
// Library: chartjs 4.6.1 | JavaScript 22.24.0
// Quality: pending | Updated: 2026-12-26

//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const ATTRIBUTE = "Attribute"; // role: category
const ROASTS = ["Filter roast", "Espresso roast"]; // role: value

// Data: one invented coffee in two roasts, mean tasting-panel intensity (0 none to 10 very strong)
const data = [
  { [ATTRIBUTE]: "Acidity", "Filter roast": 7.4, "Espresso roast": 3.1 },
  { [ATTRIBUTE]: "Fruity", "Filter roast": 6.2, "Espresso roast": 2.3 },
  { [ATTRIBUTE]: "Floral", "Filter roast": 4.1, "Espresso roast": 0.8 },
  { [ATTRIBUTE]: "Sweet", "Filter roast": 5.0, "Espresso roast": 4.2 },
  { [ATTRIBUTE]: "Nutty", "Filter roast": 2.2, "Espresso roast": 5.8 },
  { [ATTRIBUTE]: "Roasted", "Filter roast": 1.9, "Espresso roast": 7.6 },
  { [ATTRIBUTE]: "Bitter", "Filter roast": 2.4, "Espresso roast": 6.5 },
  { [ATTRIBUTE]: "Body", "Filter roast": 3.0, "Espresso roast": 7.2 },
];

// Plot: reads only data and the constants above
const pointStyles = ["circle", "triangle", "rect", "rectRot"];
const datasets = ROASTS.map((roast, i) => ({
  label: roast,
  data: data.map((d) => d[roast] ?? null),
  borderColor: t.palette[i],
  backgroundColor: `${t.palette[i]}40`,
  borderWidth: 3,
  pointBackgroundColor: t.palette[i],
  pointBorderColor: t.pageBg,
  pointBorderWidth: 2,
  pointRadius: 6,
  pointHoverRadius: 8,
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
        padding: { top: 24, bottom: 6 },
      },
      subtitle: {
        display: true,
        text: "One coffee in two roasts: mean panel intensity, 0 (none) to 10 (very strong)",
        color: t.inkSoft,
        font: { size: 17 },
        padding: { bottom: 16 },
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
        max: 10,
        ticks: {
          stepSize: 2,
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
