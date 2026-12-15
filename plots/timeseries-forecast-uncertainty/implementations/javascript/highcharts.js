// anyplot.ai
// timeseries-forecast-uncertainty: Time Series Forecast with Uncertainty Band
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const DATE = "Month"; // role: date
const ACTUAL = "Website sessions (thousands)"; // role: actual
const FORECAST = "Predicted sessions (thousands)"; // role: forecast
const LOWER_80 = "Lower 80%"; // role: lower_80
const UPPER_80 = "Upper 80%"; // role: upper_80
const LOWER_95 = "Lower 95%"; // role: lower_95
const UPPER_95 = "Upper 95%"; // role: upper_95

// Fixed-seed generator: the browser has no seeded RNG
function makeLcg(seed) {
  let s = seed;
  return () => {
    s = (s * 1103515245 + 12345) & 0x7fffffff;
    return s / 0x7fffffff;
  };
}

// Data: replace this block with your own records, one object per row
const data = (() => {
  const random = makeLcg(42);
  const histMonths = 42; // 3.5 years of monthly history
  const forecastMonths = 12; // 1-year-ahead forecast, starting at the last actual point
  const rows = [];
  for (let i = 0; i < histMonths + forecastMonths; i++) {
    const trend = 110 + 1.6 * i;
    const seasonal = 18 * Math.sin((2 * Math.PI * (i % 12)) / 12 - Math.PI / 2);
    const expected = trend + seasonal;
    const row = {
      [DATE]: new Date(Date.UTC(2023, 8 + i, 1)).toISOString().slice(0, 10),
      [ACTUAL]: null,
      [FORECAST]: null,
      [LOWER_80]: null,
      [UPPER_80]: null,
      [LOWER_95]: null,
      [UPPER_95]: null,
    };
    if (i < histMonths) {
      row[ACTUAL] = Math.round((expected + (random() - 0.5) * 14) * 10) / 10;
    }
    if (i >= histMonths - 1) {
      const horizon = i - (histMonths - 1);
      const spread80 = 6 + 2.4 * Math.sqrt(horizon + 1);
      const spread95 = 10 + 4.1 * Math.sqrt(horizon + 1);
      const point = Math.round(expected * 10) / 10;
      row[FORECAST] = point;
      row[LOWER_80] = Math.round((point - spread80) * 10) / 10;
      row[UPPER_80] = Math.round((point + spread80) * 10) / 10;
      row[LOWER_95] = Math.round((point - spread95) * 10) / 10;
      row[UPPER_95] = Math.round((point + spread95) * 10) / 10;
    }
    rows.push(row);
  }
  return rows;
})();

// Plot: reads only data and the constants above
const hexToRgba = (hex, alpha) =>
  `rgba(${parseInt(hex.slice(1, 3), 16)}, ${parseInt(hex.slice(3, 5), 16)}, ${parseInt(hex.slice(5, 7), 16)}, ${alpha})`;

const dated = data.filter((d) => d[DATE] != null);
const ts = (d) => new Date(d[DATE]).getTime();
const points = (key) => dated.map((d) => [ts(d), d[key]]);
// A band is a transparent base at the lower bound with the band height stacked on it
const baseOf = (lower) => dated.map((d) => [ts(d), d[lower]]);
const heightOf = (lower, upper) => dated.map((d) => [ts(d), d[lower] == null ? null : d[upper] - d[lower]]);

const lastActual = dated.filter((d) => d[ACTUAL] != null).slice(-1)[0];
const forecastColor = t.palette[1];
const band80Color = hexToRgba(forecastColor, 0.38); // darker, tighter band
const band95Color = hexToRgba(forecastColor, 0.2); // lighter, wider band

const TITLE = "timeseries-forecast-uncertainty · javascript · highcharts · anyplot.ai";
const TITLE_FONTSIZE = Math.max(15, Math.round(22 * Math.min(1, 67 / TITLE.length)));

const hiddenBase = (name, lower, stack) => ({
  name,
  type: "area",
  data: baseOf(lower),
  stack,
  color: "transparent",
  lineWidth: 0,
  fillOpacity: 0,
  enableMouseTracking: false,
  showInLegend: false,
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
    text: TITLE,
    style: { color: t.ink, fontSize: `${TITLE_FONTSIZE}px`, fontWeight: "600" },
  },
  xAxis: {
    type: "datetime",
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    plotLines: [
      {
        value: ts(lastActual),
        color: t.inkSoft,
        width: 2,
        dashStyle: "Dash",
        zIndex: 5,
        label: {
          text: "Forecast start",
          rotation: 0,
          y: 20,
          style: { color: t.inkSoft, fontSize: "13px" },
        },
      },
    ],
  },
  yAxis: {
    reversedStacks: false, // keep the invisible base series at the bottom of the stack
    // Stacked areas pull the axis down to 0; start just below the lowest value instead
    min: Math.floor(Math.min(...dated.flatMap((d) => [d[ACTUAL], d[LOWER_95]]).filter((v) => v != null)) * 0.95),
    startOnTick: false,
    title: {
      text: ACTUAL,
      style: { color: t.inkSoft, fontSize: "16px" },
    },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  tooltip: {
    shared: true,
    backgroundColor: t.elevatedBg,
    borderColor: t.grid,
    style: { color: t.ink, fontSize: "13px" },
    valueSuffix: "k",
    xDateFormat: "%b %Y",
  },
  legend: {
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  plotOptions: {
    series: { animation: false },
    line: { marker: { enabled: false } },
    area: { stacking: "normal", marker: { enabled: false }, animation: false },
  },
  series: [
    hiddenBase("95% confidence", LOWER_95, "ci95"),
    {
      name: "95% confidence",
      type: "area",
      data: heightOf(LOWER_95, UPPER_95),
      stack: "ci95",
      color: band95Color,
      lineWidth: 0,
      enableMouseTracking: false,
      legendIndex: 3,
    },
    hiddenBase("80% confidence", LOWER_80, "ci80"),
    {
      name: "80% confidence",
      type: "area",
      data: heightOf(LOWER_80, UPPER_80),
      stack: "ci80",
      color: band80Color,
      lineWidth: 0,
      enableMouseTracking: false,
      legendIndex: 2,
    },
    {
      name: "Historical",
      type: "line",
      data: points(ACTUAL),
      color: t.palette[0],
      lineWidth: 3,
      legendIndex: 0,
    },
    {
      name: "Forecast",
      type: "line",
      data: points(FORECAST),
      color: forecastColor,
      lineWidth: 2.5,
      dashStyle: "Dash",
      legendIndex: 1,
    },
  ],
});
