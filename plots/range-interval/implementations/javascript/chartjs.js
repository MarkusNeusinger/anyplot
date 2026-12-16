// anyplot.ai
// range-interval: Range Interval Chart
// Library: chartjs 4.4.7 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-02

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const MONTH = "Month"; // role: category
const LOW = "Average low (°C)"; // role: min_value
const HIGH = "Average high (°C)"; // role: max_value

// Data: Berlin monthly average daily low and high temperature
const data = [
  { [MONTH]: "Jan", [LOW]: 0, [HIGH]: 3 },
  { [MONTH]: "Feb", [LOW]: 0, [HIGH]: 5 },
  { [MONTH]: "Mar", [LOW]: 2, [HIGH]: 9 },
  { [MONTH]: "Apr", [LOW]: 5, [HIGH]: 14 },
  { [MONTH]: "May", [LOW]: 9, [HIGH]: 19 },
  { [MONTH]: "Jun", [LOW]: 13, [HIGH]: 22 },
  { [MONTH]: "Jul", [LOW]: 15, [HIGH]: 24 },
  { [MONTH]: "Aug", [LOW]: 14, [HIGH]: 24 },
  { [MONTH]: "Sep", [LOW]: 11, [HIGH]: 19 },
  { [MONTH]: "Oct", [LOW]: 7, [HIGH]: 13 },
  { [MONTH]: "Nov", [LOW]: 3, [HIGH]: 7 },
  { [MONTH]: "Dec", [LOW]: 1, [HIGH]: 4 },
];

// Plot: reads only data and the constants above
const months = data.map((d) => d[MONTH]);
const spans = data.map((d) => d[HIGH] - d[LOW]);
const widest = Math.max(...spans);
// every month that ties for the widest span is emphasised and keyed in the legend
const rangesWhere = (isWidest) => data.map((d, i) => (spans[i] === widest) === isWidest ? [d[LOW], d[HIGH]] : null);

const title = "Berlin Monthly Temperature Range · range-interval · javascript · chartjs · anyplot.ai";
const titleFontSize = Math.max(14, Math.round(22 * Math.min(1, 67 / title.length)));

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

const barStyle = { borderSkipped: false, borderRadius: 6, barPercentage: 0.6, grouped: false, borderColor: t.palette[0] };

new Chart(canvas, {
  type: "bar",
  data: {
    labels: months,
    datasets: [
      { ...barStyle, label: "Monthly range", data: rangesWhere(false), backgroundColor: t.palette[0] + "80", borderWidth: 2 },
      {
        ...barStyle,
        label: `Widest range (${widest} °C)`,
        data: rangesWhere(true),
        backgroundColor: t.palette[0] + "E6",
        borderWidth: 3,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    plugins: {
      title: { display: true, text: title, color: t.ink, font: { size: titleFontSize, weight: "500" } },
      legend: { display: true, position: "top", labels: { color: t.ink, font: { size: 16 }, boxWidth: 28, boxHeight: 18 } },
      tooltip: {
        callbacks: {
          label: (ctx) => `Low ${data[ctx.dataIndex][LOW]}°C – High ${data[ctx.dataIndex][HIGH]}°C`,
        },
      },
    },
    scales: {
      x: {
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { display: false },
        title: { display: true, text: MONTH, color: t.ink, font: { size: 16 } },
      },
      y: {
        ticks: { color: t.inkSoft, font: { size: 14 }, callback: (v) => `${v}°C` },
        grid: { color: t.grid },
        title: { display: true, text: "Average Temperature (°C)", color: t.ink, font: { size: 16 } },
      },
    },
  },
});
