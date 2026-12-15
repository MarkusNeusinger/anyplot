// anyplot.ai
// line-timeseries: Time Series Line Plot
// Library: chartjs 4.4.7 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-05

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const DATE = "Date"; // role: date
const CLOSE = "Closing Price ($)"; // role: value

// A tiny fixed-seed LCG stands in for a seeded RNG (the browser has none).
function makeLcg(seed) {
  let state = seed >>> 0;
  return () => {
    state = (state * 1664525 + 1013904223) >>> 0;
    return state / 4294967296;
  };
}

// Data: daily closing price of a fictional tech stock across trading days of 2024
const rand = makeLcg(42);
const days = [];
const closes = [];
let price = 182;
const cursor = new Date(Date.UTC(2024, 0, 2));
while (days.length < 252) {
  const weekday = cursor.getUTCDay();
  if (weekday !== 0 && weekday !== 6) {
    price = Math.max(20, price + 0.15 + (rand() - 0.5) * 6);
    days.push(cursor.toISOString().slice(0, 10));
    closes.push(Math.round(price * 100) / 100);
  }
  cursor.setUTCDate(cursor.getUTCDate() + 1);
}
const data = days.map((day, i) => ({ [DATE]: day, [CLOSE]: closes[i] }));

// Plot: reads only data and the constants above
const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const dated = data.filter((d) => d[DATE] != null);
const dates = dated.map((d) => new Date(d[DATE]));
const prices = dated.map((d) => d[CLOSE]);
const dateLabels = dates.map((d) => `${MONTHS[d.getUTCMonth()]} ${d.getUTCDate()}, ${d.getUTCFullYear()}`);

// Highlight the year's peak close, a focal point for an otherwise flat line.
const peakIndex = prices.indexOf(Math.max(...prices.filter((v) => v != null)));

// Brand-green fill fading to transparent, built from the chart's own canvas
// context so it scales with the actual plot area (Chart.js scriptable option).
function hexToRgba(hex, alpha) {
  const n = parseInt(hex.slice(1), 16);
  return `rgba(${(n >> 16) & 255}, ${(n >> 8) & 255}, ${n & 255}, ${alpha})`;
}
function areaGradient({ chart }) {
  const { ctx, chartArea } = chart;
  if (!chartArea) return hexToRgba(t.palette[0], 0);
  const gradient = ctx.createLinearGradient(0, chartArea.top, 0, chartArea.bottom);
  gradient.addColorStop(0, hexToRgba(t.palette[0], 0.32));
  gradient.addColorStop(1, hexToRgba(t.palette[0], 0));
  return gradient;
}

// One tick per calendar month (UTC). Chart.js has no bundled date adapter, so
// the month spacing is chosen here rather than by a `type: 'time'` scale.
const monthTickIndices = new Set();
dates.forEach((d, i) => {
  if (i === 0 || d.getUTCMonth() !== dates[i - 1].getUTCMonth()) monthTickIndices.add(i);
});

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "line",
  data: {
    labels: dateLabels,
    datasets: [
      {
        label: CLOSE,
        data: prices,
        borderColor: t.palette[0],
        backgroundColor: areaGradient,
        borderWidth: 3,
        pointRadius: (ctx) => (ctx.dataIndex === peakIndex ? 6 : 0),
        pointHoverRadius: 4,
        pointBackgroundColor: t.palette[0],
        pointBorderColor: t.pageBg,
        pointBorderWidth: 2,
        fill: true,
        tension: 0,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 8, right: 24, bottom: 8, left: 8 } },
    plugins: {
      title: {
        display: true,
        text: "line-timeseries · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
        padding: { bottom: 20 },
      },
      legend: { display: false },
      tooltip: {
        callbacks: {
          title: (items) => dateLabels[items[0].dataIndex],
          label: (item) =>
            item.dataIndex === peakIndex
              ? `${CLOSE}: ${item.parsed.y.toFixed(2)} (year high)`
              : `${CLOSE}: ${item.parsed.y.toFixed(2)}`,
        },
      },
    },
    scales: {
      x: {
        type: "category",
        afterBuildTicks: (axis) => {
          axis.ticks = axis.ticks.filter((tick) => monthTickIndices.has(tick.value));
        },
        ticks: {
          color: t.inkSoft,
          font: { size: 14 },
          callback: (value) => {
            const d = dates[value];
            const isYearStart = value === 0 || d.getUTCMonth() === 0;
            return isYearStart ? `${MONTHS[d.getUTCMonth()]} ${d.getUTCFullYear()}` : MONTHS[d.getUTCMonth()];
          },
        },
        grid: { color: t.grid },
        title: { display: true, text: DATE, color: t.ink, font: { size: 16 } },
      },
      y: {
        ticks: {
          color: t.inkSoft,
          font: { size: 14 },
          callback: (value) => `$${value}`,
        },
        grid: { color: t.grid },
        title: { display: true, text: CLOSE, color: t.ink, font: { size: 16 } },
      },
    },
  },
});
