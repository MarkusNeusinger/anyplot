// anyplot.ai
// map-connection-lines: Connection Lines Map (Origin-Destination)
// Library: d3 7.9.2 | JavaScript 22.24.0
// Quality: pending | Updated: 2026-12-19

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Constants: coarse coastline outlines [lon, lat] for the base map (context, not data)
const COASTS = [
  // North America
  [[-168,65.5],[-156,71],[-141,70],[-125,70],[-110,68],[-95,69],[-82,69],[-80,63],[-94,59],[-92,57],[-82,55],[-79,52],[-78,58],[-77,62],[-70,61],[-64,60],[-61,56],[-56,52],[-60,47],[-65,45],[-70,43],[-70,41.5],[-74,40],[-76,37],[-76,35],[-81,31],[-80,26],[-82,27],[-84,30],[-89,30],[-94,29.5],[-97,26],[-97.5,22],[-95,18.5],[-91,18.5],[-90,21],[-87,21.5],[-88,16],[-84,15.5],[-83,11],[-80,9],[-77.5,8.5],[-79,7.5],[-82,8],[-86,11],[-88,13],[-92,14.5],[-96,16],[-105,20],[-106,23],[-109,26],[-114.7,31.5],[-117,32.5],[-121,35],[-124,40],[-124,46],[-123,49],[-128,51],[-134,57],[-140,60],[-148,60],[-152,58],[-158,56],[-164,55],[-158,58.5],[-162,60],[-165,62],[-161,64.5]],
  // Greenland
  [[-73,78],[-60,82],[-30,83.5],[-20,80],[-20,72],[-24,69],[-40,65],[-44,60],[-50,62],[-54,67],[-58,75]],
  // Baffin, Victoria and Ellesmere islands
  [[-80,73],[-68,70],[-62,66],[-65,63],[-72,64],[-78,64.5],[-90,70]],
  [[-118,71],[-105,73],[-100,70],[-110,68],[-117,69]],
  [[-90,76.5],[-78,76.5],[-62,82],[-80,83],[-92,81]],
  // Cuba and Iceland
  [[-85,22],[-80,23],[-74,20],[-78,20],[-82,23]],
  [[-24,65.5],[-18,66.2],[-13.5,65],[-18,63.4],[-22.5,63.8]],
  // South America
  [[-77,8.5],[-72,12],[-64,10.5],[-60,8],[-52,5],[-50,0],[-44,-2],[-35,-5],[-35,-9],[-39,-14],[-39,-18],[-41,-22],[-48,-26],[-49,-29],[-53,-34],[-57,-35],[-58,-38],[-62,-39],[-65,-42],[-67,-46],[-69,-51],[-68,-54],[-72,-54],[-75,-50],[-74,-42],[-73,-37],[-71,-30],[-70,-18],[-76,-14],[-81,-6],[-80,-2],[-78,2],[-77.5,7]],
  // Eurasia
  [[-9,43],[-2,43.5],[-1.5,46],[-4.5,48.5],[1.5,50.5],[4,52],[8,54],[8.5,57],[10.5,57.5],[10.5,54.5],[14,54],[19,54.5],[21,57],[24,59.5],[30,60],[23,60.5],[21.5,63],[25,65.5],[22,65.8],[17.5,62],[18.5,59.5],[16.5,56.5],[13,55.5],[11,58.5],[6,58],[5,62],[13,67],[19,70],[26,71],[33,69.5],[41,67],[34,66],[40,64.5],[44,66],[44,68.5],[60,69],[68,69],[69,73],[80,73],[87,75],[100,77.5],[113,74],[128,72],[140,72.5],[160,70],[170,70],[179.9,68],[178,64.5],[170,60],[163,59],[163,56],[156,51],[156,57],[160,61],[155,59.5],[142,59],[135,54.5],[141,52],[140,48],[135,43.5],[131,42.5],[129,40],[128,35],[126,34.5],[126,38],[125,40],[122,40],[121,38.5],[118.5,38],[122,37],[119,34],[121,31],[122,29],[119,25],[116,22.5],[110,21],[108,21.5],[106,18],[109,13],[107,10.5],[105,8.7],[104,10.5],[100.5,13.5],[100,9],[101,6.5],[103.5,1.4],[101,3],[98.5,8],[98,13],[97.5,17],[94.5,16],[94,19],[91.5,22.5],[88,21.5],[86.5,20],[84,18],[80.2,15],[80,10],[77.5,8],[76,10.5],[73,17],[72.8,21],[70,21],[68.5,23.5],[66.5,25.5],[61.5,25],[57,25.7],[56.5,27],[52,27.5],[50,30],[48,30],[48.5,28],[50.5,26],[51.5,24.5],[54,24],[56,26],[56.5,24.5],[59.5,22.5],[57.5,19],[52,16],[45,12.8],[43,13],[39,21],[35,28],[34,31],[35.5,36],[30,36.3],[27,37],[26.5,40],[23.5,40],[24,37.5],[22,36.5],[19.5,40],[19,42],[13.5,45.5],[12.3,44.5],[16.5,41],[18.5,40.2],[16.5,38.5],[15.7,38],[15.7,40],[12,42],[10.5,43],[8.8,44.4],[6,43],[3,43],[3,42],[0,39],[-0.5,38],[-2,36.7],[-5.5,36],[-9,37],[-9,39]],
  // Great Britain, Ireland
  [[-5,50],[1.5,51],[1.7,52.7],[-0.5,54],[-2,56],[-2,57.5],[-4,58.6],[-6,57.5],[-5,55],[-3,54.5],[-4.5,53.3],[-3,51.5]],
  [[-10,52],[-6,52.2],[-6,54],[-8,55.2],[-10,54]],
  // Japan
  [[130.9,34],[135,33.7],[140,35],[141,38],[142,41],[140,41],[139.5,38],[136.5,37],[132,35.5]],
  [[140,42],[141,45.5],[145.5,43.3],[143,42]],
  // Maritime Southeast Asia and New Guinea
  [[95,5.5],[98,4],[104,-1],[106,-3],[104,-5.9],[101,-3],[95.5,2]],
  [[109,1.5],[111,2],[117,7],[119,5],[118,1],[116.5,-3.5],[114,-4],[110,-3],[109,-1]],
  [[105.5,-6.5],[114.5,-7.7],[114,-8.5],[106,-7.5]],
  [[131,-1],[141,-2.5],[146,-5.5],[150,-10],[143,-9],[141,-9],[138,-8],[135,-4],[132,-3]],
  // Africa and Madagascar
  [[-5.5,35.8],[10,37],[11,33.5],[20,32],[30,31],[32.5,30],[35,24],[37,19],[39,15.5],[43,12],[51,12],[51,10.5],[48,5],[41,-1.5],[39.5,-5],[40.5,-11],[40.5,-15],[35,-20],[35,-24],[32.8,-26],[32.5,-28.5],[30,-31.5],[27,-33.5],[22,-34],[18.5,-34.2],[17,-29],[14.5,-23],[11.8,-17],[13.5,-12],[12,-5],[9.5,-1],[9.5,3.8],[6,4.3],[3,6.3],[-2,5],[-7.5,4.4],[-13,8],[-17,14.5],[-16.5,19],[-13,27.5],[-10,30],[-9.8,31.5],[-6.8,34]],
  [[49.3,-12],[50.5,-15.5],[47,-25],[44,-25],[43.5,-21],[44.5,-16],[47,-15]],
  // Australia and New Zealand
  [[114,-22],[122,-18],[130,-12],[136,-12],[136.5,-15],[141,-12.5],[143.5,-14],[146,-19],[153,-26],[153,-31],[150,-37],[146,-39],[141,-38.5],[138,-35.5],[135,-33],[131,-31.5],[124,-33.5],[118,-35],[115,-34],[115,-30],[113.5,-26]],
  [[173,-35],[178,-37.5],[176,-39.5],[175,-41.5],[174,-39],[175,-37]],
  [[172.7,-40.5],[174.3,-41.7],[170.5,-46],[167,-46],[168,-44],[171.5,-41.5]],
];

// Columns: set these to your data's column names
const ORIGIN = "Origin airport"; // role: origin
const ORIGIN_LAT = "Origin latitude"; // role: origin_lat
const ORIGIN_LON = "Origin longitude"; // role: origin_lon
const DEST = "Destination airport"; // role: dest
const DEST_LAT = "Destination latitude"; // role: dest_lat
const DEST_LON = "Destination longitude"; // role: dest_lon
const VALUE = "Passenger volume (000s/yr)"; // role: value

// Data: replace this block with your own records, one object per route
const airports = {
  JFK: [40.6, -73.8], LAX: [33.9, -118.4], ORD: [41.98, -87.9], YYZ: [43.68, -79.63],
  GRU: [-23.43, -46.47], LHR: [51.47, -0.45], CDG: [49.0, 2.55], FRA: [50.03, 8.57],
  JNB: [-26.13, 28.25], DXB: [25.25, 55.36], DOH: [25.27, 51.6], DEL: [28.56, 77.1],
  SIN: [1.36, 103.99], HKG: [22.3, 113.9], NRT: [35.76, 140.39], SYD: [-33.95, 151.18],
};
const flights = [
  ["JFK", "LHR", 1200], ["JFK", "CDG", 950], ["JFK", "FRA", 780], ["LAX", "NRT", 640],
  ["LAX", "SYD", 420], ["LHR", "DXB", 890], ["LHR", "JNB", 380], ["CDG", "DXB", 610],
  ["FRA", "DEL", 520], ["DXB", "SIN", 700], ["DXB", "HKG", 560], ["DOH", "SIN", 480],
  ["SIN", "SYD", 610], ["HKG", "NRT", 540], ["HKG", "SYD", 390], ["DEL", "SIN", 460],
  ["GRU", "JNB", 260], ["GRU", "LHR", 430], ["ORD", "LHR", 560], ["YYZ", "LHR", 470],
  ["JFK", "GRU", 500], ["NRT", "SYD", 330],
];
const data = flights.map(([from, to, volume]) => ({
  [ORIGIN]: from,
  [ORIGIN_LAT]: airports[from][0],
  [ORIGIN_LON]: airports[from][1],
  [DEST]: to,
  [DEST_LAT]: airports[to][0],
  [DEST_LON]: airports[to][1],
  [VALUE]: volume,
}));

// Plot: reads only data and the constants above
const routes = data.filter(
  (d) => d[VALUE] != null && d[ORIGIN_LAT] != null && d[ORIGIN_LON] != null && d[DEST_LAT] != null && d[DEST_LON] != null,
);

// Hubs: every distinct endpoint, sized by the traffic of the routes that meet there
const hubMap = new Map();
for (const r of routes) {
  for (const [id, lat, lon] of [
    [r[ORIGIN], r[ORIGIN_LAT], r[ORIGIN_LON]],
    [r[DEST], r[DEST_LAT], r[DEST_LON]],
  ]) {
    const hub = hubMap.get(id) || { id, lat, lon, total: 0 };
    hub.total += r[VALUE];
    hubMap.set(id, hub);
  }
}
const hubs = Array.from(hubMap.values());

// --- Layout ------------------------------------------------------------
const margin = { top: 130, right: 260, bottom: 40, left: 40 };
const mapW = width - margin.left - margin.right;
const mapH = height - margin.top - margin.bottom;

// --- Projection: whole-world pseudo-cylindrical, fit to the map area -------
const projection = d3.geoNaturalEarth1().fitExtent(
  [
    [0, 0],
    [mapW, mapH],
  ],
  { type: "Sphere" },
);
projection.precision(0.15); // finer resampling so great-circle arcs read smoothly
const path = d3.geoPath(projection);
const graticule = d3.geoGraticule10();

// --- Scales --------------------------------------------------------------
const valueExtent = d3.extent(routes, (d) => d[VALUE]);
// Imprint marks ramp (lines on the page), positions kept via one domain value per stop
const arcColor = d3
  .scaleLinear()
  .domain(t.seqMarks.map(([p]) => valueExtent[0] + p * (valueExtent[1] - valueExtent[0])))
  .range(t.seqMarks.map(([, c]) => c))
  .clamp(true);
const arcWidth = d3.scaleLinear().domain(valueExtent).range([1.5, 5]);
// Opaque at the low end, translucent at the high end where the busy corridors stack up
const arcOpacity = d3.scaleLinear().domain(valueExtent).range([1, 0.5]);
const nodeRadius = d3
  .scaleSqrt()
  .domain(d3.extent(hubs, (h) => h.total))
  .range([5, 12]);

// --- SVG mount -----------------------------------------------------------
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);
const mapG = g.append("g");

// Sphere outline — the globe's silhouette under the Natural Earth projection
mapG
  .append("path")
  .datum({ type: "Sphere" })
  .attr("d", path)
  .attr("fill", "none")
  .attr("stroke", t.inkSoft)
  .attr("stroke-width", 1)
  .attr("stroke-opacity", 0.4);

// Graticule — subtle lon/lat grid for geographic context
mapG
  .append("path")
  .datum(graticule)
  .attr("d", path)
  .attr("fill", "none")
  .attr("stroke", t.grid)
  .attr("stroke-width", 0.6)
  .attr("stroke-opacity", 0.5);

// Coastlines — quiet land fill under the routes. d3-geo reads a ring that
// encloses more than a hemisphere as the complement, so each ring is turned
// to the winding that encloses the small side.
const toLand = (ring) => {
  const closed = [...ring, ring[0]];
  const area = d3.geoArea({ type: "Polygon", coordinates: [closed] });
  return { type: "Polygon", coordinates: [area > 2 * Math.PI ? closed.reverse() : closed] };
};
mapG
  .selectAll("path.landmass")
  .data(COASTS.map(toLand))
  .join("path")
  .attr("class", "landmass")
  .attr("d", path)
  .attr("fill", t.inkSoft)
  .attr("fill-opacity", 0.16)
  .attr("stroke", t.inkSoft)
  .attr("stroke-opacity", 0.45)
  .attr("stroke-width", 0.8)
  .attr("stroke-linejoin", "round");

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
  .style("font-size", "13px")
  .style("font-family", "sans-serif")
  .style("line-height", "1.5")
  .style("box-shadow", "0 2px 8px rgba(0,0,0,0.25)")
  .style("transition", "opacity 0.1s linear");

// Connection arcs — geodesic (great-circle) paths, thickness + color encode
// passenger volume; d3.geoPath adaptively resamples a 2-point LineString
// along the sphere, so this bows the way a real flight route would.
mapG
  .selectAll("path.route")
  .data(routes)
  .join("path")
  .attr("class", "route")
  .attr("d", (d) =>
    path({
      type: "LineString",
      coordinates: [
        [d[ORIGIN_LON], d[ORIGIN_LAT]],
        [d[DEST_LON], d[DEST_LAT]],
      ],
    }),
  )
  .attr("fill", "none")
  .attr("stroke", (d) => arcColor(d[VALUE]))
  .attr("stroke-width", (d) => arcWidth(d[VALUE]))
  .attr("stroke-opacity", (d) => arcOpacity(d[VALUE]))
  .attr("stroke-linecap", "round")
  .style("cursor", "pointer")
  .on("mouseenter", function () {
    d3.select(this).attr("stroke-opacity", 1);
    tooltip.style("opacity", 1);
  })
  .on("mousemove", function (event, d) {
    tooltip
      .style("left", `${event.clientX + 16}px`)
      .style("top", `${event.clientY + 16}px`)
      .html(`<strong>${d[ORIGIN]} → ${d[DEST]}</strong><br>${d[VALUE]}k passengers/yr`);
  })
  .on("mouseleave", function (event, d) {
    d3.select(this).attr("stroke-opacity", arcOpacity(d[VALUE]));
    tooltip.style("opacity", 0);
  });

// Hub markers — location endpoints, sized by total connected volume
mapG
  .selectAll("circle.hub")
  .data(hubs)
  .join("circle")
  .attr("class", "hub")
  .attr("cx", (d) => projection([d.lon, d.lat])[0])
  .attr("cy", (d) => projection([d.lon, d.lat])[1])
  .attr("r", (d) => nodeRadius(d.total))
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
      .html(`<strong>${d.id}</strong><br>${d.total}k connected passengers/yr`);
  })
  .on("mouseleave", function () {
    d3.select(this).attr("stroke", t.pageBg);
    tooltip.style("opacity", 0);
  });

// --- Legend: passenger volume (color + width) -----------------------------
const legendW = 26;
const legendH = mapH * 0.5;
const legendX = mapW + 55;
const legendY = mapH * 0.08;
const nStops = 10;

svg
  .append("defs")
  .append("linearGradient")
  .attr("id", "legend-gradient")
  .attr("x1", "0%")
  .attr("y1", "100%")
  .attr("x2", "0%")
  .attr("y2", "0%")
  .selectAll("stop")
  .data(d3.range(nStops + 1))
  .join("stop")
  .attr("offset", (d) => `${(d / nStops) * 100}%`)
  .attr("stop-color", (d) => arcColor(valueExtent[0] + (d / nStops) * (valueExtent[1] - valueExtent[0])));

const legendG = g.append("g").attr("transform", `translate(${legendX},${legendY})`);
const legendRectTop = 26; // clears the title/unit text stacked above the bar
legendG
  .append("rect")
  .attr("y", legendRectTop)
  .attr("width", legendW)
  .attr("height", legendH)
  .attr("fill", "url(#legend-gradient)")
  .attr("stroke", t.inkSoft)
  .attr("stroke-width", 1);

const legendScale = d3.scaleLinear().domain(valueExtent).range([legendH + legendRectTop, legendRectTop]);
const legendAxis = d3
  .axisRight(legendScale)
  .ticks(5)
  .tickFormat((d) => d.toFixed(0));
const legendAxisG = legendG.append("g").attr("transform", `translate(${legendW},0)`).call(legendAxis);
legendAxisG.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
legendAxisG.selectAll("line").attr("stroke", t.grid);
legendAxisG.select(".domain").attr("stroke", t.inkSoft);

// Legend title from the value column: name on the first line, unit below
const [valueName, ...valueUnit] = VALUE.split(" (");
legendG
  .append("text")
  .attr("x", 0)
  .attr("y", -16)
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .style("font-weight", "600")
  .text(valueName);

legendG
  .append("text")
  .attr("x", 0)
  .attr("y", 2)
  .attr("fill", t.inkSoft)
  .style("font-size", "13px")
  .text(valueUnit.length ? `(${valueUnit.join(" (")}` : "");

// Marker-size note, placed under the volume legend for context
legendG
  .append("circle")
  .attr("cx", legendW / 2)
  .attr("cy", legendH + legendRectTop + 48)
  .attr("r", 9)
  .attr("fill", t.palette[0])
  .attr("fill-opacity", 0.9)
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 1.5);
legendG
  .append("text")
  .attr("x", legendW / 2 + 22)
  .attr("y", legendH + legendRectTop + 44)
  .attr("fill", t.inkSoft)
  .style("font-size", "13px")
  .text("Hub, sized by");
legendG
  .append("text")
  .attr("x", legendW / 2 + 22)
  .attr("y", legendH + legendRectTop + 60)
  .attr("fill", t.inkSoft)
  .style("font-size", "13px")
  .text("total traffic");

// --- Title -----------------------------------------------------------------
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 50)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text("map-connection-lines · javascript · d3 · anyplot.ai");

svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 78)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "15px")
  .text("International flight routes between major hub airports");
