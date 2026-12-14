// anyplot.ai
// scatter-connected-temporal: Connected Scatter Plot with Temporal Path
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const CO2 = "CO₂ concentration (ppm)"; // role: x
const ANOMALY = "Global temperature anomaly (°C)"; // role: y
const YEAR = "Year"; // role: time
const MARK = "Milestone"; // role: label

// Data: annual Mauna Loa CO₂ vs. GISTEMP temperature anomaly, 1980–2023
const years = [
  1980, 1981, 1982, 1983, 1984, 1985, 1986, 1987, 1988, 1989,
  1990, 1991, 1992, 1993, 1994, 1995, 1996, 1997, 1998, 1999,
  2000, 2001, 2002, 2003, 2004, 2005, 2006, 2007, 2008, 2009,
  2010, 2011, 2012, 2013, 2014, 2015, 2016, 2017, 2018, 2019,
  2020, 2021, 2022, 2023,
];
const co2 = [
  338.7, 340.1, 341.4, 343.0, 344.4, 345.9, 347.2, 348.9, 351.5, 352.9,
  354.4, 355.6, 356.3, 357.1, 358.9, 360.6, 362.4, 363.8, 366.6, 368.3,
  369.5, 371.1, 373.2, 375.8, 377.5, 379.8, 381.9, 383.8, 385.6, 387.4,
  389.9, 391.6, 394.0, 396.5, 398.6, 400.9, 404.2, 406.5, 408.5, 411.4,
  413.9, 416.2, 418.6, 421.1,
];
const anomaly = [
  0.26, 0.32, 0.14, 0.31, 0.16, 0.12, 0.18, 0.33, 0.40, 0.29,
  0.45, 0.41, 0.22, 0.24, 0.31, 0.45, 0.35, 0.46, 0.61, 0.40,
  0.42, 0.54, 0.63, 0.62, 0.54, 0.68, 0.61, 0.66, 0.54, 0.64,
  0.72, 0.61, 0.64, 0.68, 0.75, 0.87, 1.01, 0.92, 0.83, 0.98,
  1.02, 0.85, 0.89, 1.17,
];
const milestones = new Set([1980, 2000, 2010, 2023]);
const data = years.map((year, i) => ({
  [CO2]: co2[i],
  [ANOMALY]: anomaly[i],
  [YEAR]: year,
  [MARK]: milestones.has(year) ? String(year) : null,
}));

// Plot: reads only data and the constants above
const n = data.length;
const xs = data.map((d) => d[CO2]);
const ys = data.map((d) => d[ANOMALY]);
// Axis extents land on the tick step so no odd edge tick appears
const xStep = 10;
const yStep = 0.2;
const xMin = Math.floor(Math.min(...xs) / xStep) * xStep;
const xMax = Math.ceil(Math.max(...xs) / xStep) * xStep;
const yMin = Math.round(Math.floor(Math.min(...ys) / yStep) * yStep * 100) / 100;
const yMax = Math.round(Math.ceil(Math.max(...ys) / yStep) * yStep * 100) / 100;

// Imprint marks ramp sampled at 256 even steps for visualMap
const rampAt = (stops, v) => {
  const i = Math.max(1, stops.findIndex(([p]) => p >= v));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (v - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};
const ramp = Array.from({ length: 256 }, (_, k) => rampAt(t.seqMarks, k / 255));

const seriesData = data.map((d, i) => {
  const isKey = d[MARK] != null;
  return {
    value: [d[CO2], d[ANOMALY], i],
    name: String(d[YEAR]),
    symbolSize: isKey ? 18 : 11,
    itemStyle: { borderColor: t.pageBg, borderWidth: 1.5 },
    label: {
      show: isKey,
      formatter: d[MARK] ?? "",
      position: i === 0 ? "left" : i === n - 1 ? "right" : "top",
      color: t.inkSoft,
      fontSize: 15,
      fontWeight: "bold",
      distance: 10,
    },
  };
});

const titleText =
  "Temperature Anomaly vs CO₂ · scatter-connected-temporal · javascript · echarts · anyplot.ai";
const titleFontSize = Math.max(13, Math.round(22 * (67 / titleText.length)));

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  // The time index (third value) drives marker fill and path color
  visualMap: {
    show: false,
    type: "continuous",
    min: 0,
    max: n - 1,
    dimension: 2,
    inRange: { color: ramp },
  },
  title: {
    text: titleText,
    left: "center",
    top: 18,
    textStyle: { color: t.ink, fontSize: titleFontSize, fontWeight: "bold" },
  },
  grid: { left: 110, right: 50, top: 80, bottom: 90 },
  xAxis: {
    type: "value",
    name: CO2,
    nameLocation: "middle",
    nameGap: 48,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    min: xMin,
    max: xMax,
    interval: xStep,
    axisLabel: { color: t.inkSoft, fontSize: 15 },
    axisLine: { show: false },
    axisTick: { show: false },
    splitLine: { lineStyle: { color: t.grid } },
  },
  yAxis: {
    type: "value",
    name: ANOMALY,
    nameLocation: "middle",
    nameGap: 62,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    min: yMin,
    max: yMax,
    interval: yStep,
    axisLabel: { color: t.inkSoft, fontSize: 15, formatter: (v) => v.toFixed(1) },
    axisLine: { show: false },
    axisTick: { show: false },
    splitLine: { lineStyle: { color: t.grid } },
  },
  series: [
    {
      type: "line",
      symbol: "circle",
      showSymbol: true,
      label: { show: false },
      lineStyle: { color: t.inkSoft, width: 2.5, opacity: 0.55 },
      // Arrow on the final segment shows the direction of time
      markLine: {
        silent: true,
        label: { show: false },
        lineStyle: { color: ramp[255], width: 2.5, opacity: 0.85 },
        symbol: ["none", "arrow"],
        symbolSize: 14,
        data: [[
          { coord: [data[n - 2][CO2], data[n - 2][ANOMALY]] },
          { coord: [data[n - 1][CO2], data[n - 1][ANOMALY]] },
        ]],
      },
      data: seriesData,
    },
  ],
});
