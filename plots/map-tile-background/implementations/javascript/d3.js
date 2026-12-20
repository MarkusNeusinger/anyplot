// anyplot.ai
// map-tile-background: Map with Tile Background
// Library: d3 7.9.2 | JavaScript 22.24.0
// Quality: pending | Updated: 2026-12-20

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Columns: set these to your data's column names
const STATION = "Station"; // role: label
const LAT = "Latitude (°N)"; // role: lat
const LON = "Longitude (°E)"; // role: lon
const RIDES = "Daily rides"; // role: value
const LABEL_DX = "Label offset x (px)"; // role: extra
const LABEL_DY = "Label offset y (px)"; // role: extra

// Data: replace this block with your own records, one object per row.
// Barcelona Bicing bike-share stations. The runtime is offline (no fetch/CDN),
// so the tile background below is a deterministic, procedurally generated
// street-grid basemap rather than a fetched OSM/CartoDB raster. The label
// offsets spread the stations of the dense city centre apart; a row without
// them gets a radial label placement.
const data = [
  { [STATION]: "Plaça Catalunya", [LAT]: 41.387, [LON]: 2.1701, [RIDES]: 1450, [LABEL_DX]: 0, [LABEL_DY]: -50 },
  { [STATION]: "Passeig de Gràcia", [LAT]: 41.3917, [LON]: 2.1649, [RIDES]: 1280, [LABEL_DX]: 62, [LABEL_DY]: -20 },
  { [STATION]: "Rambla Catalunya", [LAT]: 41.39, [LON]: 2.162, [RIDES]: 990, [LABEL_DX]: -62, [LABEL_DY]: 10 },
  { [STATION]: "Sagrada Família", [LAT]: 41.4036, [LON]: 2.1744, [RIDES]: 980, [LABEL_DX]: null, [LABEL_DY]: null },
  { [STATION]: "Barceloneta Beach", [LAT]: 41.3784, [LON]: 2.1925, [RIDES]: 1120, [LABEL_DX]: null, [LABEL_DY]: null },
  { [STATION]: "Gòtic · Pl. Sant Jaume", [LAT]: 41.3825, [LON]: 2.1769, [RIDES]: 860, [LABEL_DX]: -62, [LABEL_DY]: 26 },
  { [STATION]: "Park Güell", [LAT]: 41.4145, [LON]: 2.1527, [RIDES]: 640, [LABEL_DX]: null, [LABEL_DY]: null },
  { [STATION]: "El Born", [LAT]: 41.385, [LON]: 2.1815, [RIDES]: 790, [LABEL_DX]: 55, [LABEL_DY]: -36 },
  { [STATION]: "Montjuïc · Fundació Miró", [LAT]: 41.369, [LON]: 2.159, [RIDES]: 420, [LABEL_DX]: null, [LABEL_DY]: null },
  { [STATION]: "Poble Sec", [LAT]: 41.3735, [LON]: 2.162, [RIDES]: 560, [LABEL_DX]: 58, [LABEL_DY]: 26 },
  { [STATION]: "Vila de Gràcia", [LAT]: 41.402, [LON]: 2.156, [RIDES]: 710, [LABEL_DX]: null, [LABEL_DY]: null },
  { [STATION]: "Diagonal Mar", [LAT]: 41.409, [LON]: 2.214, [RIDES]: 480, [LABEL_DX]: null, [LABEL_DY]: null },
  { [STATION]: "Port Vell", [LAT]: 41.3755, [LON]: 2.183, [RIDES]: 870, [LABEL_DX]: null, [LABEL_DY]: null },
  { [STATION]: "Sant Antoni Market", [LAT]: 41.3757, [LON]: 2.1636, [RIDES]: 730, [LABEL_DX]: -62, [LABEL_DY]: -7 },
];

// Plot: reads only data and the constants above
// --- Layout ------------------------------------------------------------
const margin = { top: 96, right: 40, bottom: 40, left: 40 };
const mapX0 = margin.left;
const mapY0 = margin.top;
const mapX1 = width - margin.right;
const mapY1 = height - margin.bottom;
const mapW = mapX1 - mapX0;
const mapH = mapY1 - mapY0;

// --- Fit-bounds projection (equirectangular, latitude-corrected) -----------
// Auto-fits the initial view to the padded data extent, the way a real tile
// map's fitBounds() call would before picking a zoom level.
const lats = data.map((d) => d[LAT]);
const lons = data.map((d) => d[LON]);
let latMin = d3.min(lats);
let latMax = d3.max(lats);
let lonMin = d3.min(lons);
let lonMax = d3.max(lons);
const latPad = Math.max((latMax - latMin) * 0.28, 0.008);
const lonPad = Math.max((lonMax - lonMin) * 0.28, 0.008);
latMin -= latPad;
latMax += latPad;
lonMin -= lonPad;
lonMax += lonPad;

const projection = d3.geoMercator().fitExtent(
  [
    [mapX0, mapY0],
    [mapX1, mapY1],
  ],
  { type: "MultiPoint", coordinates: [[lonMin, latMin], [lonMax, latMax]] },
);
const projX = (lon) => projection([lon, 0])[0];
const projY = (lat) => projection([0, lat])[1];

const zoomLevel = Math.max(10, Math.min(18, Math.round(Math.log2((360 * mapW) / (256 * (lonMax - lonMin))))));

// --- Basemap tones (theme-adaptive, decorative — not data colors) ----------
// Derived from the Imprint chrome/categorical tokens by blending toward the
// page background, instead of introducing custom hex values.
const blend = (hex, amt) => d3.interpolateRgb(t.pageBg, hex)(amt);
const providers = ["Streets", "Terrain", "Satellite"];
const tones = {
  Streets: {
    land: blend(t.inkSoft, 0.1),
    block: blend(t.inkSoft, 0.18),
    park: blend(t.palette[7], 0.22), // lime
    water: blend(t.palette[2], 0.24), // blue
  },
  Terrain: {
    land: blend(t.palette[7], 0.16), // lime
    block: blend(t.palette[7], 0.28),
    park: blend(t.palette[7], 0.42),
    water: blend(t.palette[2], 0.26),
  },
  Satellite: {
    land: blend(t.palette[2], 0.28), // blue
    block: blend(t.palette[5], 0.3), // cyan
    park: blend(t.palette[7], 0.26),
    water: blend(t.palette[2], 0.48),
  },
};
let activeProvider = "Streets";
const streetStroke = t.grid;

// --- SVG mount ---------------------------------------------------------
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);

svg
  .append("clipPath")
  .attr("id", "map-viewport")
  .append("rect")
  .attr("x", mapX0)
  .attr("y", mapY0)
  .attr("width", mapW)
  .attr("height", mapH)
  .attr("rx", 18);

const mapG = svg.append("g").attr("clip-path", "url(#map-viewport)");

// Static land base — always fills the viewport regardless of pan/zoom, the
// way a real tile layer falls back to a base color while tiles load.
const bgRect = mapG
  .append("rect")
  .attr("x", mapX0)
  .attr("y", mapY0)
  .attr("width", mapW)
  .attr("height", mapH)
  .attr("fill", tones[activeProvider].land);

// Everything that should pan/zoom together lives inside this group.
const zoomLayer = mapG.append("g").attr("class", "zoom-layer");

// --- Synthetic tile texture: deterministic street-grid basemap -------------
// Fixed-hash pseudo-noise (no Math.random) so the "tiles" are reproducible.
// Evokes Barcelona's Eixample grid blocks, with a coastline band toward the
// bottom-right standing in for the Mediterranean. The grid extends a buffer
// of cells beyond the viewport so panning/zooming still reveals basemap
// texture instead of bare background.
function blockHash(i, j) {
  const s = Math.sin(i * 12.9898 + j * 78.233) * 43758.5453;
  return s - Math.floor(s);
}

const cell = 42;
const gap = 3;
const bufferCells = 4;
const cols = Math.ceil(mapW / cell) + 1 + bufferCells * 2;
const rows = Math.ceil(mapH / cell) + 1 + bufferCells * 2;

const blocks = [];
for (let j = 0; j < rows; j += 1) {
  for (let i = 0; i < cols; i += 1) {
    const gx = mapX0 + (i - bufferCells) * cell;
    const gy = mapY0 + (j - bufferCells) * cell;
    const [cLon, cLat] = projection.invert([gx + cell / 2, gy + cell / 2]);
    // Mediterranean coast: a straight SW-NE line through Barcelona's waterfront.
    const isWater = cLon > 2.164 + 1.2 * (cLat - 41.35);
    // Montjuïc hill and Park Güell / Collserola foothills stay green.
    const inPark =
      Math.hypot((cLon - 2.16) * 0.75, cLat - 41.366) < 0.008 || Math.hypot((cLon - 2.1527) * 0.75, cLat - 41.4145) < 0.006;
    const h = blockHash(i, j);
    let kind = null;
    if (isWater) kind = "water";
    else if (inPark || h > 0.96) kind = "park";
    else if (h > 0.2) kind = "block";
    if (kind) blocks.push({ x: gx, y: gy, kind, isWater });
  }
}

const blockSel = zoomLayer
  .selectAll("rect.block")
  .data(blocks)
  .join("rect")
  .attr("class", "block")
  .attr("x", (d) => d.x + (d.isWater ? 0 : gap / 2))
  .attr("y", (d) => d.y + (d.isWater ? 0 : gap / 2))
  .attr("width", (d) => cell - (d.isWater ? 0 : gap))
  .attr("height", (d) => cell - (d.isWater ? 0 : gap))
  .attr("rx", (d) => (d.isWater ? 0 : 7))
  .attr("fill", (d) => tones[activeProvider][d.kind]);

const streetLines = [];
for (let i = 0; i <= cols; i += 1) {
  const gx = mapX0 + (i - bufferCells) * cell;
  streetLines.push({ x1: gx, y1: mapY0 - bufferCells * cell, x2: gx, y2: mapY1 + bufferCells * cell });
}
for (let j = 0; j <= rows; j += 1) {
  const gy = mapY0 + (j - bufferCells) * cell;
  streetLines.push({ x1: mapX0 - bufferCells * cell, y1: gy, x2: mapX1 + bufferCells * cell, y2: gy });
}

// Avinguda Diagonal: the avenue cutting diagonally across the Eixample grid.
zoomLayer
  .append("line")
  .attr("x1", projX(2.115))
  .attr("y1", projY(41.395))
  .attr("x2", projX(2.226))
  .attr("y2", projY(41.4115))
  .attr("stroke", t.inkSoft)
  .attr("stroke-opacity", 0.5)
  .attr("stroke-width", 6)
  .attr("stroke-linecap", "round");

zoomLayer
  .selectAll("line.street")
  .data(streetLines)
  .join("line")
  .attr("class", "street")
  .attr("x1", (d) => d.x1)
  .attr("y1", (d) => d.y1)
  .attr("x2", (d) => d.x2)
  .attr("y2", (d) => d.y2)
  .attr("stroke", streetStroke)
  .attr("stroke-width", 1);

// --- Station markers: color-encode daily rides via imprint_seq -------------
const rideExtent = d3.extent(data, (d) => d[RIDES]);
const colorScale = d3
  .scaleLinear()
  .domain(t.seqMarks.map(([p]) => rideExtent[0] + p * (rideExtent[1] - rideExtent[0])))
  .range(t.seqMarks.map(([, c]) => c))
  .clamp(true);
const markerR = 14;

zoomLayer
  .selectAll("circle.station")
  .data(data)
  .join("circle")
  .attr("class", "station")
  .attr("cx", (d) => projX(d[LON]))
  .attr("cy", (d) => projY(d[LAT]))
  .attr("r", markerR)
  .attr("fill", (d) => colorScale(d[RIDES]))
  .attr("stroke", t.ink)
  .attr("stroke-width", 2)
  .attr("fill-opacity", 0.92);

// --- Station labels: radial placement + measured halo for legibility -------
// Stations with explicit offsets in the data (the dense city centre) use them;
// every other station is pushed radially away from the map centre.
const centerX = mapX0 + mapW / 2;
const centerY = mapY0 + mapH / 2;
const labelG = zoomLayer.append("g");

for (const d of data) {
  const px = projX(d[LON]);
  const py = projY(d[LAT]);
  let lx;
  let ly;
  let anchor;
  if (d[LABEL_DX] != null && d[LABEL_DY] != null) {
    const ox = d[LABEL_DX];
    lx = px + ox;
    ly = py + d[LABEL_DY];
    anchor = ox >= 0 ? "start" : "end";
  } else {
    const dx = px - centerX;
    const dy = py - centerY;
    const norm = Math.hypot(dx, dy) || 1;
    lx = px + (dx / norm) * 48;
    ly = py + (dy / norm) * 30;
    anchor = dx >= 0 ? "start" : "end";
  }

  const grp = labelG.append("g");
  const text = grp
    .append("text")
    .attr("x", lx)
    .attr("y", ly)
    .attr("text-anchor", anchor)
    .attr("dominant-baseline", "middle")
    .style("font-size", "13px")
    .style("font-weight", "500")
    .attr("fill", t.ink)
    .text(d[STATION]);

  const bbox = text.node().getBBox();
  grp
    .insert("rect", "text")
    .attr("x", bbox.x - 5)
    .attr("y", bbox.y - 3)
    .attr("width", bbox.width + 10)
    .attr("height", bbox.height + 6)
    .attr("rx", 4)
    .attr("fill", t.elevatedBg)
    .attr("fill-opacity", 0.88);
}

// Map viewport frame (drawn above the zoom layer, stays fixed while panning)
svg
  .append("rect")
  .attr("x", mapX0)
  .attr("y", mapY0)
  .attr("width", mapW)
  .attr("height", mapH)
  .attr("rx", 18)
  .attr("fill", "none")
  .attr("stroke", t.inkSoft)
  .attr("stroke-width", 1.5);

// --- Pan & zoom: d3.zoom() on a capture rect drives the map group ----------
const zoomBehavior = d3
  .zoom()
  .scaleExtent([1, 4])
  .extent([
    [mapX0, mapY0],
    [mapX1, mapY1],
  ])
  .translateExtent([
    [mapX0 - bufferCells * cell, mapY0 - bufferCells * cell],
    [mapX1 + bufferCells * cell, mapY1 + bufferCells * cell],
  ])
  .on("zoom", (event) => {
    zoomLayer.attr("transform", event.transform);
  });

mapG
  .append("rect")
  .attr("class", "zoom-capture")
  .attr("x", mapX0)
  .attr("y", mapY0)
  .attr("width", mapW)
  .attr("height", mapH)
  .attr("fill", "transparent")
  .style("pointer-events", "all")
  .style("cursor", "grab")
  .call(zoomBehavior);

// --- Legend: rides color scale + functional tile-provider switcher ---------
const legendX = mapX1 - 158;
const legendBarY = mapY0 + 54;
const legendBarH = 120;
const legendBoxH = 54 + legendBarH + 20 + providers.length * 22 + 12;

svg
  .append("rect")
  .attr("x", legendX - 16)
  .attr("y", mapY0 + 14)
  .attr("width", 158)
  .attr("height", legendBoxH)
  .attr("rx", 10)
  .attr("fill", t.elevatedBg)
  .attr("fill-opacity", 0.92)
  .attr("stroke", t.inkSoft)
  .attr("stroke-width", 1);

svg
  .append("text")
  .attr("x", legendX)
  .attr("y", mapY0 + 34)
  .style("font-size", "13px")
  .style("font-weight", "600")
  .attr("fill", t.ink)
  .text(RIDES);

svg
  .append("defs")
  .append("linearGradient")
  .attr("id", "rides-gradient")
  .attr("x1", "0%")
  .attr("y1", "100%")
  .attr("x2", "0%")
  .attr("y2", "0%")
  .selectAll("stop")
  .data(t.seqMarks)
  .join("stop")
  .attr("offset", (d) => `${d[0] * 100}%`)
  .attr("stop-color", (d) => d[1]);

svg
  .append("rect")
  .attr("x", legendX)
  .attr("y", legendBarY)
  .attr("width", 14)
  .attr("height", legendBarH)
  .attr("rx", 3)
  .attr("fill", "url(#rides-gradient)");

const barScale = d3.scaleLinear().domain(rideExtent).range([legendBarY + legendBarH, legendBarY]);
svg
  .selectAll("text.bar-tick")
  .data(d3.ticks(rideExtent[0], rideExtent[1], 4).filter((v) => v >= rideExtent[0] && v <= rideExtent[1]))
  .join("text")
  .attr("class", "bar-tick")
  .attr("x", legendX + 22)
  .attr("y", (v) => barScale(v))
  .attr("dominant-baseline", "middle")
  .style("font-size", "14px")
  .attr("fill", t.inkSoft)
  .text((v) => v);

// Tile-provider switcher — clicking a provider re-tints the basemap group
// (bgRect + block fills) via the `tones` lookup; fully offline/deterministic,
// no live tile fetch.
const providerY0 = legendBarY + legendBarH + 26;
const providerRows = providers.map((name, idx) => {
  const py = providerY0 + idx * 22;
  const row = svg.append("g").style("cursor", "pointer").on("click", () => setProvider(name));
  const swatch = row
    .append("rect")
    .attr("x", legendX - 2)
    .attr("y", py - 11)
    .attr("width", 13)
    .attr("height", 13)
    .attr("rx", 3);
  const label = row
    .append("text")
    .attr("x", legendX + 16)
    .attr("y", py)
    .attr("dominant-baseline", "middle")
    .style("font-size", "12px");
  return { name, swatch, label };
});

function setProvider(name) {
  activeProvider = name;
  bgRect.attr("fill", tones[name].land);
  blockSel.attr("fill", (d) => tones[name][d.kind]);
  for (const row of providerRows) {
    const isActive = row.name === name;
    row.swatch
      .attr("fill", isActive ? t.palette[0] : "none")
      .attr("stroke", isActive ? t.palette[0] : t.inkSoft)
      .attr("stroke-width", 1.5);
    row.label
      .style("font-weight", isActive ? "600" : "400")
      .attr("fill", isActive ? t.ink : t.inkSoft)
      .text(row.name);
  }
}
setProvider(activeProvider);

// --- Auto-fit / attribution footnotes (bottom corners, inside viewport) ----
function footnote(x, anchor, str) {
  const grp = svg.append("g");
  const text = grp
    .append("text")
    .attr("x", x)
    .attr("y", mapY1 - 14)
    .attr("text-anchor", anchor)
    .style("font-size", "14px")
    .attr("fill", t.inkSoft)
    .text(str);
  const bbox = text.node().getBBox();
  grp
    .insert("rect", "text")
    .attr("x", bbox.x - 6)
    .attr("y", bbox.y - 3)
    .attr("width", bbox.width + 12)
    .attr("height", bbox.height + 6)
    .attr("rx", 4)
    .attr("fill", t.elevatedBg)
    .attr("fill-opacity", 0.85);
}
footnote(mapX0 + 14, "start", `Auto-fit to data bounds · zoom ≈ ${zoomLevel} · drag to pan, scroll to zoom`);
footnote(mapX1 - 14, "end", "Basemap: anyplot synthetic street tiles (offline render)");

// --- Title -------------------------------------------------------------
const title = "Barcelona Bike-Share Network · map-tile-background · javascript · d3 · anyplot.ai";
const titleFontSize = Math.min(22, Math.round((22 * 67) / title.length));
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
  .attr("y", 72)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "15px")
  .text("Bike-share stations on a tile-style basemap, colored by " + RIDES.toLowerCase());
