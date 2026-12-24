// anyplot.ai
// heatmap-geographic: Geographic Heatmap for Spatial Density
// Library: echarts 6.1.0 | JavaScript 22.24.0
// Quality: pending | Updated: 2026-12-24

//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;

// Constants: the mapped extent and the KDE bandwidth (degrees) of this map
const LON_MIN = -122.52, LON_MAX = -122.375;
const LAT_MIN = 37.725, LAT_MAX = 37.82;
const TICK_STEP = 0.02; // degrees between axis ticks
const BANDWIDTH_LON = 0.0025, BANDWIDTH_LAT = 0.0021;
const NX = 160, NY = 150; // density grid resolution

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
// --- Kernel density estimation onto a lon/lat grid --------------------------
const cellLon = (i) => LON_MIN + ((LON_MAX - LON_MIN) * i) / (NX - 1);
const cellLat = (j) => LAT_MIN + ((LAT_MAX - LAT_MIN) * j) / (NY - 1);
const lonIndexF = (lon) => ((lon - LON_MIN) / (LON_MAX - LON_MIN)) * (NX - 1);
const latIndexF = (lat) => ((lat - LAT_MIN) / (LAT_MAX - LAT_MIN)) * (NY - 1);

const rawGrid = [];
let maxDensity = 0;
for (let i = 0; i < NX; i++) {
  const lon = cellLon(i);
  for (let j = 0; j < NY; j++) {
    const lat = cellLat(j);
    let density = 0;
    for (const p of data) {
      const dLon = (lon - p[LONGITUDE]) / BANDWIDTH_LON;
      const dLat = (lat - p[LATITUDE]) / BANDWIDTH_LAT;
      density += p[VISITS] * Math.exp(-0.5 * (dLon * dLon + dLat * dLat));
    }
    // Power-law compression (exponent 0.35) keeps the strongest hotspot from
    // washing out the weaker ones on the color scale.
    const scaled = Math.pow(density, 0.35);
    rawGrid.push([i, j, scaled]);
    if (scaled > maxDensity) maxDensity = scaled;
  }
}

// Cells at the very bottom of the scale are left out; above that floor the
// opacity rises from 0 (visualMap colorAlpha), so each hot spot fades into the
// basemap instead of ending in a hard edge.
const minDensity = 0.04 * maxDensity;
const grid = rawGrid.filter(([, , scaled]) => scaled >= minDensity);

const markers = neighborhoods.map((c) => ({
  value: [Math.round(lonIndexF(c.lon)), Math.round(latIndexF(c.lat))],
  name: c.name,
}));

// Axis labels sit only on round multiples of TICK_STEP (nearest cell), so equal
// spacing on the page means equal steps in degrees.
const tickLabels = (n, lo, hi, digits) => {
  const labels = Array(n).fill("");
  for (let m = Math.ceil(lo / TICK_STEP - 1e-9); m * TICK_STEP <= hi + 1e-9; m++) {
    const v = m * TICK_STEP;
    labels[Math.round(((v - lo) / (hi - lo)) * (n - 1))] = v.toFixed(digits);
  }
  return labels;
};
const lonLabels = tickLabels(NX, LON_MIN, LON_MAX, 2);
const latLabels = tickLabels(NY, LAT_MIN, LAT_MAX, 2);

// Plot area sized so a degree of longitude and of latitude keep their ground
// ratio (1° lon = cos(lat) × 1° lat).
const gridLeft = 100, gridRight = 40, gridTop = 70;
const gridWidth = window.ANYPLOT_SIZE.width - gridLeft - gridRight;
const midLat = (LAT_MIN + LAT_MAX) / 2;
const gridHeight = Math.round(
  (gridWidth * (LAT_MAX - LAT_MIN)) / ((LON_MAX - LON_MIN) * Math.cos((midLat * Math.PI) / 180))
);

// San Francisco shoreline, hand-picked lon/lat vertices: Ocean Beach, Lands End,
// the Golden Gate, the Presidio and Marina shore, the Embarcadero and the bay side.
const coastlinePoints = [
  [-122.5000, 37.725],
  [-122.5030, 37.735],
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
  [-122.3830, 37.7400],
  [-122.3870, 37.7290],
].map(([lon, lat]) => [lonIndexF(lon), latIndexF(lat)]);

// --- Title (fontsize scales down for the descriptive prefix) ---------------
const title = "San Francisco Retail Visits · heatmap-geographic · javascript · echarts · anyplot.ai";
const titleFontSize = Math.max(14, Math.round(22 * Math.min(1, 67 / title.length)));

// visualMap takes evenly spaced colors only: sample the Imprint field ramp
const rampAt = (stops, v) => {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};
const ramp = Array.from({ length: 256 }, (_, k) => rampAt(t.seqFields, k / 255));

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
  grid: { left: gridLeft, right: gridRight, top: gridTop, height: gridHeight },
  xAxis: {
    type: "category",
    data: lonLabels,
    name: LONGITUDE + " (°)",
    nameLocation: "middle",
    nameGap: 62,
    nameTextStyle: { color: t.inkSoft, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14, interval: 0, rotate: 45 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitArea: { show: false },
  },
  yAxis: {
    type: "category",
    data: latLabels,
    name: LATITUDE + " (°)",
    nameLocation: "middle",
    nameGap: 62,
    nameTextStyle: { color: t.inkSoft, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14, interval: 0 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitArea: { show: false },
  },
  visualMap: {
    type: "continuous",
    min: minDensity,
    max: maxDensity,
    calculable: false,
    orient: "horizontal",
    left: "center",
    bottom: 30,
    itemWidth: 16,
    itemHeight: 220,
    text: ["High visit density", "Low"],
    textStyle: { color: t.inkSoft, fontSize: 14 },
    inRange: { color: ramp, colorAlpha: [0, 1] },
  },
  dataZoom: [
    { type: "inside", xAxisIndex: 0 },
    { type: "inside", yAxisIndex: 0 },
  ],
  series: [
    {
      // Basemap layer, below the heatmap: visible wherever the masked grid has a gap.
      name: "Coastline",
      type: "line",
      coordinateSystem: "cartesian2d",
      data: coastlinePoints,
      showSymbol: false,
      smooth: false,
      lineStyle: { color: t.inkSoft, width: 2.5, type: "dashed", opacity: 0.8 },
      z: 1,
      silent: true,
      tooltip: { show: false },
    },
    {
      name: "Visit density",
      type: "heatmap",
      coordinateSystem: "cartesian2d",
      data: grid,
      progressive: 0,
      itemStyle: { borderWidth: 0 },
      z: 2,
    },
    {
      name: "Neighborhood",
      type: "scatter",
      data: markers,
      symbolSize: 10,
      itemStyle: { color: t.ink, borderColor: t.pageBg, borderWidth: 2 },
      label: {
        show: true,
        formatter: "{b}",
        position: "top",
        distance: 10,
        color: t.ink,
        backgroundColor: t.pageBg,
        borderRadius: 4,
        padding: [3, 6],
        fontSize: 13,
        fontWeight: 500,
      },
      z: 10,
      tooltip: { show: false },
    },
  ],
});
