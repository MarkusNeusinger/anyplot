// anyplot.ai
// bar-permutation-importance: Permutation Feature Importance Plot
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const FEATURE = "feature"; // role: feature
const IMPORTANCE_MEAN = "importance_mean"; // role: importance_mean
const IMPORTANCE_STD = "importance_std"; // role: importance_std

// Data: permutation importance of a random forest predicting house sale price
const data = [
  { [FEATURE]: "median_income", [IMPORTANCE_MEAN]: 0.352, [IMPORTANCE_STD]: 0.028 },
  { [FEATURE]: "avg_rooms", [IMPORTANCE_MEAN]: 0.184, [IMPORTANCE_STD]: 0.021 },
  { [FEATURE]: "distance_to_coast", [IMPORTANCE_MEAN]: 0.146, [IMPORTANCE_STD]: 0.019 },
  { [FEATURE]: "school_rating", [IMPORTANCE_MEAN]: 0.098, [IMPORTANCE_STD]: 0.015 },
  { [FEATURE]: "latitude", [IMPORTANCE_MEAN]: 0.071, [IMPORTANCE_STD]: 0.013 },
  { [FEATURE]: "longitude", [IMPORTANCE_MEAN]: 0.058, [IMPORTANCE_STD]: 0.012 },
  { [FEATURE]: "house_age", [IMPORTANCE_MEAN]: 0.042, [IMPORTANCE_STD]: 0.01 },
  { [FEATURE]: "population_density", [IMPORTANCE_MEAN]: 0.029, [IMPORTANCE_STD]: 0.009 },
  { [FEATURE]: "crime_rate", [IMPORTANCE_MEAN]: 0.021, [IMPORTANCE_STD]: 0.008 },
  { [FEATURE]: "avg_occupancy", [IMPORTANCE_MEAN]: 0.014, [IMPORTANCE_STD]: 0.007 },
  { [FEATURE]: "num_bathrooms", [IMPORTANCE_MEAN]: 0.009, [IMPORTANCE_STD]: 0.006 },
  { [FEATURE]: "lot_size", [IMPORTANCE_MEAN]: 0.006, [IMPORTANCE_STD]: 0.006 },
  { [FEATURE]: "garage_size", [IMPORTANCE_MEAN]: 0.003, [IMPORTANCE_STD]: 0.005 },
  { [FEATURE]: "year_built", [IMPORTANCE_MEAN]: 0.001, [IMPORTANCE_STD]: 0.004 },
  { [FEATURE]: "parcel_id_checksum", [IMPORTANCE_MEAN]: -0.004, [IMPORTANCE_STD]: 0.005 },
];

// Plot: reads only data and the constants above
// Sorted ascending because ECharts stacks category entries bottom-to-top,
// which puts the highest importance at the top.
const rows = data
  .filter((d) => d[IMPORTANCE_MEAN] != null)
  .sort((a, b) => a[IMPORTANCE_MEAN] - b[IMPORTANCE_MEAN]);
const minImportance = Math.min(0, ...rows.map((d) => d[IMPORTANCE_MEAN]));
const maxImportance = Math.max(...rows.map((d) => d[IMPORTANCE_MEAN]));
// Axis starts just left of the lowest whisker end instead of ECharts' rounded-down extent
const lowestWhisker = Math.min(0, ...rows.map((d) => d[IMPORTANCE_MEAN] - d[IMPORTANCE_STD]));
const axisMin = Math.floor(lowestWhisker * 100) / 100;

// Imprint sequential ramp (marks stops: bars sit on the page), sampled at 256 even steps
const rampAt = (stops, v) => {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};
const rampColors = Array.from({ length: 256 }, (_, k) => rampAt(t.seqMarks, k / 255));

const chart = echarts.init(document.getElementById("container"));

// Error-bar renderer (±1 SD whiskers around each bar's mean)
function renderErrorBar(params, api) {
  const idx = params.dataIndex;
  const mean = api.value(0);
  const std = api.value(1);
  const y = api.coord([0, idx])[1];
  const lowPt = api.coord([mean - std, idx]);
  const highPt = api.coord([mean + std, idx]);
  const capHalf = Math.max(6, api.size([0, 1])[1] * 0.16);
  // Page-colored edge under the ink line keeps the whisker visible on any bar fill
  const edge = { stroke: t.pageBg, lineWidth: 5, lineCap: "butt" };
  const ink = { stroke: t.ink, lineWidth: 2, lineCap: "butt" };
  const shapes = [
    { x1: lowPt[0], y1: y, x2: highPt[0], y2: y },
    { x1: lowPt[0], y1: y - capHalf, x2: lowPt[0], y2: y + capHalf },
    { x1: highPt[0], y1: y - capHalf, x2: highPt[0], y2: y + capHalf },
  ];
  return {
    type: "group",
    children: [
      ...shapes.map((shape) => ({ type: "line", shape, style: edge })),
      ...shapes.map((shape) => ({ type: "line", shape, style: ink })),
    ],
  };
}

chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: "bar-permutation-importance · javascript · echarts · anyplot.ai",
    left: "center",
    textStyle: { color: t.ink, fontSize: 22 },
  },
  tooltip: {
    trigger: "axis",
    axisPointer: { type: "none" },
    formatter: (ps) => {
      const d = rows[ps[0].dataIndex];
      return `${d[FEATURE]}<br/>Importance: ${d[IMPORTANCE_MEAN].toFixed(3)} ± ${d[IMPORTANCE_STD].toFixed(3)} (SD)`;
    },
  },
  grid: { left: 260, right: 170, top: 100, bottom: 90 },
  xAxis: {
    type: "value",
    min: axisMin,
    name: "Decrease in Model R² Score",
    nameLocation: "middle",
    nameGap: 40,
    nameTextStyle: { color: t.inkSoft, fontSize: 14 },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { lineStyle: { color: t.grid } },
  },
  yAxis: {
    type: "category",
    data: rows.map((d) => d[FEATURE]),
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: false },
  },
  visualMap: {
    type: "continuous",
    dimension: 0,
    seriesIndex: 0,
    min: minImportance,
    max: maxImportance,
    calculable: false,
    orient: "vertical",
    right: 24,
    top: "middle",
    itemWidth: 20,
    itemHeight: 320,
    text: [`High\n${maxImportance.toFixed(2)}`, `Low\n${minImportance.toFixed(3)}`],
    textGap: 14,
    textStyle: { color: t.inkSoft, fontSize: 13 },
    inRange: { color: rampColors },
  },
  series: [
    {
      type: "bar",
      name: "Importance",
      data: rows.map((d) => ({ value: d[IMPORTANCE_MEAN] })),
      barWidth: "55%",
      z: 2,
      markLine: {
        silent: true,
        z: 4,
        zlevel: 0,
        symbol: "none",
        lineStyle: { color: t.ink, type: "dashed", width: 1.5 },
        label: { show: false },
        data: [{ xAxis: 0 }],
      },
    },
    {
      type: "custom",
      name: "Variability (±1 SD)",
      coordinateSystem: "cartesian2d",
      renderItem: renderErrorBar,
      data: rows.map((d) => [d[IMPORTANCE_MEAN], d[IMPORTANCE_STD]]),
      z: 3,
    },
  ],
});
