// anyplot.ai
// polar-basic: Basic Polar Chart
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-16

//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const ANGLE = "Angle (°)"; // role: theta
const DEVIATION = "Deviation (µm)"; // role: radius

// Data: roundness trace of an invented turned shaft, one reading every 5° over a
// full turn; the deviation from the nominal radius swings in three soft lobes
const data = Array.from({ length: 72 }, (_, i) => {
  const angle = i * 5;
  const rad = (angle * Math.PI) / 180;
  const deviation = 0.4 + 4.3 * Math.cos(3 * (rad - 0.77)) + 0.18 * Math.sin(5 * rad + 1);
  return { [ANGLE]: angle, [DEVIATION]: Math.round(deviation * 10) / 10 };
});

// Plot: reads only data and the constants above
// Rings: every 5 µm; the last ring is the first multiple of the step above the
// largest value, and the center sits two steps below the lowest ring that holds data
const RING_STEP = 5;
const values = data.map((d) => d[DEVIATION]);
const outerRing = Math.ceil((Math.max(...values) + 1e-9) / RING_STEP) * RING_STEP;
const centerValue = Math.floor(Math.min(...values) / RING_STEP) * RING_STEP - 2 * RING_STEP;
const signed = (v) => (v > 0 ? "+" : v < 0 ? "−" : "") + Math.abs(v);

const chart = echarts.init(document.getElementById("container"));

// the line closes after the full turn: the first reading comes back at 360°
const points = [...data, { ...data[0], [ANGLE]: 360 }].map((d) => [d[DEVIATION], d[ANGLE]]); // polar series take [radius, angle]

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "polar-basic · javascript · echarts · anyplot.ai",
    subtext: "Turned shaft: deviation from a radius of 25 mm, in micrometers (µm)",
    left: "center",
    top: 24,
    itemGap: 10,
    textStyle: { color: t.ink, fontSize: 22 },
    subtextStyle: { color: t.inkSoft, fontSize: 17 },
  },
  tooltip: {
    trigger: "item",
    formatter: (p) => `${p.value[1]}°: ${p.value[0] < 0 ? "−" : "+"}${Math.abs(p.value[0]).toFixed(1)} µm`,
  },
  polar: {
    center: ["50%", "56%"],
    radius: "76%",
  },
  angleAxis: {
    type: "value",
    min: 0,
    max: 360,
    interval: 30,
    startAngle: 0,
    clockwise: false,
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    axisLabel: { color: t.inkSoft, fontSize: 16, formatter: (v) => `${v}°` },
    splitLine: { show: false },
  },
  radiusAxis: {
    type: "value",
    min: centerValue,
    max: outerRing,
    interval: RING_STEP,
    z: 10,
    axisLine: { show: false },
    axisTick: { show: false },
    axisLabel: {
      color: t.ink,
      fontSize: 15,
      formatter: signed,
      verticalAlign: "bottom",
      margin: 26,
      backgroundColor: t.pageBg,
      padding: [2, 5],
      borderRadius: 3,
    },
    splitLine: { lineStyle: { color: t.grid, width: 1.5 } },
  },
  series: [
    {
      type: "line",
      coordinateSystem: "polar",
      name: DEVIATION,
      data: points,
      symbol: "circle",
      symbolSize: 9,
      lineStyle: { color: t.palette[0], width: 3 },
      itemStyle: { color: t.palette[0], opacity: 1 },
      z: 5,
    },
  ],
});
