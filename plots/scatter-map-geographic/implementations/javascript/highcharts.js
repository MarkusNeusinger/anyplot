// anyplot.ai
// scatter-map-geographic: Scatter Map with Geographic Points
// Library: highcharts 13.1.1 | JavaScript 22.24.0
// Quality: pending | Updated: 2026-12-26

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Synthetic earthquake epicenters traced along the Alpide seismic belt
// (Iberia -> Anatolia -> Himalaya -> Sunda arc). Only the core Highcharts
// bundle is loaded (no highmaps module), so the coastlines are lon/lat
// polygons inlined below and drawn with the SVG renderer.
function lcg(seed) {
  let s = seed >>> 0;
  return () => {
    s = (1103515245 * s + 12345) >>> 0;
    return s / 4294967296;
  };
}
const rand = lcg(42);

const ANCHORS = [
  { lon: -9, lat: 38, depth: 20 }, // Iberia
  { lon: 14, lat: 41, depth: 15 }, // Italy
  { lon: 29, lat: 39, depth: 25 }, // Anatolia
  { lon: 48, lat: 34, depth: 35 }, // Zagros
  { lon: 71, lat: 33, depth: 70 }, // Hindu Kush
  { lon: 85, lat: 28, depth: 20 }, // Himalaya
  { lon: 96, lat: 21, depth: 90 }, // Myanmar arc
  { lon: 106, lat: 2, depth: 160 }, // Sumatra
  { lon: 120, lat: -6, depth: 210 }, // Java-Banda
  { lon: 135, lat: -3, depth: 280 }, // Banda deep
];

const MIN_MAG = 4.0;
const MAX_MAG = 7.8;
const MIN_DEPTH = 5;
const MAX_DEPTH = 300;
const POINT_COUNT = 170;

// Columns
const LON = "Longitude (°E)"; // role: x
const LAT = "Latitude (°N)"; // role: y
const MAGNITUDE = "Magnitude"; // role: size
const DEPTH = "Depth (km)"; // role: value

// Data
const data = [];
for (let i = 0; i < POINT_COUNT; i++) {
  const along = (rand() * 0.9 + i / POINT_COUNT * 0.1 * (POINT_COUNT - 1) / POINT_COUNT) % 1;
  const span = along * (ANCHORS.length - 1);
  const idx = Math.min(Math.floor(span), ANCHORS.length - 2);
  const localT = span - idx;
  const a = ANCHORS[idx];
  const b = ANCHORS[idx + 1];

  const lonJitter = (rand() - 0.5) * 8;
  const latJitter = (rand() - 0.5) * 6;
  const depthJitter = (rand() - 0.5) * 60;

  const lon = a.lon + (b.lon - a.lon) * localT + lonJitter;
  const lat = a.lat + (b.lat - a.lat) * localT + latJitter;
  const depthBase = a.depth + (b.depth - a.depth) * localT;
  const depth = Math.min(MAX_DEPTH, Math.max(MIN_DEPTH, depthBase + depthJitter));

  // Gutenberg-Richter-like skew: many small quakes, few large ones.
  const magnitude = Math.min(MAX_MAG, MIN_MAG + -Math.log(1 - rand() * 0.98) * 0.55);

  data.push({ [LON]: lon, [LAT]: lat, [MAGNITUDE]: magnitude, [DEPTH]: depth });
}

// --- Encodings derived from the data ----------------------------------------
const lons = data.map((d) => d[LON]);
const lats = data.map((d) => d[LAT]);
const mags = data.map((d) => d[MAGNITUDE]);
const depths = data.map((d) => d[DEPTH]);
const [magLo, magHi] = [Math.min(...mags), Math.max(...mags)];
const [depthLo, depthHi] = [Math.min(...depths), Math.max(...depths)];

// marker radius in px: area grows with magnitude, nothing else shrinks it
function sizeForMagnitude(magnitude) {
  return 4 + ((magnitude - magLo) / (magHi - magLo || 1)) * 16;
}

// the color at v (0..1) along the [position, hex] stops, blended linearly in sRGB
function rampAt(stops, v) {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f));
}

function colorForDepth(depth, alpha) {
  const [r, g, b] = rampAt(t.seqMarks, (depth - depthLo) / (depthHi - depthLo || 1));
  return `rgba(${r}, ${g}, ${b}, ${alpha})`;
}

// Web Mercator: the regional extent spans 60+ degrees of latitude, so the
// y axis carries the projected value and its labels are converted back.
const mercY = (lat) => (Math.log(Math.tan(Math.PI / 4 + (lat * Math.PI) / 360)) * 180) / Math.PI;
const unMercY = (y) => ((2 * Math.atan(Math.exp((y * Math.PI) / 180)) - Math.PI / 2) * 180) / Math.PI;
const LAT_TICKS = [-10, 0, 10, 20, 30, 40];

// --- Coastlines (simplified, lon/lat) ---------------------------------------
// Afro-Eurasia is one ring; its Mediterranean, Red Sea and Gulf are notches
// of that ring, the Black and Caspian Seas are rings inside it that the
// even-odd fill turns into holes. Edges beyond the plot area are clipped.
const LAND = [
  [[4, 56], [4, 52], [1.6, 50.9], [-1.5, 49.7], [-4.7, 48.4], [-2, 47.2], [-1.2, 46], [-1.5, 44.3], [-1.8, 43.4], [-8, 43.7], [-9.3, 43], [-8.9, 42], [-8.8, 41], [-9.5, 38.8], [-8.9, 37], [-7.4, 37.2], [-6.3, 36.5], [-5.6, 36], [-4.5, 36.7], [-2, 36.8], [-0.5, 38.3], [0, 39.5], [0.9, 41], [3.2, 41.9], [3.1, 43.1], [4.5, 43.4], [6.2, 43.1], [7.5, 43.8], [8.8, 44.4], [10, 44], [10.5, 43], [12.3, 41.9], [14, 40.8], [15.7, 40], [16, 38.9], [15.7, 38], [16.5, 38.4], [17, 39], [16.6, 39.7], [17.2, 40.4], [18.5, 40.1], [16.2, 41.9], [14, 42.5], [12.5, 44], [12.3, 45.3], [13.7, 45.7], [13.6, 45.2], [15, 44.5], [16.5, 43.3], [18.5, 42.2], [19.5, 41.8], [19.4, 40.4], [20, 39.6], [21, 38.3], [21.7, 36.7], [22.8, 36.5], [23.3, 38], [22.9, 39], [24, 40.3], [26, 40.8], [26.4, 40.1], [26.2, 39.5], [26.7, 38.8], [26.4, 38.3], [27.2, 37.3], [28.2, 36.7], [30.5, 36.3], [30.6, 36.9], [32.3, 36.2], [34.6, 36.8], [36, 36.6], [36.2, 35.5], [35.9, 34.6], [35.1, 33], [34.6, 31.8], [34.2, 31.3], [32.3, 31.2], [29, 30.9], [25, 31.7], [23, 32.8], [20.1, 32], [19, 30.3], [17, 30.9], [15.3, 32.3], [13.2, 32.9], [11.5, 33.2], [10, 34], [10.9, 35.6], [11, 37.1], [10.2, 37.3], [9.8, 37.3], [8.5, 36.9], [5.5, 36.8], [3, 36.8], [0, 35.9], [-2, 35.2], [-3, 35.2], [-5.3, 35.9], [-5.9, 35.8], [-6.9, 34], [-8.5, 33.2], [-9.8, 31.5], [-9.6, 30.2], [-10.3, 29], [-13, 27.7], [-14.5, 26], [-16, 23.7], [-16.9, 21.5], [-16.3, 19.5], [-16.5, 16], [-17.5, 14.7], [-16.7, 13.5], [-16.8, 12.5], [-15.5, 11.5], [-14.5, 10.5], [-13.3, 9], [-12, 7.5], [-10.5, 6.3], [-8, 4.6], [-4.5, 5.2], [-2, 4.8], [1, 5.8], [3.5, 6.4], [5.5, 5], [8.3, 4.6], [9.6, 3.7], [9.6, 1], [9.3, -1], [11, -4], [12.2, -5.8], [13.2, -9], [13.5, -12], [12.3, -15], [12.3, -17], [41, -17], [40.6, -15], [40.4, -10.5], [39.3, -7], [39, -5], [40.5, -2.5], [41.8, -1], [44, 1.5], [46, 3], [48, 5], [50, 8.3], [51.2, 10.5], [51, 11.8], [49, 11.3], [45, 10.4], [43.2, 11.5], [42.5, 12.5], [41, 14.5], [39.7, 15.5], [38.5, 18], [37.2, 21], [35.5, 24.5], [34, 27], [33, 28.7], [32.6, 30], [33.5, 28.3], [34.25, 27.75], [34.7, 28.5], [35, 29.5], [35, 28.2], [36.6, 25.8], [39, 21.8], [40, 20], [41, 17], [42.5, 15.5], [43.2, 13], [45, 12.8], [48, 14], [52, 15.9], [54, 17], [56.5, 18.5], [57.5, 19], [59, 21.5], [59.8, 22.5], [58.5, 23.7], [57.5, 24.2], [56.4, 24.9], [56.4, 26.3], [56, 25.6], [55, 25.1], [54, 24.2], [52.5, 24.1], [51.6, 24.2], [51.5, 25.6], [51.2, 26.1], [50.7, 25], [50.2, 26.2], [49.6, 27.2], [48.8, 28.6], [48.1, 30], [48.9, 30.4], [50, 30.1], [50.8, 28.8], [52.5, 27.5], [54.5, 26.6], [56.3, 27.1], [57.3, 25.8], [59, 25.4], [61.5, 25.2], [66.5, 25.4], [67.5, 24.8], [68.2, 23.7], [69.5, 22.8], [70.3, 21], [72.6, 21.3], [72.8, 19], [73.3, 16], [74.6, 13], [75.9, 11], [76.4, 9.6], [77.5, 8.1], [78.2, 8.9], [79.3, 10.3], [80.2, 13], [80.1, 15.5], [82.3, 16.8], [84.7, 19], [86.9, 21], [88.7, 21.7], [90.5, 22.3], [91.8, 22.3], [92.3, 20.8], [94.4, 18], [94.3, 16], [95, 16], [96.2, 16.8], [97.6, 16.5], [97.7, 15.5], [98.5, 13], [98.3, 11], [98.6, 9.5], [98.3, 8], [99.5, 7.3], [100.3, 6.3], [100.5, 5], [101.2, 3], [103.3, 1.3], [104.2, 1.3], [104.1, 2.5], [103.4, 4.2], [103.4, 5.5], [102.2, 6.3], [101, 6.9], [100.4, 7.2], [100, 8.5], [99.3, 9.5], [99.2, 10.4], [99.9, 11.6], [100.5, 13.4], [101, 12.7], [102.3, 12.2], [102.9, 11.7], [103.5, 10.8], [104.8, 10.3], [105, 8.7], [106.5, 9.6], [107.5, 10.6], [109, 11.3], [109.3, 12.8], [109, 14.5], [108, 16], [107, 17.3], [106.5, 18.5], [105.7, 19], [106.7, 20.5], [108, 21.5], [109.5, 21.7], [110.3, 20.3], [110.5, 21.3], [113, 22.3], [114.2, 22.3], [116.5, 23], [118, 24.5], [119.5, 25.5], [120.5, 27], [121.5, 28.5], [122, 30], [121.3, 31.5], [120.8, 32.5], [119.5, 34.5], [120.3, 36], [122.5, 37], [121, 37.7], [119, 37.2], [118.5, 38.2], [117.8, 39], [118, 40], [121, 40.8], [122.3, 40.4], [123.5, 39.8], [124.8, 39.8], [125, 38.5], [126.5, 37.5], [126.3, 35], [126.5, 34.5], [127.5, 34.7], [128.5, 35], [129.4, 35.3], [129.4, 36.8], [129, 37.8], [128.3, 38.6], [127.5, 39.8], [129.7, 41], [130.7, 42.3], [132, 43], [133, 42.8], [135, 43.5], [137, 45], [139, 47], [140.5, 49], [141.5, 50.2], [142, 56]],
  // Black Sea and Caspian Sea (holes)
  [[28, 41.2], [28.5, 43.5], [30, 45.5], [33, 46], [35, 45], [37.5, 44.5], [41.5, 41.8], [41, 41.2], [36, 41.7], [33, 42], [29, 41.2]],
  [[47, 45], [49, 46.8], [53, 46.8], [53.5, 45.3], [51, 44.5], [51, 43], [52.5, 41.5], [53, 39.5], [54, 37.5], [50.5, 37], [49, 38.5], [49, 40.5], [47.5, 42], [47.5, 43.5]],
  // Sicily, Sardinia, Corsica, Crete, Cyprus
  [[12.5, 38.2], [15.6, 38.2], [15.1, 36.7], [12.5, 37.6]],
  [[8.2, 41], [9.7, 41], [9.5, 39.2], [8.5, 39]],
  [[8.6, 42.4], [9.5, 43], [9.5, 41.4]],
  [[23.5, 35.5], [26.3, 35.3], [24, 35.1]],
  [[32.3, 35], [34.5, 35.6], [33, 34.6]],
  // Sri Lanka, Hainan, Taiwan
  [[79.8, 9.7], [81.8, 7.5], [81.5, 6.5], [80, 6]],
  [[108.7, 19.2], [110.5, 20], [111, 19.5], [109.5, 18.2]],
  [[120.1, 23], [121.5, 25.2], [121.9, 24.5], [120.8, 22]],
  // Philippines (Luzon, Mindanao)
  [[120.5, 18.5], [122.2, 18.5], [121.6, 16], [122, 14], [124, 13.5], [121, 13.7], [120.6, 14.5], [120, 16]],
  [[122, 7], [125.5, 9.5], [126.5, 7], [125.5, 5.8], [123.5, 7.5]],
  // Japan: Honshu, Kyushu, Hokkaido
  [[131, 34], [132.5, 35.5], [135.5, 35.7], [136.8, 37.5], [139, 38], [140, 40.5], [141.5, 41.4], [142, 39.5], [141, 38], [140.9, 36], [140, 35], [139.8, 35.3], [138.5, 34.6], [137, 34.6], [135.1, 33.5], [135.3, 34.5], [133, 34.3]],
  [[129.8, 33.5], [131, 33.7], [131.9, 33], [131.3, 31.4], [130.2, 31.2], [130.2, 32.6]],
  [[140.3, 42.5], [141.5, 45.4], [145.5, 43.3], [143, 42], [141, 41.8]],
  // Sumatra, Java, Borneo, Sulawesi
  [[95.3, 5.6], [98, 4.2], [100.5, 2], [103.5, -0.5], [106, -3], [106, -5.8], [104.5, -5.8], [102, -4], [100.3, -1], [98.5, 1.5], [97, 3]],
  [[105.2, -6.8], [106, -5.9], [108, -6.3], [111, -6.5], [112.5, -6.9], [114.5, -7.7], [115.5, -8.4], [113, -8.4], [110, -8], [107, -7.5]],
  [[109, 1.6], [111, 1.8], [113.5, 3.2], [116, 6.8], [119, 5.2], [118, 2.5], [117.8, 0.5], [116.5, -2], [116, -3.8], [114, -3.5], [111, -3.2], [110, -2]],
  [[119.5, -5.5], [120.4, -2.8], [119.8, -0.8], [121, 0.8], [124.8, 1.5], [123, 0], [121.5, -1.2], [123, -3], [122, -4.7], [120.5, -5.5]],
  // Timor, Seram, New Guinea, northern Australia
  [[123.5, -10.2], [127, -8.4], [124.5, -9.2]],
  [[128, -3], [130.5, -3], [130.5, -3.4], [128, -3.8]],
  [[131, -0.8], [134, -0.9], [135, -3.2], [138, -1.6], [141, -2.6], [144.5, -3.8], [147.5, -6], [147.9, -6.7], [146.5, -8], [150, -10.4], [147, -10], [144.5, -7.8], [143, -9], [141, -9.1], [138.5, -8.3], [137.8, -5.3], [135.5, -4.4], [133.5, -4], [132.5, -2.8]],
  [[129, -15], [130.3, -12.5], [132.5, -11.2], [136.8, -12], [135.9, -13.9], [136.5, -15]],
  [[141.5, -12.8], [142.5, -10.8], [143.7, -14.2], [145, -15], [141.5, -15]],
];

// One round of corner cutting rounds the vertices into coast-like curves
function smoothRing(ring) {
  return ring.flatMap(([x0, y0], i) => {
    const [x1, y1] = ring[(i + 1) % ring.length];
    return [
      [x0 + 0.25 * (x1 - x0), y0 + 0.25 * (y1 - y0)],
      [x0 + 0.75 * (x1 - x0), y0 + 0.75 * (y1 - y0)],
    ];
  });
}
const COASTS = LAND.map(smoothRing);

// --- Chart -------------------------------------------------------------------
const epicenterSeries = {
  type: "scatter",
  name: "Epicenters",
  showInLegend: false,
  data: data.map((d) => ({
    x: d[LON],
    y: mercY(d[LAT]),
    custom: { lat: d[LAT], magnitude: d[MAGNITUDE], depth: d[DEPTH] },
    marker: {
      radius: sizeForMagnitude(d[MAGNITUDE]),
      fillColor: colorForDepth(d[DEPTH], 0.75),
      lineColor: t.pageBg,
      lineWidth: 1,
    },
  })),
};

// Legend-only proxy series: the swatches use the exact same
// colorForDepth / sizeForMagnitude formulas the real points use.
const depthLegend = [0.02, 0.5, 0.98].map((share) => {
  const depth = depthLo + share * (depthHi - depthLo);
  return {
    type: "scatter",
    name: `Depth ${Math.round(depth)} km`,
    showInLegend: true,
    enableMouseTracking: false,
    data: [],
    marker: { radius: 8, fillColor: colorForDepth(depth, 1), lineColor: t.pageBg, lineWidth: 1 },
  };
});

const magnitudeLegend = [0.15, 0.5, 0.9].map((share) => {
  const magnitude = magLo + share * (magHi - magLo);
  return {
    type: "scatter",
    name: `Magnitude ${magnitude.toFixed(1)}`,
    showInLegend: true,
    enableMouseTracking: false,
    data: [],
    color: "transparent",
    legendSymbolColor: "transparent",
    marker: { enabled: false },
    custom: { legendRadius: sizeForMagnitude(magnitude) },
  };
});

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "scatter",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    zooming: { type: "xy" }, // drag-select zoom + pan for exploring point clusters (core feature)
    events: {
      // Re-projects the coastlines and the belt ribbon through the axes on every
      // redraw, so they stay registered with the points when the view is zoomed.
      render: function () {
        const chart = this;
        const { plotLeft, plotTop, plotWidth, plotHeight } = chart;
        const [xAxis, yAxis] = [chart.xAxis[0], chart.yAxis[0]];
        (chart.geo || []).forEach((el) => el.destroy());
        chart.geo = [];
        chart.geoClip = chart.geoClip || chart.renderer.clipRect(plotLeft, plotTop, plotWidth, plotHeight);
        chart.geoClip.attr({ x: plotLeft, y: plotTop, width: plotWidth, height: plotHeight });
        const px = ([lon, lat]) => [xAxis.toPixels(lon), yAxis.toPixels(mercY(lat))];

        const landPath = COASTS.flatMap((ring) => ring.map((pt, i) => [i === 0 ? "M" : "L", ...px(pt)]).concat([["Z"]]));
        chart.geo.push(
          chart.renderer
            .path(landPath)
            .attr({ fill: t.grid, "fill-opacity": 0.4, "fill-rule": "evenodd", stroke: t.inkSoft, "stroke-width": 1, "stroke-opacity": 0.4, zIndex: 1 })
            .clip(chart.geoClip)
            .add()
        );

        // Soft translucent ribbon tracing the seismic-belt corridor itself.
        const beltPath = ANCHORS.map((a, i) => [i === 0 ? "M" : "L", ...px([a.lon, a.lat])]);
        chart.geo.push(
          chart.renderer
            .path(beltPath)
            .attr({ stroke: t.palette[0], "stroke-width": 26, "stroke-opacity": 0.08, "stroke-linecap": "round", "stroke-linejoin": "round", fill: "none", zIndex: 2 })
            .clip(chart.geoClip)
            .add()
        );

        // Callout labeling the densest cluster (Java-Banda) for orientation.
        const [calloutX, calloutY] = px([108, 7]);
        chart.geo.push(
          chart.renderer
            .text("Java–Banda cluster", calloutX, calloutY)
            .css({ color: t.inkSoft, fontSize: "12px", fontStyle: "italic" })
            .attr({ zIndex: 5 })
            .add()
        );
      },
    },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "scatter-map-geographic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: "Alpide seismic belt · synthetic epicenters, magnitude ≥ 4.0 · Mercator projection",
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: {
    min: Math.min(...lons) - 8,
    max: Math.max(...lons) + 8,
    tickInterval: 20,
    startOnTick: false,
    endOnTick: false,
    title: { text: LON, style: { color: t.inkSoft, fontSize: "16px" } },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    gridLineWidth: 1,
    labels: { style: { color: t.inkSoft, fontSize: "14px" }, format: "{value}°" },
  },
  yAxis: {
    min: mercY(Math.min(...lats) - 6),
    max: mercY(Math.max(...lats) + 6),
    tickPositions: LAT_TICKS.map(mercY),
    startOnTick: false,
    endOnTick: false,
    title: { text: LAT, style: { color: t.inkSoft, fontSize: "16px" } },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    gridLineWidth: 1,
    labels: {
      style: { color: t.inkSoft, fontSize: "14px" },
      formatter: function () {
        return `${Math.round(unMercY(this.value))}°`;
      },
    },
  },
  legend: {
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
    useHTML: true,
    // the legend key of a magnitude entry is a circle at the radius the points use
    labelFormatter: function () {
      const r = this.options.custom?.legendRadius;
      if (r == null) return this.name;
      const d = 2 * r;
      return `<span style="display:inline-block;width:${d}px;height:${d}px;border-radius:50%;background:${t.inkSoft};border:1px solid ${t.pageBg};box-sizing:border-box;vertical-align:middle;margin:0 6px 0 0"></span>${this.name}`;
    },
  },
  tooltip: {
    backgroundColor: t.elevatedBg,
    borderColor: t.inkSoft,
    style: { color: t.ink, fontSize: "14px" },
    pointFormatter: function () {
      return (
        `Lon ${this.x.toFixed(1)}°, Lat ${this.custom.lat.toFixed(1)}°<br/>` +
        `Magnitude ${this.custom.magnitude.toFixed(1)}<br/>` +
        `Depth ${Math.round(this.custom.depth)} km`
      );
    },
  },
  plotOptions: {
    series: { animation: false },
    scatter: { marker: { symbol: "circle" } },
  },
  series: [epicenterSeries, ...depthLegend, ...magnitudeLegend],
});
