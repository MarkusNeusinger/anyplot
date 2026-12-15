// anyplot.ai
// band-basic: Basic Band Plot
// Library: chartjs 4.4.7 | JavaScript 22.23.2
// Quality: pending | Created: 2026-08-24

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const DAY = "Day"; // role: x
const REVENUE = "Revenue ($K)"; // role: y_center
const LOWER = "Lower 95% bound ($K)"; // role: y_lower
const UPPER = "Upper 95% bound ($K)"; // role: y_upper

// Seeded LCG so the sample is deterministic
let seed = 42;
const rand = () => {
  seed = (seed * 1103515245 + 12345) & 0x7fffffff;
  return seed / 0x7fffffff;
};

// Data: 45-day revenue forecast with a widening 95% confidence interval; replace with your own records
const days = Array.from({ length: 45 }, (_, i) => i + 1);
const centers = days.map((day) => 100 + 2.4 * day + 14 * Math.sin(day / 6));
const spreadsUp = days.map((day) => 3 + 0.85 * day + (rand() - 0.5) * 2.5);
const spreadsDown = days.map((day) => 3 + 0.85 * day + (rand() - 0.5) * 2.5);
const data = days.map((day, i) => ({
  [DAY]: day,
  [REVENUE]: centers[i],
  [LOWER]: centers[i] - spreadsDown[i],
  [UPPER]: centers[i] + spreadsUp[i],
}));

// Plot: reads only data and the constants above
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "line",
  data: {
    labels: data.map((d) => d[DAY]),
    datasets: [
      {
        label: "",
        data: data.map((d) => d[LOWER]),
        borderWidth: 0,
        pointRadius: 0,
        fill: false,
      },
      {
        label: "95% Confidence Interval",
        data: data.map((d) => d[UPPER]),
        borderWidth: 1.5,
        borderColor: `${t.palette[0]}66`,
        pointRadius: 0,
        backgroundColor: (context) => {
          const { chart } = context;
          const { chartArea } = chart;
          if (!chartArea) return `${t.palette[0]}59`;
          const gradient = chart.ctx.createLinearGradient(0, chartArea.top, 0, chartArea.bottom);
          gradient.addColorStop(0, `${t.palette[0]}59`); // ~35% alpha near the line
          gradient.addColorStop(1, `${t.palette[0]}33`); // ~20% alpha toward the axis
          return gradient;
        },
        fill: "-1",
      },
      {
        label: "Forecast",
        data: data.map((d) => d[REVENUE]),
        borderColor: t.palette[0],
        backgroundColor: t.palette[0],
        borderWidth: 3,
        pointRadius: 0,
        fill: false,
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
        text: "band-basic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
      },
      legend: {
        labels: {
          color: t.ink,
          font: { size: 16 },
          filter: (item) => item.text,
        },
      },
    },
    scales: {
      x: {
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { display: false },
        title: { display: true, text: DAY, color: t.ink, font: { size: 16 } },
      },
      y: {
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
        title: { display: true, text: REVENUE, color: t.ink, font: { size: 16 } },
      },
    },
  },
});
