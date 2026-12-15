// anyplot.ai
// line-timeseries-rolling: Time Series with Rolling Average Overlay
// Library: chartjs 4.4.7 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-05

const t = window.ANYPLOT_TOKENS;

// Constants
const WINDOW_DAYS = 7; // days in the rolling window

// Columns: set these to your data's column names
const DATE = "Date"; // role: date
const USERS = "Daily Active Users (count)"; // role: value

function hexToRgba(hex, alpha) {
  const r = parseInt(hex.slice(1, 3), 16);
  const g = parseInt(hex.slice(3, 5), 16);
  const b = parseInt(hex.slice(5, 7), 16);
  return `rgba(${r}, ${g}, ${b}, ${alpha})`;
}

// Data: replace this block with your own records, one object per row
let seed = 42;
const startDate = Date.UTC(2026, 0, 1);
const data = Array.from({ length: 120 }, (_, i) => {
  const day = new Date(startDate + i * 86400000);
  seed = (seed * 1664525 + 1013904223) % 4294967296;
  const noise = (seed / 4294967296 - 0.5) * 520;
  const weekend = day.getUTCDay() === 0 || day.getUTCDay() === 6 ? -420 : 0;
  return { [DATE]: day.toISOString().slice(0, 10), [USERS]: Math.round(4200 + i * 9.5 + weekend + noise) };
});

// Plot: reads only data and the constants above
const labels = data.map((d) => d[DATE].slice(0, 10));
const values = data.map((d) => d[USERS]);

// Rolling mean over a full window; null until the window is filled or when it holds a gap
const rollingAvg = values.map((_, i) => {
  if (i < WINDOW_DAYS - 1) return null;
  const win = values.slice(i - WINDOW_DAYS + 1, i + 1);
  if (win.some((v) => v == null)) return null;
  return Math.round(win.reduce((a, b) => a + b, 0) / WINDOW_DAYS);
});
const lastValid = rollingAvg.reduce((acc, v, i) => (v != null ? i : acc), -1);

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "line",
  data: {
    labels,
    datasets: [
      {
        label: "Raw Data",
        data: values,
        borderColor: hexToRgba(t.ink, 0.28),
        backgroundColor: hexToRgba(t.ink, 0.28),
        borderWidth: 1.5,
        pointRadius: 0,
        tension: 0,
        spanGaps: false,
      },
      {
        label: `Rolling Average (${WINDOW_DAYS}-day)`,
        data: rollingAvg,
        borderColor: t.palette[0],
        borderWidth: 4,
        pointRadius: rollingAvg.map((_, i) => (i === lastValid ? 7 : 0)),
        pointBackgroundColor: t.palette[0],
        pointBorderColor: t.pageBg,
        pointBorderWidth: 2,
        tension: 0.25,
        spanGaps: false,
        fill: true,
        backgroundColor: (context) => {
          const { chartArea, ctx } = context.chart;
          if (!chartArea) return hexToRgba(t.palette[0], 0.18);
          const gradient = ctx.createLinearGradient(0, chartArea.top, 0, chartArea.bottom);
          gradient.addColorStop(0, hexToRgba(t.palette[0], 0.32));
          gradient.addColorStop(1, hexToRgba(t.palette[0], 0));
          return gradient;
        },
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
        text: "line-timeseries-rolling · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 29, weight: "600" },
        padding: { bottom: 24 },
      },
      legend: {
        position: "top",
        align: "end",
        labels: {
          color: t.ink,
          font: { size: 16 },
          usePointStyle: true,
          pointStyle: "circle",
          boxWidth: 10,
          boxHeight: 10,
          padding: 20,
        },
      },
    },
    scales: {
      x: {
        ticks: { color: t.inkSoft, font: { size: 14 }, maxTicksLimit: 10 },
        grid: { color: t.grid },
        title: { display: true, text: DATE, color: t.ink, font: { size: 16 } },
      },
      y: {
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
        title: { display: true, text: USERS, color: t.ink, font: { size: 16 } },
      },
    },
  },
});
