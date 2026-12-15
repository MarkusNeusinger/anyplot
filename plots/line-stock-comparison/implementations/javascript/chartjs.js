// anyplot.ai
// line-stock-comparison: Stock Price Comparison Chart
// Library: chartjs 4.4.7 | JavaScript 22.23.2
// Quality: pending | Created: 2026-08-26
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const DATE = "Date"; // role: date
const SYMBOL = "Symbol"; // role: symbol
const PRICE = "Price"; // role: price

// Constants
const BASE = 100; // common rebase level

// Data: replace this block with your own records, one row per symbol and day
// One year of simulated daily closes for four tickers, each with its own
// drift/volatility so the rebased comparison shows real divergence between
// winners and laggards. SPY stands in as the lower-volatility benchmark index.
let seed = 42;
const nextRand = () => {
  seed = (seed * 1103515245 + 12345) & 0x7fffffff;
  return seed / 0x7fffffff;
};
const STOCKS = [
  { symbol: "AAPL", start: 185, drift: 0.0006, vol: 0.016 },
  { symbol: "MSFT", start: 370, drift: 0.0005, vol: 0.013 },
  { symbol: "GOOGL", start: 140, drift: 0.0003, vol: 0.017 },
  { symbol: "SPY", start: 475, drift: 0.0004, vol: 0.008 },
];
const tradingDays = [];
const cursor = new Date("2024-01-02T00:00:00Z");
while (tradingDays.length < 252) {
  if (cursor.getUTCDay() !== 0 && cursor.getUTCDay() !== 6) tradingDays.push(cursor.toISOString().slice(0, 10));
  cursor.setUTCDate(cursor.getUTCDate() + 1);
}
const data = STOCKS.flatMap(({ symbol, start, drift, vol }) => {
  let price = start;
  return tradingDays.map((day, i) => {
    if (i > 0) price *= 1 + drift + (nextRand() - 0.5) * 2 * vol;
    return { [DATE]: day, [SYMBOL]: symbol, [PRICE]: price };
  });
});

// Plot: reads only data and the constants above
const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const dates = [...new Set(data.map((d) => d[DATE]))];
const dateLabels = dates.map((s) => {
  const day = new Date(s);
  return `${MONTHS[day.getUTCMonth()]} ${day.getUTCDate()}`;
});
const symbols = [...new Set(data.map((d) => d[SYMBOL]))];

// Rebase each symbol to 100 at its first available price
const series = symbols.map((symbol) => {
  const rows = data.filter((d) => d[SYMBOL] === symbol);
  const base = rows.find((d) => d[PRICE] != null)?.[PRICE];
  return {
    symbol,
    rebased: dates.map((day) => {
      const price = rows.find((d) => d[DATE] === day)?.[PRICE];
      return price == null ? null : (price / base) * BASE;
    }),
  };
});
const lastValue = (s) => s.rebased.findLast((v) => v != null);

// Thin dashed line at the common rebase point, drawn with Chart.js's native
// per-chart plugin hook (no external annotation plugin). Font matches the
// axis tick font (14px, Chart.js default family) instead of a hardcoded value.
const baselinePlugin = {
  id: "baselineMarker",
  afterDraw(chart) {
    const { ctx, chartArea, scales } = chart;
    const y = scales.y.getPixelForValue(BASE);
    ctx.save();
    ctx.strokeStyle = t.inkSoft;
    ctx.lineWidth = 1.5;
    ctx.setLineDash([6, 4]);
    ctx.beginPath();
    ctx.moveTo(chartArea.left, y);
    ctx.lineTo(chartArea.right, y);
    ctx.stroke();

    ctx.setLineDash([]);
    ctx.fillStyle = t.inkSoft;
    ctx.font = `14px ${Chart.defaults.font.family}`;
    ctx.textAlign = "right";
    ctx.textBaseline = "bottom";
    ctx.fillText(`Start = ${BASE}`, chartArea.right - 6, y - 4);
    ctx.restore();
  },
};

// End-of-series callout: labels the year's best and worst performer directly
// at their final data point, sharpening the takeaway beyond the legend alone.
const bestIdx = series.reduce((best, s, i) => (lastValue(s) > lastValue(series[best]) ? i : best), 0);
const worstIdx = series.reduce((worst, s, i) => (lastValue(s) < lastValue(series[worst]) ? i : worst), 0);

const performanceLabelsPlugin = {
  id: "performanceLabels",
  afterDatasetsDraw(chart) {
    const { ctx, chartArea, scales } = chart;
    ctx.save();
    ctx.font = `600 14px ${Chart.defaults.font.family}`;
    ctx.textAlign = "left";
    ctx.textBaseline = "middle";
    [...new Set([bestIdx, worstIdx])].forEach((i) => {
      const finalValue = lastValue(series[i]);
      const change = finalValue - BASE;
      const sign = change >= 0 ? "+" : "";
      ctx.fillStyle = t.palette[i];
      ctx.fillText(
        `${series[i].symbol} ${sign}${change.toFixed(1)}%`,
        chartArea.right + 8,
        scales.y.getPixelForValue(finalValue),
      );
    });
    ctx.restore();
  },
};

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "line",
  data: {
    labels: dateLabels,
    datasets: series.map((s, i) => ({
      label: s.symbol,
      data: s.rebased,
      borderColor: t.palette[i],
      backgroundColor: t.palette[i],
      borderWidth: 3.5,
      pointRadius: 0,
      pointHoverRadius: 4,
      tension: 0,
    })),
  },
  plugins: [baselinePlugin, performanceLabelsPlugin],
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    interaction: { intersect: false, mode: "index" },
    layout: { padding: { top: 8, right: 130, bottom: 4, left: 4 } },
    plugins: {
      title: {
        display: true,
        text: "line-stock-comparison · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "bold" },
        padding: { top: 4, bottom: 18 },
      },
      legend: {
        labels: { color: t.ink, font: { size: 16 }, usePointStyle: true, pointStyle: "line", padding: 18 },
      },
    },
    scales: {
      x: {
        ticks: { color: t.inkSoft, font: { size: 14 }, maxTicksLimit: 12, maxRotation: 0 },
        grid: { display: false },
        title: { display: true, text: DATE, color: t.ink, font: { size: 16 } },
      },
      y: {
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
        title: { display: true, text: `Rebased ${PRICE} (Start = ${BASE})`, color: t.ink, font: { size: 16 } },
      },
    },
  },
});
