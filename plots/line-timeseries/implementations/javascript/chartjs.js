// anyplot.ai
// line-timeseries: Time Series Line Plot
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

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
const formatDay = (ms) => {
  const d = new Date(ms);
  return `${MONTHS[d.getUTCMonth()]} ${d.getUTCDate()}, ${d.getUTCFullYear()}`;
};
// Each close sits at its own timestamp on a linear axis, so weekends keep their width.
const points = dates.map((d, i) => ({ x: d.getTime(), y: prices[i] }));

// Highlight the year's peak close as the focal point of the line.
const peakIndex = prices.indexOf(Math.max(...prices.filter((v) => v != null)));

// One tick per calendar month (UTC), from the first day of the first month.
// Chart.js has no bundled date adapter, so the month starts are computed here.
const firstDay = new Date(points[0].x);
const axisMin = Date.UTC(firstDay.getUTCFullYear(), firstDay.getUTCMonth(), 1);
const axisMax = points[points.length - 1].x;
const monthStarts = [];
for (let m = axisMin; m <= axisMax; ) {
  monthStarts.push(m);
  const cur = new Date(m);
  m = Date.UTC(cur.getUTCFullYear(), cur.getUTCMonth() + 1, 1);
}

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "line",
  data: {
    datasets: [
      {
        label: CLOSE,
        data: points,
        borderColor: t.palette[0],
        backgroundColor: t.palette[0],
        borderWidth: 3,
        pointRadius: (ctx) => (ctx.dataIndex === peakIndex ? 6 : 0),
        pointHoverRadius: 4,
        pointBackgroundColor: t.palette[0],
        pointBorderColor: t.pageBg,
        pointBorderWidth: 2,
        fill: false,
        clip: false,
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
          title: (items) => formatDay(items[0].parsed.x),
          label: (item) =>
            item.dataIndex === peakIndex
              ? `${CLOSE}: ${item.parsed.y.toFixed(2)} (year high)`
              : `${CLOSE}: ${item.parsed.y.toFixed(2)}`,
        },
      },
    },
    scales: {
      x: {
        type: "linear",
        min: axisMin,
        max: axisMax,
        afterBuildTicks: (axis) => {
          axis.ticks = monthStarts.map((value) => ({ value }));
        },
        ticks: {
          color: t.inkSoft,
          font: { size: 14 },
          callback: (value) => {
            const d = new Date(value);
            const isYearStart = value === axisMin || d.getUTCMonth() === 0;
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
