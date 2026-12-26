// anyplot.ai
// radar-basic: Basic Radar Chart
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const ATTRIBUTE = "Attribute"; // role: category
const MACHINES = ["New machine", "Old machine"]; // role: value

// Data: replace this block with your own records, one object per row
// Mean rating of 60 users per ticket machine, 1 (disagree) to 7 (agree)
const data = [
  { [ATTRIBUTE]: "Clear screen", "New machine": 5.6, "Old machine": 2.5 },
  { [ATTRIBUTE]: "Easy to correct", "New machine": 5.8, "Old machine": 2.6 },
  { [ATTRIBUTE]: "Fast", "New machine": 4.9, "Old machine": 5.3 },
  { [ATTRIBUTE]: "Easy to pay", "New machine": 6.1, "Old machine": 3.1 },
  { [ATTRIBUTE]: "Easy to reach", "New machine": 3.6, "Old machine": 5.5 },
  { [ATTRIBUTE]: "Easy to learn", "New machine": 5.2, "Old machine": 4.4 },
];

// Plot: reads only data and the constants above
// The scale's lowest rating sits at the center; its highest is the outermost ring
const SCALE_MIN = 1;
const scaleMax = Math.max(7, Math.ceil(Math.max(...data.flatMap((d) => MACHINES.map((m) => d[m])).filter((v) => v != null))));
// Ring values are labeled beside the top spoke only, so no label sits under another spoke's outline
const LABELED_SPOKE = 0;
const indicators = data.map((d, i) => ({
  name: d[ATTRIBUTE],
  min: SCALE_MIN,
  max: scaleMax,
  axisLabel: { show: i === LABELED_SPOKE },
}));
const valuesOf = (m) => data.map((d) => d[m] ?? null);
const tooltipText = (m) =>
  `<b>${m}</b><br/>` + data.map((d) => `${d[ATTRIBUTE]}: ${d[m] ?? "n/a"}`).join("<br/>");

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "radar-basic · javascript · echarts · anyplot.ai",
    subtext: `Mean rating by 60 users, from ${SCALE_MIN} (disagree) to ${scaleMax} (agree)`,
    left: "center",
    top: 24,
    itemGap: 10,
    textStyle: { color: t.ink, fontSize: 22 },
    subtextStyle: { color: t.inkSoft, fontSize: 16 },
  },
  legend: {
    data: MACHINES,
    bottom: 20,
    textStyle: { color: t.ink, fontSize: 16 },
    itemWidth: 20,
    itemHeight: 14,
  },
  tooltip: {
    trigger: "item",
    confine: true,
    backgroundColor: t.elevatedBg,
    borderColor: t.grid,
    textStyle: { color: t.ink, fontSize: 15 },
  },
  radar: {
    center: ["50%", "52%"],
    radius: "67%",
    shape: "polygon",
    splitNumber: Math.min(scaleMax - SCALE_MIN, 10),
    indicator: indicators,
    name: { textStyle: { color: t.inkSoft, fontSize: 15 } },
    axisLine: { lineStyle: { color: t.grid } },
    axisLabel: {
      show: true,
      color: t.inkSoft,
      fontSize: 14,
      formatter: (value) => (value === SCALE_MIN ? "" : String(value)),
    },
    splitLine: { lineStyle: { color: t.grid } },
    splitArea: { show: true, areaStyle: { color: [t.pageBg, t.elevatedBg] } },
  },
  series: [
    // Flat, light fills first, so both outlines are drawn above all of them
    {
      type: "radar",
      silent: true,
      z: 2,
      data: MACHINES.map((m, i) => ({
        name: m,
        value: valuesOf(m),
        symbol: "none",
        lineStyle: { width: 0 },
        itemStyle: { color: t.palette[i] },
        areaStyle: { color: t.palette[i], opacity: 0.18 },
      })),
    },
    {
      type: "radar",
      z: 3,
      tooltip: { formatter: (p) => tooltipText(p.name) },
      data: MACHINES.map((m, i) => ({
        name: m,
        value: valuesOf(m),
        symbol: "circle",
        symbolSize: 9,
        lineStyle: { color: t.palette[i], width: 3 },
        itemStyle: { color: t.palette[i] },
        emphasis: { lineStyle: { width: 5 } },
      })),
    },
  ],
});
