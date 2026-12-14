// anyplot.ai
// indicator-bollinger: Bollinger Bands Indicator Chart
// Library: Highcharts | Node
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-09-02

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const DATE = "Date"; // role: date
const CLOSE = "Close (USD)"; // role: close
const SMA = "SMA (20)"; // role: sma
const UPPER = "Upper band (+2σ)"; // role: upper_band
const LOWER = "Lower band (-2σ)"; // role: lower_band

// Data: replace this block with your own records, one object per row
// A seeded random walk, so the render is reproducible without a browser RNG.
let seed = 42;
function lcg() {
  seed = (seed * 16807) % 2147483647;
  return (seed - 1) / 2147483646;
}
function randNormal() {
  const u1 = Math.max(lcg(), 1e-9);
  const u2 = lcg();
  return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
}

const period = 20;
const rawDays = 139; // trimmed to 120 trading days once the SMA window fills
const closes = [180];
for (let i = 1; i < rawDays; i++) closes.push(closes[i - 1] + randNormal() * 1.5);

const days = [];
let cursor = Date.UTC(2024, 0, 2);
for (let i = 0; i < rawDays; i++) {
  const weekday = new Date(cursor).getUTCDay();
  if (weekday === 6) cursor += 2 * 86400000;
  else if (weekday === 0) cursor += 86400000;
  days.push(new Date(cursor).toISOString().slice(0, 10));
  cursor += 86400000;
}

const round2 = (v) => Math.round(v * 100) / 100;
const stats = (i) => {
  const window_ = closes.slice(i - period + 1, i + 1);
  const mean = window_.reduce((a, b) => a + b, 0) / period;
  const std = Math.sqrt(window_.reduce((a, b) => a + (b - mean) ** 2, 0) / period);
  return { mean, std };
};
const data = Array.from({ length: rawDays - period + 1 }, (_, k) => {
  const i = k + period - 1;
  const { mean, std } = stats(i);
  return {
    [DATE]: days[i],
    [CLOSE]: round2(closes[i]),
    [SMA]: round2(mean),
    [UPPER]: round2(mean + 2 * std),
    [LOWER]: round2(mean - 2 * std),
  };
});

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[DATE] != null);
const series = (col) => rows.map((d) => [new Date(d[DATE]).getTime(), d[col]]);
const closeData = series(CLOSE);
const upperData = series(UPPER);
const lowerData = series(LOWER);

// Area series default to a zero threshold, which would pull the y-axis down to
// $0; pin bounds from the data range instead.
const yMin = Math.min(...rows.map((d) => d[LOWER]).filter((v) => v != null));
const yMax = Math.max(...rows.map((d) => d[UPPER]).filter((v) => v != null));
const yPad = (yMax - yMin) * 0.1;

// The closest approach of the price to either band edge is the focal point.
let touchIdx = 0;
let touchType = "upper";
let minGap = Infinity;
rows.forEach((d, i) => {
  const gapUpper = d[UPPER] - d[CLOSE];
  const gapLower = d[CLOSE] - d[LOWER];
  if (gapUpper < minGap) {
    minGap = gapUpper;
    touchIdx = i;
    touchType = "upper";
  }
  if (gapLower < minGap) {
    minGap = gapLower;
    touchIdx = i;
    touchType = "lower";
  }
});
const touchLabel = touchType === "upper" ? "Overbought touch" : "Oversold touch";

// Bollinger fill without the arearange module: the upper "area" is tinted down
// to the axis floor, the lower "area" is filled in the page color and masks
// everything below the lower band, so only the band between the lines is tinted.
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
    text: "indicator-bollinger · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: "20-day SMA · ±2σ bands",
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: {
    type: "datetime",
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    labels: { format: "{value:%d %b}", style: { color: t.inkSoft, fontSize: "14px" } },
  },
  yAxis: {
    title: { text: "Price (USD)", style: { color: t.inkSoft, fontSize: "16px" } },
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" }, format: "${value}" },
    min: Math.floor(yMin - yPad),
    max: Math.ceil(yMax + yPad),
  },
  legend: {
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  tooltip: { shared: true, valueDecimals: 2, valuePrefix: "$" },
  plotOptions: {
    series: { animation: false, marker: { enabled: false } },
  },
  series: [
    {
      name: "Bollinger Bands (±2σ)",
      type: "area",
      data: upperData,
      color: t.palette[1],
      fillOpacity: 0.15,
      lineWidth: 1,
    },
    {
      name: "Lower Band (-2σ)",
      type: "area",
      data: lowerData,
      color: t.palette[1],
      fillColor: t.pageBg,
      fillOpacity: 1,
      lineWidth: 1,
      showInLegend: false,
    },
    {
      name: SMA,
      type: "line",
      data: series(SMA),
      color: t.ink,
      dashStyle: "ShortDash",
      lineWidth: 2,
    },
    {
      name: "Close",
      type: "line",
      data: closeData,
      color: t.palette[0],
      lineWidth: 3,
    },
    {
      name: touchLabel,
      type: "scatter",
      data: [closeData[touchIdx]],
      color: t.amber,
      marker: {
        enabled: true,
        symbol: "diamond",
        radius: 8,
        lineWidth: 2,
        lineColor: t.ink,
      },
      dataLabels: {
        enabled: true,
        format: touchLabel,
        y: touchType === "upper" ? -16 : 22,
        style: { color: t.ink, fontSize: "13px", fontWeight: "600", textOutline: "none" },
      },
      showInLegend: false,
      enableMouseTracking: false,
    },
  ],
});
