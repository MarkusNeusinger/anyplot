// anyplot.ai
// scatter-map-geographic: Scatter Map with Geographic Points
// Library: echarts 6.1.0 | JavaScript 22.24.0
// Quality: pending | Updated: 2026-12-26
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const PLACE = "Place";  // role: label
const LONGITUDE = "Longitude";  // role: x
const LATITUDE = "Latitude";  // role: y
const MAGNITUDE = "Magnitude";  // role: size
const DEPTH = "Focal depth (km)";  // role: value

// Data: replace this block with your own records, one object per row
// (notable earthquake epicenters, illustrative and approximate)
const data = [
  { [PLACE]: "Tohoku, Japan", [LONGITUDE]: 142.37, [LATITUDE]: 38.3, [MAGNITUDE]: 7.8, [DEPTH]: 32 },
  { [PLACE]: "Sumatra, Indonesia", [LONGITUDE]: 95.85, [LATITUDE]: 3.3, [MAGNITUDE]: 8.1, [DEPTH]: 22 },
  { [PLACE]: "Sulawesi, Indonesia", [LONGITUDE]: 119.85, [LATITUDE]: -0.18, [MAGNITUDE]: 6.5, [DEPTH]: 15 },
  { [PLACE]: "Mindanao, Philippines", [LONGITUDE]: 126.6, [LATITUDE]: 6.6, [MAGNITUDE]: 6.9, [DEPTH]: 45 },
  { [PLACE]: "Kanto, Japan", [LONGITUDE]: 139.7, [LATITUDE]: 35.7, [MAGNITUDE]: 5.4, [DEPTH]: 60 },
  { [PLACE]: "Kamchatka, Russia", [LONGITUDE]: 160.0, [LATITUDE]: 53.0, [MAGNITUDE]: 7.2, [DEPTH]: 180 },
  { [PLACE]: "Aleutian Islands, USA", [LONGITUDE]: -176.0, [LATITUDE]: 51.9, [MAGNITUDE]: 6.8, [DEPTH]: 35 },
  { [PLACE]: "Southern Alaska, USA", [LONGITUDE]: -149.9, [LATITUDE]: 61.2, [MAGNITUDE]: 7.1, [DEPTH]: 47 },
  { [PLACE]: "Cascadia, USA", [LONGITUDE]: -124.0, [LATITUDE]: 44.0, [MAGNITUDE]: 5.9, [DEPTH]: 20 },
  { [PLACE]: "Baja California, Mexico", [LONGITUDE]: -115.3, [LATITUDE]: 32.3, [MAGNITUDE]: 6.4, [DEPTH]: 10 },
  { [PLACE]: "Michoacan, Mexico", [LONGITUDE]: -102.5, [LATITUDE]: 18.4, [MAGNITUDE]: 7.4, [DEPTH]: 24 },
  { [PLACE]: "Guatemala", [LONGITUDE]: -90.5, [LATITUDE]: 14.6, [MAGNITUDE]: 6.2, [DEPTH]: 65 },
  { [PLACE]: "Managua, Nicaragua", [LONGITUDE]: -86.2, [LATITUDE]: 12.1, [MAGNITUDE]: 5.8, [DEPTH]: 40 },
  { [PLACE]: "Valparaiso, Chile", [LONGITUDE]: -71.6, [LATITUDE]: -33.0, [MAGNITUDE]: 8.2, [DEPTH]: 28 },
  { [PLACE]: "Concepcion, Chile", [LONGITUDE]: -73.0, [LATITUDE]: -36.8, [MAGNITUDE]: 8.8, [DEPTH]: 35 },
  { [PLACE]: "Arequipa, Peru", [LONGITUDE]: -71.5, [LATITUDE]: -16.4, [MAGNITUDE]: 7.0, [DEPTH]: 55 },
  { [PLACE]: "Bogota, Colombia", [LONGITUDE]: -74.1, [LATITUDE]: 4.6, [MAGNITUDE]: 5.5, [DEPTH]: 150 },
  { [PLACE]: "Ecuador Coast", [LONGITUDE]: -80.0, [LATITUDE]: -1.0, [MAGNITUDE]: 6.7, [DEPTH]: 20 },
  { [PLACE]: "Reykjanes, Iceland", [LONGITUDE]: -22.5, [LATITUDE]: 63.9, [MAGNITUDE]: 5.2, [DEPTH]: 8 },
  { [PLACE]: "Azores", [LONGITUDE]: -25.7, [LATITUDE]: 37.7, [MAGNITUDE]: 5.6, [DEPTH]: 12 },
  { [PLACE]: "L'Aquila, Italy", [LONGITUDE]: 13.4, [LATITUDE]: 42.35, [MAGNITUDE]: 6.3, [DEPTH]: 9 },
  { [PLACE]: "Izmir, Turkey", [LONGITUDE]: 27.1, [LATITUDE]: 38.4, [MAGNITUDE]: 6.9, [DEPTH]: 17 },
  { [PLACE]: "Athens, Greece", [LONGITUDE]: 23.7, [LATITUDE]: 37.98, [MAGNITUDE]: 5.9, [DEPTH]: 14 },
  { [PLACE]: "Tehran, Iran", [LONGITUDE]: 51.4, [LATITUDE]: 35.7, [MAGNITUDE]: 6.1, [DEPTH]: 25 },
  { [PLACE]: "Kashmir, Pakistan", [LONGITUDE]: 73.5, [LATITUDE]: 34.5, [MAGNITUDE]: 7.6, [DEPTH]: 26 },
  { [PLACE]: "Gorkha, Nepal", [LONGITUDE]: 84.7, [LATITUDE]: 28.2, [MAGNITUDE]: 7.8, [DEPTH]: 15 },
  { [PLACE]: "Assam, India", [LONGITUDE]: 92.9, [LATITUDE]: 26.2, [MAGNITUDE]: 6.4, [DEPTH]: 34 },
  { [PLACE]: "Sichuan, China", [LONGITUDE]: 103.4, [LATITUDE]: 31.0, [MAGNITUDE]: 7.9, [DEPTH]: 19 },
  { [PLACE]: "Taiwan Strait", [LONGITUDE]: 121.5, [LATITUDE]: 23.9, [MAGNITUDE]: 6.6, [DEPTH]: 12 },
  { [PLACE]: "Ryukyu Islands, Japan", [LONGITUDE]: 128.2, [LATITUDE]: 26.5, [MAGNITUDE]: 6.0, [DEPTH]: 130 },
  { [PLACE]: "Vanuatu", [LONGITUDE]: 167.8, [LATITUDE]: -17.7, [MAGNITUDE]: 7.3, [DEPTH]: 42 },
  { [PLACE]: "Tonga Trench", [LONGITUDE]: -173.0, [LATITUDE]: -21.1, [MAGNITUDE]: 7.9, [DEPTH]: 205 },
  { [PLACE]: "Fiji", [LONGITUDE]: 178.0, [LATITUDE]: -18.0, [MAGNITUDE]: 6.5, [DEPTH]: 400 },
  { [PLACE]: "North Island, New Zealand", [LONGITUDE]: 176.2, [LATITUDE]: -38.7, [MAGNITUDE]: 6.3, [DEPTH]: 30 },
  { [PLACE]: "South Island, New Zealand", [LONGITUDE]: 172.6, [LATITUDE]: -43.5, [MAGNITUDE]: 7.1, [DEPTH]: 15 },
  { [PLACE]: "Papua New Guinea", [LONGITUDE]: 147.2, [LATITUDE]: -6.7, [MAGNITUDE]: 7.0, [DEPTH]: 90 },
  { [PLACE]: "East Africa Rift, Tanzania", [LONGITUDE]: 35.6, [LATITUDE]: -6.2, [MAGNITUDE]: 5.7, [DEPTH]: 18 },
  { [PLACE]: "Algiers, Algeria", [LONGITUDE]: 3.0, [LATITUDE]: 36.7, [MAGNITUDE]: 6.0, [DEPTH]: 10 },
  { [PLACE]: "Cape Town Margin, S. Africa", [LONGITUDE]: 20.0, [LATITUDE]: -33.0, [MAGNITUDE]: 4.8, [DEPTH]: 8 },
  { [PLACE]: "Sea of Okhotsk", [LONGITUDE]: 148.0, [LATITUDE]: 54.0, [MAGNITUDE]: 6.8, [DEPTH]: 580 },
  { [PLACE]: "Bonin Islands, Japan", [LONGITUDE]: 140.5, [LATITUDE]: 27.0, [MAGNITUDE]: 6.2, [DEPTH]: 470 },
];

// --- Basemap: simplified continent silhouettes (rough, low-vertex trace --
// geographic context only, not a precise survey boundary). Rendered as
// unprojected (equirectangular / plate carrée) lon/lat on the chart's own
// value axes rather than a Natural Earth/Robinson or Mercator projection:
// ECharts has no bundled world GeoJSON to register, and reprojecting the
// data points to match a curved projection without fetching one would need
// an extra library. Equirectangular is an accepted world-map tradeoff. -----
const NORTH_AMERICA = [
  [-168, 66], [-155, 71], [-140, 70], [-125, 55], [-124, 46], [-120, 34],
  [-110, 23], [-105, 20], [-97, 16], [-92, 14.5], [-88, 13], [-86, 11], [-83, 8.5],
  [-79, 8], [-83, 10], [-88, 16], [-87, 21], [-91, 19], [-97, 22], [-97, 27],
  [-90, 29], [-84, 30], [-82, 27], [-80, 25], [-76, 35], [-70, 41], [-66, 44],
  [-60, 47], [-55, 51], [-65, 60], [-80, 63], [-100, 70], [-120, 72], [-140, 70],
  [-155, 71], [-168, 66],
];
const SOUTH_AMERICA = [
  [-79, 9], [-77, 1], [-80, -4], [-81, -14], [-75, -19], [-70, -30],
  [-71, -40], [-73, -50], [-68, -55], [-64, -52], [-58, -38], [-48, -25],
  [-35, -8], [-48, 3], [-60, 6], [-72, 8], [-79, 9],
];
const AFRICA = [
  [-17, 15], [-16, 21], [-9, 32], [0, 37], [10, 37], [20, 32], [32, 31],
  [35, 27], [43, 13], [51, 12], [45, 0], [40, -12], [35, -20], [33, -27],
  [27, -33], [18, -35], [13, -23], [12, -6], [9, 4], [-5, 5], [-11, 7], [-17, 15],
];
const EURASIA = [
  [-9, 37], [-9, 44], [-5, 48], [3, 51], [8, 58], [25, 70], [40, 68],
  [60, 72], [90, 76], [130, 76], [170, 67], [160, 55], [142, 45], [130, 35],
  [122, 31], [108, 10], [100, 6], [95, 16], [88, 22], [80, 9], [73, 20],
  [65, 25], [55, 26], [48, 14], [38, 10], [35, 15], [35, 32], [27, 36],
  [23, 37], [12, 38], [-5, 36], [-9, 37],
];
const AUSTRALIA = [
  [113, -22], [114, -30], [121, -34], [130, -32], [137, -35], [141, -38],
  [147, -38], [150, -37], [153, -28], [145, -17], [142, -11], [136, -12],
  [130, -12], [124, -15], [113, -22],
];
const GREENLAND = [[-73, 78], [-60, 82], [-30, 83], [-20, 75], [-22, 70], [-40, 62], [-50, 62], [-56, 70], [-73, 78]];
const BRITAIN = [[-5, 50], [1, 51], [2, 53], [-2, 57], [-3, 59], [-6, 58], [-5, 55], [-3, 54], [-5, 50]];
const JAPAN = [[130, 31], [132, 34], [136, 35], [140, 38], [142, 40], [141, 43], [145, 44], [141, 45], [139, 40], [136, 36], [131, 34], [130, 31]];
const SUMATRA = [[95, 5], [98, 4], [104, -1], [106, -6], [102, -4], [97, 0], [95, 5]];
const BORNEO = [[109, 1], [113, 4], [117, 7], [119, 1], [116, -4], [110, -3], [109, 1]];
const NEW_GUINEA = [[131, -1], [138, -2], [145, -5], [150, -10], [143, -9], [138, -8], [132, -4], [131, -1]];
const NEW_ZEALAND = [[172, -34], [178, -38], [175, -41], [172, -41], [174, -36], [172, -34]];
const NEW_ZEALAND_S = [[172, -41], [174, -42], [171, -45], [167, -46], [168, -44], [172, -41]];
const MADAGASCAR = [[44, -25], [47, -25], [50, -15], [49, -12], [44, -17], [44, -25]];
const ICELAND = [[-24, 65.5], [-22, 66.4], [-16, 66.5], [-13.5, 65], [-18, 63.4], [-22.5, 63.8], [-24, 65.5]];
const LUZON = [[120, 18], [122, 18.5], [122, 14], [124, 13], [121, 13.5], [120, 16], [120, 18]];
const VISAYAS = [[122, 11], [125, 12.5], [125.5, 10], [123, 9.5], [122, 11]];
const MINDANAO = [[122, 7.5], [125, 9.5], [126.6, 8.5], [126.8, 6], [125.5, 5.8], [124, 6.8], [122, 7.5]];
const TAIWAN = [[120.2, 23], [121, 25.2], [122, 24.5], [120.9, 22], [120.2, 23]];
const CONTINENTS = [NORTH_AMERICA, SOUTH_AMERICA, AFRICA, EURASIA, AUSTRALIA, GREENLAND, BRITAIN, JAPAN, SUMATRA, BORNEO, NEW_GUINEA, NEW_ZEALAND, NEW_ZEALAND_S, MADAGASCAR, ICELAND, LUZON, VISAYAS, MINDANAO, TAIWAN];

// Fills+outlines one continent polygon; coordinates are projected through the
// chart's own lon/lat value axes via api.coord (cartesian2d custom series --
// ECharts has no bundled world GeoJSON to register, so the basemap is drawn
// as ordinary shapes on the same axes the data points use).
function makeLandRenderer(coords) {
  return function renderLand(params, api) {
    const points = coords.map(([lon, lat]) => api.coord([lon, lat]));
    return {
      type: "polygon",
      shape: { points },
      style: { fill: t.grid, stroke: t.inkSoft, lineWidth: 1, opacity: 0.5 },
      silent: true,
    };
  };
}

// Imprint marks ramp: [position, hex] stops sampled at 256 even steps
const rampAt = (stops, v) => {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};
const even = (stops) => Array.from({ length: 256 }, (_, k) => rampAt(stops, k / 255));

const MAGS = data.map((d) => d[MAGNITUDE]);
const DEPTHS = data.map((d) => d[DEPTH]);
const MAG_MIN = Math.min(...MAGS);
const MAG_MAX = Math.max(...MAGS);
const DEPTH_MIN = Math.min(...DEPTHS);
const DEPTH_MAX = Math.max(...DEPTHS);
const SIZE_MIN = 12;
const SIZE_MAX = 38;

// Magnitude is already a log-scaled quantity (each unit ~31x the energy), so
// point diameter scales linearly with magnitude rather than sqrt(value).
function magSize(mag) {
  const ratio = (mag - MAG_MIN) / (MAG_MAX - MAG_MIN);
  return SIZE_MIN + ratio * (SIZE_MAX - SIZE_MIN);
}

const GRID = { left: 90, top: 140, width: 1300, height: 700 };
const LON_RANGE = [-180, 180];
const LAT_RANGE = [-60, 80];

// --- Init ---------------------------------------------------------------
const chart = echarts.init(document.getElementById("container"));

// --- Magnitude size-key legend (fixed screen-space graphic) -----------------
const MAG_LEGEND_VALUES = [5, 6, 7, 8];
const LEGEND_X = 1500;
const legendGraphics = [
  {
    type: "text",
    left: LEGEND_X - 34,
    top: 500,
    style: { text: "Magnitude", fill: t.inkSoft, fontSize: 13, fontWeight: 500 },
  },
];
let cy = 528;
for (const mag of MAG_LEGEND_VALUES) {
  const r = magSize(mag) / 2;
  cy += r;
  legendGraphics.push({
    type: "circle",
    shape: { cx: LEGEND_X, cy, r },
    style: { fill: "none", stroke: t.inkSoft, lineWidth: 1.5 },
  });
  legendGraphics.push({
    type: "text",
    left: LEGEND_X + r + 14,
    top: cy - 7,
    style: { text: `M${mag}`, fill: t.inkSoft, fontSize: 13 },
  });
  cy += r + 16;
}

// --- Option -----------------------------------------------------------------
const title = "Global Earthquakes · scatter-map-geographic · javascript · echarts · anyplot.ai";

chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: title,
    left: "center",
    top: 24,
    textStyle: { color: t.ink, fontSize: 19, fontWeight: 500 },
  },
  tooltip: {
    trigger: "item",
    formatter: (p) =>
      `${p.data.name}<br/>M${p.data.value[3].toFixed(1)} · depth ${p.data.value[2]} km`,
  },
  visualMap: {
    type: "continuous",
    dimension: 2,
    seriesIndex: CONTINENTS.length,
    min: DEPTH_MIN,
    max: DEPTH_MAX,
    orient: "vertical",
    right: 40,
    top: 140,
    itemHeight: 260,
    calculable: false,
    text: [`Deep (${DEPTH_MAX} km)`, `Shallow (${DEPTH_MIN} km)`],
    textStyle: { color: t.inkSoft, fontSize: 13 },
    inRange: { color: even(t.seqMarks) },
  },
  grid: GRID,
  dataZoom: [
    { type: "inside", xAxisIndex: 0, filterMode: "none" },
    { type: "inside", yAxisIndex: 0, filterMode: "none" },
  ],
  xAxis: {
    type: "value",
    name: LONGITUDE,
    nameLocation: "middle",
    nameGap: 34,
    nameTextStyle: { color: t.inkSoft, fontSize: 14 },
    min: LON_RANGE[0],
    max: LON_RANGE[1],
    interval: 30,
    axisLabel: {
      color: t.inkSoft,
      fontSize: 12,
      formatter: (v) => `${Math.abs(v)}°${v < 0 ? "W" : v > 0 ? "E" : ""}`,
    },
    axisLine: { onZero: false, lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { lineStyle: { color: t.grid } },
  },
  yAxis: {
    type: "value",
    name: LATITUDE,
    nameTextStyle: { color: t.inkSoft, fontSize: 14 },
    min: LAT_RANGE[0],
    max: LAT_RANGE[1],
    interval: 30,
    axisLabel: {
      color: t.inkSoft,
      fontSize: 12,
      formatter: (v) => `${Math.abs(v)}°${v < 0 ? "S" : v > 0 ? "N" : ""}`,
    },
    axisLine: { onZero: false, lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { lineStyle: { color: t.grid } },
  },
  graphic: legendGraphics,
  series: [
    ...CONTINENTS.map((coords, i) => ({
      name: `Basemap ${i}`,
      type: "custom",
      coordinateSystem: "cartesian2d",
      renderItem: makeLandRenderer(coords),
      data: [[0, 0]],
      silent: true,
      tooltip: { show: false },
      z: 0,
    })),
    {
      name: "Earthquakes",
      type: "scatter",
      data: data.map((d) => ({
        name: d[PLACE],
        value: [d[LONGITUDE], d[LATITUDE], d[DEPTH], d[MAGNITUDE]],
      })),
      symbolSize: (val) => magSize(val[3]),
      itemStyle: { opacity: 1, borderColor: t.pageBg, borderWidth: 1 },
      emphasis: { itemStyle: { opacity: 1 } },
      z: 2,
    },
  ],
});
