// anyplot.ai
// hexbin-map-geographic: Hexagonal Binning Map
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Constants: base-map context and the unit of the measurement
const UNIT = "µg/m³";
const HEX_SIZE = 24; // hexagon center-to-corner, CSS px
// Coastline waypoints (west to east): the sea lies south of this line
const COAST_LON_LAT = [
  [-74.34, 40.655],
  [-74.26, 40.645],
  [-74.2, 40.615],
  [-74.12, 40.605],
  [-74.04, 40.62],
  [-73.98, 40.595],
  [-73.94, 40.575],
  [-73.9, 40.56],
];
// River waypoints: a water band that joins the sea, drawn under the hexagons
const RIVER_LON_LAT = [
  [-74.04, 40.62],
  [-74.0, 40.68],
  [-73.97, 40.74],
  [-73.9, 40.82],
  [-73.82, 40.88],
  [-73.7, 40.94],
];
// Street grid: spacing in degrees of the avenues (north-south) and streets (east-west)
const GRID_STEP_LON = 0.04;
const GRID_STEP_LAT = 0.03;

// Columns: set these to your data's column names
const LON = "Longitude"; // role: lon
const LAT = "Latitude"; // role: lat
const VALUE = "PM2.5"; // role: value

// Data: air-quality sensor readings across a river-adjacent metro area; replace with your own records
const data = (() => {
  let seed = 42;
  const nextRandom = () => {
    seed = (1103515245 * seed + 12345) % 2147483648;
    return seed / 2147483648;
  };
  const randomGaussian = () => {
    const u1 = Math.max(nextRandom(), 1e-6);
    const u2 = nextRandom();
    return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
  };
  const clamp = (value, lo, hi) => Math.max(lo, Math.min(hi, value));
  const [lonMin, lonMax, latMin, latMax] = [-74.32, -73.68, 40.58, 40.92];
  const hotspots = [
    { lon: -74.1, lat: 40.7, spread: 0.045, boost: 24 }, // industrial zone
    { lon: -73.95, lat: 40.78, spread: 0.05, boost: 16 }, // highway interchange
    { lon: -73.8, lat: 40.62, spread: 0.04, boost: 20 }, // downtown core
  ];
  const rows = [];
  for (let i = 0; i < 5000; i += 1) {
    const roll = nextRandom();
    let lon;
    let lat;
    let baseValue;
    if (roll < 0.72) {
      const hs = hotspots[Math.min(hotspots.length - 1, Math.floor(nextRandom() * hotspots.length))];
      lon = hs.lon + randomGaussian() * hs.spread;
      lat = hs.lat + randomGaussian() * hs.spread;
      const dist = Math.hypot(lon - hs.lon, lat - hs.lat) / hs.spread;
      baseValue = 7 + hs.boost * Math.exp(-0.5 * dist * dist) + randomGaussian() * 2;
    } else {
      lon = lonMin + nextRandom() * (lonMax - lonMin);
      lat = latMin + nextRandom() * (latMax - latMin);
      baseValue = 6 + randomGaussian() * 1.5;
    }
    rows.push({
      [LON]: clamp(lon, lonMin, lonMax),
      [LAT]: clamp(lat, latMin, latMax),
      [VALUE]: Math.max(1, baseValue),
    });
  }
  return rows;
})();

// Plot: reads only data and the constants above
const margin = { top: 110, right: 230, bottom: 90, left: 90 };
const mapW = width - margin.left - margin.right;
const mapH = height - margin.top - margin.bottom;

const points = data.filter((d) => d[LON] != null && d[LAT] != null && d[VALUE] != null);
const [lonMin, lonMax] = d3.extent(points, (d) => d[LON]);
const [latMin, latMax] = d3.extent(points, (d) => d[LAT]);
const xScale = d3.scaleLinear().domain([lonMin, lonMax]).range([0, mapW]);
const yScale = d3.scaleLinear().domain([latMin, latMax]).range([mapH, 0]);

// Hexagonal binning (axial cube-rounding, pointy-top hexagons)
function cubeRound(qf, rf) {
  const yf = -qf - rf;
  let rx = Math.round(qf);
  let ry = Math.round(yf);
  let rz = Math.round(rf);
  const dx = Math.abs(rx - qf);
  const dy = Math.abs(ry - yf);
  const dz = Math.abs(rz - rf);
  if (dx > dy && dx > dz) rx = -ry - rz;
  else if (dy > dz) ry = -rx - rz;
  else rz = -rx - ry;
  return [rx, rz];
}

function pixelToAxial(px, py, size) {
  const q = ((Math.sqrt(3) / 3) * px - py / 3) / size;
  const r = ((2 / 3) * py) / size;
  return cubeRound(q, r);
}

function axialToPixel(q, r, size) {
  return [size * (Math.sqrt(3) * q + (Math.sqrt(3) / 2) * r), size * 1.5 * r];
}

function hexPoints(cx, cy, size) {
  return d3.range(6).map((i) => {
    const angle = (Math.PI / 180) * (60 * i - 30);
    return [cx + size * Math.cos(angle), cy + size * Math.sin(angle)];
  });
}

const bins = new Map();
for (const p of points) {
  const [q, r] = pixelToAxial(xScale(p[LON]), yScale(p[LAT]), HEX_SIZE);
  const key = `${q},${r}`;
  let bin = bins.get(key);
  if (!bin) {
    bin = { q, r, count: 0, sum: 0 };
    bins.set(key, bin);
  }
  bin.count += 1;
  bin.sum += p[VALUE];
}
const hexData = Array.from(bins.values()).map((b) => ({
  ...b,
  mean: b.sum / b.count,
  center: axialToPixel(b.q, b.r, HEX_SIZE),
}));

// Imprint sequential ramp (fields stops: colored cells fill the plot)
const [meanMin, meanMax] = d3.extent(hexData, (d) => d.mean);
const countMax = d3.max(hexData, (d) => d.count);
const color = d3
  .scaleLinear()
  .domain(t.seqFields.map(([p]) => meanMin + p * (meanMax - meanMin)))
  .range(t.seqFields.map(([, c]) => c))
  .clamp(true);
const hexOpacity = d3.scaleLinear().domain([1, countMax]).range([0.55, 0.92]).clamp(true);
// Sparse cells get a firmer stroke to stay legible against the page; dense cells
// get a near-invisible stroke so the outline doesn't compete with the fill.
const hexStrokeOpacity = d3.scaleLinear().domain([1, countMax]).range([0.85, 0.18]).clamp(true);

// SVG mount
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

svg
  .append("defs")
  .append("clipPath")
  .attr("id", "map-clip")
  .append("rect")
  .attr("width", mapW)
  .attr("height", mapH);
const mapG = g.append("g").attr("clip-path", "url(#map-clip)");

// Base map under the hexagons: street grid on land, sea and river as water
const geoLine = d3
  .line()
  .x((d) => xScale(d[0]))
  .y((d) => yScale(d[1]))
  .curve(d3.curveBasis);
const WATER_COLOR = t.palette[2]; // semantic exception: water takes the Imprint blue

const avenues = d3.range(Math.ceil(lonMin / GRID_STEP_LON) * GRID_STEP_LON, lonMax, GRID_STEP_LON);
const streets = d3.range(Math.ceil(latMin / GRID_STEP_LAT) * GRID_STEP_LAT, latMax, GRID_STEP_LAT);
mapG
  .selectAll("line.street")
  .data([
    ...avenues.map((lon) => ({ x1: xScale(lon), x2: xScale(lon), y1: 0, y2: mapH })),
    ...streets.map((lat) => ({ x1: 0, x2: mapW, y1: yScale(lat), y2: yScale(lat) })),
  ])
  .join("line")
  .attr("class", "street")
  .attr("x1", (d) => d.x1)
  .attr("x2", (d) => d.x2)
  .attr("y1", (d) => d.y1)
  .attr("y2", (d) => d.y2)
  .attr("stroke", t.inkSoft)
  .attr("stroke-width", 1.5)
  .attr("opacity", 0.18);

// Sea: closed below the coastline, with an opaque page-colored base so streets stop at the shore
const seaPath = d3
  .line()
  .x((d) => xScale(d[0]))
  .y((d) => yScale(d[1]))
  .curve(d3.curveCatmullRom)(COAST_LON_LAT);
const seaD = `${seaPath}L${mapW + 10},${mapH + 10}L-10,${mapH + 10}Z`;
for (const [fill, alpha] of [
  [t.pageBg, 1],
  [WATER_COLOR, 0.28],
]) {
  mapG.append("path").attr("d", seaD).attr("fill", fill).attr("opacity", alpha);
}
mapG
  .append("path")
  .attr("d", seaPath)
  .attr("fill", "none")
  .attr("stroke", WATER_COLOR)
  .attr("stroke-width", 3)
  .attr("opacity", 0.8);

mapG
  .append("path")
  .datum(RIVER_LON_LAT)
  .attr("d", geoLine)
  .attr("fill", "none")
  .attr("stroke", WATER_COLOR)
  .attr("stroke-width", 22)
  .attr("stroke-linecap", "round")
  .attr("stroke-linejoin", "round")
  .attr("opacity", 0.3);

// Tooltip: real hover, only live in the exported interactive HTML
const tooltip = d3
  .select("#container")
  .append("div")
  .style("position", "fixed")
  .style("pointer-events", "none")
  .style("opacity", 0)
  .style("background", t.elevatedBg)
  .style("color", t.ink)
  .style("border", `1px solid ${t.grid}`)
  .style("border-radius", "6px")
  .style("padding", "8px 10px")
  .style("font-size", "13px")
  .style("font-family", "sans-serif")
  .style("line-height", "1.5")
  .style("box-shadow", "0 2px 8px rgba(0,0,0,0.25)")
  .style("transition", "opacity 0.1s linear");

// Hexagons: mean per cell as color, sample count as transparency
mapG
  .selectAll("polygon.hex")
  .data(hexData)
  .join("polygon")
  .attr("class", "hex")
  .attr("points", (d) =>
    hexPoints(d.center[0], d.center[1], HEX_SIZE * 0.96)
      .map((p) => p.join(","))
      .join(" "),
  )
  .attr("fill", (d) => color(d.mean))
  .attr("fill-opacity", (d) => hexOpacity(d.count))
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 1.2)
  .attr("stroke-opacity", (d) => hexStrokeOpacity(d.count))
  .style("cursor", "pointer")
  .on("mouseenter", function () {
    d3.select(this).attr("stroke", t.ink).attr("stroke-width", 2).attr("stroke-opacity", 1);
    tooltip.style("opacity", 1);
  })
  .on("mousemove", function (event, d) {
    const lon = xScale.invert(d.center[0]);
    const lat = yScale.invert(d.center[1]);
    tooltip
      .style("left", `${event.clientX + 16}px`)
      .style("top", `${event.clientY + 16}px`)
      .html(
        `<strong>Count:</strong> ${d.count}<br>` +
          `<strong>Sum:</strong> ${d.sum.toFixed(1)} ${UNIT}<br>` +
          `<strong>Mean:</strong> ${d.mean.toFixed(1)} ${UNIT}<br>` +
          `<strong>Center:</strong> ${lon.toFixed(3)}°, ${lat.toFixed(3)}°`,
      );
  })
  .on("mouseleave", function (event, d) {
    d3.select(this)
      .attr("stroke", t.pageBg)
      .attr("stroke-width", 1.2)
      .attr("stroke-opacity", hexStrokeOpacity(d.count));
    tooltip.style("opacity", 0);
  });

// Map frame + lon/lat axes
g.append("rect")
  .attr("width", mapW)
  .attr("height", mapH)
  .attr("fill", "none")
  .attr("stroke", t.inkSoft)
  .attr("stroke-width", 1)
  .attr("stroke-opacity", 0.5);

const lonAxisG = g
  .append("g")
  .attr("transform", `translate(0,${mapH})`)
  .call(
    d3
      .axisBottom(xScale)
      .ticks(6)
      .tickFormat((d) => `${d.toFixed(2)}°`),
  );
const latAxisG = g.append("g").call(
  d3
    .axisLeft(yScale)
    .ticks(5)
    .tickFormat((d) => `${d.toFixed(2)}°`),
);
for (const axisG of [lonAxisG, latAxisG]) {
  axisG.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
  axisG.selectAll("line").attr("stroke", t.grid);
  axisG.select(".domain").attr("stroke", t.inkSoft);
}

g.append("text")
  .attr("x", mapW / 2)
  .attr("y", mapH + 56)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text(LON);

g.append("text")
  .attr("transform", "rotate(-90)")
  .attr("x", -mapH / 2)
  .attr("y", -56)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text(LAT);

// Legend: colorbar for the mean
const legendW = 26;
const legendH = mapH * 0.6;
const legendX = mapW + 55;
const legendY = (mapH - legendH) / 2;

svg
  .append("defs")
  .append("linearGradient")
  .attr("id", "legend-gradient")
  .attr("x1", "0%")
  .attr("y1", "100%")
  .attr("x2", "0%")
  .attr("y2", "0%")
  .selectAll("stop")
  .data(t.seqFields)
  .join("stop")
  .attr("offset", ([p]) => `${p * 100}%`)
  .attr("stop-color", ([, c]) => c);

const legendG = g.append("g").attr("transform", `translate(${legendX},${legendY})`);
legendG
  .append("rect")
  .attr("width", legendW)
  .attr("height", legendH)
  .attr("fill", "url(#legend-gradient)")
  .attr("stroke", t.inkSoft)
  .attr("stroke-width", 1);

const legendAxisG = legendG
  .append("g")
  .attr("transform", `translate(${legendW},0)`)
  .call(
    d3
      .axisRight(d3.scaleLinear().domain([meanMin, meanMax]).range([legendH, 0]))
      .ticks(5)
      .tickFormat((d) => d.toFixed(0)),
  );
legendAxisG.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
legendAxisG.selectAll("line").attr("stroke", t.grid);
legendAxisG.select(".domain").attr("stroke", t.inkSoft);

legendG
  .append("text")
  .attr("x", legendW / 2)
  .attr("y", -18)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .style("font-weight", "600")
  .text(`Mean ${VALUE}`);
legendG
  .append("text")
  .attr("x", legendW / 2)
  .attr("y", -2)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "13px")
  .text(`(${UNIT})`);

// Title
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 50)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "24px")
  .style("font-weight", "600")
  .text("hexbin-map-geographic · javascript · d3 · anyplot.ai");

svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 78)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "15px")
  .text(`Color: mean ${VALUE} · Opacity: sample count`);
