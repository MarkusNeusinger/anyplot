// anyplot.ai
// errorbar-asymmetric: Asymmetric Error Bars Plot
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-05

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const STATION = "Monitoring Station"; // role: x
const MEDIAN = "Ozone Concentration (ppb)"; // role: y
const ERR_LOWER = "Error below median (ppb)"; // role: error_lower
const ERR_UPPER = "Error above median (ppb)"; // role: error_upper

// Data: ozone readings at 10 stations; the 10th-90th percentile bounds are
// asymmetric because the instrument's detection ceiling clips high excursions.
const data = [
  { [STATION]: "Riverside", [MEDIAN]: 42, [ERR_LOWER]: 6, [ERR_UPPER]: 11 },
  { [STATION]: "Lakeview", [MEDIAN]: 38, [ERR_LOWER]: 4, [ERR_UPPER]: 7 },
  { [STATION]: "Hillcrest", [MEDIAN]: 55, [ERR_LOWER]: 9, [ERR_UPPER]: 14 },
  { [STATION]: "Downtown", [MEDIAN]: 61, [ERR_LOWER]: 12, [ERR_UPPER]: 9 },
  { [STATION]: "Northgate", [MEDIAN]: 47, [ERR_LOWER]: 5, [ERR_UPPER]: 13 },
  { [STATION]: "Eastport", [MEDIAN]: 35, [ERR_LOWER]: 3, [ERR_UPPER]: 6 },
  { [STATION]: "Westfield", [MEDIAN]: 58, [ERR_LOWER]: 10, [ERR_UPPER]: 16 },
  { [STATION]: "Southbay", [MEDIAN]: 44, [ERR_LOWER]: 7, [ERR_UPPER]: 10 },
  { [STATION]: "Midtown", [MEDIAN]: 51, [ERR_LOWER]: 8, [ERR_UPPER]: 12 },
  { [STATION]: "Parkside", [MEDIAN]: 39, [ERR_LOWER]: 4, [ERR_UPPER]: 8 },
];

// Plot: reads only data and the constants above
const stations = data.map((d) => d[STATION]);
const lows = data.map((d) => d[MEDIAN] - d[ERR_LOWER]);
const highs = data.map((d) => d[MEDIAN] + d[ERR_UPPER]);
const rangePad = (Math.max(...highs) - Math.min(...lows)) * 0.08;
const capHalf = 0.12; // cap half-width in category units

// One null-separated line series: per station the arm and both caps
const whiskerPoints = data.flatMap((_, i) => [
  [i, lows[i]], [i, highs[i]], null,
  [i - capHalf, highs[i]], [i + capHalf, highs[i]], null,
  [i - capHalf, lows[i]], [i + capHalf, lows[i]], null,
]).map((p) => (p === null ? { x: null, y: null } : { x: p[0], y: p[1] }));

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
    text: "errorbar-asymmetric · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: "Whiskers span the 10th–90th percentile range at each station",
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: {
    categories: stations,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    title: { text: STATION, style: { color: t.inkSoft, fontSize: "16px" } },
  },
  yAxis: {
    min: Math.floor(Math.min(...lows) - rangePad),
    max: Math.ceil(Math.max(...highs) + rangePad),
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    title: { text: MEDIAN, style: { color: t.inkSoft, fontSize: "16px" } },
  },
  legend: { enabled: false },
  tooltip: {
    backgroundColor: t.elevatedBg,
    borderColor: t.inkSoft,
    style: { color: t.ink, fontSize: "14px" },
    formatter: function () {
      const i = this.point.index;
      return `<b>${stations[i]}</b><br/>Median: ${data[i][MEDIAN]} ppb<br/>` +
        `10th–90th pct: ${lows[i]}–${highs[i]} ppb`;
    },
  },
  plotOptions: {
    series: { animation: false },
  },
  series: [
    {
      type: "line",
      name: "10th–90th percentile",
      data: whiskerPoints,
      color: t.palette[0],
      lineWidth: 2.5,
      cropThreshold: Infinity,
      connectNulls: false,
      marker: { enabled: false },
      enableMouseTracking: false,
      states: { inactive: { opacity: 1 } },
    },
    {
      type: "scatter",
      name: "Median ozone level",
      data: data.map((d, i) => ({ x: i, y: d[MEDIAN] })),
      color: t.palette[0],
      marker: { symbol: "circle", radius: 7, fillColor: t.palette[0], lineColor: t.pageBg, lineWidth: 1 },
    },
  ],
});
