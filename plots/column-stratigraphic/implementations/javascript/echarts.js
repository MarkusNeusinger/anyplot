// anyplot.ai
// column-stratigraphic: Stratigraphic Column with Lithology Patterns
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;
const theme = window.ANYPLOT_THEME;

// Theme-adaptive chrome
const INK = t.ink; // primary text
const INK_SOFT = t.inkSoft; // secondary text
const GRID = t.grid; // gridlines
// Decal (lithology symbol) ink — texture flips with theme so the FGDC-style
// hatch stays legible on the saturated Imprint fills on both surfaces.
const DECAL_INK = theme === "dark" ? "rgba(240,239,232,0.82)" : "rgba(26,26,23,0.80)";

// Constants
// FGDC/USGS-style symbols: dots = sandstone, dashes = shale, brick = limestone,
// diagonal = siltstone, pebbles = conglomerate, fine laminae = mudstone.
const DECALS = {
  dots: { symbol: "circle", color: DECAL_INK, symbolSize: 0.4, dashArrayX: [6, 6], dashArrayY: [6, 6] },
  hdash: { symbol: "rect", color: DECAL_INK, symbolSize: 0.85, dashArrayX: [26, 16], dashArrayY: [6, 20] },
  brick: {
    symbol: "rect",
    color: DECAL_INK,
    symbolSize: 0.9,
    dashArrayX: [[16, 5], [16, 5]],
    dashArrayY: [11, 5],
    maxTileWidth: 40,
    maxTileHeight: 32,
  },
  diagonal: { symbol: "line", color: DECAL_INK, dashArrayX: [1, 0], dashArrayY: [3, 8], rotation: Math.PI / 5 },
  pebbles: { symbol: "circle", color: DECAL_INK, symbolSize: 0.62, dashArrayX: [24, 18], dashArrayY: [22, 18] },
  fline: { symbol: "rect", color: DECAL_INK, symbolSize: 0.7, dashArrayX: [44, 0], dashArrayY: [3, 12] },
};
const DECAL_ORDER = Object.keys(DECALS);
// Standard symbol per rock type; an unknown rock type takes the next free symbol.
const SYMBOL_OF = {
  Sandstone: "dots",
  Shale: "hdash",
  Limestone: "brick",
  Siltstone: "diagonal",
  Conglomerate: "pebbles",
  Mudstone: "fline",
};
const BAR_WIDTH = 300; // chart px; column width (final PNG is 2×)

// Columns: set these to your data's column names
const TOP = "Top (m)"; // role: top
const BOTTOM = "Bottom (m)"; // role: bottom
const LITHOLOGY = "Lithology"; // role: lithology
const FORMATION = "Formation"; // role: formation
const AGE = "Age"; // role: age

// Data: replace this block with your own layers, one object per row (depth increasing downward)
const data = [
  { [TOP]: 0, [BOTTOM]: 42, [LITHOLOGY]: "Sandstone", [FORMATION]: "Fernhollow Fm", [AGE]: "Paleocene" },
  { [TOP]: 42, [BOTTOM]: 108, [LITHOLOGY]: "Shale", [FORMATION]: "Blackreed Shale", [AGE]: "Late Cretaceous" },
  { [TOP]: 108, [BOTTOM]: 152, [LITHOLOGY]: "Limestone", [FORMATION]: "Pearlcliff Fm", [AGE]: "Late Cretaceous" },
  { [TOP]: 152, [BOTTOM]: 205, [LITHOLOGY]: "Shale", [FORMATION]: "Duskwater Shale", [AGE]: "Late Cretaceous" },
  { [TOP]: 205, [BOTTOM]: 246, [LITHOLOGY]: "Sandstone", [FORMATION]: "Bramblegate Fm", [AGE]: "Late Cretaceous" },
  { [TOP]: 246, [BOTTOM]: 318, [LITHOLOGY]: "Shale", [FORMATION]: "Sootfield Shale", [AGE]: "Early Cretaceous" },
  { [TOP]: 318, [BOTTOM]: 352, [LITHOLOGY]: "Conglomerate", [FORMATION]: "Cobblerun Cgl.", [AGE]: "Early Cretaceous" },
  { [TOP]: 352, [BOTTOM]: 418, [LITHOLOGY]: "Mudstone", [FORMATION]: "Mudlark Fm", [AGE]: "Late Jurassic" },
  { [TOP]: 418, [BOTTOM]: 470, [LITHOLOGY]: "Sandstone", [FORMATION]: "Ochre Bend Fm", [AGE]: "Late Jurassic" },
];

// Plot: reads only data and the constants above
const lithologies = [...new Set(data.map((d) => d[LITHOLOGY]))];
const maxDepth = Math.max(...data.map((d) => d[BOTTOM]));
// Palette in Imprint order; the semantic-red slot (index 4) is skipped for these neutral earth categories.
const fills = t.palette.filter((_, i) => i !== 4);
const styleOf = (name) => {
  const i = lithologies.indexOf(name);
  return {
    color: fills[i % fills.length],
    decal: DECALS[SYMBOL_OF[name] ?? DECAL_ORDER[i % DECAL_ORDER.length]],
  };
};

// One stacked bar series per layer — decal + color carry the lithology; the
// solid INK border draws the layer boundary lines.
const barSeries = data.map((d) => ({
  name: d[LITHOLOGY],
  type: "bar",
  stack: "section",
  barWidth: BAR_WIDTH,
  data: [d[BOTTOM] - d[TOP]],
  itemStyle: {
    color: styleOf(d[LITHOLOGY]).color,
    decal: styleOf(d[LITHOLOGY]).decal,
    borderColor: INK,
    borderWidth: 2,
  },
  emphasis: { disabled: true },
  tooltip: {
    trigger: "item",
    formatter: () =>
      `<b>${d[FORMATION]}</b><br/>${d[LITHOLOGY]} · ${d[AGE]}<br/>${d[TOP]}–${d[BOTTOM]} m (${d[BOTTOM] - d[TOP]} m thick)`,
  },
}));

// Label overlay: a custom series in the same grid draws the formation
// (right of column) and age/period (left of column) for each layer.
function renderLabels(params, api) {
  const d = data[params.dataIndex];
  const mid = (d[TOP] + d[BOTTOM]) / 2;
  const center = api.coord([0, mid]); // [centerX_px, y_px] for the single category
  const cx = center[0];
  const cy = center[1];
  const half = BAR_WIDTH / 2;

  const formation = {
    type: "text",
    style: {
      text: d[FORMATION],
      x: cx + half + 20,
      y: cy - 11,
      textAlign: "left",
      textVerticalAlign: "middle",
      fill: INK,
      fontSize: 17,
      fontWeight: "bold",
    },
  };
  const lithology = {
    type: "text",
    style: {
      text: d[LITHOLOGY],
      x: cx + half + 20,
      y: cy + 12,
      textAlign: "left",
      textVerticalAlign: "middle",
      fill: INK_SOFT,
      fontSize: 14,
    },
  };
  const age = {
    type: "text",
    style: {
      text: d[AGE],
      x: cx - half - 20,
      y: cy,
      textAlign: "right",
      textVerticalAlign: "middle",
      fill: INK_SOFT,
      fontSize: 15,
    },
  };
  return { type: "group", children: [age, formation, lithology] };
}

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  color: t.palette,
  tooltip: { trigger: "item", confine: true },
  title: {
    text: "column-stratigraphic · javascript · echarts · anyplot.ai",
    left: "center",
    top: 14,
    textStyle: { color: INK, fontSize: 22, fontWeight: "bold" },
  },
  legend: {
    data: lithologies,
    bottom: 16,
    textStyle: { color: INK_SOFT, fontSize: 15 },
    itemWidth: 34,
    itemHeight: 18,
    itemGap: 28,
    selectedMode: false, // legend is a key only; every layer keeps its depth
  },
  grid: { left: 96, right: 40, top: 78, bottom: 78 },
  xAxis: {
    type: "category",
    data: ["Section"],
    show: false,
  },
  yAxis: {
    type: "value",
    name: "Depth (m)",
    nameLocation: "middle",
    nameGap: 58,
    nameTextStyle: { color: INK, fontSize: 16, fontWeight: "bold" },
    min: 0,
    max: maxDepth,
    inverse: true,
    interval: 50,
    axisLine: { lineStyle: { color: INK_SOFT } },
    axisTick: { lineStyle: { color: INK_SOFT } },
    axisLabel: { color: INK_SOFT, fontSize: 14 },
    splitLine: { lineStyle: { color: GRID } },
  },
  series: [
    ...barSeries,
    {
      name: "labels",
      type: "custom",
      renderItem: renderLabels,
      data: data.map((d) => [(d[TOP] + d[BOTTOM]) / 2]),
      silent: true,
      z: 10,
      tooltip: { show: false },
    },
  ],
});
