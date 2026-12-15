// anyplot.ai
// line-filled: Filled Line Plot
// Library: chartjs 4.4.7 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-05

const t = window.ANYPLOT_TOKENS;

// Seeded generator: the browser has no seeded RNG, so a tiny LCG keeps the data deterministic.
function makeLcg(seed) {
  let s = seed;
  return () => {
    s = (s * 1664525 + 1013904223) % 4294967296;
    return s / 4294967296;
  };
}

// Columns: set these to your data's column names
const DAY = "Day since launch"; // role: x
const USERS = "Daily active users"; // role: y

// Data: replace this block with your own records, one object per row
// Daily active users over a 30-day product launch window.
const lcg = makeLcg(42);
let level = 2400;
const data = Array.from({ length: 30 }, (_, i) => {
  level = Math.max(level + 180 + (lcg() - 0.35) * 260, 1800);
  // Weekend-style lull on day 20 breaks the otherwise steady climb.
  const lull = i + 1 === 20 ? 0.9 : 1;
  return { [DAY]: i + 1, [USERS]: Math.round(Math.round(level) * lull) };
});

// Plot: reads only data and the constants above
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

const title = "line-filled · javascript · chartjs · anyplot.ai";
const values = data.map((d) => d[USERS]);
const peakIndex = values.indexOf(Math.max(...values));

// Vertical gradient: brand green at the line fading to transparent at the baseline.
function fillGradient(context) {
  const { ctx, chartArea } = context.chart;
  if (!chartArea) return t.palette[0] + "4D";
  const gradient = ctx.createLinearGradient(0, chartArea.top, 0, chartArea.bottom);
  gradient.addColorStop(0, t.palette[0] + "80");
  gradient.addColorStop(1, t.palette[0] + "00");
  return gradient;
}

new Chart(canvas, {
  type: "line",
  data: {
    labels: data.map((d) => d[DAY]),
    datasets: [
      {
        label: USERS,
        data: values,
        borderColor: t.palette[0],
        backgroundColor: fillGradient,
        borderWidth: 3.5,
        borderCapStyle: "round",
        borderJoinStyle: "round",
        fill: "origin",
        pointRadius: (context) => (context.dataIndex === peakIndex ? 6 : 0),
        pointHoverRadius: 0,
        pointBackgroundColor: t.palette[0],
        pointBorderColor: t.pageBg,
        pointBorderWidth: 2,
        tension: 0,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 8, right: 28, bottom: 4, left: 4 } },
    plugins: {
      title: { display: true, text: title, color: t.ink, font: { size: 22, weight: "500" } },
      legend: { display: false },
    },
    scales: {
      x: {
        title: { display: true, text: DAY, color: t.ink, font: { size: 16 } },
        ticks: { color: t.inkSoft, font: { size: 14 }, maxTicksLimit: 10 },
        grid: { display: false },
      },
      y: {
        title: { display: true, text: USERS, color: t.ink, font: { size: 16 } },
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
        beginAtZero: true,
      },
    },
  },
});
