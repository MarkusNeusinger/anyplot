// anyplot.ai
// scatter-map-geographic: Scatter Map with Geographic Points
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-02

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// --- Data (in-memory, deterministic) ----------------------------------------
// Synthetic earthquake epicenters traced along the Alpide seismic belt
// (Iberia -> Anatolia -> Himalaya -> Sunda arc). Only the core Highcharts
// bundle is loaded (no highmaps module), so geographic context comes from a
// simplified landmass outline drawn by hand with SVGRenderer (see
// "Geographic context" below) rather than a rendered map projection.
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

// --- Helpers: size + color encoding -----------------------------------------
function sizeForMagnitude(magnitude) {
  const frac = (magnitude - MIN_MAG) / (MAX_MAG - MIN_MAG);
  return 4 + frac * 16;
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
  const [r, g, b] = rampAt(t.seqMarks, (depth - MIN_DEPTH) / (MAX_DEPTH - MIN_DEPTH));
  return `rgba(${r}, ${g}, ${b}, ${alpha})`;
}

// Wherever epicenters crowd together (Zagros, Hindu Kush, Java-Banda) circles
// fuse into a blob even with alpha blending, so markers shrink and lighten in
// proportion to the number of neighbors within a fixed lon/lat radius.
const CROWD_RADIUS = 4;
function neighbors(row) {
  return data.filter((o) => o !== row && Math.hypot(o[LON] - row[LON], o[LAT] - row[LAT]) < CROWD_RADIUS).length;
}

// --- Chart -------------------------------------------------------------------
const epicenterSeries = {
  type: "scatter",
  name: "Epicenters",
  showInLegend: false,
  data: data.map((d) => {
    const crowd = Math.min(1, neighbors(d) / 14);
    return {
      x: d[LON],
      y: d[LAT],
      custom: { magnitude: d[MAGNITUDE], depth: d[DEPTH] },
      marker: {
        radius: sizeForMagnitude(d[MAGNITUDE]) * (1 - 0.35 * crowd),
        fillColor: colorForDepth(d[DEPTH], 0.8 - 0.25 * crowd),
        lineColor: t.pageBg,
        lineWidth: 1,
      },
    };
  }),
};

// Dummy legend-only series — a standard Highcharts technique for a manual
// legend (no interactive module is required; the swatches use the exact same
// colorForDepth / sizeForMagnitude formulas the real points use).
// Representative depths pushed toward each bin's extreme (rather than its
// midpoint) so the three swatches span a wider slice of the imprint_seq
// gradient and stay visually distinguishable at a glance.
const depthLegend = [
  { label: "Depth 5–80 km", depth: 10 },
  { label: "Depth 80–150 km", depth: 145 },
  { label: "Depth 150–300 km", depth: 295 },
].map((bin) => ({
  type: "scatter",
  name: bin.label,
  showInLegend: true,
  enableMouseTracking: false,
  data: [],
  marker: { radius: 9, fillColor: colorForDepth(bin.depth, 1), lineColor: t.pageBg, lineWidth: 1 },
}));

const magnitudeLegend = [
  { label: "Magnitude 4.5", magnitude: 4.5 },
  { label: "Magnitude 6.0", magnitude: 6.0 },
  { label: "Magnitude 7.5", magnitude: 7.5 },
].map((bin) => ({
  type: "scatter",
  name: bin.label,
  showInLegend: true,
  enableMouseTracking: false,
  data: [],
  marker: { radius: sizeForMagnitude(bin.magnitude), fillColor: t.palette[0], lineColor: t.pageBg, lineWidth: 1 },
}));

// Simplified landmass silhouettes (lon/lat polygons, hand-traced and rounded
// by corner cutting) for the land the belt crosses. Drawn on
// chart.events.render via renderer.path() + toPixels() so it re-projects with
// the axes — core Highcharts has no map module.
const LANDMASSES = [
  // S. Europe / N. Africa, Middle East, India, mainland SE Asia (coarse)
  [[-20, 50], [-20, 36], [-9, 36], [-9, 30], [10, 30], [10, 36], [20, 36], [20, 32], [36, 32], [36, 42], [20, 44], [0, 44], [-10, 44], [-20, 50]],
  [[36, 32], [36, 12], [44, 12], [50, 18], [56, 25], [56, 32], [70, 38], [75, 38], [75, 30], [68, 24], [60, 25], [50, 30], [44, 30], [36, 32]],
  [[68, 24], [72, 20], [73, 8], [80, 8], [80, 20], [88, 22], [92, 26], [97, 27], [97, 20], [92, 22], [85, 26], [80, 26], [73, 24], [68, 24]],
  [[92, 26], [97, 27], [105, 23], [108, 16], [105, 10], [100, 7], [97, 15], [94, 16], [92, 20], [92, 26]],
  // Sumatra
  [[95.3, 5.6], [98, 4.2], [100.5, 2], [103.5, -0.5], [106, -3], [106, -5.8], [104.5, -5.8], [102, -4], [100.3, -1], [98.5, 1.5], [97, 3], [95.3, 5.6]],
  // Java and Bali
  [[105.2, -6.8], [106, -5.9], [108, -6.3], [111, -6.5], [112.5, -6.9], [114.5, -7.7], [115.5, -8.4], [113, -8.4], [110, -8], [107, -7.5], [105.2, -6.8]],
  // Borneo
  [[109, 1.6], [111, 1.8], [113.5, 3.2], [116, 6.8], [119, 5.2], [118, 2.5], [117.8, 0.5], [116.5, -2], [116, -3.8], [114, -3.5], [111, -3.2], [110, -2], [109, 1.6]],
  // Sulawesi
  [[119.5, -5.5], [120.4, -2.8], [119.8, -0.8], [121, 0.8], [124.8, 1.5], [123, 0], [121.5, -1.2], [123, -3], [122, -4.7], [120.5, -5.5], [119.5, -5.5]],
  // New Guinea, west to the Banda arc
  [[131, -0.8], [134, -0.8], [136, -2.5], [139, -3], [141, -2.6], [144.5, -3.8], [146.5, -8], [146.5, -15], [143, -9.2], [141, -9.2], [138, -8.4], [137, -5.5], [133, -4], [131, -0.8]],
  // Japan (Honshu and Kyushu)
  [[130.5, 31.5], [132, 33.5], [135, 33.8], [138, 34.6], [140.8, 35.5], [141, 38.5], [142, 40.5], [140, 41], [139.5, 38], [136.5, 37], [135.5, 35.7], [132, 35.5], [130, 33.6], [130.5, 31.5]],
];

// Two rounds of corner cutting round the hand-traced vertices into coast-like curves
function smoothPolygon(points, iterations) {
  let pts = points;
  for (let iter = 0; iter < iterations; iter++) {
    const refined = [];
    for (let i = 0; i < pts.length - 1; i++) {
      const [x0, y0] = pts[i];
      const [x1, y1] = pts[i + 1];
      refined.push([x0 + 0.25 * (x1 - x0), y0 + 0.25 * (y1 - y0)]);
      refined.push([x0 + 0.75 * (x1 - x0), y0 + 0.75 * (y1 - y0)]);
    }
    refined.push(refined[0]);
    pts = refined;
  }
  return pts;
}

function drawGeoContext(chart) {
  if (chart.customGeo) {
    chart.customGeo.forEach((el) => el.destroy());
  }
  chart.customGeo = [];

  const xAxis = chart.xAxis[0];
  const yAxis = chart.yAxis[0];
  if (!chart.customClip) {
    chart.customClip = chart.renderer.clipRect(chart.plotLeft, chart.plotTop, chart.plotWidth, chart.plotHeight);
  } else {
    chart.customClip.attr({ x: chart.plotLeft, y: chart.plotTop, width: chart.plotWidth, height: chart.plotHeight });
  }

  const toPath = (points) =>
    points.map((pt, i) => (i === 0 ? ["M", xAxis.toPixels(pt[0]), yAxis.toPixels(pt[1])] : ["L", xAxis.toPixels(pt[0]), yAxis.toPixels(pt[1])])).concat([["Z"]]);

  LANDMASSES.forEach((poly) => {
    chart.customGeo.push(
      chart.renderer
        .path(toPath(smoothPolygon(poly, 2)))
        .attr({ fill: t.grid, "fill-opacity": 0.4, stroke: t.inkSoft, "stroke-width": 1, "stroke-opacity": 0.35, zIndex: 1 })
        .clip(chart.customClip)
        .add()
    );
  });

  // Soft translucent ribbon tracing the seismic-belt corridor itself.
  const beltPath = ANCHORS.map((a, i) => (i === 0 ? ["M", xAxis.toPixels(a.lon), yAxis.toPixels(a.lat)] : ["L", xAxis.toPixels(a.lon), yAxis.toPixels(a.lat)]));
  chart.customGeo.push(
    chart.renderer
      .path(beltPath)
      .attr({ stroke: t.palette[0], "stroke-width": 26, "stroke-opacity": 0.08, "stroke-linecap": "round", "stroke-linejoin": "round", fill: "none", zIndex: 2 })
      .clip(chart.customClip)
      .add()
  );

  // Callout labeling the densest cluster (Java-Banda) for orientation,
  // anchored above the cluster in open space so it clears both the markers
  // and the trailing Banda-deep point further along the belt.
  const calloutX = xAxis.toPixels(108);
  const calloutY = yAxis.toPixels(7);
  chart.customGeo.push(
    chart.renderer
      .text("Java–Banda cluster", calloutX, calloutY)
      .css({ color: t.inkSoft, fontSize: "12px", fontStyle: "italic" })
      .attr({ zIndex: 5 })
      .add()
  );
}

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "scatter",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    zooming: { type: "xy" }, // drag-select zoom + pan for exploring point clusters (core feature)
    events: { render: function () { drawGeoContext(this); } },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "scatter-map-geographic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: "Alpide seismic belt · synthetic epicenters, magnitude ≥ 4.0",
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: {
    min: -20,
    max: 145,
    tickInterval: 20,
    title: { text: LON, style: { color: t.inkSoft, fontSize: "16px" } },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    gridLineWidth: 1,
    labels: { style: { color: t.inkSoft, fontSize: "14px" }, format: "{value}°" },
  },
  yAxis: {
    min: -15,
    max: 50,
    tickInterval: 10,
    startOnTick: false,
    endOnTick: false,
    title: { text: LAT, style: { color: t.inkSoft, fontSize: "16px" } },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    gridLineWidth: 1,
    labels: { style: { color: t.inkSoft, fontSize: "14px" }, format: "{value}°" },
  },
  legend: {
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
    symbolHeight: 12,
    symbolWidth: 12,
    symbolRadius: 6,
  },
  tooltip: {
    backgroundColor: t.elevatedBg,
    borderColor: t.inkSoft,
    style: { color: t.ink, fontSize: "14px" },
    pointFormatter: function () {
      return (
        `Lon ${this.x.toFixed(1)}°, Lat ${this.y.toFixed(1)}°<br/>` +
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
