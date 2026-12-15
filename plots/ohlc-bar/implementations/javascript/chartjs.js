// anyplot.ai
// ohlc-bar: OHLC Bar Chart
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const DATE = "Date"; // role: date
const OPEN = "Open"; // role: open
const HIGH = "High"; // role: high
const LOW = "Low"; // role: low
const CLOSE = "Close"; // role: close
const PRICE_TITLE = "Price (USD/barrel)";

// Data: replace this block with your own records, one object per row
// (crude oil futures, USD per barrel; fixed-seed LCG, the browser has no seeded RNG)
const rows = [];
let state = 7;
const rand = () => {
  state = (state * 1664525 + 1013904223) % 4294967296;
  return state / 4294967296;
};
let price = 62;
const day = new Date(Date.UTC(2024, 2, 1));
for (let i = 0; i < 45; i++) {
  while (day.getUTCDay() === 0 || day.getUTCDay() === 6) {
    day.setUTCDate(day.getUTCDate() + 1);
  }
  const open = price;
  const close = Math.max(open + (rand() - 0.48) * 1.6, 1);
  const high = Math.max(open, close) + rand() * 0.9;
  const low = Math.min(open, close) - rand() * 0.9;
  rows.push({ [DATE]: day.toISOString().slice(0, 10), [OPEN]: open, [HIGH]: high, [LOW]: low, [CLOSE]: close });
  price = close;
  day.setUTCDate(day.getUTCDate() + 1);
}
const data = rows;

// Plot: reads only data and the constants above
const labels = data.map((d) =>
  new Date(d[DATE]).toLocaleDateString("en-US", { month: "short", day: "numeric", timeZone: "UTC" }),
);
const opens = data.map((d) => d[OPEN]);
const highs = data.map((d) => d[HIGH]);
const lows = data.map((d) => d[LOW]);
const closes = data.map((d) => d[CLOSE]);
const sessionCount = data.length;
const barColors = data.map((d) => (d[CLOSE] >= d[OPEN] ? t.palette[0] : t.palette[4]));

const priceMin = Math.min(...lows);
const priceMax = Math.max(...highs);
// Axis limits snap outward to whole tick steps so every edge tick sits on the rhythm
const priceStep = 2;
const axisMin = Math.floor(priceMin / priceStep) * priceStep;
const axisMax = Math.ceil(priceMax / priceStep) * priceStep;

// --- Mount -------------------------------------------------------------------
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// --- Open/close tick + storytelling plugin -------------------------------------
// Draws the left (open) and right (close) horizontal ticks per bar, a small
// direction glyph (redundant to color, for CVD readers), and dashed period
// high/low reference lines — all directly on the canvas via core Chart.js
// plugin hooks. No external financial plugin.
const tickHalfWidth = 8;
const ohlcTicksPlugin = {
  id: "ohlcTicks",
  beforeDatasetsDraw(chart) {
    const { ctx, chartArea, scales } = chart;
    const highY = scales.y.getPixelForValue(priceMax);
    const lowY = scales.y.getPixelForValue(priceMin);

    ctx.save();
    ctx.lineWidth = 1;
    ctx.strokeStyle = t.inkSoft;
    ctx.setLineDash([5, 4]);
    ctx.beginPath();
    ctx.moveTo(chartArea.left, highY);
    ctx.lineTo(chartArea.right, highY);
    ctx.stroke();
    ctx.beginPath();
    ctx.moveTo(chartArea.left, lowY);
    ctx.lineTo(chartArea.right, lowY);
    ctx.stroke();
    ctx.setLineDash([]);

    ctx.fillStyle = t.inkSoft;
    ctx.font = "13px sans-serif";
    ctx.textAlign = "right";
    ctx.textBaseline = "bottom";
    ctx.fillText(`Period high: $${priceMax.toFixed(2)}`, chartArea.right - 6, highY - 4);
    ctx.textBaseline = "top";
    ctx.fillText(`Period low: $${priceMin.toFixed(2)}`, chartArea.right - 6, lowY + 4);
    ctx.restore();
  },
  afterDatasetsDraw(chart) {
    const { ctx, scales } = chart;
    ctx.save();
    ctx.lineWidth = 3;
    for (let i = 0; i < sessionCount; i++) {
      const x = scales.x.getPixelForValue(i);
      const openY = scales.y.getPixelForValue(opens[i]);
      const closeY = scales.y.getPixelForValue(closes[i]);
      const highY = scales.y.getPixelForValue(highs[i]);
      const lowY = scales.y.getPixelForValue(lows[i]);
      const isUp = closes[i] >= opens[i];
      ctx.lineWidth = 3;
      ctx.strokeStyle = barColors[i];

      ctx.beginPath();
      ctx.moveTo(x - tickHalfWidth, openY);
      ctx.lineTo(x, openY);
      ctx.stroke();

      ctx.beginPath();
      ctx.moveTo(x, closeY);
      ctx.lineTo(x + tickHalfWidth, closeY);
      ctx.stroke();

      // Direction glyph — redundant (non-color) cue for CVD readers: a small
      // triangle above the high (up days) or below the low (down days),
      // pointing in the direction of the move.
      const glyphHalfWidth = 4;
      const glyphHeight = 7;
      const baseY = isUp ? highY - 4 : lowY + 4;
      const apexY = isUp ? baseY - glyphHeight : baseY + glyphHeight;
      ctx.beginPath();
      ctx.moveTo(x, apexY);
      ctx.lineTo(x - glyphHalfWidth, baseY);
      ctx.lineTo(x + glyphHalfWidth, baseY);
      ctx.closePath();
      ctx.fillStyle = barColors[i];
      ctx.fill();
      ctx.lineWidth = 1;
      ctx.strokeStyle = t.ink;
      ctx.stroke();
    }
    ctx.restore();
  },
};

// --- Chart -------------------------------------------------------------------
// Core Chart.js has no dedicated OHLC type, so the high-low range is a thin
// floating bar (one core "bar" dataset, data=[low, high]) and the open/close
// ticks are drawn with the plugin above. Only core Chart.js bar-chart and
// plugin-hook features are used — no chartjs-chart-financial or other package.
new Chart(canvas, {
  type: "bar",
  data: {
    labels,
    datasets: [
      {
        label: "Range",
        data: lows.map((low, i) => [low, highs[i]]),
        backgroundColor: barColors,
        borderWidth: 0,
        barThickness: 3,
      },
    ],
  },
  plugins: [ohlcTicksPlugin],
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    plugins: {
      title: {
        display: true,
        text: "ohlc-bar · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
      },
      legend: {
        labels: {
          color: t.ink,
          font: { size: 16 },
          generateLabels: () => [
            { text: "Up ▲ (close ≥ open)", fillStyle: t.palette[0], strokeStyle: t.ink, lineWidth: 1, fontColor: t.ink },
            { text: "Down ▼ (close < open)", fillStyle: t.palette[4], strokeStyle: t.ink, lineWidth: 1, fontColor: t.ink },
          ],
        },
        onClick: () => {},
      },
      tooltip: {
        mode: "index",
        intersect: false,
        callbacks: {
          label: (item) => {
            const i = item.dataIndex;
            return `O: $${opens[i].toFixed(2)}  H: $${highs[i].toFixed(2)}  L: $${lows[i].toFixed(2)}  C: $${closes[i].toFixed(2)}`;
          },
        },
      },
    },
    scales: {
      x: {
        ticks: {
          color: t.inkSoft,
          font: { size: 14 },
          maxRotation: 45,
          minRotation: 45,
          autoSkip: true,
          maxTicksLimit: 14,
        },
        grid: { display: false },
        title: { display: true, text: DATE, color: t.ink, font: { size: 16 } },
      },
      y: {
        min: axisMin,
        max: axisMax,
        ticks: {
          stepSize: priceStep,
          color: t.inkSoft,
          font: { size: 14 },
          callback: (value) => "$" + value.toFixed(2),
        },
        grid: { color: t.grid },
        title: { display: true, text: PRICE_TITLE, color: t.ink, font: { size: 16 } },
      },
    },
  },
});
