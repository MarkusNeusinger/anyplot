// anyplot.ai
// indicator-rsi: RSI Technical Indicator Chart
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// Constants
const LOOKBACK = 14; // standard Wilder lookback, noted in the legend and title
const OVERBOUGHT = 70;
const OVERSOLD = 30;
const CENTERLINE = 50;

// Columns: set these to your data's column names
const DATE = "Trading Date"; // role: date
const RSI = "RSI"; // role: rsi

// Data: replace this block with your own records, one object per row
const data = (() => {
  // Tiny fixed-seed LCG: the browser has no seeded RNG.
  let state = 42;
  const rand = () => {
    state = (state * 1664525 + 1013904223) % 4294967296;
    return state / 4294967296;
  };
  const closes = [182.4];
  for (let i = 1; i < 120; i++) {
    closes.push(Math.max(5, closes[i - 1] + Math.sin(i / 8) * 1.3 + (rand() - 0.5) * 2.4));
  }
  // Wilder's smoothed RSI; only days with a full lookback carry a value.
  const toRSI = (avgGain, avgLoss) => (avgLoss === 0 ? 100 : 100 - 100 / (1 + avgGain / avgLoss));
  let avgGain = 0;
  let avgLoss = 0;
  for (let i = 1; i <= LOOKBACK; i++) {
    avgGain += Math.max(closes[i] - closes[i - 1], 0) / LOOKBACK;
    avgLoss += Math.max(closes[i - 1] - closes[i], 0) / LOOKBACK;
  }
  const rows = [];
  const start = new Date("2024-01-02T00:00:00Z");
  for (let i = LOOKBACK; i < closes.length; i++) {
    if (i > LOOKBACK) {
      avgGain = (avgGain * (LOOKBACK - 1) + Math.max(closes[i] - closes[i - 1], 0)) / LOOKBACK;
      avgLoss = (avgLoss * (LOOKBACK - 1) + Math.max(closes[i - 1] - closes[i], 0)) / LOOKBACK;
    }
    const day = new Date(start);
    day.setUTCDate(day.getUTCDate() + i);
    rows.push({ [DATE]: day.toISOString().slice(0, 10), [RSI]: toRSI(avgGain, avgLoss) });
  }
  return rows;
})();

// Plot: reads only data and the constants above
const labels = data.map((d) => d[DATE].slice(0, 10));
const rsiSeries = data.map((d) => d[RSI]);
const constantLine = (value) => labels.map(() => value);

const OVERBOUGHT_COLOR = t.palette[4]; // matte red
const OVERSOLD_COLOR = t.palette[2]; // blue, distinct from the RSI line's brand green
const withAlpha = (hex, alpha) => {
  const ch = (k) => parseInt(hex.slice(1 + 2 * k, 3 + 2 * k), 16);
  return `rgba(${ch(0)}, ${ch(1)}, ${ch(2)}, ${alpha})`;
};

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// Zone shading plugin (core Chart.js plugin API, no external dependency)
const rsiZonesPlugin = {
  id: "rsiZones",
  beforeDraw(chart) {
    const { ctx, chartArea, scales } = chart;
    const yScale = scales.y;
    const shadeZone = (from, to, color) => {
      const yTop = yScale.getPixelForValue(to);
      const yBottom = yScale.getPixelForValue(from);
      ctx.save();
      ctx.fillStyle = color;
      ctx.fillRect(chartArea.left, yTop, chartArea.right - chartArea.left, yBottom - yTop);
      ctx.restore();
    };
    shadeZone(OVERBOUGHT, yScale.max, withAlpha(OVERBOUGHT_COLOR, 0.12));
    shadeZone(yScale.min, OVERSOLD, withAlpha(OVERSOLD_COLOR, 0.1));
  },
};

new Chart(canvas, {
  type: "line",
  data: {
    labels,
    datasets: [
      {
        label: `${RSI} (${LOOKBACK})`,
        data: rsiSeries,
        borderColor: t.palette[0],
        backgroundColor: t.palette[0],
        borderWidth: 3,
        pointStyle: "line",
        pointRadius: 0,
        tension: 0.15,
        fill: false,
      },
      {
        label: `Overbought (${OVERBOUGHT})`,
        data: constantLine(OVERBOUGHT),
        borderColor: OVERBOUGHT_COLOR,
        borderWidth: 1.5,
        borderDash: [8, 5],
        pointStyle: "line",
        pointRadius: 0,
        fill: false,
      },
      {
        label: `Oversold (${OVERSOLD})`,
        data: constantLine(OVERSOLD),
        borderColor: OVERSOLD_COLOR,
        borderWidth: 1.5,
        borderDash: [8, 5],
        pointStyle: "line",
        pointRadius: 0,
        fill: false,
      },
      {
        label: `Centerline (${CENTERLINE})`,
        data: constantLine(CENTERLINE),
        borderColor: t.inkSoft,
        borderWidth: 1,
        borderDash: [2, 4],
        pointRadius: 0,
        fill: false,
      },
    ],
  },
  plugins: [rsiZonesPlugin],
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 8, right: 16, bottom: 4, left: 4 } },
    plugins: {
      title: {
        display: true,
        text: `Daily RSI (${LOOKBACK}) · indicator-rsi · javascript · chartjs · anyplot.ai`,
        color: t.ink,
        font: { size: 22, weight: "500" },
        padding: { bottom: 20 },
      },
      legend: {
        labels: {
          color: t.inkSoft,
          font: { size: 14 },
          filter: (item) => item.datasetIndex !== 3,
          usePointStyle: true,
          boxWidth: 40,
        },
      },
    },
    scales: {
      x: {
        ticks: { color: t.inkSoft, font: { size: 13 }, maxTicksLimit: 10, autoSkip: true },
        grid: { display: false },
        title: { display: true, text: DATE, color: t.ink, font: { size: 16 } },
      },
      y: {
        min: 0,
        max: 100,
        ticks: { color: t.inkSoft, font: { size: 13 }, stepSize: 10 },
        grid: { color: t.grid },
        title: { display: true, text: RSI, color: t.ink, font: { size: 16 } },
      },
    },
  },
});
