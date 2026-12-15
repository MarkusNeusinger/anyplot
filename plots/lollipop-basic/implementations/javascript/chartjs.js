// anyplot.ai
// lollipop-basic: Basic Lollipop Chart
// Library: chartjs 4.4.7 | JavaScript 22.23.0
// Quality: pending | Created: 2026-07-01
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const CHANNEL = "Marketing Channel";  // role: category
const VISITORS = "Monthly Visitors (thousands)";  // role: value

// Data: website traffic by marketing channel, sorted descending
const data = [
  { [CHANNEL]: "Paid Search", [VISITORS]: 312 },
  { [CHANNEL]: "Organic", [VISITORS]: 285 },
  { [CHANNEL]: "Social Media", [VISITORS]: 198 },
  { [CHANNEL]: "Blog", [VISITORS]: 176 },
  { [CHANNEL]: "Direct", [VISITORS]: 165 },
  { [CHANNEL]: "Email", [VISITORS]: 142 },
  { [CHANNEL]: "Influencer", [VISITORS]: 118 },
  { [CHANNEL]: "Referral", [VISITORS]: 89 },
  { [CHANNEL]: "Video Ads", [VISITORS]: 67 },
  { [CHANNEL]: "Podcast", [VISITORS]: 43 },
];

// Plot: reads only data and the constants above
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

const labels = data.map((d) => d[CHANNEL]);
const values = data.map((d) => d[VISITORS]);

// Lollipop: thin bars as stems + line points as dots
new Chart(canvas, {
  type: "bar",
  data: {
    labels,
    datasets: [
      {
        // Stems: very thin bars from baseline to value
        type: "bar",
        label: VISITORS,
        data: values,
        backgroundColor: t.palette[0],
        barThickness: 3,
        order: 1,
      },
      {
        // Dots: circular points at each value
        type: "line",
        label: VISITORS,
        data: values,
        backgroundColor: t.palette[0],
        borderColor: t.pageBg,
        borderWidth: 2,
        pointRadius: 14,
        pointHoverRadius: 16,
        showLine: false,
        order: 2,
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
        text: "lollipop-basic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "bold" },
        padding: { top: 20, bottom: 30 },
      },
      legend: {
        display: false,
      },
    },
    scales: {
      x: {
        border: { display: false },
        ticks: {
          color: t.inkSoft,
          font: { size: 14 },
        },
        grid: { display: false },
        title: {
          display: true,
          text: CHANNEL,
          color: t.ink,
          font: { size: 16 },
          padding: { top: 12 },
        },
      },
      y: {
        border: { display: false },
        ticks: {
          color: t.inkSoft,
          font: { size: 14 },
        },
        grid: { color: t.grid },
        beginAtZero: true,
        title: {
          display: true,
          text: VISITORS,
          color: t.ink,
          font: { size: 16 },
          padding: { bottom: 12 },
        },
      },
    },
    layout: {
      padding: { top: 40, bottom: 20, left: 30, right: 30 },
    },
  },
});
