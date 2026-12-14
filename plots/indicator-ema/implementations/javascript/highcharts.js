// anyplot.ai
// indicator-ema: Exponential Moving Average (EMA) Indicator Chart
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-09-02

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const DAY = "Date"; // role: date
const CLOSE = "Close price (USD)"; // role: close

// Data: replace this block with your own records, one object per row
// LCG PRNG (Numerical Recipes constants) — the browser has no seeded RNG.
let seed = 42;
function nextRandom() {
  seed = (seed * 1664525 + 1013904223) % 4294967296;
  return seed / 4294967296;
}
const startDate = Date.UTC(2024, 0, 2);
let price = 148;
// Piecewise drift: a downtrend, an uptrend, then a rollover, enough regime
// change to produce real EMA crosses.
const data = Array.from({ length: 120 }, (_, i) => {
  const drift = i < 35 ? -0.35 : i < 80 ? 0.55 : -0.25;
  price = Math.max(price + drift + (nextRandom() - 0.5) * 3.2, 20);
  return {
    [DAY]: new Date(startDate + i * 86400000).toISOString(),
    [CLOSE]: Math.round(price * 100) / 100,
  };
});

// Plot: reads only data and the constants above
// EMA periods to overlay
const SHORT_PERIOD = 12;
const LONG_PERIOD = 26;

function computeEma(values, period) {
  const k = 2 / (period + 1);
  const ema = new Array(values.length);
  ema[0] = values[0];
  for (let i = 1; i < values.length; i++) {
    ema[i] = values[i] * k + ema[i - 1] * (1 - k);
  }
  return ema;
}

const rows = data.filter((d) => d[DAY] != null && d[CLOSE] != null);
const times = rows.map((d) => new Date(d[DAY]).getTime());
const closes = rows.map((d) => d[CLOSE]);
const emaShort = computeEma(closes, SHORT_PERIOD);
const emaLong = computeEma(closes, LONG_PERIOD);

// Crossovers: golden cross (short over long, bullish) vs death cross (short
// under long, bearish). The scan starts once both EMAs have warmed up past the
// long period, because both seed from the same first close and an earlier
// start would flag that shared seed as a cross.
const goldenCrosses = [];
const deathCrosses = [];
for (let i = LONG_PERIOD; i < rows.length; i++) {
  const prevDiff = emaShort[i - 1] - emaLong[i - 1];
  const diff = emaShort[i] - emaLong[i];
  if (prevDiff <= 0 && diff > 0) goldenCrosses.push([times[i], emaShort[i]]);
  else if (prevDiff >= 0 && diff < 0) deathCrosses.push([times[i], emaShort[i]]);
}

const round2 = (v) => Math.round(v * 100) / 100;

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
    text: "indicator-ema · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  xAxis: {
    type: "datetime",
    lineColor: t.inkSoft,
    tickWidth: 0,
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  yAxis: {
    title: {
      text: CLOSE.replace("Close price", "Price"),
      style: { color: t.inkSoft, fontSize: "16px" },
    },
    gridLineColor: t.grid,
    labels: {
      style: { color: t.inkSoft, fontSize: "14px" },
      formatter() {
        return "$" + this.value;
      },
    },
  },
  legend: {
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  tooltip: {
    shared: false,
    xDateFormat: "%b %e, %Y",
    pointFormatter() {
      return `<span style="color:${this.color}">●</span> ${this.series.name}: <b>$${this.y.toFixed(2)}</b><br/>`;
    },
  },
  plotOptions: {
    series: { animation: false, marker: { enabled: false } },
  },
  series: [
    {
      name: "Close price",
      type: "line",
      data: times.map((x, i) => [x, closes[i]]),
      color: t.palette[0],
      lineWidth: 3,
    },
    {
      name: `EMA ${SHORT_PERIOD}`,
      type: "line",
      data: times.map((x, i) => [x, round2(emaShort[i])]),
      color: t.palette[1],
      lineWidth: 2,
    },
    {
      name: `EMA ${LONG_PERIOD}`,
      type: "line",
      data: times.map((x, i) => [x, round2(emaLong[i])]),
      color: t.palette[2],
      lineWidth: 2,
    },
    {
      name: "Golden cross",
      type: "scatter",
      data: goldenCrosses,
      color: t.palette[0],
      marker: {
        enabled: true,
        radius: 7,
        symbol: "triangle",
        lineWidth: 1,
        lineColor: t.ink,
      },
    },
    {
      name: "Death cross",
      type: "scatter",
      data: deathCrosses,
      color: t.palette[4],
      marker: {
        enabled: true,
        radius: 7,
        symbol: "triangle-down",
        lineWidth: 1,
        lineColor: t.ink,
      },
    },
  ],
});
