// anyplot.ai
// radar-multi: Multi-Series Radar Chart
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const CATEGORY = "Metric";  // role: category
const VALUE = "Score (0-100)";  // role: value
const SERIES = "Product";  // role: series

// Data: replace this block with your own records, one object per row
const scores = {
  "AudioMax Pro": [88, 72, 80, 92, 60, 75],
  "SoundWave Elite": [70, 90, 85, 65, 78, 82],
  "EchoBuds Plus": [78, 68, 92, 74, 88, 70],
};
const metrics = ["Sound Quality", "Battery Life", "Comfort", "Noise Cancel.", "Value", "Durability"];
const data = Object.entries(scores).flatMap(([product, values]) =>
  metrics.map((metric, k) => ({ [SERIES]: product, [CATEGORY]: metric, [VALUE]: values[k] })),
);

// Plot: reads only data and the constants above
const categories = [...new Set(data.map((d) => d[CATEGORY]))];
const groups = [...new Set(data.map((d) => d[SERIES]))];
const top = Math.max(...data.map((d) => d[VALUE]).filter((v) => v != null));
const magnitude = 10 ** Math.floor(Math.log10(top));
const scaleMax = Math.ceil(top / magnitude) * magnitude;

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "radar-multi · javascript · echarts · anyplot.ai",
    left: "center",
    top: 24,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: "bold" },
  },
  legend: {
    data: groups,
    bottom: 16,
    textStyle: { color: t.ink, fontSize: 16 },
    itemWidth: 18,
    itemHeight: 12,
  },
  radar: {
    // Ring values are printed on the first spoke only, to keep them clear of vertex markers.
    indicator: categories.map((name, i) => ({ name, max: scaleMax, axisLabel: { show: i === 0 } })),
    shape: "circle",
    center: ["50%", "52%"],
    radius: "70%",
    splitNumber: 5,
    axisName: { color: t.inkSoft, fontSize: 15 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    axisLabel: { show: true, color: t.inkSoft, fontSize: 14, formatter: (v) => (v === 0 ? "" : String(v)) },
    splitLine: { lineStyle: { color: t.grid } },
    splitArea: {
      show: true,
      areaStyle: { color: [t.elevatedBg, "transparent"] },
    },
  },
  series: [
    {
      type: "radar",
      symbol: "circle",
      symbolSize: 6,
      emphasis: { focus: "series", lineStyle: { width: 5 } },
      data: groups.map((group, i) => ({
        name: group,
        value: categories.map((c) => data.find((d) => d[SERIES] === group && d[CATEGORY] === c)?.[VALUE] ?? null),
        // The first series (brand green) is the focal one: a bolder
        // outline plus a soft glow lift it above the other polygons.
        lineStyle:
          i === 0
            ? { color: t.palette[i], width: 4, shadowBlur: 12, shadowColor: t.palette[i] }
            : { color: t.palette[i], width: 3 },
        areaStyle: { color: t.palette[i], opacity: i === 0 ? 0.3 : 0.2 },
        itemStyle: { color: t.palette[i] },
      })),
    },
  ],
});
