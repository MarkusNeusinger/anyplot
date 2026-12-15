// anyplot.ai
// cartogram-area-distortion: Cartogram with Area Distortion by Data Value
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const CODE = "Code";  // role: label
const NAME = "Country";  // role: category
const GDP = "GDP (billion USD)";  // role: value
const GDPPC = "GDP per capita (thousand USD)";  // role: value
const LON = "Cartogram longitude";  // role: x
const LAT = "Cartogram latitude";  // role: y
const TRUE_LON = "True longitude";  // role: x
const TRUE_LAT = "True latitude";  // role: y

// Data: European GDP 2023 estimates. The cartogram position is the country centroid
// moved just far enough that neighbouring circles touch without overlapping (Dorling layout).
const data = [
  { [CODE]: "GB", [NAME]: "United Kingdom", [GDP]: 3131, [GDPPC]: 46.1, [LON]: -1.5, [LAT]: 53.5, [TRUE_LON]: -1.5, [TRUE_LAT]: 53.5 },
  { [CODE]: "ES", [NAME]: "Spain", [GDP]: 1623, [GDPPC]: 34.3, [LON]: -3.7, [LAT]: 40.4, [TRUE_LON]: -3.7, [TRUE_LAT]: 40.4 },
  { [CODE]: "IE", [NAME]: "Ireland", [GDP]: 550, [GDPPC]: 107.8, [LON]: -8.2, [LAT]: 53.3, [TRUE_LON]: -8.2, [TRUE_LAT]: 53.3 },
  { [CODE]: "PT", [NAME]: "Portugal", [GDP]: 255, [GDPPC]: 24.8, [LON]: -8.2, [LAT]: 39.5, [TRUE_LON]: -8.2, [TRUE_LAT]: 39.5 },
  { [CODE]: "FR", [NAME]: "France", [GDP]: 3131, [GDPPC]: 46.0, [LON]: 2.1, [LAT]: 45.8, [TRUE_LON]: 2.2, [TRUE_LAT]: 46.2 },
  { [CODE]: "BE", [NAME]: "Belgium", [GDP]: 627, [GDPPC]: 54.1, [LON]: 3.1, [LAT]: 49.9, [TRUE_LON]: 3.0, [TRUE_LAT]: 49.5 },
  { [CODE]: "NL", [NAME]: "Netherlands", [GDP]: 1118, [GDPPC]: 63.9, [LON]: 5.3, [LAT]: 52.4, [TRUE_LON]: 5.3, [TRUE_LAT]: 52.4 },
  { [CODE]: "CH", [NAME]: "Switzerland", [GDP]: 905, [GDPPC]: 103.1, [LON]: 8.1, [LAT]: 47.2, [TRUE_LON]: 8.2, [TRUE_LAT]: 47.4 },
  { [CODE]: "DK", [NAME]: "Denmark", [GDP]: 406, [GDPPC]: 68.5, [LON]: 10.0, [LAT]: 56.3, [TRUE_LON]: 10.0, [TRUE_LAT]: 56.3 },
  { [CODE]: "DE", [NAME]: "Germany", [GDP]: 4456, [GDPPC]: 53.1, [LON]: 10.6, [LAT]: 51.4, [TRUE_LON]: 10.5, [TRUE_LAT]: 51.2 },
  { [CODE]: "NO", [NAME]: "Norway", [GDP]: 548, [GDPPC]: 101.5, [LON]: 10.7, [LAT]: 60.5, [TRUE_LON]: 10.7, [TRUE_LAT]: 60.5 },
  { [CODE]: "IT", [NAME]: "Italy", [GDP]: 2130, [GDPPC]: 36.3, [LON]: 12.6, [LAT]: 42.8, [TRUE_LON]: 12.6, [TRUE_LAT]: 42.8 },
  { [CODE]: "AT", [NAME]: "Austria", [GDP]: 526, [GDPPC]: 57.8, [LON]: 14.6, [LAT]: 47.7, [TRUE_LON]: 14.6, [TRUE_LAT]: 47.7 },
  { [CODE]: "CZ", [NAME]: "Czechia", [GDP]: 330, [GDPPC]: 30.3, [LON]: 15.5, [LAT]: 49.8, [TRUE_LON]: 15.5, [TRUE_LAT]: 49.8 },
  { [CODE]: "SE", [NAME]: "Sweden", [GDP]: 627, [GDPPC]: 59.7, [LON]: 17.1, [LAT]: 62.2, [TRUE_LON]: 17.1, [TRUE_LAT]: 62.2 },
  { [CODE]: "PL", [NAME]: "Poland", [GDP]: 748, [GDPPC]: 19.7, [LON]: 19.5, [LAT]: 52.1, [TRUE_LON]: 19.5, [TRUE_LAT]: 52.1 },
  { [CODE]: "GR", [NAME]: "Greece", [GDP]: 222, [GDPPC]: 21.3, [LON]: 21.8, [LAT]: 39.1, [TRUE_LON]: 21.8, [TRUE_LAT]: 39.1 },
  { [CODE]: "FI", [NAME]: "Finland", [GDP]: 305, [GDPPC]: 55.5, [LON]: 27.0, [LAT]: 64.5, [TRUE_LON]: 27.0, [TRUE_LAT]: 64.5 },
];

// Plot: reads only data and the constants above
// Imprint sequential ramp for marks, sampled at 256 even steps for visualMap
const rampAt = (stops, v) => {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};
const seqColors = Array.from({ length: 256 }, (_, k) => rampAt(t.seqMarks, k / 255));
// Country codes: pick dark or light text by the luminance of the circle color
const lum = (hex) => {
  const c = [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16) / 255);
  return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2];
};

const maxGdp = Math.max(...data.map((d) => d[GDP]));
const gdppcMin = Math.min(...data.map((d) => d[GDPPC]));
const gdppcMax = Math.max(...data.map((d) => d[GDPPC]));
const lonLo = Math.floor(Math.min(...data.map((d) => d[TRUE_LON])) - 4);
const lonHi = Math.ceil(Math.max(...data.map((d) => d[TRUE_LON])) + 4);
const latLo = Math.floor(Math.min(...data.map((d) => d[TRUE_LAT])) - 4);
const latHi = Math.ceil(Math.max(...data.map((d) => d[TRUE_LAT])) + 4);

// Dorling circles: diameter = sqrt(GDP / max) * MAX_D, so drawn area is proportional to GDP
const MAX_D = 160;
const diameter = (gdp) => Math.sqrt(gdp / maxGdp) * MAX_D;

const scatterData = data.map((d) => ({
  value: [d[LON], d[LAT], d[GDP], d[GDPPC], d[CODE], d[NAME]],
  symbolSize: diameter(d[GDP]),
  label: { color: lum(seqColors[Math.round(((d[GDPPC] - gdppcMin) / (gdppcMax - gdppcMin)) * 255)]) > 0.45 ? "#1A1A17" : "#FAF8F1" },
}));

// Reference inset: true centroids, one equal-size dot per country, labeled
const refData = data.map((d) => ({
  value: [d[TRUE_LON], d[TRUE_LAT], d[GDP], d[GDPPC], d[CODE], d[NAME]],
  label: { formatter: d[CODE] },
}));

const chart = echarts.init(document.getElementById("container"));

const titleStr = "cartogram-area-distortion · javascript · echarts · anyplot.ai";
const titleFontSize = Math.round(22 * Math.min(1, 67 / titleStr.length));

// Right column: inset on top, nested size-legend circles below (same diameter formula as the marks)
const colX = 1292;
const legBase = 640;
const legCx = colX + diameter(4456) / 2;
const legGdps = [4456, 2000, 500];
const legLabels = ["$4.5T", "$2T", "$500B"];
const graphicEls = [
  { type: "text", left: colX, top: 98, style: { text: "True geography (equal-size dots)", fill: t.inkSoft, fontSize: 14, fontWeight: "bold" } },
  { type: "text", left: colX, top: 430, style: { text: "Circle area ∝ GDP", fill: t.inkSoft, fontSize: 14, fontWeight: "bold" } },
  { type: "text", left: colX, top: 700, style: { text: "Circle color ∝ GDP per capita", fill: t.inkSoft, fontSize: 14, fontWeight: "bold" } },
];
legGdps.forEach((gdp, i) => {
  const r = diameter(gdp) / 2;
  const topY = legBase - 2 * r;
  graphicEls.push(
    { type: "circle", shape: { cx: legCx, cy: legBase - r, r }, style: { fill: "none", stroke: t.inkSoft, lineWidth: 1.5 } },
    { type: "line", shape: { x1: legCx, y1: topY, x2: legCx + 100, y2: topY }, style: { stroke: t.inkSoft, lineWidth: 1, opacity: 0.6 } },
    { type: "text", left: legCx + 106, top: topY - 8, style: { text: legLabels[i], fill: t.inkSoft, fontSize: 14 } },
  );
});

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",

  title: {
    text: titleStr,
    subtext: "Dorling cartogram of Europe 2023 — circle area ∝ total GDP · color ∝ GDP per capita",
    subtextStyle: { color: t.inkSoft, fontSize: 15 },
    left: "center",
    top: 18,
    textStyle: { color: t.ink, fontSize: titleFontSize, fontWeight: "normal" },
  },

  tooltip: {
    trigger: "item",
    backgroundColor: t.elevatedBg,
    borderWidth: 0,
    padding: [8, 12],
    textStyle: { color: t.ink, fontSize: 14 },
    formatter: (params) => {
      const v = params.value;
      return `<b>${v[5]} (${v[4]})</b><br/>GDP: $${v[2].toLocaleString()}B<br/>Per capita: $${v[3].toFixed(1)}k`;
    },
  },

  visualMap: {
    type: "continuous",
    dimension: 3,
    min: gdppcMin,
    max: gdppcMax,
    inRange: { color: seqColors },
    text: ["$108k", "$20k"],
    textStyle: { color: t.inkSoft, fontSize: 14 },
    itemWidth: 16,
    itemHeight: 170,
    left: colX,
    top: 735,
    orient: "horizontal",
    hoverLink: false,
    seriesIndex: 0,
  },

  grid: [
    { left: 90, right: 330, top: 105, bottom: 80 },
    { left: colX, top: 125, width: 280, height: 285 },
  ],

  xAxis: [
    {
      gridIndex: 0,
      type: "value",
      name: "Longitude (°E)",
      nameLocation: "middle",
      nameGap: 40,
      nameTextStyle: { color: t.inkSoft, fontSize: 16 },
      min: lonLo,
      max: lonHi,
      interval: 10,
      axisLabel: { color: t.inkSoft, fontSize: 14, formatter: (v) => `${v}\xb0` },
      axisLine: { show: false },
      axisTick: { show: false },
      splitLine: { lineStyle: { color: t.grid } },
    },
    {
      gridIndex: 1,
      type: "value",
      min: lonLo,
      max: lonHi,
      axisLabel: { show: false },
      axisLine: { show: false },
      axisTick: { show: false },
      splitLine: { lineStyle: { color: t.grid } },
    },
  ],

  yAxis: [
    {
      gridIndex: 0,
      type: "value",
      name: "Latitude (°N)",
      nameLocation: "middle",
      nameGap: 48,
      nameTextStyle: { color: t.inkSoft, fontSize: 16 },
      min: latLo,
      max: latHi,
      interval: 10,
      axisLabel: { color: t.inkSoft, fontSize: 14, formatter: (v) => `${v}\xb0` },
      axisLine: { show: false },
      axisTick: { show: false },
      splitLine: { lineStyle: { color: t.grid } },
    },
    {
      gridIndex: 1,
      type: "value",
      min: latLo,
      max: latHi,
      axisLabel: { show: false },
      axisLine: { show: false },
      axisTick: { show: false },
      splitLine: { lineStyle: { color: t.grid } },
    },
  ],

  series: [
    {
      type: "scatter",
      xAxisIndex: 0,
      yAxisIndex: 0,
      data: scatterData,
      label: { show: true, formatter: (params) => params.value[4], fontSize: 14, fontWeight: "bold" },
      itemStyle: { opacity: 1 },
      emphasis: { focus: "self", scale: true },
    },
    {
      type: "scatter",
      xAxisIndex: 1,
      yAxisIndex: 1,
      data: refData,
      symbolSize: 8,
      itemStyle: { color: t.inkSoft },
      label: { show: true, position: "right", distance: 3, fontSize: 11, color: t.inkSoft },
      emphasis: { disabled: true },
    },
  ],

  graphic: graphicEls,
});
