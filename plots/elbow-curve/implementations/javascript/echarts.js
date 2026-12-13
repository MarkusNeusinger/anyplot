// anyplot.ai
// elbow-curve: Elbow Curve for K-Means Clustering
// Library: echarts 6.1.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-05

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const K = "Number of Clusters (k)"; // role: k_values
const INERTIA = "Inertia (within-cluster sum of squares)"; // role: inertia

// Data: customer segmentation, k-means on RFM (recency, frequency, monetary)
// features across 500 customers; replace this block with your own records
const data = [
  { [K]: 1, [INERTIA]: 18200 },
  { [K]: 2, [INERTIA]: 9800 },
  { [K]: 3, [INERTIA]: 6200 },
  { [K]: 4, [INERTIA]: 4100 },
  { [K]: 5, [INERTIA]: 3400 },
  { [K]: 6, [INERTIA]: 2950 },
  { [K]: 7, [INERTIA]: 2650 },
  { [K]: 8, [INERTIA]: 2420 },
  { [K]: 9, [INERTIA]: 2250 },
  { [K]: 10, [INERTIA]: 2120 },
];

// Plot: reads only data and the constants above
// Elbow = the point farthest from the chord joining the first and last points
const valid = data.filter((d) => d[INERTIA] != null);
const first = valid[0];
const last = valid[valid.length - 1];
const spanK = last[K] - first[K];
const spanY = first[INERTIA] - last[INERTIA];
const elbowDist = valid.map((d) =>
  Math.abs((d[K] - first[K]) / spanK - (first[INERTIA] - d[INERTIA]) / spanY),
);
const elbowK = valid[elbowDist.indexOf(Math.max(...elbowDist))][K];

const seriesData = data.map((d) => ({
  value: [d[K], d[INERTIA]],
  itemStyle: {
    color: d[K] === elbowK ? t.palette[2] : t.palette[0],
    borderColor: t.pageBg,
    borderWidth: 2,
  },
  symbolSize: d[K] === elbowK ? 22 : 14,
}));

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: "elbow-curve · javascript · echarts · anyplot.ai",
    left: "center",
    top: 24,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: 500 },
  },
  grid: { left: 130, right: 80, top: 100, bottom: 110, containLabel: false },
  tooltip: {
    trigger: "axis",
    formatter: (params) => {
      const [k, value] = params[0].value;
      return `k = ${k}<br/>inertia = ${value.toLocaleString("en-US")}`;
    },
  },
  xAxis: {
    type: "value",
    min: data[0][K],
    max: data[data.length - 1][K],
    interval: 1,
    name: K,
    nameLocation: "middle",
    nameGap: 46,
    nameTextStyle: { color: t.ink, fontSize: 18 },
    axisLabel: { color: t.inkSoft, fontSize: 15 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: false },
  },
  yAxis: {
    type: "value",
    name: INERTIA,
    nameLocation: "middle",
    nameGap: 90,
    nameTextStyle: { color: t.ink, fontSize: 18 },
    axisLabel: {
      color: t.inkSoft,
      fontSize: 15,
      formatter: (v) => v.toLocaleString("en-US"),
    },
    axisLine: { show: false },
    axisTick: { show: false },
    splitLine: { lineStyle: { color: t.grid } },
  },
  series: [
    {
      type: "line",
      data: seriesData,
      lineStyle: { color: t.palette[0], width: 3.5 },
      symbol: "circle",
      smooth: 0.25,
      z: 2,
      markLine: {
        symbol: "none",
        silent: true,
        lineStyle: { color: t.inkSoft, type: "dashed", width: 2 },
        label: {
          formatter: `Elbow · k = ${elbowK}`,
          position: "end",
          rotate: 0,
          align: "left",
          offset: [8, -10],
          color: t.ink,
          fontSize: 16,
        },
        data: [[{ coord: [elbowK, "min"] }, { coord: [elbowK, "max"] }]],
      },
    },
  ],
});
