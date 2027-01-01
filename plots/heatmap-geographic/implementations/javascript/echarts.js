// anyplot.ai
// heatmap-geographic: Geographic Heatmap for Spatial Density
// Library: echarts 6.1.0 | JavaScript 22.24.0
// Quality: pending | Updated: 2026-12-24

const t = window.ANYPLOT_TOKENS;

// Constants: the mapped extent (round degrees, so the ticks are round) and the KDE bandwidth (degrees)
const LON_MIN = -122.54, LON_MAX = -122.38;
const LAT_MIN = 37.74, LAT_MAX = 37.81;
const LON_STEP = 0.02, LAT_STEP = 0.01; // tick steps
const BANDWIDTH_LON = 0.0025, BANDWIDTH_LAT = 0.0021;
const NX = 240; // density image width in cells; the height follows from equal ground distance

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
const chart = echarts.init(document.getElementById("container"));

// --- Frame: 1 km is as long from east to west as from north to south -------
// One degree of longitude is cos(latitude) as long as one of latitude.
const kmPerLon = Math.cos((((LAT_MIN + LAT_MAX) / 2) * Math.PI) / 180);
const plotAspect = ((LON_MAX - LON_MIN) * kmPerLon) / (LAT_MAX - LAT_MIN);
const GRID = { left: 120, top: 80, bottom: 110 };
const plotH = chart.getHeight() - GRID.top - GRID.bottom;
const plotW = Math.round(plotH * plotAspect);

// --- Kernel density estimation onto a lon/lat grid (image rows run north to south) ---
const NY = Math.round(NX / plotAspect);
const cellLon = (i) => LON_MIN + ((LON_MAX - LON_MIN) * (i + 0.5)) / NX;
const cellLat = (j) => LAT_MAX - ((LAT_MAX - LAT_MIN) * (j + 0.5)) / NY;
const points = data.filter((d) => d[LONGITUDE] != null && d[LATITUDE] != null);

const densityAt = (lon, lat) => {
  let density = 0;
  for (const p of points) {
    const dLon = (lon - p[LONGITUDE]) / BANDWIDTH_LON;
    const dLat = (lat - p[LATITUDE]) / BANDWIDTH_LAT;
    density += (p[VISITS] ?? 1) * Math.exp(-0.5 * (dLon * dLon + dLat * dLat));
  }
  return density;
};

const density = new Float64Array(NX * NY);
let maxDensity = 0;
for (let j = 0; j < NY; j++) {
  for (let i = 0; i < NX; i++) {
    const v = densityAt(cellLon(i), cellLat(j));
    density[j * NX + i] = v;
    if (v > maxDensity) maxDensity = v;
  }
}
if (maxDensity === 0) maxDensity = 1;

// --- Imprint field ramp, sampled evenly for the color bar and for the image ---
const rampAt = (stops, v) => {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f));
};
const toHex = (rgb) => "#" + rgb.map((c) => c.toString(16).padStart(2, "0")).join("");
const rampRgb = Array.from({ length: 256 }, (_, k) => rampAt(t.seqFields, k / 255));
const ramp = rampRgb.map(toHex);

// Color is proportional to density; opacity rises from zero with it, so the layer
// fades out into the basemap without a hard edge.
const raster = document.createElement("canvas");
raster.width = NX;
raster.height = NY;
const ctx = raster.getContext("2d");
const pixels = ctx.createImageData(NX, NY);
for (let n = 0; n < NX * NY; n++) {
  const share = density[n] / maxDensity;
  const [r, g, b] = rampRgb[Math.round(share * 255)];
  const s = Math.min(1, share / 0.3);
  pixels.data.set([r, g, b, Math.round(255 * s * s * (3 - 2 * s))], n * 4);
}
ctx.putImageData(pixels, 0, 0);

// Coarse grid of invisible hover targets that report the local density
const hoverPoints = [];
for (let j = 4; j < NY; j += 8) {
  for (let i = 4; i < NX; i += 8) {
    hoverPoints.push([cellLon(i), cellLat(j), (100 * density[j * NX + i]) / maxDensity]);
  }
}

const markers = neighborhoods.map((c) => ({ value: [c.lon, c.lat], name: c.name }));

// San Francisco shoreline, hand-picked lon/lat vertices: Ocean Beach, Lands End,
// the Golden Gate, the Presidio and Marina shore, the Embarcadero and the bay side.
// The first and last vertices lie outside the frame, so the line leaves the view there.
const coastlinePoints = [
  [-122.4990, 37.730],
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
  [-122.3700, 37.7450],
];

// --- Title (fontsize scales down for the descriptive prefix) ---------------
const title = "San Francisco Retail Visits · heatmap-geographic · javascript · echarts · anyplot.ai";
const titleFontSize = Math.max(14, Math.round(22 * Math.min(1, 67 / title.length)));

const axisBase = {
  type: "value",
  nameLocation: "middle",
  nameTextStyle: { color: t.inkSoft, fontSize: 16 },
  axisLabel: { color: t.inkSoft, fontSize: 14 },
  axisLine: { lineStyle: { color: t.inkSoft } },
  axisTick: { show: false },
  splitLine: { show: false },
};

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
    backgroundColor: t.elevatedBg,
    borderColor: t.grid,
    textStyle: { color: t.ink, fontSize: 14 },
  },
  grid: { left: GRID.left, top: GRID.top, width: plotW, height: plotH },
  xAxis: {
    ...axisBase,
    min: LON_MIN,
    max: LON_MAX,
    interval: LON_STEP,
    name: LONGITUDE + " (°)",
    nameGap: 40,
    axisLabel: { ...axisBase.axisLabel, formatter: (v) => v.toFixed(2) },
  },
  yAxis: {
    ...axisBase,
    min: LAT_MIN,
    max: LAT_MAX,
    interval: LAT_STEP,
    name: LATITUDE + " (°)",
    nameGap: 62,
    axisLabel: { ...axisBase.axisLabel, formatter: (v) => v.toFixed(2) },
  },
  // Color bar only: the density image is drawn from the same ramp
  visualMap: {
    type: "continuous",
    seriesIndex: [],
    min: 0,
    max: 100,
    calculable: false,
    orient: "vertical",
    left: GRID.left + plotW + 50,
    top: GRID.top + plotH / 2 - 170,
    itemWidth: 24,
    itemHeight: 340,
    text: ["High visit density", "Low"],
    formatter: (v) => Math.round(v) + " %",
    textStyle: { color: t.inkSoft, fontSize: 14 },
    inRange: { color: ramp },
  },
  dataZoom: [
    { type: "inside", xAxisIndex: 0, filterMode: "none" },
    { type: "inside", yAxisIndex: 0, filterMode: "none" },
  ],
  series: [
    {
      // Basemap layer, below the density image: visible wherever the layer is clear.
      name: "Coastline",
      type: "line",
      data: coastlinePoints,
      showSymbol: false,
      smooth: false,
      clip: true,
      lineStyle: { color: t.inkSoft, width: 3, type: "dashed", opacity: 0.85 },
      z: 1,
      silent: true,
      tooltip: { show: false },
    },
    {
      // Smooth density raster: opacity rises from zero with the density
      name: "Visit density",
      type: "custom",
      data: [[LON_MIN, LAT_MAX]],
      clip: true,
      silent: true,
      tooltip: { show: false },
      z: 2,
      renderItem: (params, api) => {
        const topLeft = api.coord([LON_MIN, LAT_MAX]);
        const bottomRight = api.coord([LON_MAX, LAT_MIN]);
        return {
          type: "image",
          style: {
            image: raster,
            x: topLeft[0],
            y: topLeft[1],
            width: bottomRight[0] - topLeft[0],
            height: bottomRight[1] - topLeft[1],
          },
        };
      },
    },
    {
      // Invisible hover targets: local density as a share of the peak
      name: "Density readout",
      type: "scatter",
      data: hoverPoints,
      symbol: "rect",
      symbolSize: 44,
      itemStyle: { opacity: 0 },
      emphasis: { disabled: true },
      clip: true,
      z: 3,
      tooltip: {
        formatter: (p) =>
          `Visit density ${Math.round(p.value[2])} % of peak<br/>` +
          `${p.value[1].toFixed(3)}° N, ${Math.abs(p.value[0]).toFixed(3)}° W`,
      },
    },
    {
      name: "Neighborhood",
      type: "scatter",
      data: markers,
      symbolSize: 10,
      itemStyle: { color: t.ink, borderColor: t.pageBg, borderWidth: 2 },
      clip: true,
      label: {
        show: true,
        formatter: "{b}",
        position: "top",
        distance: 10,
        color: t.ink,
        backgroundColor: t.pageBg,
        borderRadius: 4,
        padding: [3, 6],
        fontSize: 16,
        fontWeight: 500,
      },
      z: 10,
      tooltip: { formatter: (p) => p.name },
    },
  ],
});
