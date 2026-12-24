// anyplot.ai
// map-route-path: Route Path Map
// Library: d3 7.9.2 | JavaScript 22.24.0
// Quality: pending | Updated: 2026-12-24

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Columns: set these to your data's column names
const SEQUENCE = "sequence"; // role: order
const LAT = "lat"; // role: latitude
const LON = "lon"; // role: longitude
const ELEVATION = "Elevation (m)"; // role: value

// Small linear-congruential generator so the waypoint wander is reproducible
// (the browser has no seeded RNG).
let seed = 42;
function rand() {
  seed = (seed * 1103515245 + 12345) & 0x7fffffff;
  return seed / 0x7fffffff;
}

// Data: deterministic mountain-trail GPS track, one record per waypoint
const n = 220;
const data = [];
let lat = 46.82;
let lon = -121.58;
let heading = 95; // degrees from north — overall eastbound traverse through the pass
for (let i = 0; i < n; i++) {
  const progress = i / (n - 1);
  if (i > 0) {
    // Switchback climb: the target bearing oscillates north/south of due
    // east so the trail zigzags up the pass (realistic for a mountain
    // trail, and it fills the canvas — a near-straight bearing leaves the
    // north/south half of the map empty).
    const targetHeading = 95 + 55 * Math.sin(progress * Math.PI * 6);
    heading += (targetHeading - heading) * 0.15 + (rand() - 0.5) * 4;
    const stepM = 45 + rand() * 20; // meters between consecutive GPS fixes
    lat += (stepM * Math.cos((heading * Math.PI) / 180)) / 111320;
    lon += (stepM * Math.sin((heading * Math.PI) / 180)) / (111320 * Math.cos((lat * Math.PI) / 180));
  }
  // Single climb-then-descend profile: trailhead -> pass -> different trailhead
  const elevation = 1450 + 950 * Math.sin(Math.PI * progress) + (rand() - 0.5) * 25;
  data.push({ [SEQUENCE]: i, [LAT]: lat, [LON]: lon, [ELEVATION]: elevation });
}

// Plot: reads only data and the constants above
function haversineM(a, b) {
  const R = 6371000;
  const rad = Math.PI / 180;
  const dLat = (b[LAT] - a[LAT]) * rad;
  const dLon = (b[LON] - a[LON]) * rad;
  const s = Math.sin(dLat / 2) ** 2 + Math.cos(a[LAT] * rad) * Math.cos(b[LAT] * rad) * Math.sin(dLon / 2) ** 2;
  return 2 * R * Math.asin(Math.sqrt(s));
}
let totalDistanceM = 0;
let elevationGainM = 0;
for (let i = 1; i < data.length; i++) {
  totalDistanceM += haversineM(data[i - 1], data[i]);
  const delta = data[i][ELEVATION] - data[i - 1][ELEVATION];
  if (delta > 0) elevationGainM += delta;
}
const totalDistanceKm = totalDistanceM / 1000;
const peak = data.reduce((a, b) => (b[ELEVATION] > a[ELEVATION] ? b : a));
const elevExtent = d3.extent(data, (d) => d[ELEVATION]);
// Imprint marks ramp (colored line on the page), one domain value per stop
const elevColor = d3
  .scaleLinear()
  .domain(t.seqMarks.map(([p]) => elevExtent[0] + p * (elevExtent[1] - elevExtent[0])))
  .range(t.seqMarks.map(([, c]) => c))
  .clamp(true);

// --- Layout ------------------------------------------------------------
const margin = { top: 140, right: 240, bottom: 110, left: 50 };
const mapW = width - margin.left - margin.right;
const mapH = height - margin.top - margin.bottom;

// --- Projection: local Mercator fit to the track's bounding box ------------
const routeLine = { type: "LineString", coordinates: data.map((d) => [d[LON], d[LAT]]) };
const projection = d3.geoMercator().fitExtent(
  [
    [30, 30],
    [mapW - 30, mapH - 30],
  ],
  routeLine,
);
const path = d3.geoPath(projection);

const lonExtent = d3.extent(data, (d) => d[LON]);
const latExtent = d3.extent(data, (d) => d[LAT]);
const pad = 0.01;
const graticule = d3
  .geoGraticule()
  .extent([
    [lonExtent[0] - pad, latExtent[0] - pad],
    [lonExtent[1] + pad, latExtent[1] + pad],
  ])
  .step([0.02, 0.02]);

// --- SVG mount -----------------------------------------------------------
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);
const mapG = g.append("g");

// Map panel — delineates the geographic frame the route sits in
mapG
  .append("rect")
  .attr("x", -10)
  .attr("y", -10)
  .attr("width", mapW + 20)
  .attr("height", mapH + 20)
  .attr("fill", t.elevatedBg)
  .attr("stroke", t.grid)
  .attr("stroke-width", 1);

// Everything under the route is clipped to the map panel
svg
  .append("defs")
  .append("clipPath")
  .attr("id", "map-clip")
  .append("rect")
  .attr("x", -10)
  .attr("y", -10)
  .attr("width", mapW + 20)
  .attr("height", mapH + 20);
const baseG = mapG.append("g").attr("clip-path", "url(#map-clip)");

// Terrain basemap — a synthetic elevation field sampled on a pixel grid through
// the inverse projection, then drawn as banded fills and contour lines with
// d3.contours. A massif centred on the pass with ridges, kept quiet so the
// route stays the focus.
const cell = 8;
const gx0 = -10;
const gy0 = -10;
const gridNx = Math.ceil((mapW + 20) / cell) + 1;
const gridNy = Math.ceil((mapH + 20) / cell) + 1;
const kmPerDegLat = 111.32;
const kmPerDegLon = kmPerDegLat * Math.cos((peak[LAT] * Math.PI) / 180);
const field = new Float64Array(gridNx * gridNy);
for (let j = 0; j < gridNy; j++) {
  for (let i = 0; i < gridNx; i++) {
    const [lo, la] = projection.invert([gx0 + i * cell, gy0 + j * cell]);
    const dx = (lo - peak[LON]) * kmPerDegLon;
    const dy = (la - peak[LAT]) * kmPerDegLat;
    const massif = Math.exp(-(dx * dx + dy * dy) / (2 * 2.6 * 2.6));
    const ridges = 70 * Math.sin(dx * 1.3 + dy * 0.7) * Math.sin(dy * 1.1 - dx * 0.4) + 45 * Math.sin(dx * 2.9 - dy * 2.3);
    field[j * gridNx + i] = elevExtent[0] - 120 + (elevExtent[1] - elevExtent[0] + 120) * massif + ridges;
  }
}
const contourStep = 150;
const contourThresholds = d3.range(
  Math.ceil(d3.min(field) / contourStep) * contourStep,
  d3.max(field),
  contourStep,
);
const contourPath = d3.geoPath(d3.geoIdentity().scale(cell).translate([gx0, gy0]));
const terrainFill = d3
  .scaleLinear()
  .domain([contourThresholds[0], contourThresholds[contourThresholds.length - 1]])
  .range([0.0, 0.2]);
const bands = d3.contours().size([gridNx, gridNy]).thresholds(contourThresholds)(field);
baseG
  .selectAll("path.terrain")
  .data(bands)
  .join("path")
  .attr("class", "terrain")
  .attr("d", contourPath)
  .attr("fill", t.inkSoft)
  .attr("fill-opacity", (d) => terrainFill(d.value))
  .attr("stroke", t.inkSoft)
  .attr("stroke-opacity", 0.3)
  .attr("stroke-width", 0.9);

// Lon/lat graticule — geographic reference grid for spatial context
baseG
  .append("path")
  .datum(graticule)
  .attr("d", path)
  .attr("fill", "none")
  .attr("stroke", t.grid)
  .attr("stroke-width", 0.7)
  .attr("stroke-opacity", 0.6);

// Route — consecutive segments colored by midpoint elevation
const segments = [];
for (let i = 0; i < data.length - 1; i++) {
  segments.push({
    line: {
      type: "LineString",
      coordinates: [
        [data[i][LON], data[i][LAT]],
        [data[i + 1][LON], data[i + 1][LAT]],
      ],
    },
    elevation: (data[i][ELEVATION] + data[i + 1][ELEVATION]) / 2,
  });
}
mapG
  .selectAll("path.route-segment")
  .data(segments)
  .join("path")
  .attr("class", "route-segment")
  .attr("d", (d) => path(d.line))
  .attr("fill", "none")
  .attr("stroke", (d) => elevColor(d.elevation))
  .attr("stroke-width", 4)
  .attr("stroke-linecap", "round")
  .attr("stroke-linejoin", "round");

// Direction arrows — travel-direction indicators along the path (static, not
// simulated interactivity: each arrow is a fixed triangle oriented to the
// local tangent).
const arrowStep = 28;
const arrows = [];
for (let i = arrowStep; i < data.length - 4; i += arrowStep) {
  const p0 = projection([data[i - 2][LON], data[i - 2][LAT]]);
  const p1 = projection([data[i + 2][LON], data[i + 2][LAT]]);
  const mid = projection([data[i][LON], data[i][LAT]]);
  arrows.push({ x: mid[0], y: mid[1], angle: (Math.atan2(p1[1] - p0[1], p1[0] - p0[0]) * 180) / Math.PI });
}
mapG
  .selectAll("path.arrow")
  .data(arrows)
  .join("path")
  .attr("class", "arrow")
  .attr("d", "M -6,-5 L 7,0 L -6,5 Z")
  .attr("transform", (d) => `translate(${d.x},${d.y}) rotate(${d.angle})`)
  .attr("fill", t.pageBg)
  .attr("stroke", t.ink)
  .attr("stroke-width", 1)
  .attr("fill-opacity", 0.9);

// Start (brand green circle) / finish (matte red square) endpoints
const startPt = projection([data[0][LON], data[0][LAT]]);
const endPt = projection([data[data.length - 1][LON], data[data.length - 1][LAT]]);

mapG
  .append("circle")
  .attr("cx", startPt[0])
  .attr("cy", startPt[1])
  .attr("r", 11)
  .attr("fill", t.palette[0])
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 2.5);
mapG
  .append("text")
  .attr("x", startPt[0])
  .attr("y", startPt[1] - 18)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "13px")
  .style("font-weight", "600")
  .text("Start");

const endSize = 16;
mapG
  .append("rect")
  .attr("x", endPt[0] - endSize / 2)
  .attr("y", endPt[1] - endSize / 2)
  .attr("width", endSize)
  .attr("height", endSize)
  .attr("fill", t.palette[4])
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 2.5);
mapG
  .append("text")
  .attr("x", endPt[0])
  .attr("y", endPt[1] - 20)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "13px")
  .style("font-weight", "600")
  .text("Finish");

// North arrow + distance scale bar
const chromeY = mapH + 30;
mapG
  .append("path")
  .attr("d", "M 0,-16 L 7,8 L 0,3 L -7,8 Z")
  .attr("transform", `translate(20,${chromeY - 10})`)
  .attr("fill", t.inkSoft);
mapG
  .append("text")
  .attr("x", 20)
  .attr("y", chromeY + 14)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "12px")
  .text("N");

const meanLat = d3.mean(data, (d) => d[LAT]);
const meanLon = d3.mean(data, (d) => d[LON]);
const degPerKm = 1000 / (111320 * Math.cos((meanLat * Math.PI) / 180));
const [sx0] = projection([meanLon, meanLat]);
const [sx1] = projection([meanLon + degPerKm, meanLat]);
const scaleBarPx = Math.abs(sx1 - sx0);
const scaleX = 60;
mapG
  .append("line")
  .attr("x1", scaleX)
  .attr("x2", scaleX + scaleBarPx)
  .attr("y1", chromeY)
  .attr("y2", chromeY)
  .attr("stroke", t.inkSoft)
  .attr("stroke-width", 2);
for (const x of [scaleX, scaleX + scaleBarPx]) {
  mapG
    .append("line")
    .attr("x1", x)
    .attr("x2", x)
    .attr("y1", chromeY - 5)
    .attr("y2", chromeY + 5)
    .attr("stroke", t.inkSoft)
    .attr("stroke-width", 2);
}
mapG
  .append("text")
  .attr("x", scaleX + scaleBarPx / 2)
  .attr("y", chromeY + 20)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "12px")
  .text("1 km");

mapG
  .append("text")
  .attr("x", mapW)
  .attr("y", chromeY + 20)
  .attr("text-anchor", "end")
  .attr("fill", t.inkSoft)
  .style("font-size", "12px")
  .text(`Terrain contours every ${contourStep} m (illustrative relief)`);

// --- Legend: elevation gradient + endpoint markers --------------------------
const legendW = 26;
const legendH = mapH * 0.45;
const legendX = mapW + 55;
const legendY = mapH * 0.06;
const nStops = 10;

svg
  .append("defs")
  .append("linearGradient")
  .attr("id", "elev-gradient")
  .attr("x1", "0%")
  .attr("y1", "100%")
  .attr("x2", "0%")
  .attr("y2", "0%")
  .selectAll("stop")
  .data(d3.range(nStops + 1))
  .join("stop")
  .attr("offset", (d) => `${(d / nStops) * 100}%`)
  .attr("stop-color", (d) => elevColor(elevExtent[0] + (d / nStops) * (elevExtent[1] - elevExtent[0])));

const legendG = g.append("g").attr("transform", `translate(${legendX},${legendY})`);
const legendTop = 26;
legendG
  .append("rect")
  .attr("y", legendTop)
  .attr("width", legendW)
  .attr("height", legendH)
  .attr("fill", "url(#elev-gradient)")
  .attr("stroke", t.inkSoft)
  .attr("stroke-width", 1);

const legendScale = d3.scaleLinear().domain(elevExtent).range([legendH + legendTop, legendTop]);
const legendAxis = d3
  .axisRight(legendScale)
  .ticks(5)
  .tickFormat((d) => `${Math.round(d)}`);
const legendAxisG = legendG.append("g").attr("transform", `translate(${legendW},0)`).call(legendAxis);
legendAxisG.selectAll("text").attr("fill", t.inkSoft).style("font-size", "13px");
legendAxisG.selectAll("line").attr("stroke", t.grid);
legendAxisG.select(".domain").attr("stroke", t.inkSoft);

legendG
  .append("text")
  .attr("x", legendW / 2)
  .attr("y", -6)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "15px")
  .style("font-weight", "600")
  .text(ELEVATION);

const startLegendY = legendTop + legendH + 55;
legendG
  .append("circle")
  .attr("cx", legendW / 2)
  .attr("cy", startLegendY)
  .attr("r", 8)
  .attr("fill", t.palette[0])
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 2);
legendG
  .append("text")
  .attr("x", legendW + 14)
  .attr("y", startLegendY + 4)
  .attr("fill", t.inkSoft)
  .style("font-size", "13px")
  .text("Start");

const finishLegendY = startLegendY + 32;
legendG
  .append("rect")
  .attr("x", legendW / 2 - 7)
  .attr("y", finishLegendY - 7)
  .attr("width", 14)
  .attr("height", 14)
  .attr("fill", t.palette[4])
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 2);
legendG
  .append("text")
  .attr("x", legendW + 14)
  .attr("y", finishLegendY + 4)
  .attr("fill", t.inkSoft)
  .style("font-size", "13px")
  .text("Finish");

// --- Title -------------------------------------------------------------------
const title = "Backcountry Trail Traverse · map-route-path · javascript · d3 · anyplot.ai";
const titleFontSize = Math.round(22 * (title.length > 67 ? 67 / title.length : 1));

svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 46)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", `${titleFontSize}px`)
  .style("font-weight", "600")
  .text(title);

svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 76)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "15px")
  .text("GPS track of a point-to-point mountain hike, colored by elevation");

svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 102)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "13px")
  .text(`${totalDistanceKm.toFixed(1)} km · ${Math.round(elevationGainM)} m elevation gain · ${data.length} waypoints`);
