// anyplot.ai
// indicator-bollinger: Bollinger Bands Indicator Chart
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14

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
const lowerData = series(LOWER);

// Area series default to a zero threshold, which would pull the y-axis down to
// $0; pin bounds from the data range instead.
const yMin = Math.min(...rows.map((d) => d[LOWER]).filter((v) => v != null));
const yMax = Math.max(...rows.map((d) => d[UPPER]).filter((v) => v != null));
const yPad = (yMax - yMin) * 0.1;

// The close farthest outside the bands is the focal point; none outside, no mark.
let outIdx = -1;
let outGap = 0;
rows.forEach((d, i) => {
  const gap = Math.max(d[CLOSE] - d[UPPER], d[LOWER] - d[CLOSE]);
  if (gap > outGap) {
    outGap = gap;
    outIdx = i;
  }
});
const outAbove = outIdx >= 0 && rows[outIdx][CLOSE] > rows[outIdx][UPPER];
const outLabel = `Close $${outGap.toFixed(2)} ${outAbove ? "above the upper band" : "below the lower band"}`;
const outData = outIdx >= 0 ? [closeData[outIdx]] : [];

// Band tint without the arearange module: an invisible area up to the lower band
// carries a stacked area of the band width, so only the space between the bands
// is filled and the grid lines stay visible everywhere else.
const widthData = rows.map((d) => [new Date(d[DATE]).getTime(), Math.round((d[UPPER] - d[LOWER]) * 100) / 100]);
const money = (v) => `$${v.toFixed(2)}`;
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
  tooltip: {
    shared: true,
    formatter() {
      const d = rows.find((r) => new Date(r[DATE]).getTime() === this.x);
      if (!d) return false;
      return [
        `<b>${Highcharts.dateFormat("%e %b %Y", this.x)}</b>`,
        `Close: ${money(d[CLOSE])}`,
        `${SMA}: ${money(d[SMA])}`,
        `${UPPER}: ${money(d[UPPER])}`,
        `${LOWER}: ${money(d[LOWER])}`,
      ].join("<br/>");
    },
  },
  plotOptions: {
    series: { animation: false, marker: { enabled: false } },
  },
  series: [
    // Highcharts stacks later series below earlier ones: the width rides on the lower band.
    {
      name: "Bollinger Bands (±2σ)",
      type: "area",
      data: widthData,
      stacking: "normal",
      color: t.palette[1],
      fillOpacity: 0.15,
      lineWidth: 1,
      enableMouseTracking: false,
    },
    {
      name: "Lower Band (-2σ)",
      type: "area",
      data: lowerData,
      stacking: "normal",
      color: t.palette[1],
      fillOpacity: 0,
      lineWidth: 1,
      showInLegend: false,
      enableMouseTracking: false,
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
      name: outLabel,
      type: "scatter",
      data: outData,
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
        format: outLabel,
        align: "right",
        verticalAlign: "middle",
        x: -18,
        y: 22,
        style: { color: t.ink, fontSize: "13px", fontWeight: "600", textOutline: "none" },
      },
      showInLegend: false,
      enableMouseTracking: false,
    },
  ],
});
