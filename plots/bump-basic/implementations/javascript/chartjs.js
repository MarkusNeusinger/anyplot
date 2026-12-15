// anyplot.ai
// bump-basic: Basic Bump Chart
// Library: chartjs 4.4.7 | JavaScript 22.23.2
// Quality: pending | Created: 2026-08-24

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const WEEK = "Week"; // role: period
const PLATFORM = "Platform"; // role: entity
const RANK = "Rank"; // role: rank

// Data: replace this block with your own records, one object per row
// Streaming platform weekly top-6 popularity ranking (1 = most popular).
const weeklyRanks = {
  Netflix: [1, 1, 2, 1, 1, 1, 2, 2],
  "Disney+": [2, 3, 1, 2, 2, 3, 3, 3],
  Max: [3, 2, 3, 3, 4, 4, 4, 4],
  "Prime Video": [4, 4, 4, 5, 5, 5, 5, 5],
  "Apple TV+": [6, 6, 5, 4, 3, 2, 1, 1],
  "Paramount+": [5, 5, 6, 6, 6, 6, 6, 6],
};
const data = Object.entries(weeklyRanks).flatMap(([platform, ranks]) =>
  ranks.map((rank, w) => ({ [WEEK]: `Wk ${w + 1}`, [PLATFORM]: platform, [RANK]: rank })),
);

// Plot: reads only data and the constants above
const weeks = [...new Set(data.map((d) => d[WEEK]))];
const platforms = [...new Set(data.map((d) => d[PLATFORM]))];
const ranks = data.map((d) => d[RANK]).filter((v) => v != null);

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "line",
  data: {
    labels: weeks,
    datasets: platforms.map((platform, i) => ({
      label: platform,
      data: weeks.map((w) => data.find((d) => d[WEEK] === w && d[PLATFORM] === platform)?.[RANK] ?? null),
      borderColor: t.palette[i],
      backgroundColor: t.palette[i],
      borderWidth: 3,
      pointRadius: 7,
      pointHoverRadius: 7,
      pointBackgroundColor: t.palette[i],
      pointBorderColor: t.pageBg,
      pointBorderWidth: 2,
      tension: 0,
      fill: false,
      clip: false,
    })),
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 8, right: 24, bottom: 8, left: 8 } },
    plugins: {
      title: {
        display: true,
        text: "bump-basic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "500" },
        padding: { bottom: 20 },
      },
      legend: {
        position: "right",
        labels: {
          color: t.ink,
          font: { size: 16 },
          usePointStyle: true,
          pointStyle: "circle",
          boxWidth: 8,
          boxHeight: 8,
        },
      },
    },
    scales: {
      x: {
        title: { display: true, text: WEEK, color: t.ink, font: { size: 16 } },
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { display: false },
      },
      y: {
        reverse: true,
        min: Math.min(...ranks),
        max: Math.max(...ranks),
        ticks: {
          stepSize: 1,
          color: t.inkSoft,
          font: { size: 14 },
          callback: (value) => `#${value}`,
        },
        title: { display: true, text: RANK, color: t.ink, font: { size: 16 } },
        grid: { color: t.grid },
      },
    },
  },
});
