// anyplot.ai
// windrose-basic: Wind Rose Chart
// Library: echarts 6.1.0 | JavaScript 22.23.1
// Quality: pending | Created: 2026-08-05

//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const DIRECTION = "Wind direction"; // role: direction
const SPEED = "Wind speed (m/s)"; // role: speed
const FREQUENCY = "Frequency (%)"; // role: frequency

// Data: one year of hourly wind observations from a coastal weather station,
// binned into 16 compass sectors and 5 speed classes; one record per bin
const compass = [
  "N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE",
  "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW",
];
const speedClasses = ["0-3", "3-6", "6-9", "9-12", "12+"];
// Relative direction frequency: prevailing wind out of the SW quadrant,
// with a calmer secondary lobe out of the N.
const directionWeight = [
  6.0, 3.2, 2.0, 1.8, 2.4, 2.6, 3.4, 4.6,
  6.8, 9.5, 13.0, 12.4, 10.2, 7.0, 4.4, 3.4,
];
const totalWeight = directionWeight.reduce((a, b) => a + b, 0);
const maxWeight = Math.max(...directionWeight);
const data = compass.flatMap((direction, i) => {
  const pct = (directionWeight[i] / totalWeight) * 100;
  // Speed mix shifts toward the higher bins as the direction strengthens
  const strength = directionWeight[i] / maxWeight;
  const raw = [0.42, 0.28, 0.16, 0.09, 0.05].map((base, k) => base + (strength - 0.5) * k * 0.03);
  const sum = raw.reduce((a, b) => a + b, 0);
  return speedClasses.map((speed, k) => ({
    [DIRECTION]: direction,
    [SPEED]: speed,
    [FREQUENCY]: Number(((pct * raw[k]) / sum).toFixed(2)),
  }));
});

// Plot: reads only data and the constants above
const directions = [...new Set(data.map((d) => d[DIRECTION]))];
const speeds = [...new Set(data.map((d) => d[SPEED]))];
const totals = directions.map((dir) =>
  data.filter((d) => d[DIRECTION] === dir).reduce((a, d) => a + d[FREQUENCY], 0)
);
const dominantDirection = directions[totals.indexOf(Math.max(...totals))];

// Imprint sequential ramp (marks stops), sampled evenly across the speed classes
const rampAt = (stops, x) => {
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: "windrose-basic · javascript · echarts · anyplot.ai",
    left: "center",
    top: 20,
    textStyle: { color: t.ink, fontSize: 26, fontWeight: "bold" },
  },
  legend: {
    bottom: 20,
    left: "center",
    data: speeds.map((label) => `${label} m/s`),
    textStyle: { color: t.inkSoft, fontSize: 15 },
    itemWidth: 18,
    itemHeight: 14,
  },
  polar: { center: ["50%", "52%"], radius: "62%" },
  angleAxis: {
    type: "category",
    data: directions,
    // boundaryGap centers each category within its sector, so the start
    // angle is offset by half a sector width to land N exactly at top.
    startAngle: 90 + 180 / directions.length,
    clockwise: true,
    axisLabel: {
      color: t.inkSoft,
      fontSize: 14,
      formatter: (value) => (value === dominantDirection ? `{bold|${value}}` : value),
      rich: { bold: { color: t.ink, fontWeight: "bold", fontSize: 15 } },
    },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { lineStyle: { color: t.grid } },
  },
  radiusAxis: {
    type: "value",
    splitNumber: 4,
    axisLabel: { color: t.inkSoft, fontSize: 12, formatter: "{value}%" },
    axisLine: { show: false },
    splitLine: { lineStyle: { color: t.grid } },
  },
  series: speeds.map((speed, j) => ({
    name: `${speed} m/s`,
    type: "bar",
    coordinateSystem: "polar",
    stack: "speed",
    barCategoryGap: "20%",
    data: directions.map((dir) => data.find((d) => d[DIRECTION] === dir && d[SPEED] === speed)?.[FREQUENCY] ?? null),
    itemStyle: {
      color: rampAt(t.seqMarks, speeds.length > 1 ? j / (speeds.length - 1) : 0),
      borderColor: t.pageBg,
      borderWidth: 1,
    },
  })),
});
