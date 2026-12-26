// anyplot.ai
// scatter-map-geographic: Scatter Map with Geographic Points
// Library: d3 7.9.2 | JavaScript 22.24.0
// Quality: pending | Updated: 2026-12-26

//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 110, right: 40, bottom: 30, left: 40 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Columns: set these to your data's column names
const LONGITUDE = "Longitude (°)"; // role: x
const LATITUDE = "Latitude (°)"; // role: y
const DEPTH = "Depth (km)"; // role: value
const MAGNITUDE = "Magnitude"; // role: size

// Data: replace this block with your own records, one object per row
// Earthquake epicenters scattered around major fault zones. A small fixed-seed
// LCG stands in for the browser's missing seeded RNG.
let seed = 42;
const rand = () => {
  seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0;
  return seed / 4294967296;
};
// maxDepth: deepest plausible focus (km); deep only where a slab subducts
const faultZones = [
  { lon: 140, lat: 36, spread: 5, n: 11, maxDepth: 600 }, // Japan Trench
  { lon: 118, lat: -4, spread: 10, n: 12, maxDepth: 600 }, // Indonesia
  { lon: 122, lat: 13, spread: 7, n: 8, maxDepth: 500 }, // Philippines
  { lon: -71, lat: -28, spread: 7, n: 11, maxDepth: 600 }, // Chile
  { lon: -120, lat: 36, spread: 4, n: 8, maxDepth: 30 }, // California
  { lon: -155, lat: 58, spread: 11, n: 8, maxDepth: 250 }, // Aleutians
  { lon: 174, lat: -40, spread: 5, n: 6, maxDepth: 400 }, // New Zealand
  { lon: 85, lat: 29, spread: 7, n: 8, maxDepth: 120 }, // Himalaya
  { lon: 28, lat: 38, spread: 7, n: 6, maxDepth: 30 }, // Anatolia
  { lon: -30, lat: 0, spread: 12, n: 8, maxDepth: 20 }, // Mid-Atlantic Ridge
];
const data = faultZones.flatMap((z) =>
  Array.from({ length: z.n }, () => ({
    [LONGITUDE]: Math.max(-179, Math.min(179, z.lon + (rand() - 0.5) * z.spread * 2)),
    [LATITUDE]: Math.max(-80, Math.min(80, z.lat + (rand() - 0.5) * z.spread)),
    [MAGNITUDE]: 4.0 + rand() * 4.2,
    [DEPTH]: 3 + rand() * rand() * z.maxDepth,
  }))
);

// Plot: reads only data and the constants above
// Low-poly continent outlines (in-memory GeoJSON, simplified from Natural Earth shapes)
const northAmerica = [
  [-168, 66], [-162, 70], [-156, 71], [-141, 70], [-128, 70], [-115, 68], [-95, 72],
  [-85, 69], [-82, 63], [-93, 59], [-94, 57], [-85, 55], [-79, 52], [-78, 62],
  [-70, 60], [-62, 57], [-56, 52], [-60, 47], [-66, 45], [-70, 42], [-74, 40],
  [-76, 35], [-81, 31], [-80, 26], [-82, 28], [-85, 30], [-90, 29], [-94, 29],
  [-97, 26], [-97, 21], [-94, 18], [-90, 21], [-87, 21], [-88, 16], [-83, 15],
  [-83, 10], [-79, 9], [-77, 8], [-80, 7], [-84, 9], [-88, 13], [-94, 16],
  [-100, 17], [-105, 20], [-109, 25], [-113, 31], [-110, 23], [-112, 25],
  [-115, 30], [-118, 34], [-121, 36], [-124, 40], [-124, 46], [-123, 48],
  [-128, 51], [-133, 56], [-140, 60], [-148, 60], [-152, 58], [-158, 56],
  [-164, 55], [-158, 59], [-162, 63], [-166, 62], [-168, 66],
];
const greenland = [
  [-73, 78], [-60, 82], [-35, 83], [-20, 81], [-18, 76], [-22, 70], [-32, 68],
  [-42, 60], [-50, 64], [-54, 69], [-58, 75], [-68, 76], [-73, 78],
];
const southAmerica = [
  [-80, 0], [-78, 8], [-72, 12], [-63, 10], [-55, 6], [-50, 0], [-44, -2],
  [-35, -6], [-38, -13], [-40, -21], [-48, -26], [-53, -34], [-58, -38],
  [-63, -41], [-66, -47], [-69, -52], [-68, -55], [-73, -53], [-75, -46],
  [-73, -38], [-71, -30], [-70, -20], [-76, -14], [-81, -6], [-80, 0],
];
const africa = [
  [-17, 21], [-13, 28], [-6, 35], [10, 37], [11, 33], [20, 31], [32, 31],
  [34, 27], [38, 18], [43, 12], [51, 12], [47, 5], [41, -2], [40, -10],
  [36, -19], [35, -25], [31, -30], [26, -34], [20, -35], [17, -30], [12, -18],
  [13, -9], [9, -1], [9, 4], [4, 6], [-3, 5], [-8, 4], [-13, 8], [-17, 14],
  [-17, 21],
];
const eurasia = [
  [-9, 37], [-9, 43], [-2, 44], [-1, 48], [4, 51], [8, 54], [10, 57], [12, 55],
  [20, 55], [23, 60], [28, 60], [22, 65], [18, 62], [18, 59], [12, 56], [6, 59],
  [5, 62], [14, 68], [25, 71], [40, 68], [44, 67], [60, 69], [70, 73], [80, 73],
  [100, 77], [113, 74], [130, 72], [142, 72], [160, 70], [170, 70], [180, 68],
  [180, 65], [170, 60], [163, 58], [156, 51], [155, 58], [143, 59], [137, 54],
  [140, 48], [132, 43], [129, 40], [127, 35], [125, 38], [121, 40], [122, 37],
  [119, 33], [122, 30], [120, 24], [112, 21], [108, 17], [109, 12], [105, 9],
  [101, 13], [100, 8], [103, 2], [98, 8], [98, 16], [94, 17], [92, 22], [87, 21],
  [80, 15], [77, 8], [73, 17], [72, 22], [67, 25], [58, 25], [56, 27], [50, 30],
  [48, 29], [51, 25], [56, 25], [57, 22], [52, 16], [43, 13], [39, 21], [35, 28],
  [34, 31], [35, 36], [30, 36], [27, 37], [26, 40], [29, 41], [34, 42], [40, 41],
  [41, 43], [37, 45], [30, 45], [28, 42], [24, 40], [22, 37], [19, 41], [14, 45],
  [12, 44], [16, 41], [16, 38], [10, 44], [3, 43], [-1, 38], [-6, 36], [-9, 37],
];
const australia = [
  [114, -22], [114, -34], [118, -35], [124, -33], [131, -31], [136, -35],
  [140, -38], [146, -39], [150, -37], [153, -30], [153, -25], [146, -19],
  [142, -11], [141, -17], [136, -12], [131, -12], [126, -14], [122, -17], [114, -22],
];
const britain = [[-5, 50], [1, 51], [2, 53], [-2, 56], [-3, 58], [-6, 58], [-5, 54], [-3, 52], [-5, 50]];
const japan = [[130, 31], [135, 34], [140, 36], [142, 40], [140, 42], [143, 44], [140, 40], [137, 37], [132, 34], [130, 31]];
const indonesia = [
  [[95, 5], [98, 4], [104, -2], [106, -6], [102, -4], [96, 2], [95, 5]],
  [[109, 1], [114, 4], [119, 1], [116, -4], [111, -3], [109, 1]],
  [[106, -6], [114, -7], [114, -8], [106, -7], [106, -6]],
];
const newZealand = [[[173, -35], [178, -38], [175, -41], [172, -39], [173, -35]], [[172, -41], [174, -42], [170, -46], [167, -46], [172, -41]]];

// d3 treats a ring as the small side only when it winds clockwise; flip any ring that encloses more than a hemisphere.
const wound = (ring) => (d3.geoArea({ type: "Polygon", coordinates: [ring] }) > 2 * Math.PI ? [...ring].reverse() : ring);
const landmasses = {
  type: "FeatureCollection",
  features: [
    ...[northAmerica, greenland, southAmerica, africa, eurasia, australia, britain, japan].map((ring) => ({
      type: "Feature",
      geometry: { type: "Polygon", coordinates: [wound(ring)] },
    })),
    { type: "Feature", geometry: { type: "MultiPolygon", coordinates: indonesia.map((r) => [wound(r)]) } },
    { type: "Feature", geometry: { type: "MultiPolygon", coordinates: newZealand.map((r) => [wound(r)]) } },
  ],
};

const projection = d3.geoNaturalEarth1().fitSize([iw, ih], { type: "Sphere" });
const path = d3.geoPath(projection);

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// Zoomable layer: sphere, graticule, land and points pan and zoom together;
// the title and legends stay fixed in screen space.
const mapLayer = g.append("g");

// Basemap: sphere outline, graticule, coastlines
mapLayer
  .append("path")
  .datum({ type: "Sphere" })
  .attr("d", path)
  .attr("fill", "none")
  .attr("stroke", t.inkSoft)
  .attr("stroke-width", 1.5);

mapLayer
  .append("path")
  .datum(d3.geoGraticule10())
  .attr("d", path)
  .attr("fill", "none")
  .attr("stroke", t.grid)
  .attr("stroke-width", 0.75);

mapLayer
  .selectAll("path.land")
  .data(landmasses.features)
  .join("path")
  .attr("class", "land")
  .attr("d", path)
  .attr("fill", t.elevatedBg)
  .attr("stroke", t.inkSoft)
  .attr("stroke-opacity", 0.85)
  .attr("stroke-width", 1.5);

// Scales: depth drives color on the Imprint marks ramp, magnitude drives area
const depthExtent = d3.scaleLinear().domain(d3.extent(data, (d) => d[DEPTH])).nice().domain();
const magExtent = d3.extent(data, (d) => d[MAGNITUDE]);
const color = d3
  .scaleLinear()
  .domain(t.seqMarks.map(([p]) => depthExtent[0] + p * (depthExtent[1] - depthExtent[0])))
  .range(t.seqMarks.map(([, c]) => c))
  .clamp(true);
const radius = d3.scaleSqrt().domain(magExtent).range([4, 17]).clamp(true);

// Points at their exact projected coordinates, translucent so stacks stay visible
mapLayer
  .selectAll("circle.epicenter")
  .data(data)
  .join("circle")
  .attr("class", "epicenter")
  .attr("cx", (d) => projection([d[LONGITUDE], d[LATITUDE]])[0])
  .attr("cy", (d) => projection([d[LONGITUDE], d[LATITUDE]])[1])
  .attr("r", (d) => radius(d[MAGNITUDE]))
  .attr("fill", (d) => color(d[DEPTH]))
  .attr("fill-opacity", 0.62)
  .attr("stroke", t.ink)
  .attr("stroke-opacity", 0.55)
  .attr("stroke-width", 0.9);

// Zoom and pan to explore dense clusters (identity at rest)
const zoom = d3
  .zoom()
  .scaleExtent([1, 8])
  .translateExtent([
    [0, 0],
    [iw, ih],
  ])
  .on("zoom", (event) => mapLayer.attr("transform", event.transform));
svg.call(zoom);

// Legend: depth (color)
const legendX = 24;
const legendY = ih - 70;
const defs = svg.append("defs");
const gradient = defs.append("linearGradient").attr("id", "depthGradient");
t.seqMarks.forEach(([p, c]) => gradient.append("stop").attr("offset", `${p * 100}%`).attr("stop-color", c));

const legend = g.append("g").attr("transform", `translate(${legendX},${legendY})`);
legend.append("text").attr("x", 0).attr("y", -10).attr("fill", t.ink).style("font-size", "16px").text(DEPTH);
legend
  .append("rect")
  .attr("width", 160)
  .attr("height", 14)
  .attr("fill", "url(#depthGradient)")
  .attr("stroke", t.inkSoft)
  .attr("stroke-width", 0.5);
const depthAxis = d3.scaleLinear().domain(depthExtent).range([0, 160]);
legend
  .selectAll("text.depth-tick")
  .data(depthAxis.ticks(3))
  .join("text")
  .attr("class", "depth-tick")
  .attr("x", (v) => depthAxis(v))
  .attr("y", 34)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "14px")
  .text((v) => v);

// Legend: magnitude (size)
const sizeLegend = g.append("g").attr("transform", `translate(${legendX + 240},${legendY})`);
sizeLegend.append("text").attr("x", 0).attr("y", -32).attr("fill", t.ink).style("font-size", "16px").text(MAGNITUDE);
const magSteps = d3.range(Math.floor(magExtent[0] / 2) * 2, magExtent[1], 2);
let cx = 0;
magSteps.forEach((m) => {
  const r = radius(m);
  cx += r + 6;
  sizeLegend
    .append("circle")
    .attr("cx", cx)
    .attr("cy", 14 - r)
    .attr("r", r)
    .attr("fill", t.inkSoft)
    .attr("fill-opacity", 0.35)
    .attr("stroke", t.inkSoft)
    .attr("stroke-width", 1);
  sizeLegend
    .append("text")
    .attr("x", cx)
    .attr("y", 34)
    .attr("text-anchor", "middle")
    .attr("fill", t.inkSoft)
    .style("font-size", "14px")
    .text(m);
  cx += r + 14;
});

// Title
const title = "Global Earthquake Epicenters · scatter-map-geographic · javascript · d3 · anyplot.ai";
const titleFontSize = Math.round(22 * Math.min(1, 67 / title.length));
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 56)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", `${titleFontSize}px`)
  .style("font-weight", "600")
  .text(title);
