// anyplot.ai
// bar-stacked-percent: 100% Stacked Bar Chart
// Library: echarts 6.1.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-08-18

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const YEAR = "Year"; // role: category
const MODE = "Commute mode"; // role: component
const COMMUTERS = "Commuters (thousands)"; // role: value

// Constants
const LABEL_MIN_SHARE = 6; // segments thinner than this share (%) stay unlabeled

// Data: replace this block with your own records, one object per row
// Urban commute mode share, thousands of commuters per year. Yearly totals
// drift (500 -> 512), which is why a 100% stacked view helps: it isolates
// the share shift from the underlying volume growth.
const data = [
  { [YEAR]: "2019", [MODE]: "Car", [COMMUTERS]: 310 },
  { [YEAR]: "2020", [MODE]: "Car", [COMMUTERS]: 305 },
  { [YEAR]: "2021", [MODE]: "Car", [COMMUTERS]: 288 },
  { [YEAR]: "2022", [MODE]: "Car", [COMMUTERS]: 275 },
  { [YEAR]: "2023", [MODE]: "Car", [COMMUTERS]: 260 },
  { [YEAR]: "2024", [MODE]: "Car", [COMMUTERS]: 245 },
  { [YEAR]: "2019", [MODE]: "Public Transit", [COMMUTERS]: 120 },
  { [YEAR]: "2020", [MODE]: "Public Transit", [COMMUTERS]: 110 },
  { [YEAR]: "2021", [MODE]: "Public Transit", [COMMUTERS]: 95 },
  { [YEAR]: "2022", [MODE]: "Public Transit", [COMMUTERS]: 115 },
  { [YEAR]: "2023", [MODE]: "Public Transit", [COMMUTERS]: 130 },
  { [YEAR]: "2024", [MODE]: "Public Transit", [COMMUTERS]: 150 },
  { [YEAR]: "2019", [MODE]: "Bicycle", [COMMUTERS]: 40 },
  { [YEAR]: "2020", [MODE]: "Bicycle", [COMMUTERS]: 55 },
  { [YEAR]: "2021", [MODE]: "Bicycle", [COMMUTERS]: 62 },
  { [YEAR]: "2022", [MODE]: "Bicycle", [COMMUTERS]: 70 },
  { [YEAR]: "2023", [MODE]: "Bicycle", [COMMUTERS]: 78 },
  { [YEAR]: "2024", [MODE]: "Bicycle", [COMMUTERS]: 85 },
  { [YEAR]: "2019", [MODE]: "Walking", [COMMUTERS]: 30 },
  { [YEAR]: "2020", [MODE]: "Walking", [COMMUTERS]: 45 },
  { [YEAR]: "2021", [MODE]: "Walking", [COMMUTERS]: 40 },
  { [YEAR]: "2022", [MODE]: "Walking", [COMMUTERS]: 38 },
  { [YEAR]: "2023", [MODE]: "Walking", [COMMUTERS]: 35 },
  { [YEAR]: "2024", [MODE]: "Walking", [COMMUTERS]: 32 },
];

// Plot: reads only data and the constants above
const years = [...new Set(data.map((d) => d[YEAR]))];
const modes = [...new Set(data.map((d) => d[MODE]))];

const valueOf = (year, mode) =>
  data.find((d) => d[YEAR] === year && d[MODE] === mode)?.[COMMUTERS] ?? null;
const totalsByYear = years.map((year) =>
  modes.reduce((sum, mode) => sum + (valueOf(year, mode) ?? 0), 0)
);
const percentByMode = modes.map((mode) =>
  years.map((year, yearIdx) => {
    const v = valueOf(year, mode);
    return v == null ? null : (v / totalsByYear[yearIdx]) * 100;
  })
);

const chart = echarts.init(document.getElementById("container"));

const title = "Urban Commute Mode Share · bar-stacked-percent · javascript · echarts · anyplot.ai";

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: title,
    left: "center",
    top: 24,
    textStyle: { color: t.ink, fontSize: 18, fontWeight: 500 },
  },
  tooltip: {
    trigger: "axis",
    axisPointer: { type: "shadow" },
    valueFormatter: (value) => `${value.toFixed(1)}%`,
  },
  legend: {
    data: modes,
    top: 76,
    textStyle: { color: t.ink, fontSize: 16 },
  },
  grid: { left: 90, right: 60, top: 140, bottom: 70, containLabel: true },
  xAxis: {
    type: "category",
    data: years,
    name: YEAR,
    nameLocation: "middle",
    nameGap: 36,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: false },
  },
  yAxis: {
    type: "value",
    min: 0,
    max: 100,
    interval: 20,
    name: "Share of commuters",
    nameLocation: "middle",
    nameGap: 56,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14, formatter: "{value}%" },
    axisLine: { show: false },
    axisTick: { show: false },
    splitLine: { lineStyle: { color: t.grid } },
  },
  series: modes.map((mode, i) => ({
    name: mode,
    type: "bar",
    stack: "total",
    barWidth: "66%",
    data: percentByMode[i],
    label: {
      show: true,
      position: "inside",
      formatter: (params) =>
        params.value >= LABEL_MIN_SHARE ? `${Math.round(params.value)}%` : "",
      color: t.ink,
      textBorderColor: t.pageBg,
      textBorderWidth: 3,
      fontSize: 13,
    },
  })),
});
