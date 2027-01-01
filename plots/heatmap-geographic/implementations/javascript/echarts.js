// anyplot.ai
// heatmap-geographic: Geographic Heatmap for Spatial Density
// Library: echarts 6.1.0 | JavaScript 22.24.0
// Quality: pending | Updated: 2026-12-24

const t = window.ANYPLOT_TOKENS;

// Constants: the mapped extent, ticks and the KDE bandwidth (degrees) of this map
const LON_MIN = -122.54, LON_MAX = -122.36, LON_STEP = 0.02;
const LAT_MIN = 37.74, LAT_MAX = 37.81, LAT_STEP = 0.01;
const BANDWIDTH_LON = 0.0025, BANDWIDTH_LAT = 0.0021;
const CELLS_ACROSS = 400; // density cells across the width of the map
const FULL_AT = 30; // % of the peak at which the layer is fully opaque
const MIN_ALPHA = 0.01; // cells fainter than this are not drawn

// Columns: set these to your data's column names
const LONGITUDE = "Longitude"; // role: longitude
const LATITUDE = "Latitude"; // role: latitude
const VISITS = "Visit weight"; // role: value

// Data: synthetic retail-visit pings across San Francisco; replace with your own records
// Fixed-seed LCG (no seeded Math.random in the browser)
function makeLcg(seed) {
  let state = seed >>> 0;
  return function rng() {
    state = (Math.imul(state, 1664525) + 1013904223) >>> 0;
    return state / 4294967296;
  };
}
const rng = makeLcg(42);

function gaussian(mean, std) {
  const u1 = Math.max(rng(), 1e-9);
  const u2 = rng();
  const z = Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
  return mean + z * std;
}

// Neighborhood clusters: center, point count, spread, visit-weight range.
const neighborhoods = [
  { name: "Downtown", lon: -122.4194, lat: 37.7749, n: 700, lonStd: 0.0025, latStd: 0.0021, weightMean: 62, weightStd: 20 },
  { name: "Mission", lon: -122.4090, lat: 37.7599, n: 600, lonStd: 0.0025, latStd: 0.0021, weightMean: 50, weightStd: 18 },
  { name: "Sunset", lon: -122.4862, lat: 37.7599, n: 540, lonStd: 0.0032, latStd: 0.0028, weightMean: 45, weightStd: 15 },
];

const data = [];
neighborhoods.forEach((c) => {
  for (let i = 0; i < c.n; i++) {
    data.push({
      [LONGITUDE]: gaussian(c.lon, c.lonStd),
      [LATITUDE]: gaussian(c.lat, c.latStd),
      [VISITS]: Math.max(5, gaussian(c.weightMean, c.weightStd)),
    });
  }
});

// Plot: reads only data and the constants above
// --- Kernel density on a grid whose cells are as long east-west as north-south ---
const cosLat = Math.cos((((LAT_MIN + LAT_MAX) / 2) * Math.PI) / 180);
const dLon = (LON_MAX - LON_MIN) / CELLS_ACROSS;
const cellsDown = Math.round((LAT_MAX - LAT_MIN) / (dLon * cosLat));
const dLat = (LAT_MAX - LAT_MIN) / cellsDown;
const REACH = 4.5; // kernel reach in bandwidths

const density = new Float64Array(CELLS_ACROSS * cellsDown);
for (const p of data) {
  const lon = p[LONGITUDE], lat = p[LATITUDE], w = p[VISITS];
  if (![lon, lat, w].every(Number.isFinite)) continue;
  const i0 = Math.max(0, Math.floor((lon - REACH * BANDWIDTH_LON - LON_MIN) / dLon));
  const i1 = Math.min(CELLS_ACROSS - 1, Math.floor((lon + REACH * BANDWIDTH_LON - LON_MIN) / dLon));
  const j0 = Math.max(0, Math.floor((lat - REACH * BANDWIDTH_LAT - LAT_MIN) / dLat));
  const j1 = Math.min(cellsDown - 1, Math.floor((lat + REACH * BANDWIDTH_LAT - LAT_MIN) / dLat));
  for (let i = i0; i <= i1; i++) {
    const zx = (LON_MIN + (i + 0.5) * dLon - lon) / BANDWIDTH_LON;
    for (let j = j0; j <= j1; j++) {
      const zy = (LAT_MIN + (j + 0.5) * dLat - lat) / BANDWIDTH_LAT;
      density[i * cellsDown + j] += w * Math.exp(-0.5 * (zx * zx + zy * zy));
    }
  }
}
const peak = density.reduce((m, v) => Math.max(m, v), 0);

// One datum per cell: [longitude, latitude, percent of the peak]; the layer's
// opacity rises from zero with the density, so cells below MIN_ALPHA are left out.
const alphaAt = (pct) => Math.min(1, pct / FULL_AT);
const cells = [];
for (let i = 0; i < CELLS_ACROSS; i++) {
  for (let j = 0; j < cellsDown; j++) {
    const pct = (100 * density[i * cellsDown + j]) / peak;
    if (alphaAt(pct) >= MIN_ALPHA) cells.push([LON_MIN + (i + 0.5) * dLon, LAT_MIN + (j + 0.5) * dLat, pct]);
  }
}

const markers = neighborhoods.map((c) => ({ value: [c.lon, c.lat], name: c.name }));

// San Francisco shoreline, hand-picked lon/lat vertices: Ocean Beach, Lands End,
// the Golden Gate, the Presidio and Marina shore, the Embarcadero and the bay side.
const coastlinePoints = [
  [-122.5040, 37.730],
  [-122.5040, 37.745],
  [-122.5095, 37.752],
  [-122.5120, 37.760],
  [-122.5105, 37.770],
  [-122.5130, 37.778],
  [-122.5100, 37.782],
  [-122.5050, 37.787],
  [-122.5000, 37.789],
  [-122.4930, 37.7905],
  [-122.4860, 37.7925],
  [-122.4795, 37.8055],
  [-122.4740, 37.8075],
  [-122.4680, 37.8065],
  [-122.4600, 37.8070],
  [-122.4530, 37.8080],
  [-122.4470, 37.8068],
  [-122.4400, 37.8062],
  [-122.4330, 37.8082],
  [-122.4260, 37.8085],
  [-122.4200, 37.8092],
  [-122.4140, 37.8090],
  [-122.4090, 37.8070],
  [-122.4030, 37.8040],
  [-122.3990, 37.7990],
  [-122.3935, 37.7940],
  [-122.3895, 37.7880],
  [-122.3880, 37.7800],
  [-122.3875, 37.7750],
  [-122.3850, 37.7690],
  [-122.3840, 37.7630],
  [-122.3790, 37.7570],
  [-122.3800, 37.7510],
  [-122.3760, 37.7450],
  [-122.3740, 37.7350],
];

// --- Title (fontsize scales down for the descriptive prefix) ---------------
const title = "San Francisco Retail Visits · heatmap-geographic · javascript · echarts · anyplot.ai";
const titleFontSize = Math.max(14, Math.round(22 * Math.min(1, 67 / title.length)));

// The Imprint field ramp sampled at 256 even steps, for the color bar and the cells
const rampAt = (stops, v) => {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return [0, 1, 2].map((k) => ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f);
};
const hex = (rgb) => "#" + rgb.map((v) => Math.round(v).toString(16).padStart(2, "0")).join("");
const ramp = Array.from({ length: 256 }, (_, k) => rampAt(t.seqFields, k / 255));
const pageRgb = [1, 3, 5].map((k) => parseInt(t.pageBg.slice(k, k + 2), 16));

// Ramp color mixed with the page color by the opacity: opaque, so overlapping
// neighbors leave no darker seams
const cellColor = (pct) => {
  const a = alphaAt(pct);
  const rgb = ramp[Math.round(Math.min(100, pct) * 2.55)];
  return hex(rgb.map((v, k) => v * a + pageRgb[k] * (1 - a)));
};

// Plot area in CSS px; its height follows the extent so 1 km is as long in both directions
const CANVAS = window.ANYPLOT_SIZE;
const GRID = { left: 100, right: 50, top: 70 };
const gridWidth = CANVAS.width - GRID.left - GRID.right;
const gridHeight = Math.round((gridWidth * (LAT_MAX - LAT_MIN)) / ((LON_MAX - LON_MIN) * cosLat));

const axis = (name, min, max, step, gap) => ({
  type: "value",
  name,
  min,
  max,
  interval: step,
  nameLocation: "middle",
  nameGap: gap,
  nameTextStyle: { color: t.inkSoft, fontSize: 16 },
  axisLabel: { color: t.inkSoft, fontSize: 14, formatter: (v) => v.toFixed(2) },
  axisLine: { lineStyle: { color: t.inkSoft } },
  axisTick: { show: true, lineStyle: { color: t.inkSoft } },
  splitLine: { show: false },
});

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: title,
    left: "center",
    top: 16,
    textStyle: { color: t.ink, fontSize: titleFontSize, fontWeight: 500 },
  },
  tooltip: {
    trigger: "item",
    formatter: (p) =>
      `Visit density ${p.value[2].toFixed(0)} % of peak<br/>` +
      `${LONGITUDE} ${p.value[0].toFixed(4)}°, ${LATITUDE} ${p.value[1].toFixed(4)}°`,
  },
  grid: { left: GRID.left, right: GRID.right, top: GRID.top, width: gridWidth, height: gridHeight },
  xAxis: axis(LONGITUDE + " (°)", LON_MIN, LON_MAX, LON_STEP, 40),
  yAxis: axis(LATITUDE + " (°)", LAT_MIN, LAT_MAX, LAT_STEP, 58),
  visualMap: {
    type: "continuous",
    seriesIndex: 1,
    dimension: 2,
    min: 0,
    max: 100,
    calculable: false,
    hoverLink: false,
    orient: "horizontal",
    left: "center",
    top: GRID.top + gridHeight + 68,
    itemWidth: 16,
    itemHeight: 260,
    text: ["High visit density (100 % of peak)", "Low"],
    textStyle: { color: t.inkSoft, fontSize: 14 },
    inRange: { color: ramp.map(hex) },
  },
  dataZoom: [
    { type: "inside", xAxisIndex: 0, filterMode: "none" },
    { type: "inside", yAxisIndex: 0, filterMode: "none" },
  ],
  series: [
    {
      // Coastline above the density layer, clipped at the frame
      name: "Coastline",
      type: "line",
      data: coastlinePoints,
      showSymbol: false,
      smooth: false,
      clip: true,
      lineStyle: { color: t.inkSoft, width: 2.5, type: "dashed", opacity: 0.9 },
      z: 5,
      silent: true,
      tooltip: { show: false },
    },
    {
      name: "Visit density",
      type: "custom",
      coordinateSystem: "cartesian2d",
      data: cells,
      encode: { x: 0, y: 1 },
      progressive: 0,
      clip: true,
      z: 2,
      renderItem: (params, api) => {
        const [x, y] = api.coord([api.value(0), api.value(1)]);
        const [w, h] = api.size([dLon, dLat]);
        const cw = Math.abs(w), ch = Math.abs(h);
        return {
          type: "rect",
          shape: { x: x - cw / 2 - 0.3, y: y - ch / 2 - 0.3, width: cw + 0.6, height: ch + 0.6 },
          style: { fill: cellColor(api.value(2)) },
        };
      },
    },
    {
      name: "Neighborhood",
      type: "scatter",
      data: markers,
      symbolSize: 11,
      itemStyle: { color: t.ink, borderColor: t.pageBg, borderWidth: 2, opacity: 1 },
      label: {
        show: true,
        formatter: "{b}",
        position: "top",
        distance: 10,
        color: t.ink,
        backgroundColor: t.pageBg,
        borderRadius: 4,
        padding: [3, 6],
        fontSize: 14,
        fontWeight: 500,
        opacity: 1,
      },
      z: 10,
      tooltip: { show: false },
    },
  ],
});
