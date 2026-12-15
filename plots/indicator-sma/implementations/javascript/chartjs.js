// anyplot.ai
// indicator-sma: Simple Moving Average (SMA) Indicator Chart
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const DATE = "Date"; // role: date
const CLOSE = "Close"; // role: close
const SMA_SHORT = "SMA 20"; // role: sma_short
const SMA_MEDIUM = "SMA 50"; // role: sma_medium
const SMA_LONG = "SMA 200"; // role: sma_long
const PRICE_UNIT = "Price (USD)";

// Data: replace this block with your own records, one object per row
const data = (() => {
  // deterministic LCG random walk, 320 trading days
  let state = 42;
  const rand = () => {
    state = (state * 1103515245 + 12345) % 2147483648;
    return state / 2147483648;
  };
  const days = [];
  const prices = [];
  let price = 148;
  let cursor = Date.UTC(2023, 0, 2);
  while (days.length < 320) {
    const dow = new Date(cursor).getUTCDay();
    if (dow !== 0 && dow !== 6) {
      // regime shift: sustained uptrend, then a pullback, so the SMAs cross
      const drift = days.length + 1 < 170 ? 0.0009 : -0.0004;
      price *= 1 + drift + (rand() - 0.5) * 0.03;
      days.push(new Date(cursor).toISOString().slice(0, 10));
      prices.push(price);
    }
    cursor += 86400000;
  }
  // an SMA exists only where its window is full
  const sma = (n, i) => (i < n - 1 ? null : prices.slice(i - n + 1, i + 1).reduce((a, b) => a + b, 0) / n);
  return days.map((day, i) => ({
    [DATE]: day,
    [CLOSE]: prices[i],
    [SMA_SHORT]: sma(20, i),
    [SMA_MEDIUM]: sma(50, i),
    [SMA_LONG]: sma(200, i),
  }));
})();

// Plot: reads only data and the constants above
const close = data.map((d) => d[CLOSE]);
const smaMedium = data.map((d) => d[SMA_MEDIUM]);
const smaSeries = [SMA_SHORT, SMA_MEDIUM, SMA_LONG];

// Golden-cross / death-cross emphasis: color each Close segment by whether
// price sits above (bullish, brand green) or below (bearish, semantic-red
// anchor) the medium SMA, a Chart.js `segment` feature that turns the
// crossover signal into the chart's visual focal point.
function crossState(i) {
  const s = smaMedium[i];
  if (s == null || close[i] == null) return "above";
  return close[i] >= s ? "above" : "below";
}
function hexToRgba(hex, alpha) {
  const r = parseInt(hex.slice(1, 3), 16);
  const g = parseInt(hex.slice(3, 5), 16);
  const b = parseInt(hex.slice(5, 7), 16);
  return `rgba(${r}, ${g}, ${b}, ${alpha})`;
}
const bullish = t.palette[0]; // #009E73 brand green
const bearish = t.palette[4]; // #AE3030 matte-red semantic anchor
const bullishFill = hexToRgba(bullish, 0.14);
const bearishFill = hexToRgba(bearish, 0.1);

const labels = data.map((d) =>
  new Date(d[DATE]).toLocaleDateString("en-US", { month: "short", day: "numeric", year: "2-digit", timeZone: "UTC" }),
);

// --- Title (fontsize scales down when the descriptive prefix pushes past the
// 67-char baseline) ----------------------------------------------------------
const title = "TechCorp Stock · indicator-sma · javascript · chartjs · anyplot.ai";
const titleFontSize = title.length > 67 ? Math.max(15, Math.round((22 * 67) / title.length)) : 22;

// --- Mount -------------------------------------------------------------------
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// --- Chart ---------------------------------------------------------------
new Chart(canvas, {
  type: "line",
  data: {
    labels,
    datasets: [
      {
        label: CLOSE,
        data: close,
        borderColor: bullish,
        backgroundColor: bullishFill,
        borderWidth: 2,
        pointRadius: 0,
        tension: 0,
        // Fill the gap between Close and SMA 50 (dataset index 2) rather than
        // down to the axis bottom — a narrow, legible band that visualizes
        // the crossover spread instead of a heavy full-height area.
        fill: 2,
        segment: {
          borderColor: (ctx) => (crossState(ctx.p0DataIndex) === "below" ? bearish : bullish),
          backgroundColor: (ctx) => (crossState(ctx.p0DataIndex) === "below" ? bearishFill : bullishFill),
        },
      },
      ...smaSeries.map((col, k) => ({
        label: col,
        data: data.map((d) => d[col]),
        borderColor: t.palette[k + 1],
        backgroundColor: t.palette[k + 1],
        borderWidth: [2.5, 2.5, 3][k] ?? 3,
        pointRadius: 0,
        tension: 0,
        fill: false,
      })),
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    interaction: { mode: "nearest", intersect: false },
    plugins: {
      title: {
        display: true,
        text: title,
        color: t.ink,
        font: { size: titleFontSize, weight: "500" },
      },
      legend: {
        position: "top",
        align: "end",
        labels: {
          color: t.ink,
          font: { size: 16 },
          boxWidth: 24,
          boxHeight: 3,
          // Key both Close states: the default Close entry becomes the bullish
          // state and a second entry explains the red (below SMA 50) segments.
          generateLabels: (chart) => {
            const items = Chart.defaults.plugins.legend.labels.generateLabels(chart);
            return items.flatMap((item) =>
              item.datasetIndex === 0
                ? [
                    { ...item, text: `${CLOSE}, above ${SMA_MEDIUM}` },
                    { ...item, text: `${CLOSE}, below ${SMA_MEDIUM}`, fillStyle: bearish, strokeStyle: bearish },
                  ]
                : [item],
            );
          },
        },
      },
    },
    scales: {
      x: {
        ticks: { color: t.inkSoft, font: { size: 14 }, maxTicksLimit: 10, autoSkip: true },
        grid: { display: false },
        title: { display: true, text: DATE, color: t.ink, font: { size: 18 } },
      },
      y: {
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
        title: { display: true, text: PRICE_UNIT, color: t.ink, font: { size: 18 } },
      },
    },
  },
});
