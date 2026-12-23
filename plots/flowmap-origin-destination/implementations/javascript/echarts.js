// anyplot.ai
// flowmap-origin-destination: Origin-Destination Flow Map
// Library: echarts 6.1.0 | JavaScript 22.24.0
// Quality: pending | Updated: 2026-12-23

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const ORIGIN = "origin_name";  // role: label
const DEST = "dest_name";  // role: label
const ORIGIN_LAT = "origin_lat";  // role: y
const ORIGIN_LON = "origin_lon";  // role: x
const DEST_LAT = "dest_lat";  // role: y
const DEST_LON = "dest_lon";  // role: x
const FLOW = "flow_kteu";  // role: value

// Data: container-shipping corridors, annual volume in thousand TEU
const PORT_XY = {
  Shanghai: [121.47, 31.23],
  Singapore: [103.82, 1.35],
  Busan: [129.04, 35.1],
  "Jebel Ali": [55.02, 25.02],
  Mumbai: [72.93, 18.95],
  Colombo: [79.85, 6.93],
  Rotterdam: [4.48, 51.95],
  Hamburg: [9.97, 53.55],
  Piraeus: [23.63, 37.94],
  "Los Angeles": [-118.22, 33.75],
  "New York": [-74.03, 40.7],
  Santos: [-46.33, -23.96],
  Durban: [31.02, -29.87],
  Sydney: [151.2, -33.87],
};
const FLOWS = [
  ["Shanghai", "Los Angeles", 3800],
  ["Shanghai", "Rotterdam", 3200],
  ["Shanghai", "Singapore", 2600],
  ["Shanghai", "Busan", 1400],
  ["Shanghai", "Durban", 800],
  ["Singapore", "Rotterdam", 2400],
  ["Singapore", "Jebel Ali", 1800],
  ["Singapore", "Mumbai", 1500],
  ["Singapore", "Colombo", 900],
  ["Singapore", "Sydney", 1100],
  ["Busan", "Los Angeles", 2000],
  ["Busan", "Rotterdam", 1300],
  ["Jebel Ali", "Rotterdam", 1600],
  ["Jebel Ali", "Mumbai", 1200],
  ["Jebel Ali", "Durban", 700],
  ["Jebel Ali", "Sydney", 750],
  ["Mumbai", "Rotterdam", 1100],
  ["Mumbai", "Colombo", 600],
  ["Colombo", "Rotterdam", 800],
  ["Rotterdam", "New York", 2100],
  ["Hamburg", "New York", 1300],
  ["Piraeus", "Santos", 900],
  ["New York", "Santos", 1000],
  ["Los Angeles", "New York", 1500],
];
const data = FLOWS.map(([o, d, teu]) => ({
  [ORIGIN]: o,
  [DEST]: d,
  [ORIGIN_LON]: PORT_XY[o][0],
  [ORIGIN_LAT]: PORT_XY[o][1],
  [DEST_LON]: PORT_XY[d][0],
  [DEST_LAT]: PORT_XY[d][1],
  [FLOW]: teu,
}));

// Plot: reads only data and the constants above
const maxFlow = Math.max(...data.map((d) => d[FLOW]).filter((v) => v != null));

// Ports are the distinct endpoints of the flows; throughput = flow in + out
const ports = new Map();
for (const d of data) {
  for (const [name, lon, lat] of [
    [d[ORIGIN], d[ORIGIN_LON], d[ORIGIN_LAT]],
    [d[DEST], d[DEST_LON], d[DEST_LAT]],
  ]) {
    const p = ports.get(name) || { name, lon, lat, volume: 0 };
    p.volume += d[FLOW];
    ports.set(name, p);
  }
}
const maxThroughput = Math.max(...[...ports.values()].map((p) => p.volume));

// Label side per port keeps neighbours (Shanghai/Busan, Rotterdam/Hamburg) apart
const LABEL_SIDE = {
  Shanghai: "left",
  Busan: "right",
  Colombo: "left",
  Mumbai: "top",
  Rotterdam: "left",
  Hamburg: "right",
  "New York": "top",
};

// Hand-simplified continent silhouettes (lon/lat vertex lists) so the arcs
// read against a basemap — no bundled world GeoJSON or network fetch is
// available to this offline browser runtime, so coastlines are coarse,
// low-vertex approximations rather than authoritative boundary data.
const NORTH_AMERICA = [
  [-165, 68], [-140, 70], [-120, 68], [-125, 55], [-124, 40], [-120.6, 34.5],
  [-117.2, 32.6], [-105, 20], [-95, 15], [-85, 10], [-80, 8], [-77, 9],
  [-82, 20], [-80, 30], [-75, 36], [-70, 42], [-65, 45], [-60, 50], [-70, 58],
  [-90, 65], [-110, 70], [-140, 72], [-165, 68],
];
const SOUTH_AMERICA = [
  [-77, 9], [-80, 2], [-81, -4], [-80, -14], [-75, -18], [-70, -25],
  [-71, -35], [-73, -45], [-68, -54], [-64, -52], [-58, -38], [-54, -34],
  [-48.5, -26], [-45, -23.5], [-41, -22], [-39, -13], [-35, -8], [-40, -3],
  [-50, 0], [-60, 6], [-70, 10], [-77, 9],
];
const EURASIA = [
  [-9, 43], [-9, 37], [-6, 36], [-1, 37], [3, 42], [7, 44], [12, 44],
  [14, 41], [16, 38], [18, 40], [21, 39], [23, 36.5], [26, 38], [27, 37],
  [30, 36.5], [36, 36], [35, 33], [34, 31], [35, 28], [39, 22], [43, 13],
  [45, 12.8], [52, 16], [57, 19], [59, 22.5], [56.3, 26.2], [55.3, 25.4],
  [54, 24.3], [51.5, 24.2], [51.5, 26], [50, 27], [48, 30], [50, 30],
  [51, 28], [54, 27], [57, 26.5], [61, 25.2], [66, 25], [68, 23.5], [70, 21],
  [72.7, 21], [72.75, 19], [73.3, 17], [75, 12], [77.5, 8], [80, 10],
  [80.3, 13], [82, 17], [87, 21.5], [90, 22], [92, 20], [94, 16], [98, 16],
  [98, 8], [100, 6], [104.2, 1.4], [103, 5], [102, 11], [105, 9], [107, 11],
  [109, 13], [108, 17], [106, 20], [108, 21.5], [111, 21], [114, 22.3],
  [119, 25], [122, 30], [122, 31], [120.5, 36], [122.5, 37], [119, 38],
  [118, 39], [122, 40.5], [125, 39.5], [126, 37], [126.5, 34.5], [129.5, 35.2],
  [129.5, 37], [128, 39], [130, 42.5], [135, 43.5], [140, 48], [141, 52],
  [137, 54], [143, 59], [155, 59], [162, 57], [156, 51], [163, 58],
  [170, 60], [180, 65], [180, 69], [170, 70], [130, 73], [105, 77], [80, 73],
  [60, 70], [45, 68], [33, 70], [25, 71], [19, 70], [13, 68], [5, 62],
  [6, 58], [9, 57.5], [8.5, 55], [8, 54], [4, 52], [3.5, 51.5], [1.5, 51],
  [-2, 48.5], [-4.5, 48.5], [-1.5, 46], [-1.8, 43.4], [-9, 43],
];
const BRITAIN = [
  [-5, 50], [1.5, 51], [1.7, 53], [-0.5, 55], [-2, 57.5], [-3, 58.6],
  [-5.5, 58.5], [-5, 55], [-3, 54], [-4.5, 53], [-5, 51.5], [-5, 50],
];
const JAPAN = [
  [130, 31], [132, 34], [136, 34], [140, 35], [141, 38], [142, 40],
  [141.5, 42], [145, 43.5], [141.5, 45], [140, 41], [139.5, 38], [136.5, 36.5],
  [132, 35.5], [130, 33.5], [130, 31],
];
const SRI_LANKA = [
  [80, 9.8], [81.8, 7.5], [81, 6], [80, 6], [79.7, 7.5], [80, 9.8],
];
const BAFFIN_ISLAND = [
  [-64, 70], [-70, 73], [-78, 72], [-80, 68], [-75, 64], [-68, 63], [-64, 66],
  [-64, 70],
];
const AFRICA = [
  [-17, 15], [-16, 25], [-8, 33], [3, 37], [12, 36], [20, 32], [32, 31],
  [35, 25], [38, 18], [41, 15], [43, 12], [48, 11], [51, 12], [50, 5],
  [45, -1], [40, -14], [35, -22], [33, -28], [27, -33], [18, -34], [13, -22],
  [9, -4], [8, 4], [-5, 6], [-11, 7], [-17, 15],
];
const AUSTRALIA = [
  [113, -22], [114, -30], [121, -34], [130, -32], [138, -35], [142, -38],
  [150, -37], [151.3, -34], [153.2, -28], [145, -16], [142, -11], [136, -12],
  [130, -11], [124, -15], [113, -22],
];
const CONTINENTS = [
  NORTH_AMERICA,
  BAFFIN_ISLAND,
  SOUTH_AMERICA,
  EURASIA,
  BRITAIN,
  JAPAN,
  SRI_LANKA,
  AFRICA,
  AUSTRALIA,
];

function renderLand(coords) {
  return (params, api) => ({
    type: "polygon",
    shape: { points: coords.map((p) => api.coord(p)) },
    style: { fill: t.grid, stroke: t.inkSoft, lineWidth: 1, opacity: 0.55 },
    silent: true,
  });
}

// Line width grows and opacity falls with flow share (thin arcs stay opaque); curveness alternates so
// converging routes into the same hub stay visually separable.
const lineData = data.map((d, i) => {
  const share = d[FLOW] / maxFlow;
  return {
    coords: [
      [d[ORIGIN_LON], d[ORIGIN_LAT]],
      [d[DEST_LON], d[DEST_LAT]],
    ],
    value: d[FLOW],
    lineStyle: {
      width: 1.5 + share * 6,
      opacity: 1 - share * 0.4,
      curveness: 0.15 + (i % 4) * 0.05,
    },
  };
});

const nodeData = [...ports.values()].map((p) => ({
  name: p.name,
  value: [p.lon, p.lat, p.volume],
  label: { position: LABEL_SIDE[p.name] || "bottom" },
}));

// Continuous Imprint ramp (marks stops), sampled at 256 even steps
const rampAt = (stops, v) => {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};
const flowRamp = Array.from({ length: 256 }, (_, k) => rampAt(t.seqMarks, k / 255));

// --- Init --------------------------------------------------------------
const chart = echarts.init(document.getElementById("container"));

// --- Option --------------------------------------------------------------
const title = "Global Trade Flows · flowmap-origin-destination · javascript · echarts · anyplot.ai";
const titleFontSize = Math.round(22 * Math.min(1, 67 / title.length));
const routesSeriesIndex = CONTINENTS.length;

chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  color: [t.palette[0]],
  title: {
    text: title,
    subtext: "Arc width & color scale with annual container volume (thousand TEU) · marker size scales with port throughput",
    left: "center",
    top: 24,
    textStyle: { color: t.ink, fontSize: titleFontSize, fontWeight: 500 },
    subtextStyle: { color: t.inkSoft, fontSize: 15 },
  },
  tooltip: {
    trigger: "item",
    formatter: (p) =>
      p.seriesType === "lines"
        ? `${p.data.value.toLocaleString()}k TEU/yr`
        : `${p.name}: ${p.value[2].toLocaleString()}k TEU/yr throughput`,
  },
  visualMap: {
    type: "continuous",
    min: 0,
    max: maxFlow,
    seriesIndex: routesSeriesIndex,
    calculable: false,
    orient: "horizontal",
    left: "center",
    bottom: 20,
    itemWidth: 16,
    itemHeight: 140,
    text: [`${maxFlow.toLocaleString("en-US")}k TEU`, "0"],
    textStyle: { color: t.inkSoft, fontSize: 13 },
    inRange: { color: flowRamp },
  },
  grid: { left: 110, right: 90, top: 190, bottom: 150, containLabel: true },
  xAxis: {
    type: "value",
    min: -180,
    max: 180,
    interval: 30,
    name: "Longitude",
    nameLocation: "middle",
    nameGap: 40,
    nameTextStyle: { color: t.inkSoft, fontSize: 14 },
    axisLabel: {
      color: t.inkSoft,
      fontSize: 13,
      formatter: (v) => `${Math.abs(v)}°${v > 0 ? "E" : v < 0 ? "W" : ""}`,
    },
    axisLine: { onZero: false, lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: true, lineStyle: { color: t.grid } },
  },
  yAxis: {
    type: "value",
    min: -60,
    max: 80,
    interval: 30,
    name: "Latitude",
    nameLocation: "middle",
    nameGap: 55,
    nameTextStyle: { color: t.inkSoft, fontSize: 14 },
    axisLabel: {
      color: t.inkSoft,
      fontSize: 13,
      formatter: (v) => `${Math.abs(v)}°${v > 0 ? "N" : v < 0 ? "S" : ""}`,
    },
    axisLine: { onZero: false, lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: true, lineStyle: { color: t.grid } },
  },
  series: [
    ...CONTINENTS.map((coords, i) => ({
      name: `Basemap ${i}`,
      type: "custom",
      coordinateSystem: "cartesian2d",
      renderItem: renderLand(coords),
      data: [0],
      silent: true,
      tooltip: { show: false },
      z: 1,
    })),
    {
      name: "Trade routes",
      type: "lines",
      coordinateSystem: "cartesian2d",
      symbol: ["none", "arrow"],
      symbolSize: [0, 9],
      data: lineData,
      z: 2,
    },
    {
      name: "Ports",
      type: "scatter",
      data: nodeData,
      symbolSize: (val) => 14 + Math.sqrt(val[2] / maxThroughput) * 26,
      itemStyle: { color: t.palette[0], opacity: 0.9, borderColor: t.pageBg, borderWidth: 1.5 },
      label: { show: true, formatter: "{b}", color: t.ink, fontSize: 13, fontWeight: 500, textBorderColor: t.pageBg, textBorderWidth: 3 },
      z: 3,
    },
  ],
});
