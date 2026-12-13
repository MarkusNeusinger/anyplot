// anyplot.ai
// gauge-activity-rings: Activity Rings Progress Chart
// Library: echarts 5.5.1 | JavaScript 22.22.3
// Quality: pending | Created: 2026-06-14
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const METRIC = "Metric";  // role: metric
const VALUE = "Value";  // role: value
const GOAL = "Goal";  // role: goal

// Data: replace this block with your own records, one object per row
const data = [
  { [METRIC]: "Steps",      [VALUE]: 4521, [GOAL]: 10000 },
  { [METRIC]: "Active Min", [VALUE]: 57,   [GOAL]: 60 },
  { [METRIC]: "Stand",      [VALUE]: 12,   [GOAL]: 12 },
];

// Plot: reads only data and the constants above
// Percentage completion, sweep clamped to one full turn
const pcts = data.map((d) => parseFloat(Math.min(((d[VALUE] ?? 0) / d[GOAL]) * 100, 100).toFixed(1)));
const fmt = (n) => (n == null ? "n/a" : n.toLocaleString("en-US"));
const colors = data.map((_, i) => t.palette[i % t.palette.length]);
// Faint track: the ring's own hex colour at ~15% opacity (alpha byte 0x26)
const trackColors = colors.map((c) => c + "26");

// Rings run outer to inner, evenly spaced, filling the square canvas
const radii = data.map((_, i) => `${74 - i * (36 / Math.max(data.length - 1, 1))}%`);
const ringW = 34;  // CSS px (68 physical px at DPR 2)

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  backgroundColor: "transparent",

  title: {
    text: "gauge-activity-rings · javascript · echarts · anyplot.ai",
    left: "center",
    top: 24,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: "normal" },
  },

  // Center headline and per-ring labels inside the innermost ring (mount 1200×1200 CSS px, centre 600,600),
  // then the raw values just below the outer ring
  graphic: {
    elements: [
      {
        type: "text",
        style: {
          x: 600, y: 536,
          text: "Daily Goals",
          fill: t.inkSoft,
          fontSize: 20,
          textAlign: "center",
          fontStyle: "italic",
        },
      },
      ...data.map((d, i) => ({
        type: "text",
        style: {
          x: 600, y: 574 + i * 38,
          text: `${d[METRIC]}: ${pcts[i]}%`,
          fill: colors[i],
          fontSize: 24,
          fontWeight: "bold",
          textAlign: "center",
        },
      })),
      {
        type: "text",
        style: {
          x: 600, y: 1066,
          text: data.map((d) => `${d[METRIC]} ${fmt(d[VALUE])} / ${fmt(d[GOAL])}`).join("   ·   "),
          fill: t.inkSoft,
          fontSize: 20,
          textAlign: "center",
        },
      },
    ],
  },

  series: data.map((d, i) => ({
    type: "gauge",
    startAngle: 90,
    endAngle: -270,   // full circle clockwise from top
    min: 0,
    max: 100,
    radius: radii[i],
    center: ["50%", "50%"],
    progress: {
      show: true,
      roundCap: true,
      width: ringW,
      itemStyle: { color: colors[i] },
    },
    axisLine: {
      roundCap: true,
      lineStyle: { width: ringW, color: [[1, trackColors[i]]] },
    },
    pointer:   { show: false },
    axisTick:  { show: false },
    splitLine: { show: false },
    axisLabel: { show: false },
    detail:    { show: false },
    title:     { show: false },
    data: [{ value: pcts[i] }],
  })),
});
