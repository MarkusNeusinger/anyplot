// anyplot.ai
// errorbar-asymmetric: Asymmetric Error Bars Plot
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-09-05

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const STATION = "Monitoring Station"; // role: x
const OZONE = "Ozone Concentration (ppb)"; // role: y
const ERR_LOWER = "Error below median (ppb)"; // role: error_lower
const ERR_UPPER = "Error above median (ppb)"; // role: error_upper

// Data: ozone readings at 10 monitoring stations (median, 10th and 90th percentile
// distances). Asymmetric because the instrument's detection ceiling clips high excursions.
const data = [
  { [STATION]: "Riverside", [OZONE]: 42, [ERR_LOWER]: 6, [ERR_UPPER]: 11 },
  { [STATION]: "Lakeview", [OZONE]: 38, [ERR_LOWER]: 4, [ERR_UPPER]: 7 },
  { [STATION]: "Hillcrest", [OZONE]: 55, [ERR_LOWER]: 9, [ERR_UPPER]: 14 },
  { [STATION]: "Downtown", [OZONE]: 61, [ERR_LOWER]: 12, [ERR_UPPER]: 9 },
  { [STATION]: "Northgate", [OZONE]: 47, [ERR_LOWER]: 5, [ERR_UPPER]: 13 },
  { [STATION]: "Eastport", [OZONE]: 35, [ERR_LOWER]: 3, [ERR_UPPER]: 6 },
  { [STATION]: "Westfield", [OZONE]: 58, [ERR_LOWER]: 10, [ERR_UPPER]: 16 },
  { [STATION]: "Southbay", [OZONE]: 44, [ERR_LOWER]: 7, [ERR_UPPER]: 10 },
  { [STATION]: "Midtown", [OZONE]: 51, [ERR_LOWER]: 8, [ERR_UPPER]: 12 },
  { [STATION]: "Parkside", [OZONE]: 39, [ERR_LOWER]: 4, [ERR_UPPER]: 8 },
];

// Plot: reads only data and the constants above
const lows = data.map((d) => d[OZONE] - d[ERR_LOWER]);
const highs = data.map((d) => d[OZONE] + d[ERR_UPPER]);
const pad = (Math.max(...highs) - Math.min(...lows)) * 0.06;
const capHalf = 0.07; // cap half-width in category units

// The core bundle has no errorbar series, so one null-separated line series
// draws every whisker: a vertical arm and two caps per station.
const whiskerPoints = data.flatMap((d, i) => [
  [i, highs[i]], [i, lows[i]], null,
  [i - capHalf, highs[i]], [i + capHalf, highs[i]], null,
  [i - capHalf, lows[i]], [i + capHalf, lows[i]], null,
]);

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: { backgroundColor: "transparent", animation: false, style: { fontFamily: "inherit" } },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "errorbar-asymmetric · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: "Whiskers span the 10th–90th percentile range at each station",
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: {
    categories: data.map((d) => d[STATION]),
    min: -0.5,
    max: data.length - 0.5,
    startOnTick: false,
    endOnTick: false,
    tickPositions: data.map((_, i) => i),
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    title: { text: STATION, style: { color: t.inkSoft, fontSize: "16px" } },
  },
  yAxis: {
    min: Math.floor(Math.min(...lows) - pad),
    max: Math.ceil(Math.max(...highs) + pad),
    startOnTick: false,
    endOnTick: false,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    title: { text: OZONE, style: { color: t.inkSoft, fontSize: "16px" } },
  },
  legend: { enabled: false },
  tooltip: {
    backgroundColor: t.elevatedBg,
    borderColor: t.inkSoft,
    style: { color: t.ink, fontSize: "14px" },
    formatter: function () {
      const i = this.point.index;
      return `<b>${data[i][STATION]}</b><br/>Median: ${data[i][OZONE]} ppb<br/>` +
        `10th–90th pct: ${lows[i]}–${highs[i]} ppb`;
    },
  },
  plotOptions: { series: { animation: false } },
  series: [
    {
      type: "line",
      name: "10th–90th percentile",
      data: whiskerPoints,
      color: t.palette[0],
      lineWidth: 2.5,
      marker: { enabled: false },
      enableMouseTracking: false,
      cropThreshold: Infinity,
      states: { inactive: { opacity: 1 } },
    },
    {
      type: "scatter",
      name: "Median ozone level",
      data: data.map((d, i) => ({ x: i, y: d[OZONE] })),
      color: t.palette[0],
      marker: { radius: 7, fillColor: t.palette[0], lineColor: t.pageBg, lineWidth: 1.5 },
    },
  ],
});
