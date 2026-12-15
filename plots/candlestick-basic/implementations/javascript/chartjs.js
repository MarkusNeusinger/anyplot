// anyplot.ai
// candlestick-basic: Basic Candlestick Chart
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const DAY = "Date"; // role: date
const OPEN = "Open"; // role: open
const HIGH = "High"; // role: high
const LOW = "Low"; // role: low
const CLOSE = "Close"; // role: close

// Tiny fixed-seed LCG: the browser has no seeded RNG.
function lcg(seed) {
  let state = seed;
  return () => {
    state = (state * 1664525 + 1013904223) % 4294967296;
    return state / 4294967296;
  };
}

// Data: replace this block with your own records, one object per row
const data = (() => {
  const rand = lcg(42);
  const rows = [];
  let price = 148;
  const date = new Date(Date.UTC(2024, 0, 2));
  for (let i = 0; i < 26; i++) {
    while (date.getUTCDay() === 0 || date.getUTCDay() === 6) {
      date.setUTCDate(date.getUTCDate() + 1);
    }
    const open = price;
    const close = open * (1 + (rand() - 0.5) * 0.05);
    const high = Math.max(open, close) * (1 + rand() * 0.012);
    const low = Math.min(open, close) * (1 - rand() * 0.012);
    rows.push({ [DAY]: date.toISOString().slice(0, 10), [OPEN]: open, [HIGH]: high, [LOW]: low, [CLOSE]: close });
    price = close;
    date.setUTCDate(date.getUTCDate() + 1);
  }
  return rows;
})();

// Plot: reads only data and the constants above
const dated = data.filter((d) => d[DAY] != null);
const labels = dated.map((d) => d[DAY].slice(0, 10));
const isBearish = dated.map((d) => d[CLOSE] < d[OPEN]);
const barColors = isBearish.map((b) => (b ? t.palette[4] : t.palette[0]));
// Redundant shape cue: bearish bodies get an ink outline so direction
// doesn't rely on hue alone for colorblind viewers.
const barBorderColors = isBearish.map((b) => (b ? t.ink : "transparent"));
const barBorderWidths = isBearish.map((b) => (b ? 1 : 0));

const priceMin = Math.min(...dated.map((d) => d[LOW]));
const priceMax = Math.max(...dated.map((d) => d[HIGH]));
const pricePad = (priceMax - priceMin) * 0.08;
// Bounds sit on tick steps so no edge tick carries a rounded-off value.
const priceStep = 2;
const axisMin = Math.floor((priceMin - pricePad) / priceStep) * priceStep;
const axisMax = Math.ceil((priceMax + pricePad) / priceStep) * priceStep;

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// Core Chart.js has no candlestick type, so the candle is two overlaid
// floating-bar datasets on one category axis: a thin wick (low -> high) and a
// wider body (open -> close), both centered on the same tick via grouped: false.
new Chart(canvas, {
  type: "bar",
  data: {
    labels,
    datasets: [
      {
        label: "Wick",
        data: dated.map((d) => [d[LOW], d[HIGH]]),
        backgroundColor: barColors,
        borderWidth: 0,
        barThickness: 3,
        grouped: false,
      },
      {
        label: "Body",
        data: dated.map((d) => [d[OPEN], d[CLOSE]]),
        backgroundColor: barColors,
        borderColor: barBorderColors,
        borderWidth: barBorderWidths,
        barThickness: 18,
        grouped: false,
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
        text: "candlestick-basic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
      },
      legend: {
        labels: {
          color: t.ink,
          font: { size: 16 },
          generateLabels: () => [
            { text: "Bullish (close ≥ open)", fontColor: t.ink, fillStyle: t.palette[0], strokeStyle: t.palette[0], lineWidth: 0 },
            { text: "Bearish (close < open)", fontColor: t.ink, fillStyle: t.palette[4], strokeStyle: t.ink, lineWidth: 1 },
          ],
        },
        onClick: () => {},
      },
      tooltip: {
        mode: "index",
        intersect: false,
        filter: (item) => item.dataset.label === "Body",
        callbacks: {
          label: (item) => {
            const d = dated[item.dataIndex];
            return `${OPEN[0]}: $${d[OPEN].toFixed(2)}  ${HIGH[0]}: $${d[HIGH].toFixed(2)}  ${LOW[0]}: $${d[LOW].toFixed(2)}  ${CLOSE[0]}: $${d[CLOSE].toFixed(2)}`;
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
          maxTicksLimit: 12,
        },
        grid: { display: false },
        title: { display: true, text: DAY, color: t.ink, font: { size: 16 } },
      },
      y: {
        min: axisMin,
        max: axisMax,
        ticks: {
          stepSize: priceStep,
          color: t.inkSoft,
          font: { size: 14 },
          callback: (value) => "$" + value.toFixed(0),
        },
        grid: { color: t.grid },
        title: { display: true, text: "Price (USD)", color: t.ink, font: { size: 16 } },
      },
    },
  },
});
