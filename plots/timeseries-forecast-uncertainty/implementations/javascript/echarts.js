// anyplot.ai
// timeseries-forecast-uncertainty: Time Series Forecast with Uncertainty Band
// Library: echarts 6.1.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-02

const t = window.ANYPLOT_TOKENS;

// Constants
const Y_TITLE = "Revenue ($k)";
const HIST_MONTHS = 42; // 3.5 years of history
const FCST_MONTHS = 12; // 1 year forecast

const round1 = (v) => Math.round(v * 10) / 10;

// Columns: set these to your data's column names
const DATE = "Month"; // role: date
const ACTUAL = "Actual"; // role: actual
const FORECAST = "Forecast"; // role: forecast
const LOWER_80 = "Lower 80%"; // role: lower_80
const UPPER_80 = "Upper 80%"; // role: upper_80
const LOWER_95 = "Lower 95%"; // role: lower_95
const UPPER_95 = "Upper 95%"; // role: upper_95

// Data: replace this block with your own records, one object per row
// (deterministic monthly SaaS revenue: linear growth + yearly seasonality)
let seed = 42;
const lcg = () => {
  seed = (seed * 1103515245 + 12345) % 2147483648;
  return seed / 2147483648;
};
const gaussian = (std) => {
  const u1 = 1 - lcg();
  const u2 = lcg();
  return std * Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
};
const trendAt = (i) => 120 + i * 1.15;
const seasonalityAt = (i) => 14 * Math.sin((2 * Math.PI * i) / 12 - Math.PI / 2);
const monthStart = (i) => new Date(Date.UTC(2022, i, 1)).toISOString().slice(0, 10);

const data = (() => {
const rows = [];
let lastHistorical = 0;
for (let i = 0; i < HIST_MONTHS + FCST_MONTHS; i++) {
  const row = {
    [DATE]: monthStart(i), [ACTUAL]: null, [FORECAST]: null,
    [LOWER_80]: null, [UPPER_80]: null, [LOWER_95]: null, [UPPER_95]: null,
  };
  if (i < HIST_MONTHS) {
    row[ACTUAL] = round1(trendAt(i) + seasonalityAt(i) + gaussian(3.5));
    lastHistorical = row[ACTUAL];
  }
  if (i === HIST_MONTHS - 1) {
    // the forecast picks up where the history ends, with no uncertainty yet
    Object.assign(row, {
      [FORECAST]: lastHistorical, [LOWER_80]: lastHistorical, [UPPER_80]: lastHistorical,
      [LOWER_95]: lastHistorical, [UPPER_95]: lastHistorical,
    });
  } else if (i >= HIST_MONTHS) {
    const h = i - HIST_MONTHS + 1;
    const median = trendAt(i) + seasonalityAt(i);
    const sigma = 4 + 2.1 * Math.sqrt(h);
    Object.assign(row, {
      [FORECAST]: round1(median),
      [LOWER_80]: round1(median - 1.28 * sigma), [UPPER_80]: round1(median + 1.28 * sigma),
      [LOWER_95]: round1(median - 1.96 * sigma), [UPPER_95]: round1(median + 1.96 * sigma),
    });
  }
  rows.push(row);
}
return rows;
})();

// Plot: reads only data and the constants above
const categories = data.map((d) =>
  new Date(d[DATE]).toLocaleDateString("en-US", { month: "short", year: "numeric", timeZone: "UTC" }));
const col = (name) => data.map((d) => d[name]);
// Stacked-area technique: an invisible "floor" series plus a visible "span"
// series on top of it renders as a band between lower and upper bounds.
const span = (lo, hi) => data.map((d) => (d[lo] == null || d[hi] == null ? null : round1(d[hi] - d[lo])));
const lastActual = data.reduce((k, d, i) => (d[ACTUAL] != null ? i : k), 0);

const hexToRgba = (hex, alpha) => {
  const r = parseInt(hex.slice(1, 3), 16);
  const g = parseInt(hex.slice(3, 5), 16);
  const b = parseInt(hex.slice(5, 7), 16);
  return `rgba(${r},${g},${b},${alpha})`;
};

// Tighten the y-axis to the data range
const spanned = data
  .flatMap((d) => [d[ACTUAL], d[LOWER_95], d[UPPER_95]])
  .filter((v) => v != null);
const yAxisMin = Math.floor((Math.min(...spanned) - 10) / 10) * 10;
const yAxisMax = Math.ceil((Math.max(...spanned) + 10) / 10) * 10;

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  color: t.palette,
  title: {
    text: "timeseries-forecast-uncertainty · javascript · echarts · anyplot.ai",
    left: "center",
    top: 20,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: 600 },
  },
  legend: {
    data: [ACTUAL, FORECAST, "80% CI", "95% CI"],
    top: 72,
    left: "center",
    itemWidth: 22,
    itemHeight: 14,
    textStyle: { color: t.ink, fontSize: 15 },
  },
  grid: { left: 90, right: 60, top: 140, bottom: 90, containLabel: true },
  xAxis: {
    type: "category",
    data: categories,
    boundaryGap: false,
    axisLabel: { color: t.inkSoft, fontSize: 14, interval: 3 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: false },
  },
  yAxis: {
    type: "value",
    name: Y_TITLE,
    nameTextStyle: { color: t.inkSoft, fontSize: 14 },
    min: yAxisMin,
    max: yAxisMax,
    axisLabel: { color: t.inkSoft, fontSize: 14, formatter: "${value}k" },
    axisLine: { show: false },
    splitLine: { lineStyle: { color: t.grid } },
  },
  series: [
    // 95% CI band (widest, drawn first so it sits behind the 80% band)
    {
      name: "__lower95",
      type: "line",
      data: col(LOWER_95),
      stack: "ci95",
      symbol: "none",
      silent: true,
      lineStyle: { opacity: 0 },
      tooltip: { show: false },
    },
    {
      name: "95% CI",
      type: "line",
      data: span(LOWER_95, UPPER_95),
      stack: "ci95",
      symbol: "none",
      lineStyle: { opacity: 0 },
      areaStyle: { color: t.palette[1], opacity: 0.15 },
      // Legend swatch uses a higher alpha than the in-chart band so the
      // 80%/95% entries stay visually distinct at a glance.
      itemStyle: { color: hexToRgba(t.palette[1], 0.45) },
    },
    // 80% CI band (narrower, drawn on top of the 95% band)
    {
      name: "__lower80",
      type: "line",
      data: col(LOWER_80),
      stack: "ci80",
      symbol: "none",
      silent: true,
      lineStyle: { opacity: 0 },
      tooltip: { show: false },
    },
    {
      name: "80% CI",
      type: "line",
      data: span(LOWER_80, UPPER_80),
      stack: "ci80",
      symbol: "none",
      lineStyle: { opacity: 0 },
      areaStyle: { color: t.palette[1], opacity: 0.32 },
      itemStyle: { color: hexToRgba(t.palette[1], 0.85) },
    },
    // Historical + forecast lines on top
    {
      name: ACTUAL,
      type: "line",
      data: col(ACTUAL),
      symbol: "none",
      lineStyle: { color: t.palette[0], width: 3.5 },
      itemStyle: { color: t.palette[0] },
      markLine: {
        symbol: "none",
        silent: true,
        lineStyle: { color: t.inkSoft, type: "dashed", width: 2 },
        label: {
          formatter: "Forecast start",
          color: t.inkSoft,
          fontSize: 13,
          position: "insideEndTop",
        },
        data: [{ xAxis: lastActual - 0.5 }],
      },
    },
    {
      name: FORECAST,
      type: "line",
      data: col(FORECAST),
      symbol: "none",
      lineStyle: { color: t.palette[1], width: 3, type: "dashed" },
      itemStyle: { color: t.palette[1] },
    },
  ],
});
