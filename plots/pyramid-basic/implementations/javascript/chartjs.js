// anyplot.ai
// pyramid-basic: Basic Pyramid Chart
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const AGE = "Age Group"; // role: category
const MALE = "Male"; // role: value_left
const FEMALE = "Female"; // role: value_right

// Data: replace this block with your own records, one object per row (youngest first)
const data = [
  { [AGE]: "0-9", [MALE]: 42, [FEMALE]: 40 },
  { [AGE]: "10-19", [MALE]: 45, [FEMALE]: 43 },
  { [AGE]: "20-29", [MALE]: 40, [FEMALE]: 39 },
  { [AGE]: "30-39", [MALE]: 38, [FEMALE]: 39 },
  { [AGE]: "40-49", [MALE]: 41, [FEMALE]: 42 },
  { [AGE]: "50-59", [MALE]: 35, [FEMALE]: 37 },
  { [AGE]: "60-69", [MALE]: 28, [FEMALE]: 31 },
  { [AGE]: "70-79", [MALE]: 15, [FEMALE]: 19 },
  { [AGE]: "80+", [MALE]: 6, [FEMALE]: 9 },
];

// Plot: reads only data and the constants above
// One symmetric limit for both sides, rounded up to the next tick step
const tickStep = 10;
const axisMax = Math.ceil(Math.max(...data.flatMap((d) => [d[MALE], d[FEMALE]])) / tickStep) * tickStep;

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "bar",
  data: {
    labels: data.map((d) => d[AGE]),
    datasets: [
      {
        label: MALE,
        data: data.map((d) => -d[MALE]),
        backgroundColor: t.palette[0],
        borderWidth: 0,
        borderRadius: 4,
        categoryPercentage: 0.85,
        barPercentage: 0.9,
      },
      {
        label: FEMALE,
        data: data.map((d) => d[FEMALE]),
        backgroundColor: t.palette[1],
        borderWidth: 0,
        borderRadius: 4,
        categoryPercentage: 0.85,
        barPercentage: 0.9,
      },
    ],
  },
  options: {
    indexAxis: "y",
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    plugins: {
      title: {
        display: true,
        text: "pyramid-basic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "600" },
        padding: { bottom: 8 },
      },
      legend: {
        position: "top",
        labels: { color: t.ink, font: { size: 16 } },
      },
      tooltip: {
        callbacks: {
          label: (ctx) => `${ctx.dataset.label}: ${Math.abs(ctx.parsed.x)}k`,
        },
      },
    },
    scales: {
      x: {
        stacked: true,
        min: -axisMax,
        max: axisMax,
        ticks: {
          color: t.inkSoft,
          font: { size: 14 },
          stepSize: tickStep,
          callback: (value) => Math.abs(value),
        },
        // the zero line is the shared central axis, drawn a little stronger than the grid
        grid: {
          color: (ctx) => (ctx.tick.value === 0 ? t.inkSoft : t.grid),
          lineWidth: (ctx) => (ctx.tick.value === 0 ? 2 : 1),
        },
        title: { display: true, text: "Population (thousands)", color: t.ink, font: { size: 18 } },
      },
      y: {
        stacked: true,
        // youngest group at the bottom, so the pyramid stands on its base
        reverse: true,
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { display: false },
        title: { display: true, text: AGE, color: t.ink, font: { size: 18 } },
      },
    },
  },
});
