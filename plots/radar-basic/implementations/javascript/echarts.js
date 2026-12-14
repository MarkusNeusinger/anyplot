// anyplot.ai
// radar-basic: Basic Radar Chart
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const ATTRIBUTE = "Attribute"; // role: category
const MODELS = ["Aurora X", "Nimbus S", "Vega Lite"]; // role: value

// Data: replace this block with your own records, one object per row
const data = [
  { [ATTRIBUTE]: "Battery Life", "Aurora X": 78, "Nimbus S": 85, "Vega Lite": 90 },
  { [ATTRIBUTE]: "Camera", "Aurora X": 92, "Nimbus S": 70, "Vega Lite": 55 },
  { [ATTRIBUTE]: "Performance", "Aurora X": 95, "Nimbus S": 72, "Vega Lite": 50 },
  { [ATTRIBUTE]: "Display", "Aurora X": 88, "Nimbus S": 75, "Vega Lite": 60 },
  { [ATTRIBUTE]: "Price Value", "Aurora X": 45, "Nimbus S": 78, "Vega Lite": 92 },
  { [ATTRIBUTE]: "Build Quality", "Aurora X": 90, "Nimbus S": 68, "Vega Lite": 55 },
];

// Plot: reads only data and the constants above
const scoreMax =
  Math.ceil(Math.max(...data.flatMap((d) => MODELS.map((m) => d[m])).filter((v) => v != null)) / 20) * 20;
// Ring values are labeled on one spoke only, so no value label sits under another spoke's vertices
const LABELED_SPOKE = 1;
const indicators = data.map((d, i) => ({
  name: d[ATTRIBUTE],
  max: scoreMax,
  axisLabel: { show: i === LABELED_SPOKE },
}));
const valuesOf = (m) => data.map((d) => d[m] ?? null);

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "radar-basic · javascript · echarts · anyplot.ai",
    left: "center",
    top: 24,
    textStyle: { color: t.ink, fontSize: 22 },
  },
  legend: {
    data: MODELS,
    bottom: 20,
    textStyle: { color: t.ink, fontSize: 16 },
    itemWidth: 20,
    itemHeight: 14,
  },
  radar: {
    center: ["50%", "51%"],
    radius: "67%",
    shape: "polygon",
    splitNumber: 5,
    indicator: indicators,
    name: { textStyle: { color: t.inkSoft, fontSize: 15 } },
    axisLine: { lineStyle: { color: t.grid } },
    axisLabel: {
      show: true,
      color: t.inkSoft,
      fontSize: 12,
      formatter: (value) => (value === 0 ? "" : String(value)),
    },
    splitLine: { lineStyle: { color: t.grid } },
    splitArea: { show: true, areaStyle: { color: [t.pageBg, t.elevatedBg] } },
  },
  series: [
    {
      type: "radar",
      data: MODELS.map((m, i) => ({
        name: m,
        value: valuesOf(m),
        symbol: "circle",
        symbolSize: 8,
        lineStyle: { color: t.palette[i], width: 3 },
        itemStyle: { color: t.palette[i] },
        areaStyle: {
          color: t.palette[i],
          opacity: 0.25,
          shadowBlur: 14,
          shadowColor: t.palette[i],
        },
        emphasis: {
          lineStyle: { width: 5 },
          areaStyle: { opacity: 0.45 },
        },
      })),
    },
  ],
});
