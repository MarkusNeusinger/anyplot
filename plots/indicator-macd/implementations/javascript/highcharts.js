// anyplot.ai
// indicator-macd: MACD Technical Indicator Chart
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Updated: 2026-12-14

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Constants: MACD 12/26/9 parameters
const FAST = 12;
const SLOW = 26;
const SIGNAL_PERIOD = 9;

// Seeded generator, so the sample is the same on every render
function lcg(seed) {
  let state = seed;
  return () => {
    state = (state * 1103515245 + 12345) % 2147483648;
    return state / 2147483648;
  };
}

// EMA seeded with the SMA of the first `period` values, standard MACD practice
function ema(values, period) {
  const k = 2 / (period + 1);
  const out = new Array(values.length).fill(null);
  let sum = 0;
  for (let i = 0; i < period; i++) sum += values[i];
  let prev = sum / period;
  out[period - 1] = prev;
  for (let i = period; i < values.length; i++) {
    prev = values[i] * k + prev * (1 - k);
    out[i] = prev;
  }
  return out;
}

// Columns: set these to your data's column names
const DATE = "Date"; // role: date
const MACD = "MACD"; // role: macd
const SIGNAL = "Signal"; // role: signal
const HISTOGRAM = "Histogram"; // role: histogram

// Data: replace this block with your own records, one object per row
const random = lcg(42);
const periods = 150;
const startDate = Date.UTC(2025, 5, 1);
const dayMs = 24 * 60 * 60 * 1000;

// Simulated daily closing price: cyclical drift + noise
const closingPrices = [];
let price = 150;
for (let i = 0; i < periods; i++) {
  price += 0.15 * Math.sin(i / 18) + (random() - 0.5) * 2.2;
  closingPrices.push(price);
}

const emaFast = ema(closingPrices, FAST);
const emaSlow = ema(closingPrices, SLOW);
// MACD line starts once the slower EMA is defined
const macdValues = [];
for (let i = SLOW - 1; i < periods; i++) macdValues.push(emaFast[i] - emaSlow[i]);
const signalValues = ema(macdValues, SIGNAL_PERIOD);

const data = macdValues.map((m, j) => ({
  [DATE]: new Date(startDate + (SLOW - 1 + j) * dayMs).toISOString(),
  [MACD]: m,
  [SIGNAL]: signalValues[j],
  [HISTOGRAM]: signalValues[j] === null ? null : m - signalValues[j],
}));

// Plot: reads only data and the constants above
const macdSeries = data
  .filter((d) => d[DATE] != null && d[MACD] != null)
  .map((d) => [new Date(d[DATE]).getTime(), d[MACD]]);
const signalSeries = data
  .filter((d) => d[DATE] != null && d[SIGNAL] != null)
  .map((d) => [new Date(d[DATE]).getTime(), d[SIGNAL]]);
const histogramSeries = data
  .filter((d) => d[DATE] != null && d[HISTOGRAM] != null)
  .map((d) => [new Date(d[DATE]).getTime(), d[HISTOGRAM]]);

// Find the deepest bearish stretch (the contiguous run of negative histogram
// bars around the global minimum) and shade it; the bar right after it is,
// by construction, the bullish crossover that ends the stretch — call it out.
let troughIdx = 0;
for (let k = 1; k < histogramSeries.length; k++) {
  if (histogramSeries[k][1] < histogramSeries[troughIdx][1]) troughIdx = k;
}
let bearStart = troughIdx;
while (bearStart > 0 && histogramSeries[bearStart - 1][1] < 0) bearStart--;
let bearEnd = troughIdx;
while (
  bearEnd < histogramSeries.length - 1 &&
  histogramSeries[bearEnd + 1][1] < 0
)
  bearEnd++;
const bearBandFrom = histogramSeries[bearStart][0];
const bearBandTo = histogramSeries[bearEnd][0];

const crossoverIdx = bearEnd + 1;
const crossoverPoint =
  crossoverIdx < histogramSeries.length && histogramSeries[crossoverIdx][1] >= 0
    ? {
        x: histogramSeries[crossoverIdx][0],
        y: signalSeries[crossoverIdx][1] + histogramSeries[crossoverIdx][1],
      }
    : null;
// MACD and signal use Imprint positions 3-4 (blue, ochre), skipping the
// lavender at position 2 on purpose: the spec suggests blue and orange lines.
const mutedMacdColor = Highcharts.color(t.palette[2]).setOpacity(0.35).get();

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "indicator-macd · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: `${FAST}/${SLOW}/${SIGNAL_PERIOD} EMA parameters`,
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  time: { timezone: "UTC" },
  xAxis: {
    type: "datetime",
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    plotBands: [
      {
        from: bearBandFrom,
        to: bearBandTo,
        color: Highcharts.color(t.palette[4]).setOpacity(0.1).get(),
        zIndex: 0,
        label: {
          text: "Deepest bearish stretch (MACD line muted)",
          align: "center",
          verticalAlign: "top",
          y: 14,
          style: { color: t.inkSoft, fontSize: "14px", fontWeight: "600" },
        },
      },
    ],
  },
  yAxis: {
    title: {
      text: "MACD Value",
      style: { color: t.inkSoft, fontSize: "16px" },
    },
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    plotLines: [
      { value: 0, color: t.inkSoft, width: 1.5, dashStyle: "Dash", zIndex: 3 },
    ],
  },
  legend: {
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  plotOptions: {
    series: { animation: false },
    column: { borderWidth: 0, pointPadding: 0.05, groupPadding: 0 },
    line: { lineWidth: 2.5, marker: { enabled: false } },
  },
  series: [
    {
      type: "column",
      name: HISTOGRAM,
      data: histogramSeries,
      color: t.palette[0],
      negativeColor: t.palette[4],
    },
    {
      type: "line",
      name: `${MACD} Line`,
      data: macdSeries,
      color: t.palette[2],
      zoneAxis: "x",
      zones: [
        { value: bearBandFrom, color: t.palette[2] },
        { value: bearBandTo, color: mutedMacdColor },
        { color: t.palette[2] },
      ],
    },
    {
      type: "line",
      name: `${SIGNAL} Line`,
      data: signalSeries,
      color: t.palette[3],
    },
    ...(crossoverPoint
      ? [
          {
            type: "scatter",
            name: "Bullish Crossover",
            data: [crossoverPoint],
            color: t.ink,
            marker: {
              symbol: "diamond",
              radius: 7,
              lineWidth: 1.5,
              lineColor: t.pageBg,
            },
            dataLabels: {
              enabled: true,
              format: "Bullish crossover",
              align: "left",
              x: 10,
              y: -12,
              style: {
                color: t.ink,
                fontSize: "13px",
                fontWeight: "600",
                textOutline: "none",
              },
            },
            enableMouseTracking: false,
            showInLegend: false,
          },
        ]
      : []),
  ],
});
