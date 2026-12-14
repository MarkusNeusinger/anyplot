// anyplot.ai
// indicator-rsi: RSI Technical Indicator Chart
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-05

const t = window.ANYPLOT_TOKENS;

// Constants
const LOOKBACK = 14; // RSI period
const OVERBOUGHT = 70;
const CENTERLINE = 50;
const OVERSOLD = 30;

// Columns: set these to your data's column names
const DATE = "Date"; // role: date
const RSI = "RSI"; // role: rsi

// Seeded generator: the browser has no seeded RNG
let seed = 42;
function lcgRandom() {
  seed = (seed * 1664525 + 1013904223) % 4294967296;
  return seed / 4294967296;
}

// Wilder's smoothed RSI over a price list
function computeRsi(prices, period) {
  const values = [];
  let avgGain = 0;
  let avgLoss = 0;
  for (let i = 1; i <= period; i += 1) {
    const change = prices[i] - prices[i - 1];
    avgGain += Math.max(change, 0);
    avgLoss += Math.max(-change, 0);
  }
  avgGain /= period;
  avgLoss /= period;

  for (let i = period + 1; i < prices.length; i += 1) {
    const change = prices[i] - prices[i - 1];
    avgGain = (avgGain * (period - 1) + Math.max(change, 0)) / period;
    avgLoss = (avgLoss * (period - 1) + Math.max(-change, 0)) / period;
    const rsi = avgLoss === 0 ? 100 : 100 - 100 / (1 + avgGain / avgLoss);
    values.push(Math.round(rsi * 100) / 100);
  }
  return values;
}

// Data: replace this block with your own records, one object per row
// Synthetic daily closes in alternating trending regimes, so the RSI breaches
// both the overbought and the oversold level.
const numDays = 120;
const regimeLength = 22;
const closes = [200];
for (let i = 1; i < numDays + LOOKBACK; i += 1) {
  const drift = Math.floor(i / regimeLength) % 2 === 0 ? 1.1 : -1.1;
  const shock = (lcgRandom() - 0.5) * 4;
  closes.push(Math.max(20, closes[closes.length - 1] + drift + shock));
}
const dayMs = 24 * 60 * 60 * 1000;
const data = computeRsi(closes, LOOKBACK).map((value, i) => ({
  [DATE]: new Date(Date.UTC(2025, 2, 3) + i * dayMs).toISOString(),
  [RSI]: value,
}));

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[DATE] != null && d[RSI] != null);
const rsiMin = Math.min(...rows.map((d) => d[RSI]));
const rsiMax = Math.max(...rows.map((d) => d[RSI]));
// Axis is fixed to the indicator's full 0-100 scale
const axisMin = Math.min(0, Math.floor(rsiMin));
const axisMax = Math.max(100, Math.ceil(rsiMax));
const threshold = (value, text, color, width, dashStyle, align = "right") => ({
  value,
  color,
  width,
  dashStyle,
  label: { text, style: { color: t.inkSoft, fontSize: "14px" }, align, x: align === "right" ? -4 : 4 },
});

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "line",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "indicator-rsi · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: `${LOOKBACK}-period ${RSI}`,
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: {
    type: "datetime",
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineWidth: 0,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  yAxis: {
    min: axisMin,
    max: axisMax,
    tickInterval: 10,
    title: { text: `${RSI} (${axisMin}–${axisMax})`, style: { color: t.inkSoft, fontSize: "16px" } },
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    plotBands: [
      { from: OVERBOUGHT, to: axisMax, color: Highcharts.color(t.palette[4]).setOpacity(0.12).get() },
      { from: axisMin, to: OVERSOLD, color: Highcharts.color(t.palette[2]).setOpacity(0.12).get() },
    ],
    plotLines: [
      threshold(OVERBOUGHT, `Overbought (${OVERBOUGHT})`, t.palette[4], 1.5, "Dash"),
      threshold(CENTERLINE, `Centerline (${CENTERLINE})`, t.inkSoft, 1, "Dot"),
      threshold(OVERSOLD, `Oversold (${OVERSOLD})`, t.palette[2], 1.5, "Dash", "left"),
    ],
  },
  legend: { enabled: false },
  plotOptions: {
    series: { animation: false },
    line: { lineWidth: 2.5, marker: { enabled: false } },
  },
  series: [
    {
      name: `${RSI} (${LOOKBACK})`,
      data: rows.map((d) => [new Date(d[DATE]).getTime(), d[RSI]]),
      color: t.palette[0],
      // Recolor the line inside the oversold and overbought zones
      zoneAxis: "y",
      zones: [
        { value: OVERSOLD, color: t.palette[2] },
        { value: OVERBOUGHT, color: t.palette[0] },
        { color: t.palette[4] },
      ],
    },
  ],
});
