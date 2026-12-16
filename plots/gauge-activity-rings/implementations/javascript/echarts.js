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
const UNIT = "Unit";  // role: extra

// Data: replace this block with your own records, one object per metric (outer ring first)
const data = [
  { [METRIC]: "Steps",      [VALUE]: 4521, [GOAL]: 10000, [UNIT]: "steps" },
  { [METRIC]: "Active Min", [VALUE]: 57,   [GOAL]: 60,    [UNIT]: "min" },
  { [METRIC]: "Stand",      [VALUE]: 12,   [GOAL]: 12,    [UNIT]: "hr" },
];

// Plot: reads only data and the constants above
const fmt = (v) => (v == null ? "–" : v.toLocaleString("en-US"));
const colors = data.map((_, i) => t.palette[i % t.palette.length]);

// Track colors: ring hue at ~15% opacity
const trackColors = colors.map((c) => {
  const ch = (k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return `rgba(${ch(0)},${ch(1)},${ch(2)},0.15)`;
});

// Percentage completion (clamped to 100)
const pcts = data.map((d) =>
  parseFloat(Math.min((d[VALUE] ?? 0) / d[GOAL] * 100, 100).toFixed(1))
);

// Ring geometry: outer → inner, 18% steps from 74% of the half-canvas
const radii = data.map((_, i) => `${Math.max(74 - 18 * i, 10)}%`);
const ringW  = 34;  // CSS px (→ 68 physical px at DPR 2)

// --- Init ---
const chart = echarts.init(document.getElementById("container"));

// --- Option ---
chart.setOption({
  animation: false,
  backgroundColor: "transparent",

  title: {
    text: "gauge-activity-rings · javascript · echarts · anyplot.ai",
    left: "center",
    top: 24,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: "normal" },
  },

  // Center labels + bottom values row (1200×1200 CSS mount, center at 600,600)
  // Inner ring inner radius: 38%×600 − 34 = 194px → center space spans y 406–794
  graphic: {
    elements: [
      // "Daily Goals" header
      {
        type: "text",
        style: {
          x: 600, y: 542,
          text: "Daily Goals",
          fill: t.inkSoft,
          fontSize: 16,
          textAlign: "center",
          fontStyle: "italic",
        },
      },
      // Per-ring: "Metric: XX.X%" in the ring's color
      ...data.map((d, i) => ({
        type: "text",
        style: {
          x: 600, y: 576 + i * 38,
          text: `${d[METRIC]}: ${pcts[i]}%`,
          fill: colors[i],
          fontSize: 22,
          fontWeight: "bold",
          textAlign: "center",
        },
      })),
      // Bottom row: raw values for each metric, just below outer ring
      {
        type: "text",
        style: {
          x: 600, y: 1068,
          text: data.map(d => `${fmt(d[VALUE])} / ${fmt(d[GOAL])} ${d[UNIT]}`).join("   ·   "),
          fill: t.inkSoft,
          fontSize: 16,
          textAlign: "center",
        },
      },
    ],
  },

  series: data.map((_, i) => ({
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
