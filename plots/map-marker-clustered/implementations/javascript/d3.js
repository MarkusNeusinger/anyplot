// anyplot.ai
// map-marker-clustered: Clustered Marker Map
// Library: d3 7.9.2 | JavaScript 22.24.0
// Quality: pending | Updated: 2026-12-25

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const SPEC_ID = "map-marker-clustered";
const margin = { top: 100, right: 260, bottom: 24, left: 40 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Columns: set these to your data's column names
const STORE = "Store"; // role: label
const LAT = "Latitude"; // role: latitude
const LON = "Longitude"; // role: longitude
const TYPE = "Store type"; // role: category

// Basemap outlines: Natural Earth 1:50m admin-1 states (public domain,
// naturalearthdata.com), simplified to about 600 points. [lon, lat] rings.
const OUTLINES = {"CA":[[[-114.61,34.99],[-114.61,34.91],[-114.56,34.79],[-114.4,34.59],[-114.37,34.49],[-114.13,34.32],[-114.13,34.29],[-114.33,34.14],[-114.42,34.05],[-114.51,33.9],[-114.5,33.69],[-114.52,33.61],[-114.6,33.47],[-114.65,33.43],[-114.7,33.42],[-114.72,33.33],[-114.7,33.17],[-114.65,33.07],[-114.55,33.04],[-114.49,32.98],[-114.47,32.91],[-114.48,32.84],[-114.52,32.77],[-114.58,32.73],[-114.84,32.7],[-117.13,32.53],[-117.14,32.65],[-117.18,32.69],[-117.24,32.66],[-117.27,32.81],[-117.26,32.94],[-117.32,33.1],[-117.47,33.3],[-117.79,33.54],[-117.95,33.62],[-118.08,33.72],[-118.16,33.75],[-118.26,33.76],[-118.29,33.71],[-118.41,33.74],[-118.39,33.86],[-118.51,34.02],[-118.6,34.04],[-118.83,34.02],[-119.14,34.11],[-119.24,34.16],[-119.27,34.26],[-119.61,34.42],[-119.71,34.4],[-119.85,34.41],[-120.05,34.47],[-120.48,34.47],[-120.56,34.54],[-120.64,34.58],[-120.62,34.81],[-120.66,34.95],[-120.63,35.08],[-120.66,35.12],[-120.71,35.16],[-120.86,35.21],[-120.88,35.27],[-120.86,35.37],[-120.9,35.43],[-121.02,35.48],[-121.14,35.61],[-121.28,35.68],[-121.34,35.79],[-121.43,35.86],[-121.47,35.93],[-121.66,36.15],[-121.88,36.33],[-121.91,36.43],[-121.92,36.57],[-121.79,36.73],[-121.81,36.85],[-121.88,36.94],[-122.16,36.99],[-122.39,37.21],[-122.41,37.37],[-122.5,37.54],[-122.51,37.77],[-122.45,37.8],[-122.38,37.79],[-122.37,37.66],[-122.3,37.59],[-122.23,37.56],[-122.17,37.5],[-122.07,37.48],[-122.12,37.54],[-122.22,37.73],[-122.3,37.79],[-122.33,37.9],[-122.39,37.96],[-122.31,38.01],[-122.22,38.04],[-122.09,38.05],[-121.72,38.03],[-121.64,38.06],[-121.53,38.06],[-121.63,38.08],[-121.88,38.08],[-122.03,38.12],[-122.15,38.07],[-122.39,38.14],[-122.48,38.11],[-122.49,37.95],[-122.47,37.84],[-122.52,37.83],[-122.58,37.87],[-122.76,37.95],[-122.93,38.06],[-123.0,37.99],[-122.97,38.1],[-122.98,38.23],[-122.88,38.12],[-122.91,38.2],[-122.99,38.28],[-123.05,38.31],[-123.12,38.45],[-123.29,38.54],[-123.42,38.68],[-123.7,38.91],[-123.72,39.11],[-123.82,39.37],[-123.78,39.51],[-123.78,39.62],[-123.83,39.78],[-123.88,39.86],[-124.11,40.09],[-124.32,40.25],[-124.36,40.37],[-124.37,40.49],[-124.28,40.71],[-124.25,40.74],[-124.25,40.7],[-124.22,40.7],[-124.19,40.77],[-124.22,40.78],[-124.22,40.79],[-124.13,40.97],[-124.14,41.16],[-124.07,41.38],[-124.12,41.62],[-124.16,41.72],[-124.24,41.79],[-124.21,41.89],[-124.21,41.98],[-124.23,42.0],[-120.0,42.0],[-120.0,39.0],[-118.13,37.69],[-116.66,36.59],[-114.61,34.99]]],"ID":[[[-117.04,48.99],[-116.05,48.99],[-116.05,48.0],[-115.86,47.84],[-115.72,47.68],[-115.69,47.61],[-115.71,47.55],[-115.67,47.5],[-115.68,47.47],[-115.71,47.45],[-115.49,47.31],[-115.31,47.23],[-114.94,46.92],[-114.89,46.84],[-114.75,46.73],[-114.66,46.75],[-114.63,46.72],[-114.62,46.68],[-114.56,46.65],[-114.34,46.66],[-114.33,46.6],[-114.35,46.55],[-114.39,46.5],[-114.38,46.45],[-114.44,46.27],[-114.45,46.2],[-114.49,46.16],[-114.46,46.11],[-114.48,46.04],[-114.42,45.98],[-114.4,45.89],[-114.52,45.82],[-114.53,45.78],[-114.5,45.69],[-114.53,45.63],[-114.53,45.58],[-114.3,45.49],[-114.12,45.58],[-114.01,45.66],[-113.99,45.69],[-113.8,45.6],[-113.8,45.54],[-113.77,45.5],[-113.7,45.3],[-113.56,45.14],[-113.5,45.11],[-113.45,45.03],[-113.44,44.99],[-113.47,44.93],[-113.46,44.9],[-113.34,44.81],[-113.23,44.81],[-113.14,44.77],[-113.06,44.67],[-113.05,44.61],[-113.01,44.54],[-113.0,44.48],[-112.85,44.4],[-112.82,44.41],[-112.79,44.46],[-112.72,44.5],[-112.38,44.47],[-112.32,44.53],[-112.23,44.56],[-111.5,44.54],[-111.47,44.56],[-111.49,44.62],[-111.45,44.71],[-111.37,44.75],[-111.3,44.72],[-111.16,44.56],[-111.05,44.5],[-111.05,42.0],[-117.02,42.0],[-117.02,43.81],[-116.96,43.96],[-116.94,44.04],[-116.96,44.08],[-116.95,44.12],[-116.91,44.16],[-116.91,44.2],[-116.95,44.25],[-117.14,44.29],[-117.2,44.34],[-117.2,44.44],[-117.12,44.58],[-116.95,44.77],[-116.86,44.91],[-116.84,44.99],[-116.55,45.46],[-116.48,45.64],[-116.52,45.72],[-116.62,45.8],[-116.76,45.87],[-116.87,45.96],[-116.93,46.06],[-116.95,46.12],[-116.92,46.16],[-116.94,46.23],[-117.04,46.4],[-117.03,46.43],[-117.04,48.99]]],"MT":[[[-114.06,48.99],[-104.03,48.99],[-104.01,45.0],[-111.05,45.0],[-111.05,44.5],[-111.16,44.56],[-111.3,44.72],[-111.37,44.75],[-111.45,44.71],[-111.49,44.62],[-111.47,44.56],[-111.5,44.54],[-112.23,44.56],[-112.32,44.53],[-112.38,44.47],[-112.72,44.5],[-112.79,44.46],[-112.83,44.4],[-112.91,44.42],[-113.0,44.48],[-113.01,44.54],[-113.05,44.61],[-113.06,44.67],[-113.14,44.77],[-113.23,44.81],[-113.34,44.81],[-113.46,44.9],[-113.47,44.93],[-113.44,44.99],[-113.45,45.03],[-113.5,45.11],[-113.56,45.14],[-113.7,45.3],[-113.77,45.5],[-113.8,45.54],[-113.8,45.6],[-113.99,45.69],[-114.01,45.66],[-114.12,45.58],[-114.3,45.49],[-114.53,45.58],[-114.53,45.63],[-114.5,45.69],[-114.53,45.78],[-114.52,45.82],[-114.4,45.89],[-114.42,45.98],[-114.48,46.04],[-114.46,46.11],[-114.49,46.16],[-114.45,46.2],[-114.44,46.27],[-114.38,46.45],[-114.39,46.5],[-114.35,46.55],[-114.33,46.6],[-114.34,46.66],[-114.56,46.65],[-114.62,46.68],[-114.63,46.72],[-114.66,46.75],[-114.75,46.73],[-114.89,46.84],[-114.94,46.92],[-115.31,47.23],[-115.7,47.44],[-115.71,47.45],[-115.68,47.47],[-115.67,47.5],[-115.71,47.55],[-115.69,47.61],[-115.72,47.68],[-115.86,47.84],[-116.05,48.0],[-116.05,48.99],[-114.06,48.99]]],"NV":[[[-114.04,37.0],[-114.04,36.18],[-114.12,36.08],[-114.18,36.03],[-114.23,36.03],[-114.33,36.12],[-114.41,36.15],[-114.51,36.16],[-114.67,36.12],[-114.72,36.08],[-114.74,36.01],[-114.69,35.92],[-114.68,35.73],[-114.65,35.63],[-114.66,35.55],[-114.59,35.35],[-114.61,34.99],[-116.66,36.59],[-118.13,37.69],[-120.0,39.0],[-120.0,42.0],[-114.04,42.0],[-114.04,37.0]]],"OR":[[[-120.0,42.0],[-124.23,42.0],[-124.36,42.12],[-124.42,42.38],[-124.41,42.58],[-124.54,42.81],[-124.35,43.34],[-124.2,43.42],[-124.23,43.44],[-124.29,43.41],[-124.18,43.65],[-124.15,43.69],[-124.1,44.33],[-124.05,44.43],[-124.07,44.52],[-124.04,44.65],[-124.06,44.78],[-123.95,45.4],[-123.96,45.48],[-123.93,45.58],[-123.96,45.84],[-123.95,46.14],[-123.99,46.22],[-123.96,46.23],[-123.91,46.18],[-123.67,46.18],[-123.52,46.22],[-123.47,46.21],[-123.4,46.15],[-123.32,46.14],[-123.12,46.18],[-123.04,46.16],[-122.94,46.11],[-122.84,45.98],[-122.73,45.67],[-122.65,45.63],[-122.2,45.59],[-122.09,45.6],[-121.88,45.69],[-121.66,45.72],[-121.4,45.71],[-121.24,45.69],[-121.18,45.64],[-121.05,45.64],[-120.35,45.73],[-120.16,45.76],[-119.93,45.84],[-119.43,45.93],[-119.18,45.95],[-119.02,46.0],[-116.9,46.0],[-116.87,45.96],[-116.76,45.87],[-116.62,45.8],[-116.52,45.72],[-116.48,45.64],[-116.55,45.46],[-116.74,45.17],[-116.84,44.99],[-116.86,44.91],[-116.95,44.77],[-117.12,44.58],[-117.2,44.44],[-117.2,44.34],[-117.14,44.29],[-116.95,44.25],[-116.91,44.2],[-116.91,44.16],[-116.95,44.12],[-116.96,44.08],[-116.94,44.04],[-116.96,43.96],[-117.02,43.81],[-117.02,42.0],[-120.0,42.0]]],"UT":[[[-109.05,37.0],[-114.04,37.0],[-114.04,42.0],[-111.05,42.0],[-111.05,41.0],[-109.05,41.0],[-109.05,37.0]]],"WA":[[[-122.79,48.99],[-117.04,48.99],[-117.03,46.43],[-117.04,46.4],[-116.94,46.23],[-116.92,46.16],[-116.95,46.12],[-116.9,46.0],[-119.02,46.0],[-119.18,45.95],[-119.43,45.93],[-119.93,45.84],[-120.16,45.76],[-120.35,45.73],[-121.05,45.64],[-121.18,45.64],[-121.24,45.69],[-121.4,45.71],[-121.66,45.72],[-121.88,45.69],[-122.09,45.6],[-122.2,45.59],[-122.65,45.63],[-122.73,45.67],[-122.84,45.98],[-122.94,46.11],[-123.04,46.16],[-123.12,46.18],[-123.22,46.15],[-123.4,46.22],[-123.46,46.27],[-123.65,46.27],[-123.69,46.3],[-123.9,46.27],[-123.96,46.3],[-124.07,46.28],[-124.05,46.37],[-124.04,46.61],[-124.02,46.52],[-123.95,46.43],[-123.89,46.66],[-123.96,46.71],[-124.07,46.74],[-124.11,46.86],[-123.84,46.96],[-123.99,46.98],[-124.04,47.03],[-124.11,47.04],[-124.14,46.95],[-124.2,47.21],[-124.31,47.4],[-124.38,47.66],[-124.46,47.78],[-124.62,47.9],[-124.66,47.97],[-124.7,48.15],[-124.68,48.29],[-124.71,48.38],[-124.63,48.38],[-123.98,48.17],[-123.29,48.12],[-123.16,48.15],[-123.12,48.15],[-123.02,48.08],[-122.97,48.07],[-122.86,48.09],[-122.78,48.14],[-122.74,48.01],[-122.66,47.88],[-122.78,47.74],[-122.8,47.74],[-122.81,47.78],[-122.82,47.79],[-123.05,47.55],[-123.13,47.44],[-123.14,47.39],[-123.14,47.36],[-123.1,47.35],[-122.92,47.41],[-123.07,47.4],[-123.05,47.48],[-122.98,47.56],[-122.81,47.66],[-122.76,47.7],[-122.72,47.76],[-122.61,47.84],[-122.59,47.86],[-122.59,47.93],[-122.53,47.92],[-122.51,47.82],[-122.52,47.77],[-122.63,47.69],[-122.61,47.62],[-122.68,47.61],[-122.59,47.53],[-122.56,47.46],[-122.58,47.29],[-122.6,47.27],[-122.65,47.28],[-122.71,47.32],[-122.77,47.22],[-122.83,47.34],[-122.92,47.29],[-122.99,47.17],[-123.03,47.14],[-122.81,47.15],[-122.7,47.11],[-122.6,47.17],[-122.54,47.28],[-122.42,47.31],[-122.35,47.37],[-122.37,47.6],[-122.41,47.65],[-122.38,47.72],[-122.4,47.78],[-122.32,47.93],[-122.24,48.01],[-122.42,48.18],[-122.39,48.08],[-122.49,48.13],[-122.52,48.16],[-122.52,48.23],[-122.4,48.27],[-122.41,48.29],[-122.54,48.41],[-122.64,48.43],[-122.67,48.47],[-122.66,48.49],[-122.63,48.5],[-122.54,48.49],[-122.5,48.51],[-122.51,48.56],[-122.51,48.67],[-122.56,48.78],[-122.65,48.76],[-122.69,48.79],[-122.79,48.99]],[[-122.57,48.16],[-122.52,48.03],[-122.5,48.08],[-122.37,47.99],[-122.37,47.94],[-122.38,47.92],[-122.41,47.92],[-122.49,47.98],[-122.56,47.99],[-122.6,48.06],[-122.62,48.15],[-122.69,48.17],[-122.75,48.24],[-122.63,48.38],[-122.54,48.32],[-122.54,48.29],[-122.7,48.23],[-122.6,48.2],[-122.57,48.16]]],"WY":[[[-104.02,41.0],[-111.05,41.0],[-111.05,45.0],[-104.04,45.0],[-104.02,41.0]]]};
const FOCUS = ["WA", "OR", "ID"];
const STATE_LABELS = [
  { name: "WASHINGTON", lon: -119.6, lat: 47.95 },
  { name: "OREGON", lon: -120.2, lat: 44.85 },
  { name: "IDAHO", lon: -114.7, lat: 44.6 },
];

// A tiny fixed-seed LCG stands in for the browser's lack of a seeded RNG.
function lcg(seed) {
  let state = seed >>> 0;
  return () => {
    state = (Math.imul(state, 1664525) + 1013904223) >>> 0;
    return state / 4294967296;
  };
}

// Data: stores of an invented chain in a real region. Six metro areas hold
// several stores each; the towns in between hold one store apiece.
const rand = lcg(20260902);
const TYPES = ["Cafe", "Grocery", "Pharmacy", "Hardware"];
const METROS = [
  { name: "Seattle", lon: -122.33, lat: 47.6, n: 74, spread: 0.2, primary: "Cafe" },
  { name: "Portland", lon: -122.67, lat: 45.52, n: 58, spread: 0.18, primary: "Grocery" },
  { name: "Spokane", lon: -117.42, lat: 47.66, n: 24, spread: 0.14, primary: "Hardware" },
  { name: "Boise", lon: -116.2, lat: 43.61, n: 36, spread: 0.16, primary: "Pharmacy" },
  { name: "Eugene", lon: -123.09, lat: 44.05, n: 20, spread: 0.12, primary: "Cafe" },
  { name: "Tri-Cities", lon: -119.2, lat: 46.2, n: 16, spread: 0.1, primary: "Grocery" },
];
const TOWNS = [
  { name: "Bellingham", lon: -122.48, lat: 48.75, type: "Cafe" },
  { name: "Port Angeles", lon: -123.43, lat: 48.12, type: "Hardware" },
  { name: "Wenatchee", lon: -120.31, lat: 47.42, type: "Grocery" },
  { name: "Yakima", lon: -120.51, lat: 46.6, type: "Pharmacy" },
  { name: "Astoria", lon: -123.83, lat: 46.19, type: "Cafe" },
  { name: "Lewiston", lon: -117.02, lat: 46.42, type: "Grocery" },
  { name: "Pendleton", lon: -118.79, lat: 45.67, type: "Hardware" },
  { name: "Bend", lon: -121.31, lat: 44.06, type: "Cafe" },
  { name: "Burns", lon: -119.05, lat: 43.59, type: "Hardware" },
  { name: "Medford", lon: -122.87, lat: 42.33, type: "Pharmacy" },
  { name: "Klamath Falls", lon: -121.78, lat: 42.22, type: "Grocery" },
  { name: "Twin Falls", lon: -114.46, lat: 42.56, type: "Pharmacy" },
  { name: "Pocatello", lon: -112.45, lat: 42.87, type: "Grocery" },
  { name: "Idaho Falls", lon: -112.03, lat: 43.49, type: "Cafe" },
  { name: "Missoula", lon: -114.0, lat: 46.87, type: "Cafe" },
  { name: "Coos Bay", lon: -124.22, lat: 43.37, type: "Hardware" },
];

const data = [];
for (const metro of METROS) {
  for (let i = 0; i < metro.n; i++) {
    const dLon = ((rand() + rand() + rand() - 1.5) / 1.5) * metro.spread;
    const dLat = ((rand() + rand() + rand() - 1.5) / 1.5) * metro.spread * 0.7;
    const type = rand() < 0.6 ? metro.primary : TYPES[Math.floor(rand() * TYPES.length)];
    data.push({ [STORE]: `${metro.name} ${i + 1}`, [LON]: metro.lon + dLon, [LAT]: metro.lat + dLat, [TYPE]: type });
  }
}
for (const town of TOWNS) {
  data.push({ [STORE]: town.name, [LON]: town.lon, [LAT]: town.lat, [TYPE]: town.type });
}

// Plot: reads only data and the constants above
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const types = d3.groupSort(data, (g) => -g.length, (d) => d[TYPE]);
const color = d3.scaleOrdinal().domain(types).range(t.palette);

// Albers conic projection fitted to the three states the chain operates in.
const toFeature = (codes) => ({
  type: "MultiPolygon",
  coordinates: codes.flatMap((c) => OUTLINES[c].map((ring) => [ring])),
});
const pad = 30;
const projection = d3
  .geoAlbers()
  .rotate([120, 0])
  .center([0, 45])
  .parallels([42, 48])
  .fitExtent([[pad, pad], [iw - pad, ih - pad]], toFeature(FOCUS));
const geoPath = d3.geoPath(projection);
const basePoints = data.map((d) => {
  const [x, y] = projection([d[LON], d[LAT]]);
  return { x, y, category: d[TYPE], label: d[STORE] };
});

const mapG = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);
const captureRect = mapG
  .append("rect")
  .attr("width", iw)
  .attr("height", ih)
  .attr("fill", t.pageBg)
  .attr("pointer-events", "all");

// A fixed clip frame keeps the viewport stable while its content pans/zooms.
svg.append("defs").append("clipPath").attr("id", "map-clip").append("rect").attr("width", iw).attr("height", ih);
const zoomLayer = mapG.append("g").attr("clip-path", "url(#map-clip)").append("g");
const landLayer = zoomLayer.append("g");
const labelLayer = zoomLayer.append("g");
const hullLayer = zoomLayer.append("g");
const focusLayer = zoomLayer.append("g");
const markerLayer = zoomLayer.append("g");

// Real state outlines as the basemap; the chain's three states stand out from
// their neighbours. non-scaling-stroke keeps the lines thin while zooming.
for (const [code, rings] of Object.entries(OUTLINES)) {
  const focus = FOCUS.includes(code);
  landLayer
    .append("path")
    .attr("d", geoPath(toFeature([code])))
    .attr("fill", t.ink)
    .attr("fill-opacity", focus ? 0.07 : 0.03)
    .attr("stroke", focus ? t.inkSoft : t.grid)
    .attr("stroke-width", focus ? 1.4 : 1)
    .attr("stroke-linejoin", "round")
    .style("vector-effect", "non-scaling-stroke");
}
labelLayer
  .selectAll("text")
  .data(STATE_LABELS)
  .join("text")
  .attr("x", (d) => projection([d.lon, d.lat])[0])
  .attr("y", (d) => projection([d.lon, d.lat])[1])
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .attr("fill-opacity", 0.75)
  .style("letter-spacing", "0.18em")
  .style("pointer-events", "none")
  .text((d) => d.name);

mapG.append("rect").attr("width", iw).attr("height", ih).attr("fill", "none").attr("stroke", t.inkSoft).attr("stroke-width", 1.5);

// --- Clustering ---------------------------------------------------------------
// Chain (flood-fill) proximity clustering: a point joins a cluster if it's
// within `radius` screen px of ANY member already in it. The radius is fixed on
// screen, so it shrinks in map units as the zoom grows and clusters break up.
function clusterPoints(points, radius) {
  const used = new Array(points.length).fill(false);
  const groups = [];
  for (let i = 0; i < points.length; i++) {
    if (used[i]) continue;
    const group = [points[i]];
    used[i] = true;
    const frontier = [points[i]];
    while (frontier.length) {
      const p = frontier.pop();
      for (let j = 0; j < points.length; j++) {
        if (used[j] || Math.hypot(p.x - points[j].x, p.y - points[j].y) >= radius) continue;
        used[j] = true;
        group.push(points[j]);
        frontier.push(points[j]);
      }
    }
    groups.push(group);
  }
  return groups.map((members) => {
    const counts = d3.rollup(members, (v) => v.length, (m) => m.category);
    return {
      x: d3.mean(members, (m) => m.x),
      y: d3.mean(members, (m) => m.y),
      count: members.length,
      category: Array.from(counts).sort((a, b) => b[1] - a[1])[0][0],
      members,
    };
  });
}

const CLUSTER_RADIUS_PX = 52;
const SCALE_MAX = 9;
const radiusFor = (count) => (count === 1 ? 8 : Math.min(70, 18 + Math.sqrt(count) * 4.5));
const tooltipFor = (d) => (d.count === 1 ? `${d.members[0].label} · ${d.category}` : `${d.count} stores · most common: ${d.category}`);

function showHull(d, k) {
  hullLayer.selectAll("*").remove();
  if (d.count < 2) return;
  const strokeW = 1.5 / k;
  if (d.count === 2) {
    hullLayer
      .selectAll("line")
      .data(d.members)
      .join("line")
      .attr("x1", d.x)
      .attr("y1", d.y)
      .attr("x2", (m) => m.x)
      .attr("y2", (m) => m.y)
      .attr("stroke", color(d.category))
      .attr("stroke-width", strokeW)
      .attr("stroke-dasharray", `${4 / k},${3 / k}`);
    return;
  }
  const hull = d3.polygonHull(d.members.map((m) => [m.x, m.y]));
  if (hull) {
    hullLayer
      .append("polygon")
      .attr("points", hull.map((p) => p.join(",")).join(" "))
      .attr("fill", color(d.category))
      .attr("fill-opacity", 0.12)
      .attr("stroke", color(d.category))
      .attr("stroke-width", strokeW);
  }
}

function zoomToCluster(d) {
  if (d.count < 2) return;
  const k2 = Math.min(SCALE_MAX, d3.zoomTransform(captureRect.node()).k * 2.4);
  const target = d3.zoomIdentity.translate(iw / 2, ih / 2).scale(k2).translate(-d.x, -d.y);
  captureRect.transition().duration(750).call(zoomBehavior.transform, target);
}

// --- Zoom / pan behavior -------------------------------------------------------
// Every zoom event re-clusters for the live zoom level and redraws the markers,
// so cluster membership tracks the zoom instead of a pre-baked state.
function zoomed(event) {
  const k = event.transform.k;
  zoomLayer.attr("transform", event.transform);
  labelLayer.selectAll("text").style("font-size", `${15 / k}px`).style("font-weight", "600");
  const clusters = clusterPoints(basePoints, CLUSTER_RADIUS_PX / k);

  markerLayer
    .selectAll("g.cluster")
    .data(clusters)
    .join((enter) => {
      const g = enter.append("g").attr("class", "cluster");
      g.append("circle");
      g.append("text");
      g.append("title");
      return g;
    })
    .attr("transform", (d) => `translate(${d.x},${d.y})`)
    .style("cursor", (d) => (d.count > 1 ? "pointer" : "default"))
    .on("mouseenter", (e, d) => showHull(d, k))
    .on("mouseleave", () => hullLayer.selectAll("*").remove())
    .on("click", (e, d) => zoomToCluster(d))
    .call((g) => g.select("title").text(tooltipFor))
    .call((g) =>
      g
        .select("circle")
        .attr("r", (d) => radiusFor(d.count) / k)
        .attr("fill", (d) => color(d.category))
        .attr("fill-opacity", (d) => (d.count > 1 ? 0.88 : 1))
        .attr("stroke", t.pageBg)
        .attr("stroke-width", (d) => (d.count > 1 ? 3 : 2) / k)
        .style("vector-effect", "non-scaling-stroke")
    )
    .call((g) =>
      g
        .select("text")
        .attr("text-anchor", "middle")
        .attr("dy", "0.35em")
        .style("font-size", `${17 / k}px`)
        .style("font-weight", "600")
        .style("fill", "#FFFFFF")
        .style("pointer-events", "none")
        .text((d) => (d.count > 1 ? d.count : ""))
    );

  // Focal point: always the largest cluster at the current zoom level.
  const busiest = d3.greatest(clusters, (c) => c.count);
  const ring = busiest && busiest.count > 1 ? [busiest] : [];
  const ringR = (c) => radiusFor(c.count) / k + 10 / k;
  const ringG = focusLayer.selectAll("g").data(ring).join((enter) => {
    const g = enter.append("g").style("pointer-events", "none");
    g.append("circle");
    g.append("text");
    return g;
  });
  ringG
    .select("circle")
    .attr("cx", (c) => c.x)
    .attr("cy", (c) => c.y)
    .attr("r", ringR)
    .attr("fill", "none")
    .attr("stroke", t.ink)
    .attr("stroke-width", 1.5 / k)
    .attr("stroke-dasharray", `${5 / k},${4 / k}`)
    .style("vector-effect", "non-scaling-stroke");
  ringG
    .select("text")
    .attr("x", (c) => c.x)
    .attr("y", (c) => (c.y - ringR(c) - 20 / k > 18 / k ? c.y - ringR(c) - 8 / k : c.y + ringR(c) + 20 / k))
    .attr("text-anchor", "middle")
    .attr("fill", t.ink)
    .attr("stroke", t.pageBg)
    .attr("stroke-width", 4 / k)
    .attr("paint-order", "stroke")
    .style("font-size", `${14 / k}px`)
    .style("font-weight", "600")
    .text("Busiest cluster");
}

const zoomBehavior = d3
  .zoom()
  .scaleExtent([1, SCALE_MAX])
  .translateExtent([[0, 0], [iw, ih]])
  .extent([[0, 0], [iw, ih]])
  .on("zoom", zoomed);
captureRect.call(zoomBehavior).call(zoomBehavior.transform, d3.zoomIdentity);

// --- Title + subtitle -----------------------------------------------------------
const titleText = `Pacific Northwest Store Locator · ${SPEC_ID} · javascript · d3 · anyplot.ai`;
const titleFontSize = titleText.length > 67 ? Math.round((22 * 67) / titleText.length) : 22;
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 44)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", `${titleFontSize}px`)
  .style("font-weight", "600")
  .text(titleText);
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 74)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "16px")
  .text(`${data.length} stores of an invented chain in Washington, Oregon and Idaho — drag to pan, scroll to zoom, click a cluster to expand`);

// --- Legend (dedicated right-margin column, never overlaps map content) --------
const legendW = 220;
const legendH = 50 + types.length * 28 + 30;
const legendG = mapG.append("g").attr("transform", `translate(${iw + 20},0)`);
legendG.append("rect").attr("width", legendW).attr("height", legendH).attr("fill", t.elevatedBg).attr("stroke", t.grid).attr("rx", 6);
legendG.append("text").attr("x", 16).attr("y", 28).attr("fill", t.ink).style("font-size", "16px").style("font-weight", "600").text(TYPE);
types.forEach((type, i) => {
  const gy = 56 + i * 28;
  legendG.append("rect").attr("x", 16).attr("y", gy - 13).attr("width", 16).attr("height", 16).attr("rx", 3).attr("fill", color(type));
  legendG.append("text").attr("x", 40).attr("y", gy).attr("fill", t.inkSoft).style("font-size", "14px").text(type);
});
legendG
  .append("text")
  .attr("x", 16)
  .attr("y", 56 + types.length * 28 + 6)
  .attr("fill", t.inkSoft)
  .style("font-size", "14px")
  .text("Circle size = store count");
legendG
  .append("text")
  .attr("x", 0)
  .attr("y", legendH + 28)
  .attr("fill", t.inkSoft)
  .style("font-size", "14px")
  .text("Outlines: Natural Earth");
