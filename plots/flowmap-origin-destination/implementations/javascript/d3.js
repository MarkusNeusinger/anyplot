// anyplot.ai
// flowmap-origin-destination: Origin-Destination Flow Map
// Library: d3 7.9.2 | JavaScript 22.24.0
// Quality: pending | Updated: 2026-12-23

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Columns: set these to your data's column names
const ORIGIN = "Origin"; // role: label
const ORIGIN_LAT = "Origin latitude"; // role: latitude
const ORIGIN_LON = "Origin longitude"; // role: longitude
const DEST = "Destination"; // role: label
const DEST_LAT = "Destination latitude"; // role: latitude
const DEST_LON = "Destination longitude"; // role: longitude
const FLOW = "Flow (thousand people/yr)"; // role: value

// Data: illustrative population movement between world cities, one row per flow
const places = {
  "Mexico City": [19.43, -99.13],
  "Washington, D.C.": [38.9, -77.04],
  Toronto: [43.65, -79.38],
  "São Paulo": [-23.55, -46.63],
  "Buenos Aires": [-34.6, -58.38],
  London: [51.5, -0.13],
  Paris: [48.85, 2.35],
  Berlin: [52.52, 13.4],
  Istanbul: [41.01, 28.98],
  Cairo: [30.04, 31.24],
  Lagos: [6.45, 3.39],
  Nairobi: [-1.29, 36.82],
  Moscow: [55.75, 37.62],
  Delhi: [28.6, 77.2],
  Dhaka: [23.81, 90.41],
  Jakarta: [-6.2, 106.85],
  Manila: [14.6, 120.98],
  Sydney: [-33.87, 151.21],
};
const routes = [
  ["Mexico City", "Washington, D.C.", 130],
  ["Toronto", "Washington, D.C.", 110],
  ["Washington, D.C.", "Toronto", 70],
  ["Mexico City", "Toronto", 25],
  ["São Paulo", "Buenos Aires", 85],
  ["Buenos Aires", "São Paulo", 50],
  ["São Paulo", "London", 40],
  ["Washington, D.C.", "London", 120],
  ["London", "Paris", 100],
  ["Paris", "Berlin", 75],
  ["Berlin", "London", 60],
  ["London", "Istanbul", 45],
  ["Paris", "Cairo", 35],
  ["Istanbul", "Cairo", 70],
  ["Cairo", "Lagos", 30],
  ["Lagos", "Nairobi", 20],
  ["Cairo", "Nairobi", 50],
  ["Nairobi", "Delhi", 25],
  ["Istanbul", "Moscow", 55],
  ["Moscow", "Berlin", 80],
  ["Delhi", "Dhaka", 135],
  ["Dhaka", "Delhi", 40],
  ["Delhi", "Jakarta", 30],
  ["Jakarta", "Manila", 45],
  ["Manila", "Sydney", 35],
  ["Jakarta", "Sydney", 60],
];
const data = routes.map(([from, to, flow]) => ({
  [ORIGIN]: from,
  [ORIGIN_LAT]: places[from][0],
  [ORIGIN_LON]: places[from][1],
  [DEST]: to,
  [DEST_LAT]: places[to][0],
  [DEST_LON]: places[to][1],
  [FLOW]: flow,
}));

// Plot: reads only data and the constants above
const cityMap = new Map();
const nodeTotals = new Map();
for (const d of data) {
  cityMap.set(d[ORIGIN], { name: d[ORIGIN], lon: d[ORIGIN_LON], lat: d[ORIGIN_LAT] });
  cityMap.set(d[DEST], { name: d[DEST], lon: d[DEST_LON], lat: d[DEST_LAT] });
  nodeTotals.set(d[ORIGIN], (nodeTotals.get(d[ORIGIN]) || 0) + d[FLOW]);
  nodeTotals.set(d[DEST], (nodeTotals.get(d[DEST]) || 0) + d[FLOW]);
}
const cities = Array.from(cityMap.values());

// --- Layout: map fills the width; the legend runs along the bottom ----------
const margin = { top: 125, right: 40, bottom: 40, left: 40 };
const mapW = width - margin.left - margin.right;
const latTop = 78;
const latBottom = -58;

// Equirectangular grid fit to the populated latitudes only
const projection = d3.geoEquirectangular().fitWidth(mapW, {
  type: "MultiPoint",
  coordinates: [
    [-180, latTop],
    [180, latBottom],
  ],
});
const geoPath = d3.geoPath(projection);
const [frameX0, frameY0] = projection([-180, latTop]);
const [frameX1, frameY1] = projection([180, latBottom]);
const mapH = frameY1 - frameY0;
const legendY = margin.top + mapH + 55;

// --- Scales --------------------------------------------------------------
const flowExtent = d3.extent(data, (d) => d[FLOW]);
const arcWidth = d3.scaleLinear().domain(flowExtent).range([1.5, 6]);
const arcOpacity = d3.scaleLinear().domain(flowExtent).range([0.45, 0.75]);
const totalExtent = d3.extent(Array.from(nodeTotals.values()));
const nodeRadius = d3.scaleSqrt().domain(totalExtent).range([6, 12]);

// --- SVG mount -----------------------------------------------------------
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const defs = svg.append("defs");
defs
  .append("clipPath")
  .attr("id", "map-clip")
  .append("rect")
  .attr("x", frameX0)
  .attr("y", frameY0)
  .attr("width", frameX1 - frameX0)
  .attr("height", mapH);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);
const mapG = g.append("g");

// Frame of the populated latitudes
mapG
  .append("rect")
  .attr("x", frameX0)
  .attr("y", frameY0)
  .attr("width", frameX1 - frameX0)
  .attr("height", mapH)
  .attr("fill", "none")
  .attr("stroke", t.inkSoft)
  .attr("stroke-width", 1)
  .attr("stroke-opacity", 0.5);

const clipped = mapG.append("g").attr("clip-path", "url(#map-clip)");

// Graticule — subtle 20-degree lon/lat grid for geographic context
clipped
  .append("path")
  .datum(
    d3
      .geoGraticule()
      .step([20, 20])
      .extent([
        [-180, latBottom],
        [180, latTop],
      ])
      .lines()
      .map((line) => ({ type: "Feature", geometry: line })),
  )
  .attr("d", (features) => features.map((f) => geoPath(f)).join(""))
  .attr("fill", "none")
  .attr("stroke", t.grid)
  .attr("stroke-width", 0.6);

// Coastlines — simplified continent and island outlines as [lon, lat] rings.
// d3-geo reads a ring as an exterior only when it winds clockwise on the sphere;
// the helper flips a ring that would otherwise fill the rest of the globe.
function landmass(points) {
  const ring = [...points, points[0]];
  const polygon = { type: "Polygon", coordinates: [ring] };
  if (d3.geoArea(polygon) > 2 * Math.PI) polygon.coordinates[0].reverse();
  return polygon;
}

const landmasses = [
  // North America
  [[-168,66],[-162,70],[-141,70],[-125,70],[-110,68],[-95,68],[-85,69],[-82,63],[-93,58],[-85,55],[-79,52],[-78,58],[-70,60],[-62,57],[-56,52],[-60,47],[-66,45],[-70,42],[-74,40],[-76,35],[-81,31],[-80,26],[-82,27],[-84,30],[-90,29],[-94,29.5],[-97,26],[-97.5,22],[-95,18.5],[-91,19],[-90,21],[-87,21.5],[-88,16],[-84,15.5],[-83,10],[-79,9],[-77.5,8],[-80,7.5],[-83,8.5],[-86,11],[-87,13],[-92,14.5],[-96,15.8],[-102,18],[-105.5,20],[-106,23],[-109,25.5],[-112.5,29.5],[-114.7,31.7],[-112.5,28],[-110,24],[-109.5,23],[-112,25],[-114.5,28],[-116,31],[-117,32.5],[-120.5,34.5],[-124,40],[-124.5,46],[-123,48.5],[-128,51],[-133,55],[-140,59.5],[-148,60.5],[-152,58.5],[-158,56.5],[-164,54.5],[-160,58.5],[-165,61]],
  // Greenland
  [[-45,60],[-42,66],[-22,70],[-20,78],[-30,83],[-60,82],[-72,78],[-58,75],[-52,68],[-50,64]],
  // Baffin Island
  [[-80,73],[-72,71.5],[-62,66.5],[-66,62],[-73,64],[-78,65],[-90,70],[-85,73.5]],
  // Cuba
  [[-85,22],[-80,23],[-74,20],[-77.5,19.8]],
  // South America
  [[-77.5,8],[-72,12],[-64,10.5],[-60,8.5],[-52,5],[-50,0],[-44,-2.5],[-35,-5.5],[-35,-9],[-39,-14],[-39,-18],[-41,-22],[-45,-23.5],[-48.5,-26],[-48.5,-28.5],[-53,-34],[-57,-35],[-57,-38],[-62,-39],[-65,-41],[-64,-45],[-67.5,-46.5],[-66,-48],[-69,-51.5],[-68.5,-54],[-72,-54],[-75,-50],[-74,-42],[-73.5,-37],[-71.5,-30],[-70.3,-18],[-76,-14],[-81,-5],[-80,-1],[-78.7,2]],
  // Africa
  [[-17,21],[-13,27.5],[-10,30],[-6,35.8],[0,35.5],[10,37],[11,33],[20,31],[25,32],[32,31.2],[34,28],[37,22],[39,16],[43,12.5],[51,12],[48,5],[41,-2],[39,-6],[40.5,-15],[35,-20],[35,-24.5],[32.5,-28.5],[28,-33],[20,-34.8],[18,-32],[14.5,-23],[12,-17],[13,-9],[9,-1],[9.5,4],[4,6.3],[-2,4.8],[-8,4.5],[-13,8],[-17,14.7]],
  // Madagascar
  [[49.3,-12],[50.5,-15.5],[47.5,-25],[45,-25.2],[43.3,-22],[44.4,-16.5]],
  // Eurasia
  [[-9,43],[-2,43.5],[-1.5,46],[-4.5,48.5],[-1.5,49.5],[2,51],[5,53.3],[8.5,54],[8.5,57],[10.5,57.7],[10.5,54.5],[14,54],[19,54.5],[21,57],[24,57.5],[23.5,59.3],[30,60],[25,60],[21.5,61],[21.5,64],[25,65.5],[22,65.8],[17.5,62.5],[17,60],[19,58],[16,56],[13,55.5],[11,59],[8,58],[5,59.5],[5,62],[12,66],[18,69.7],[26,71],[31,70],[41,67],[44,68.5],[54,68.5],[60,69],[68,69],[69,73],[80,73],[87,75],[100,77],[113,74],[130,71],[140,72.5],[160,70],[170,70],[179,68],[179,64.5],[170,60],[163,59.5],[162,56],[156.5,51],[155.5,56],[151,59.5],[142,59],[137,54],[141,52],[140,48],[135,43.5],[131,42.5],[129.5,40.5],[129.5,37],[126.5,34.5],[126,37.5],[125,39.5],[121.5,40.5],[119,39],[122,37],[119,35],[121.5,31.5],[122,29.5],[119.5,25.5],[116,22.8],[110,21],[108,21.5],[106,19],[109,12],[105,8.7],[103,10.5],[101,13],[99.5,10.5],[100.5,6.5],[103.5,1.5],[101,3],[98.5,8],[98.5,13],[97.5,16.5],[94.5,16],[94,19],[92,21.5],[90,22],[86.5,20],[80.2,15.5],[80,10],[77.5,8],[76,11],[73,17],[72.8,21],[70,21],[67,24.5],[61.5,25.2],[57,25.7],[56.5,27],[52,27.5],[50,30],[48,30],[50,26.5],[51.5,24.5],[56,26],[59.5,22.5],[55,17],[52,16],[44,12.7],[43,15],[39,21],[35,28],[34.5,29.5],[35,32],[36,35.5],[36,36.8],[32,36.2],[28,36.8],[26.5,39],[26,40.2],[23,40],[24,38],[22,36.5],[21,38.5],[19.5,41.5],[13.5,45.5],[12.3,44.3],[14,42],[16,41.5],[18.5,40.2],[16.5,38.5],[15.7,38],[16,40],[15,40.2],[12,41.8],[10.5,43],[8.8,44.4],[6.5,43.1],[3.2,43.2],[3,42],[0.5,40.5],[-0.3,39.2],[-2,36.8],[-5.3,36],[-6.5,37],[-9,37],[-9,39],[-8.8,42]],
  // Great Britain, Ireland, Iceland
  [[-5.5,50],[1.5,51],[1.7,52.7],[0,53.5],[-2,56],[-2,57.6],[-3.5,58.6],[-5,58.5],[-6,56.5],[-5,55],[-3,54.8],[-3,53.3],[-4.5,53.3],[-4.2,51.5]],
  [[-10,52],[-6,52.2],[-6,54.5],[-8,55.2],[-10,54]],
  [[-24,65.5],[-18,66.2],[-14,65],[-19,63.4],[-22.5,63.8]],
  // Japan
  [[130.9,34],[135,34.6],[137,34.6],[140,35],[141,38],[142,40.5],[140,41],[139.8,39.5],[139,37.5],[136.7,37],[133,35.5],[131,34.5]],
  [[140,42],[141.5,45.4],[145.5,43.3],[143,42]],
  // Philippines
  [[120.6,14.2],[120.85,14.7],[120.3,16.5],[122.2,18.4],[122,16],[124,13],[121.5,13.8]],
  [[122,7],[126.5,7],[126,9.5],[123.5,8.5]],
  // Indonesia and New Guinea
  [[95.3,5.5],[98,4],[104,-1.5],[106,-3],[105.8,-6],[102,-4],[98.5,0.5],[95.5,3.5]],
  [[105.2,-6.8],[106.5,-6],[111,-6.4],[114.5,-7.7],[114.5,-8.5],[109,-7.8],[105.5,-7]],
  [[109,1.5],[111,1.8],[117,7],[119,5],[117.5,1],[116,-3.5],[110.5,-3],[109,-1]],
  [[131,-1],[135,-3.3],[141,-2.6],[147,-6],[150.5,-10.5],[146,-8],[143,-9],[138,-8],[137,-5],[133.5,-4]],
  // Australia and New Zealand
  [[113,-22],[114,-26],[115,-34],[118,-35],[124,-33.5],[131,-31.5],[135,-35],[138,-35],[140,-38],[146,-39],[150,-37],[153,-31],[153,-25],[149,-20],[146,-19],[145,-15],[143,-11],[141.5,-13],[140,-17.5],[136,-15],[137,-12],[131,-11.5],[129,-15],[125,-14.5],[122,-17],[118,-20]],
  [[172.7,-34.5],[175,-37],[178.5,-37.7],[176,-41.3],[174.8,-41.3],[174.5,-39.5],[173,-35.5]],
  [[172.7,-40.5],[174.3,-41.7],[173,-43.8],[171,-44.5],[170,-46.5],[166.5,-46],[168,-44]],
].map(landmass);

clipped
  .selectAll("path.landmass")
  .data(landmasses)
  .join("path")
  .attr("class", "landmass")
  .attr("d", geoPath)
  .attr("fill", t.inkSoft)
  .attr("fill-opacity", 0.16)
  .attr("stroke", t.inkSoft)
  .attr("stroke-opacity", 0.35)
  .attr("stroke-width", 0.8);

// Direction gradient + arrowhead — every arc fades brand green (origin) into
// blue (destination), so color encodes flow direction independent of
// magnitude (width/opacity encode magnitude instead).
defs
  .append("marker")
  .attr("id", "flow-arrow")
  .attr("viewBox", "0 0 10 10")
  .attr("refX", 8.5)
  .attr("refY", 5)
  .attr("markerUnits", "userSpaceOnUse")
  .attr("markerWidth", 9)
  .attr("markerHeight", 9)
  .attr("orient", "auto")
  .append("path")
  .attr("d", "M0,0 L10,5 L0,10 Z")
  .attr("fill", t.palette[2]);

// Curved origin-destination arcs (quadratic Bezier): each arc bows to the same
// side by an amount proportional to its length.
function arcPath(x0, y0, x1, y1) {
  const dx = x1 - x0;
  const dy = y1 - y0;
  const dist = Math.hypot(dx, dy) || 1;
  const bow = dist * 0.16;
  const mx = (x0 + x1) / 2 - (dy / dist) * bow;
  const my = (y0 + y1) / 2 + (dx / dist) * bow;
  return `M${x0},${y0} Q${mx},${my} ${x1},${y1}`;
}

const arcLayer = clipped.append("g");
data.forEach((d, i) => {
  const [x0, y0] = projection([d[ORIGIN_LON], d[ORIGIN_LAT]]);
  const [x1, y1] = projection([d[DEST_LON], d[DEST_LAT]]);

  defs
    .append("linearGradient")
    .attr("id", `flow-grad-${i}`)
    .attr("gradientUnits", "userSpaceOnUse")
    .attr("x1", x0).attr("y1", y0).attr("x2", x1).attr("y2", y1)
    .selectAll("stop")
    .data([
      { offset: "0%", color: t.palette[0] },
      { offset: "100%", color: t.palette[2] },
    ])
    .join("stop")
    .attr("offset", (s) => s.offset)
    .attr("stop-color", (s) => s.color);

  arcLayer
    .append("path")
    .datum(d)
    .attr("d", arcPath(x0, y0, x1, y1))
    .attr("fill", "none")
    .attr("stroke", `url(#flow-grad-${i})`)
    .attr("stroke-width", arcWidth(d[FLOW]))
    .attr("stroke-opacity", arcOpacity(d[FLOW]))
    .attr("stroke-linecap", "round")
    .attr("marker-end", "url(#flow-arrow)");
});

// Tooltip — real hover, only live in the exported interactive HTML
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
  .style("font-size", "14px")
  .style("font-family", "sans-serif")
  .style("line-height", "1.5")
  .style("box-shadow", "0 2px 8px rgba(0,0,0,0.25)")
  .style("transition", "opacity 0.1s linear");

arcLayer
  .selectAll("path")
  .style("cursor", "pointer")
  .on("mouseenter", function () {
    d3.select(this).attr("stroke-opacity", 1);
    tooltip.style("opacity", 1);
  })
  .on("mousemove", function (event, d) {
    tooltip
      .style("left", `${event.clientX + 16}px`)
      .style("top", `${event.clientY + 16}px`)
      .html(`<strong>${d[ORIGIN]} → ${d[DEST]}</strong><br>${d[FLOW]}k people/yr`);
  })
  .on("mouseleave", function (event, d) {
    d3.select(this).attr("stroke-opacity", arcOpacity(d[FLOW]));
    tooltip.style("opacity", 0);
  });

// City markers — sized by total connected volume (inbound + outbound)
const nodeLayer = clipped.append("g");
const cityXY = new Map(cities.map((c) => [c.name, projection([c.lon, c.lat])]));
nodeLayer
  .selectAll("circle.city")
  .data(cities.slice().sort((a, b) => nodeTotals.get(b.name) - nodeTotals.get(a.name)))
  .join("circle")
  .attr("class", "city")
  .attr("cx", (d) => cityXY.get(d.name)[0])
  .attr("cy", (d) => cityXY.get(d.name)[1])
  .attr("r", (d) => nodeRadius(nodeTotals.get(d.name)))
  .attr("fill", t.palette[0])
  .attr("fill-opacity", 0.9)
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 1.5)
  .style("cursor", "pointer")
  .on("mouseenter", function () {
    d3.select(this).attr("stroke", t.ink);
    tooltip.style("opacity", 1);
  })
  .on("mousemove", function (event, d) {
    tooltip
      .style("left", `${event.clientX + 16}px`)
      .style("top", `${event.clientY + 16}px`)
      .html(`<strong>${d.name}</strong><br>${nodeTotals.get(d.name)}k connected/yr`);
  })
  .on("mouseleave", function () {
    d3.select(this).attr("stroke", t.pageBg);
    tooltip.style("opacity", 0);
  });

// City labels — the eight busiest cities. Each label takes the side (below,
// above, right, left) where it meets the fewest arc samples, markers and
// earlier labels, measured with real getBBox() boxes; a page-colored halo
// keeps the text readable where an arc still passes beneath it.
const arcSamples = [];
arcLayer.selectAll("path").each(function () {
  const len = this.getTotalLength();
  for (let k = 0; k <= 60; k += 1) {
    const p = this.getPointAtLength((k / 60) * len);
    arcSamples.push([p.x, p.y]);
  }
});
const markers = cities.map((c) => ({ xy: cityXY.get(c.name), r: nodeRadius(nodeTotals.get(c.name)) }));
const placedBoxes = [];
const overlaps = (a, b) =>
  a.x < b.x + b.width && b.x < a.x + a.width && a.y < b.y + b.height && b.y < a.y + a.height;
const labelCost = (box) => {
  const arcHits = arcSamples.filter(([x, y]) => x > box.x && x < box.x + box.width && y > box.y && y < box.y + box.height).length;
  const markerHits = markers.filter(({ xy, r }) => {
    const nx = Math.max(box.x, Math.min(xy[0], box.x + box.width));
    const ny = Math.max(box.y, Math.min(xy[1], box.y + box.height));
    return Math.hypot(nx - xy[0], ny - xy[1]) < r + 1;
  }).length;
  const labelHits = placedBoxes.filter((b) => overlaps(box, b)).length;
  const outside = box.x < frameX0 || box.x + box.width > frameX1 || box.y < frameY0 || box.y + box.height > frameY1;
  return arcHits + 40 * markerHits + 200 * labelHits + (outside ? 500 : 0);
};

nodeLayer
  .selectAll("text.city-label")
  .data(
    cities
      .slice()
      .sort((a, b) => nodeTotals.get(b.name) - nodeTotals.get(a.name))
      .slice(0, 8),
  )
  .join("text")
  .attr("class", "city-label")
  .attr("fill", t.ink)
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 4)
  .attr("stroke-linejoin", "round")
  .attr("paint-order", "stroke")
  .style("font-size", "14px")
  .style("font-weight", "500")
  .text((d) => d.name)
  .each(function (d) {
    const [px, py] = cityXY.get(d.name);
    const r = nodeRadius(nodeTotals.get(d.name));
    const options = [
      { x: px, y: py + r + 17, anchor: "middle" },
      { x: px, y: py - r - 8, anchor: "middle" },
      { x: px + r + 8, y: py + 5, anchor: "start" },
      { x: px - r - 8, y: py + 5, anchor: "end" },
    ];
    let best = null;
    for (const o of options) {
      d3.select(this).attr("x", o.x).attr("y", o.y).attr("text-anchor", o.anchor);
      const box = this.getBBox();
      const cost = labelCost(box);
      if (!best || cost < best.cost) best = { o, box, cost };
    }
    d3.select(this).attr("x", best.o.x).attr("y", best.o.y).attr("text-anchor", best.o.anchor);
    placedBoxes.push(best.box);
  });

// --- Legend: three groups along the bottom ----------------------------------
const legendG = svg.append("g").attr("transform", `translate(${margin.left},${legendY})`);
const heading = (x, label) =>
  legendG
    .append("text")
    .attr("x", x)
    .attr("fill", t.ink)
    .style("font-size", "16px")
    .style("font-weight", "600")
    .text(label);
const caption = (x, y, label) =>
  legendG.append("text").attr("x", x).attr("y", y).attr("fill", t.inkSoft).style("font-size", "14px").text(label);

// Direction: a green-to-blue bar, the same fade each arc carries
heading(0, "Direction (color)");
defs
  .append("linearGradient")
  .attr("id", "legend-direction")
  .attr("x1", "0%").attr("x2", "100%")
  .selectAll("stop")
  .data([
    { offset: "0%", color: t.palette[0] },
    { offset: "100%", color: t.palette[2] },
  ])
  .join("stop")
  .attr("offset", (s) => s.offset)
  .attr("stop-color", (s) => s.color);
legendG.append("rect").attr("y", 16).attr("width", 180).attr("height", 12).attr("fill", "url(#legend-direction)");
caption(0, 52, "origin → destination");

// Flow volume: widths for the smallest, a middle and the largest flow
const flowKeys = [flowExtent[0], Math.round((flowExtent[0] + flowExtent[1]) / 2), flowExtent[1]];
heading(380, "Flow volume (width)");
flowKeys.forEach((v, i) => {
  const x = 380 + i * 175;
  legendG
    .append("line")
    .attr("x1", x).attr("x2", x + 60).attr("y1", 22).attr("y2", 22)
    .attr("stroke", t.palette[0])
    .attr("stroke-opacity", arcOpacity(v))
    .attr("stroke-width", arcWidth(v))
    .attr("stroke-linecap", "round");
  caption(x + 72, 27, `${v}k people/yr`);
});

// City size: smallest and largest connected total
heading(1000, "City (size)");
totalExtent.forEach((v, i) => {
  const x = 1000 + i * 190;
  legendG
    .append("circle")
    .attr("cx", x + 12).attr("cy", 22).attr("r", nodeRadius(v))
    .attr("fill", t.palette[0])
    .attr("fill-opacity", 0.9)
    .attr("stroke", t.pageBg)
    .attr("stroke-width", 1.5);
  caption(x + 32, 27, `${v}k connected/yr`);
});
caption(1000, 52, "total inbound + outbound volume");

// --- Title -----------------------------------------------------------------
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 54)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text("flowmap-origin-destination · javascript · d3 · anyplot.ai");

svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 84)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "15px")
  .text("Population movement between major world cities (thousands of people per year)");
