// anyplot.ai
// gauge-basic: Basic Gauge Chart
// Library: echarts 5.5.1 | JavaScript 22.23.0
// Quality: pending | Created: 2026-06-30

//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const SCORE = "Net Promoter Score"; // role: value
const LOW = "Scale minimum"; // role: min_value
const HIGH = "Scale maximum"; // role: max_value
const BOUNDS = ["Detractor limit", "Promoter limit"]; // role: threshold_

// Data: replace this block with your own record (Q2 2026 customer survey)
const data = [{ [SCORE]: 72, [LOW]: 0, [HIGH]: 100, [BOUNDS[0]]: 30, [BOUNDS[1]]: 70 }];

// Plot: reads only data and the constants above
const row = data[0];
const lo = row[LOW];
const hi = row[HIGH];
const score = row[SCORE];
const cuts = BOUNDS.map((b) => row[b]).filter((v) => v != null);
const zoneCount = cuts.length + 1;
// first zone bad (red), last zone good (green), any between fair (amber)
const zoneColors = Array.from({ length: zoneCount }, (_, i) =>
  i === 0 ? "#AE3030" : i === zoneCount - 1 ? "#009E73" : "#DDCC77");
const zoneLabels = Array.from({ length: zoneCount }, (_, i) =>
  i === 0 ? "✗ Detractor Zone" : i === zoneCount - 1 ? "✓ Promoter Zone" : "◎ Passive Zone");
const zone = cuts.filter((c) => score >= c).length;
const bands = [...cuts, hi].map((c, i) => [(c - lo) / (hi - lo), zoneColors[i]]);
const edges = [lo, ...cuts, hi];

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: "gauge-basic · javascript · echarts · anyplot.ai",
    left: "center",
    top: 28,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: "normal" },
  },
  series: [
    {
      type: "gauge",
      center: ["50%", "58%"],
      radius: "76%",
      min: lo,
      max: hi,
      startAngle: 210,
      endAngle: -30,
      splitNumber: 10,
      axisLine: { lineStyle: { width: 30, color: bands } },
      pointer: {
        length: "65%",
        width: 8,
        itemStyle: { color: t.ink },
      },
      axisTick: {
        splitNumber: 4,
        length: 10,
        lineStyle: { color: "auto", width: 2 },
      },
      splitLine: {
        length: 20,
        lineStyle: { color: "auto", width: 5 },
      },
      axisLabel: {
        color: t.inkSoft,
        fontSize: 16,
        distance: 44,
        formatter: (value) => (edges.includes(Number(value)) ? value : ""),
      },
      anchor: {
        show: true,
        showAbove: true,
        size: 22,
        itemStyle: {
          borderWidth: 6,
          borderColor: t.ink,
          color: t.pageBg,
        },
      },
      title: {
        offsetCenter: [0, "22%"],
        fontSize: 18,
        color: t.inkSoft,
        fontWeight: "normal",
      },
      detail: {
        valueAnimation: false,
        offsetCenter: [0, "58%"],
        formatter: (value) => `{val|${value}}\n{lbl|${zoneLabels[zone]}}`,
        rich: {
          val: { fontSize: 60, fontWeight: "bold", color: t.ink, lineHeight: 80 },
          lbl: { fontSize: 18, color: zoneColors[zone], lineHeight: 32 },
        },
        color: t.ink,
      },
      data: [{ value: score, name: SCORE }],
    },
  ],
});
