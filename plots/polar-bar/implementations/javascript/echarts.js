// anyplot.ai
// polar-bar: Polar Bar Chart (Wind Rose)
// Library: echarts 6.1.0 | JavaScript 22.24.0
// Quality: pending | Updated: 2027-01-02

//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const DIRECTION = "Direction"; // role: direction
const SPEED = "Wind speed"; // stacked wind-speed bin
const FREQUENCY = "Hours observed"; // role: frequency

// Data: replace this block with your own records, one object per row
// Wind-rose observations: hourly counts by compass direction and wind-speed
// bin. Prevailing westerlies with a secondary southerly lobe.
const compass = [
  "N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE",
  "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW",
];
const speedBins = ["0-5 kt", "5-10 kt", "10-15 kt", "15-20 kt", "20+ kt"];
const hours = [
  [8, 6, 3, 1, 0], // N
  [6, 5, 2, 1, 0], // NNE
  [5, 4, 2, 1, 0], // NE
  [4, 3, 2, 1, 0], // ENE
  [4, 3, 1, 1, 0], // E
  [3, 3, 1, 1, 0], // ESE
  [4, 3, 2, 1, 0], // SE
  [5, 5, 3, 1, 0], // SSE
  [7, 8, 5, 2, 0], // S
  [9, 11, 9, 4, 1], // SSW
  [11, 15, 15, 8, 3], // SW
  [10, 16, 17, 11, 4], // WSW
  [9, 13, 13, 8, 3], // W
  [6, 9, 8, 5, 2], // WNW
  [5, 6, 5, 3, 1], // NW
  [5, 5, 4, 2, 0], // NNW
];
const data = compass.flatMap((direction, i) =>
  speedBins.map((bin, j) => ({ [DIRECTION]: direction, [SPEED]: bin, [FREQUENCY]: hours[i][j] })),
);

// Plot: reads only data and the constants above
const directions = [...new Set(data.map((d) => d[DIRECTION]))];
const bins = [...new Set(data.map((d) => d[SPEED]))];
const valueOf = (direction, bin) =>
  data.find((d) => d[DIRECTION] === direction && d[SPEED] === bin)?.[FREQUENCY] ?? null;
const totals = directions.map((dir) =>
  bins.reduce((sum, bin) => sum + (valueOf(dir, bin) ?? 0), 0),
);
// Radial limit: the tallest stack rounded up to the next ten
const radiusMax = Math.ceil(Math.max(...totals) / 10) * 10;

const chart = echarts.init(document.getElementById("container"));

// Wind-speed classes are ordered: five steps of the Imprint sequential marks ramp
const rampAt = (stops, v) => {
  const i = Math.max(1, stops.findIndex(([p]) => p >= v));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (v - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};
const binColors = bins.map((_, i) => rampAt(t.seqMarks, bins.length > 1 ? i / (bins.length - 1) : 0));

const series = bins.map((bin, binIndex) => ({
  itemStyle: { color: binColors[binIndex] },
  name: bin,
  type: "bar",
  coordinateSystem: "polar",
  stack: "wind",
  data: directions.map((dir) => valueOf(dir, bin)),
}));

chart.setOption({
  animation: false,
  color: binColors,
  tooltip: {
    trigger: "item",
    formatter: (p) => `${p.name} · ${p.seriesName}<br/>${p["value"]} ${FREQUENCY.toLowerCase()}`,
  },
  backgroundColor: "transparent",
  title: {
    text: "polar-bar · javascript · echarts · anyplot.ai",
    left: "center",
    top: 24,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: 500 },
  },
  legend: {
    bottom: 16,
    left: "center",
    itemWidth: 16,
    itemHeight: 16,
    textStyle: { color: t.ink, fontSize: 15 },
  },
  polar: { center: ["50%", "54%"], radius: "73%" },
  angleAxis: {
    type: "category",
    data: directions,
    // A category axis puts band edges on the compass points; half a band of
    // extra rotation centres N on the 12 o'clock spoke.
    startAngle: 90 + 180 / directions.length,
    clockwise: true,
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { lineStyle: { color: t.grid } },
  },
  radiusAxis: {
    type: "value",
    name: FREQUENCY,
    max: radiusMax,
    nameTextStyle: { color: t.inkSoft, fontSize: 13 },
    // No "0" label under the innermost bars; a page-coloured plate keeps the
    // rim line from striking through the outermost value.
    axisLabel: {
      color: t.inkSoft,
      fontSize: 13,
      showMinLabel: false,
      backgroundColor: t.pageBg,
      padding: [1, 4],
      borderRadius: 3,
    },
    axisLine: { show: false },
    splitLine: { lineStyle: { color: t.grid } },
  },
  series,
});
