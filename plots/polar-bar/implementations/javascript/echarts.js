// anyplot.ai
// polar-bar: Polar Bar Chart (Wind Rose)
// Library: echarts 6.1.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-05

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

// barMinHeight reserves a visible radial band for thin stack segments so the
// calm-direction wind-speed colors stay distinguishable near the center.
const series = bins.map((bin, binIndex) => ({
  itemStyle: { color: t.palette[binIndex] },
  name: bin,
  type: "bar",
  coordinateSystem: "polar",
  stack: "wind",
  barMinHeight: 5,
  data: directions.map((dir) => valueOf(dir, bin)),
}));

// Subtle amber corridor behind the prevailing sector (the tallest stack and
// its two neighbours), drawn as a custom polar series so it sits underneath
// the stacked bars (markArea does not support the polar coordinate system).
// api.coord() applies the same angle/radius transform as the bars, so the
// wedge lines up with the category bands.
const peak = totals.indexOf(Math.max(...totals));
const sectorStart = peak - 1.5;
const sectorEnd = peak + 0.5;
const arcSamples = 24;
const highlightSector = {
  // No `name`: keeps this annotation series out of the legend.
  type: "custom",
  coordinateSystem: "polar",
  silent: true,
  renderItem: (_params, api) => {
    const points = [api.coord([0, sectorStart])];
    for (let i = 0; i <= arcSamples; i += 1) {
      const angle = sectorStart + ((sectorEnd - sectorStart) * i) / arcSamples;
      points.push(api.coord([radiusMax, angle]));
    }
    return { type: "polygon", shape: { points }, style: { fill: t.amber, opacity: 0.12 } };
  },
  data: [0],
};

chart.setOption({
  animation: false,
  color: t.palette,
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
  polar: { center: ["50%", "54%"], radius: "62%" },
  angleAxis: {
    type: "category",
    data: directions,
    startAngle: 90,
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
    axisLabel: { color: t.inkSoft, fontSize: 13 },
    axisLine: { show: false },
    splitLine: { lineStyle: { color: t.grid } },
  },
  series: [highlightSector, ...series],
});
