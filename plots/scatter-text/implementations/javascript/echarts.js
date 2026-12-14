// anyplot.ai
// scatter-text: Scatter Plot with Text Labels Instead of Points
// Library: echarts 6.1.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-02
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Constants: pixel offsets [dx, dy] for labels that would otherwise collide
// with a neighbor or sit on the y=0 gridline (screen y grows downward)
const LABEL_OFFSETS = {
  Nairobi: [20, -18],
  Perth: [-20, 18],
  Berlin: [-20, 0],
  London: [20, 0],
  Lima: [0, -22],
  Cairo: [0, -22],
};

// Columns: set these to your data's column names
const CITY = "City";  // role: label
const TEMP = "Average Temperature (°C)";  // role: x
const RAIN = "Average Annual Rainfall (mm)";  // role: y
const CONTINENT = "Continent";  // color grouping

// Data: world cities, average annual temperature vs. rainfall, one record per city
const data = [
  { [CITY]: "Cairo", [TEMP]: 21.4, [RAIN]: 25, [CONTINENT]: "Africa" },
  { [CITY]: "Lagos", [TEMP]: 26.9, [RAIN]: 1700, [CONTINENT]: "Africa" },
  { [CITY]: "Nairobi", [TEMP]: 19.0, [RAIN]: 800, [CONTINENT]: "Africa" },
  { [CITY]: "Cape Town", [TEMP]: 17.0, [RAIN]: 515, [CONTINENT]: "Africa" },
  { [CITY]: "Casablanca", [TEMP]: 17.7, [RAIN]: 400, [CONTINENT]: "Africa" },
  { [CITY]: "Tokyo", [TEMP]: 15.4, [RAIN]: 1520, [CONTINENT]: "Asia" },
  { [CITY]: "Singapore", [TEMP]: 27.0, [RAIN]: 2340, [CONTINENT]: "Asia" },
  { [CITY]: "Mumbai", [TEMP]: 27.2, [RAIN]: 2200, [CONTINENT]: "Asia" },
  { [CITY]: "Bangkok", [TEMP]: 28.3, [RAIN]: 1500, [CONTINENT]: "Asia" },
  { [CITY]: "Seoul", [TEMP]: 12.5, [RAIN]: 1370, [CONTINENT]: "Asia" },
  { [CITY]: "Riyadh", [TEMP]: 26.0, [RAIN]: 100, [CONTINENT]: "Asia" },
  { [CITY]: "London", [TEMP]: 11.3, [RAIN]: 600, [CONTINENT]: "Europe" },
  { [CITY]: "Paris", [TEMP]: 12.3, [RAIN]: 640, [CONTINENT]: "Europe" },
  { [CITY]: "Berlin", [TEMP]: 9.8, [RAIN]: 570, [CONTINENT]: "Europe" },
  { [CITY]: "Madrid", [TEMP]: 14.8, [RAIN]: 430, [CONTINENT]: "Europe" },
  { [CITY]: "Moscow", [TEMP]: 5.8, [RAIN]: 700, [CONTINENT]: "Europe" },
  { [CITY]: "Rome", [TEMP]: 13.5, [RAIN]: 990, [CONTINENT]: "Europe" },
  { [CITY]: "New York", [TEMP]: 12.9, [RAIN]: 1200, [CONTINENT]: "Americas" },
  { [CITY]: "Mexico City", [TEMP]: 16.0, [RAIN]: 800, [CONTINENT]: "Americas" },
  { [CITY]: "Sao Paulo", [TEMP]: 19.2, [RAIN]: 1400, [CONTINENT]: "Americas" },
  { [CITY]: "Toronto", [TEMP]: 9.4, [RAIN]: 830, [CONTINENT]: "Americas" },
  { [CITY]: "Lima", [TEMP]: 18.9, [RAIN]: 15, [CONTINENT]: "Americas" },
  { [CITY]: "Buenos Aires", [TEMP]: 20.2, [RAIN]: 1050, [CONTINENT]: "Americas" },
  { [CITY]: "Sydney", [TEMP]: 17.9, [RAIN]: 1200, [CONTINENT]: "Oceania" },
  { [CITY]: "Auckland", [TEMP]: 15.5, [RAIN]: 1240, [CONTINENT]: "Oceania" },
  { [CITY]: "Perth", [TEMP]: 18.6, [RAIN]: 730, [CONTINENT]: "Oceania" },
];

// Plot: reads only data and the constants above
const continents = [...new Set(data.map((d) => d[CONTINENT]))];
const tempMax = Math.max(...data.map((d) => d[TEMP]));
const rainMax = Math.max(...data.map((d) => d[RAIN]));
const chart = echarts.init(document.getElementById("container"));

// --- Title (fontsize scales down for long titles, see plot-generator.md) ---
const TITLE = "scatter-text · javascript · echarts · anyplot.ai";
const titleFontSize = Math.round(22 * Math.min(1, 67 / TITLE.length));

// --- Option -----------------------------------------------------------------
chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: TITLE,
    left: "center",
    top: 34,
    textStyle: { color: t.ink, fontSize: titleFontSize, fontWeight: 500 },
  },
  legend: {
    top: 96,
    left: "center",
    itemWidth: 16,
    itemHeight: 16,
    textStyle: { color: t.inkSoft, fontSize: 16 },
  },
  tooltip: {
    trigger: "item",
    formatter: (p) =>
      `${p.marker}${p.data.name}<br/>Temperature: ${p.data.value[0]}°C<br/>Rainfall: ${p.data.value[1]} mm`,
  },
  grid: { left: 130, right: 80, top: 190, bottom: 110 },
  xAxis: {
    type: "value",
    name: TEMP,
    nameLocation: "middle",
    nameGap: 46,
    nameTextStyle: { color: t.ink, fontSize: 18 },
    max: Math.ceil((tempMax * 1.13) / 4) * 4,
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { lineStyle: { color: t.grid } },
  },
  yAxis: {
    type: "value",
    name: RAIN,
    nameLocation: "middle",
    nameGap: 80,
    nameTextStyle: { color: t.ink, fontSize: 18 },
    max: Math.ceil((rainMax * 1.05) / 500) * 500,
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { lineStyle: { color: t.grid } },
  },
  series: continents.map((continent, i) => ({
    name: continent,
    type: "scatter",
    symbol: "circle",
    symbolSize: 0,
    data: data
      .filter((d) => d[CONTINENT] === continent)
      .map((d) => {
        const offset = LABEL_OFFSETS[d[CITY]];
        return {
          name: d[CITY],
          value: [d[TEMP], d[RAIN]],
          ...(offset ? { label: { position: offset } } : {}),
        };
      }),
    label: {
      show: true,
      formatter: "{b}",
      position: "inside",
      color: t.palette[i],
      fontSize: 16,
      fontWeight: 600,
      textBorderColor: t.pageBg,
      textBorderWidth: 3,
    },
    emphasis: {
      label: { fontSize: 19 },
    },
  })),
});
