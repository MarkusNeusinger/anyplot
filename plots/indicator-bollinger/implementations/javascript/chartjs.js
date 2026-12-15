// anyplot.ai
// indicator-bollinger: Bollinger Bands Indicator Chart
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// Constants
const WINDOW = 20; // standard Bollinger period
const MULT = 2; // standard deviation multiple

// Columns: set these to your data's column names
const DAY = "Date"; // role: date
const CLOSE = "Close Price"; // role: close

// Data: replace this block with your own records, one object per row (dates as ISO strings)
// Simulated BTC/USD daily close over 90 trading days, tiny fixed-seed LCG (no seeded RNG in the browser)
const data = (() => {
  let state = 1337;
  const rand = () => {
    state = (state * 1664525 + 1013904223) % 4294967296;
    return state / 4294967296;
  };
  const randNormal = () => {
    const u1 = Math.max(rand(), 1e-9);
    const u2 = rand();
    return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
  };
  const rows = [];
  let price = 42000;
  for (let i = 0; i < 90; i++) {
    price *= 1 + (0.0006 + 0.028 * randNormal());
    rows.push({ [DAY]: new Date(Date.UTC(2024, 2, 1 + i)).toISOString().slice(0, 10), [CLOSE]: price });
  }
  return rows;
})();

// Plot: reads only data and the constants above
const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const dated = data.filter((d) => d[DAY] != null);
const N_DAYS = dated.length;
const labels = dated.map((d) => {
  const dt = new Date(d[DAY]);
  return `${MONTHS[dt.getUTCMonth()]} ${dt.getUTCDate()}`;
});
const close = dated.map((d) => d[CLOSE]);

// Rolling SMA + upper/lower bands (SMA ± MULT sample std dev); null until a full window of values
const sma = [];
const upperBand = [];
const lowerBand = [];
for (let i = 0; i < N_DAYS; i++) {
  const slice = close.slice(Math.max(0, i - WINDOW + 1), i + 1);
  if (i < WINDOW - 1 || slice.some((v) => v == null)) {
    sma.push(null);
    upperBand.push(null);
    lowerBand.push(null);
    continue;
  }
  const mean = slice.reduce((a, b) => a + b, 0) / WINDOW;
  const variance = slice.reduce((a, b) => a + (b - mean) ** 2, 0) / (WINDOW - 1);
  const std = Math.sqrt(variance);
  sma.push(mean);
  upperBand.push(mean + MULT * std);
  lowerBand.push(mean - MULT * std);
}

function hexToRgba(hex, alpha) {
  const r = parseInt(hex.slice(1, 3), 16);
  const g = parseInt(hex.slice(3, 5), 16);
  const b = parseInt(hex.slice(5, 7), 16);
  return `rgba(${r}, ${g}, ${b}, ${alpha})`;
}

const bandColor = t.palette[2]; // blue — volatility envelope
const smaColor = t.palette[1]; // lavender — middle band

// --- Storytelling: locate the tightest squeeze and the sharpest breakout ---
let squeezeIdx = -1;
let minWidth = Infinity;
for (let i = WINDOW - 1; i < N_DAYS; i++) {
  if (upperBand[i] == null) continue;
  const w = upperBand[i] - lowerBand[i];
  if (w < minWidth) {
    minWidth = w;
    squeezeIdx = i;
  }
}

let breakoutIdx = -1;
let maxDeviation = -Infinity;
for (let i = WINDOW - 1; i < N_DAYS; i++) {
  if (upperBand[i] == null) continue;
  const dev = Math.max(close[i] - upperBand[i], lowerBand[i] - close[i]);
  if (dev > maxDeviation) {
    maxDeviation = dev;
    breakoutIdx = i;
  }
}

const calloutPlugin = {
  id: "bollingerCallouts",
  afterDatasetsDraw(chart) {
    const { ctx } = chart;
    const xScale = chart.scales.x;
    const yScale = chart.scales.y;

    function draw(idx, label, valueArr, color, dy) {
      const x = xScale.getPixelForValue(labels[idx], idx);
      const y = yScale.getPixelForValue(valueArr[idx]);
      const textY = y + dy + (dy > 0 ? 16 : -10);

      ctx.save();
      ctx.strokeStyle = color;
      ctx.lineWidth = 1.5;
      ctx.setLineDash([3, 3]);
      ctx.beginPath();
      ctx.moveTo(x, y);
      ctx.lineTo(x, y + dy);
      ctx.stroke();

      ctx.setLineDash([]);
      ctx.fillStyle = color;
      ctx.beginPath();
      ctx.arc(x, y, 4, 0, Math.PI * 2);
      ctx.fill();

      ctx.font = "600 14px sans-serif";
      ctx.fillStyle = t.ink;
      ctx.textAlign = "center";
      ctx.fillText(label, x, textY);
      ctx.restore();
    }

    draw(squeezeIdx, "Squeeze", lowerBand, t.inkSoft, 36);
    draw(breakoutIdx, "Breakout", close, t.palette[0], -34);
  },
};

// --- Mount -------------------------------------------------------------
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// --- Chart ---------------------------------------------------------------
new Chart(canvas, {
  type: "line",
  plugins: [calloutPlugin],
  data: {
    labels,
    datasets: [
      {
        label: "Upper Band",
        data: upperBand,
        borderColor: bandColor,
        backgroundColor: "transparent",
        borderWidth: 1.5,
        pointRadius: 0,
        fill: false,
        tension: 0.15,
      },
      {
        label: `Bollinger Band (±${MULT}σ)`,
        data: lowerBand,
        borderColor: bandColor,
        backgroundColor: hexToRgba(bandColor, 0.2),
        borderWidth: 1.5,
        pointRadius: 0,
        fill: "-1",
        tension: 0.15,
      },
      {
        label: `SMA (${WINDOW}-day)`,
        data: sma,
        borderColor: smaColor,
        backgroundColor: "transparent",
        borderWidth: 2.5,
        borderDash: [8, 4],
        pointRadius: 0,
        fill: false,
        tension: 0.15,
      },
      {
        label: CLOSE,
        data: close,
        borderColor: t.palette[0],
        backgroundColor: "transparent",
        borderWidth: 3,
        pointRadius: 0,
        fill: false,
        tension: 0.15,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    interaction: { intersect: false, mode: "index" },
    layout: { padding: { right: 28 } },
    plugins: {
      title: {
        display: true,
        text: "indicator-bollinger · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
        padding: { top: 12, bottom: 8 },
      },
      legend: {
        labels: {
          color: t.ink,
          font: { size: 16 },
          boxWidth: 30,
          padding: 20,
          filter: (item) => item.text !== "Upper Band",
        },
      },
    },
    scales: {
      x: {
        title: { display: true, text: DAY, color: t.ink, font: { size: 18 } },
        ticks: { color: t.inkSoft, font: { size: 14 }, maxTicksLimit: 10, autoSkip: true },
        grid: { display: false },
      },
      y: {
        title: { display: true, text: "Price (USD)", color: t.ink, font: { size: 18 } },
        ticks: {
          color: t.inkSoft,
          font: { size: 14 },
          callback: (v) => "$" + v.toLocaleString(),
        },
        grid: { color: hexToRgba(t.ink, 0.1), lineWidth: 1 },
      },
    },
  },
});
