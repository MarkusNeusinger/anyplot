// anyplot.ai
// bubble-map-geographic: Bubble Map with Sized Geographic Markers
// Library: d3 7.9.2 | JavaScript 22.24.0
// Quality: pending | Updated: 2026-12-21

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const THEME = window.ANYPLOT_THEME;
const BRAND = t.palette[0];
const MUTED = THEME === "dark" ? "#A8A79F" : "#6B6A63";

// Columns: set these to your data's column names
const CITY = "City"; // role: label
const LON = "Longitude (°)"; // role: longitude
const LAT = "Latitude (°)"; // role: latitude
const POP = "Population (millions)"; // role: value

// Data: replace this block with your own records, one object per row
const data = [
  { [CITY]: "Tokyo", [LON]: 139.69, [LAT]: 35.68, [POP]: 37.4 },
  { [CITY]: "Delhi", [LON]: 77.21, [LAT]: 28.61, [POP]: 32.9 },
  { [CITY]: "Shanghai", [LON]: 121.47, [LAT]: 31.23, [POP]: 28.5 },
  { [CITY]: "Dhaka", [LON]: 90.41, [LAT]: 23.81, [POP]: 21.7 },
  { [CITY]: "São Paulo", [LON]: -46.63, [LAT]: -23.55, [POP]: 22.4 },
  { [CITY]: "Mexico City", [LON]: -99.13, [LAT]: 19.43, [POP]: 22.2 },
  { [CITY]: "Cairo", [LON]: 31.24, [LAT]: 30.04, [POP]: 21.3 },
  { [CITY]: "Mumbai", [LON]: 72.88, [LAT]: 19.08, [POP]: 21.3 },
  { [CITY]: "Beijing", [LON]: 116.41, [LAT]: 39.9, [POP]: 20.9 },
  { [CITY]: "Osaka", [LON]: 135.5, [LAT]: 34.69, [POP]: 19.1 },
  { [CITY]: "New York", [LON]: -74.01, [LAT]: 40.71, [POP]: 18.8 },
  { [CITY]: "Karachi", [LON]: 67.01, [LAT]: 24.86, [POP]: 16.8 },
  { [CITY]: "Chongqing", [LON]: 106.55, [LAT]: 29.56, [POP]: 16.4 },
  { [CITY]: "Kinshasa", [LON]: 15.27, [LAT]: -4.44, [POP]: 15.6 },
  { [CITY]: "Istanbul", [LON]: 28.98, [LAT]: 41.01, [POP]: 15.5 },
  { [CITY]: "Lagos", [LON]: 3.38, [LAT]: 6.52, [POP]: 15.4 },
  { [CITY]: "Kolkata", [LON]: 88.36, [LAT]: 22.57, [POP]: 15.1 },
  { [CITY]: "Manila", [LON]: 120.98, [LAT]: 14.6, [POP]: 14.4 },
  { [CITY]: "Rio de Janeiro", [LON]: -43.17, [LAT]: -22.91, [POP]: 13.5 },
  { [CITY]: "Moscow", [LON]: 37.62, [LAT]: 55.76, [POP]: 12.6 },
  { [CITY]: "Los Angeles", [LON]: -118.24, [LAT]: 34.05, [POP]: 12.4 },
  { [CITY]: "Jakarta", [LON]: 106.85, [LAT]: -6.21, [POP]: 10.9 },
  { [CITY]: "Paris", [LON]: 2.35, [LAT]: 48.85, [POP]: 11.1 },
  { [CITY]: "London", [LON]: -0.13, [LAT]: 51.51, [POP]: 9.5 },
];

// Plot: reads only data and the constants above

// --- Simplified world landmasses (hand-authored coastline rings, lon/lat) ---
// d3-geo clips against the antimeridian with the right-hand winding rule — a
// flipped ring fills "everything but the shape" (~4π − area). Normalize each
// hand-authored ring via its signed geoArea instead of trusting its orientation.
const poly = (ring) => {
  const f = { type: "Feature", geometry: { type: "Polygon", coordinates: [ring] } };
  return d3.geoArea(f) > 2 * Math.PI
    ? { type: "Feature", geometry: { type: "Polygon", coordinates: [ring.slice().reverse()] } }
    : f;
};

const NORTH_AMERICA = [
  [-168, 66], [-165, 62], [-162, 58], [-158, 57], [-152, 59], [-147, 61], [-140, 60],
  [-135, 57], [-130, 54], [-127, 50], [-124, 47], [-124, 42], [-121, 35], [-117, 32.5],
  [-115, 28], [-112, 24.5], [-110, 23], [-112, 26], [-114.5, 30], [-114.8, 31.8],
  [-113, 31], [-111, 27.5], [-109, 25.5], [-106, 23], [-105, 20], [-103.5, 18.5],
  [-101, 17.5], [-97, 15.8], [-94, 16.2], [-92, 14.5], [-90, 13.8], [-87.5, 13],
  [-85.5, 11], [-84, 9.5], [-81.5, 8], [-79.5, 8.8], [-77.5, 8.5], [-77.8, 9.3],
  [-79.5, 9.6], [-82, 9], [-83.5, 10.8], [-83.3, 15], [-86, 15.9], [-88, 15.8],
  [-88.2, 17.5], [-87, 21], [-90.3, 21.1], [-90.5, 19.5], [-91.8, 18.6], [-94.5, 18.2],
  [-96.2, 19], [-97.5, 21.5], [-97.5, 25], [-97, 27.5], [-94, 29.5], [-90, 29.2],
  [-88.5, 30.3], [-85.5, 29.7], [-84, 30], [-82.8, 28], [-82, 26], [-80.5, 25.2],
  [-80.2, 27], [-81, 30], [-79, 33.5], [-76, 35], [-75.8, 37.5], [-74, 39.5],
  [-74, 41], [-70, 41.7], [-70.5, 43.5], [-67, 44.8], [-64.5, 45], [-61, 45.5],
  [-60, 46.5], [-64, 48.5], [-64.5, 46.5], [-61, 50.2], [-57, 51.5], [-56, 53],
  [-60, 55.5], [-62, 58], [-65, 60.3], [-69, 60.5], [-72, 61.5], [-78, 62.3],
  [-78, 58], [-77, 55], [-79, 51.5], [-82, 52.5], [-85, 55.3], [-88, 56.5],
  [-92, 57], [-94.5, 59], [-94, 61], [-94, 64], [-90, 68.5], [-96, 68], [-108, 68],
  [-115, 68], [-125, 69.5], [-135, 69], [-141, 69.7], [-150, 70.5], [-156.5, 71.3],
  [-162, 70.2], [-166, 68.8], [-163, 67], [-168, 66],
];

const GREENLAND = [
  [-73, 78], [-60, 82], [-30, 83.5], [-20, 80], [-18, 76], [-22, 70], [-32, 68],
  [-41, 62.5], [-43.5, 60], [-48, 61], [-52, 65], [-54, 68], [-56, 72], [-60, 76],
  [-73, 78],
];

const SOUTH_AMERICA = [
  [-77, 8.5], [-72, 12], [-68, 10.7], [-63, 10.7], [-60, 8.5], [-57, 6], [-52, 5],
  [-50, 1], [-48, -1], [-44, -2.5], [-39, -3.5], [-35, -5.5], [-35, -9], [-39, -14],
  [-39, -18], [-41, -22], [-42.3, -23], [-45, -23.8], [-48, -26], [-49, -29],
  [-53, -34], [-57, -35], [-57.5, -38], [-62, -39], [-65, -41], [-64, -45],
  [-67.5, -46.5], [-66, -48], [-69, -51], [-68.5, -53], [-65, -55], [-70, -55],
  [-74, -52], [-75, -47], [-73.5, -42], [-73.5, -37], [-71.5, -30], [-70.5, -22],
  [-70.3, -18], [-76, -14], [-79, -8], [-81, -5], [-80, -2], [-80, 0.5], [-78, 2],
  [-77.5, 4], [-77, 8.5],
];

const EURASIA = [
  [-9, 37], [-9.5, 39], [-8.8, 42], [-9, 43.5], [-2, 43.5], [-1.5, 46], [-4.5, 48.5],
  [-1.5, 48.7], [1.5, 50.2], [4, 51.5], [8, 53.8], [8.5, 57], [10.5, 57.6],
  [10.5, 56], [10, 54.8], [12, 54.2], [14, 53.9], [18, 54.8], [21, 55], [21, 57],
  [24, 57.2], [24, 59.4], [28, 59.6], [30, 60], [25, 60.2], [22.5, 60], [21.5, 61.5],
  [21.5, 63], [25, 65], [22, 65.7], [19, 63], [17.5, 61], [17, 59], [18.5, 59.3],
  [16.5, 57], [14, 55.5], [12.5, 56], [11.5, 58.5], [10.5, 59.3], [8, 58], [5.5, 58.8],
  [5, 61], [8, 63.5], [13, 66], [15, 68.5], [19, 70], [25.5, 71], [31, 70], [33, 69.3],
  [41, 67], [40, 65], [44, 66.5], [55, 68.5], [60, 69.5], [66, 69], [67, 71], [70, 73],
  [73, 72.5], [80, 73.5], [87, 75], [100, 76.5], [105, 77.5], [113, 74], [128, 73],
  [140, 72.5], [150, 71.5], [160, 69.5], [170, 70], [178, 68.5], [178, 65], [170, 60.5],
  [163, 60], [162, 56], [156.5, 51], [155.5, 57.5], [151, 59.5], [142, 59], [137, 54],
  [141, 52], [140, 48], [135, 43], [131, 42.5], [129, 40], [128, 38.5], [129.5, 36],
  [126.5, 34.5], [126, 37], [125, 39.5], [121.5, 39], [121.5, 40.8], [118, 39],
  [119, 37.2], [122.5, 37], [120.5, 36], [120.5, 32], [121.8, 30.8], [120, 26],
  [117, 23.5], [113.5, 22.2], [110.5, 21], [108, 21.5], [106, 19], [108.5, 15],
  [109, 11.5], [105, 8.7], [104.8, 10.5], [103, 10.5], [100.5, 13.5], [99.5, 10],
  [101, 6.5], [103.5, 4], [104, 1.3], [101, 2.8], [98.5, 8], [98, 13], [97.5, 16.5],
  [94.5, 16.5], [94, 19], [92, 21.5], [91, 22.5], [89, 21.8], [87, 21], [85, 19.5],
  [82, 16.5], [80, 15], [80.2, 12.5], [79.5, 10], [78, 8.5], [76.5, 9.5], [75, 12.5],
  [73.5, 16.5], [72.8, 20], [72.5, 21.5], [70, 21], [68.8, 22.5], [67, 24.8],
  [61.5, 25.2], [57.5, 25.8], [56.5, 27.2], [54, 26.7], [51, 28], [49, 30.2],
  [48, 29.8], [48.8, 27.8], [50.2, 26.5], [50.8, 24.7], [51.5, 24.3], [54, 24.2],
  [56, 26], [56.5, 24.5], [58.5, 23.6], [59.8, 22.4], [58, 20.5], [57.5, 18.8],
  [55, 17], [52.5, 16], [49, 14.2], [45, 12.8], [43.3, 12.7], [42.8, 15], [40.5, 19.5],
  [39, 22], [37, 25.5], [35, 28], [34.9, 29.5], [34.2, 31.3], [35.2, 33], [36, 35.8],
  [36, 36.8], [32, 36.2], [28.5, 36.7], [27.3, 37.8], [26.5, 39.3], [26.2, 40.7],
  [23.5, 40.2], [24, 38], [22.5, 36.5], [21.2, 37.5], [21, 39.5], [19.4, 40.3],
  [19.5, 42], [16, 43.5], [13.5, 45.5], [12.3, 45.3], [12.5, 44], [14, 42],
  [16.2, 41.6], [18.5, 40.1], [17, 39], [16.5, 38.5], [15.7, 38], [16, 39.5],
  [15.7, 40], [14, 41], [12, 42], [10.5, 43.5], [8.8, 44.4], [6.5, 43.2], [3.5, 43.3],
  [3, 42], [0.5, 40.5], [-0.5, 38.5], [-2, 36.8], [-5.3, 36.1], [-6.5, 37], [-9, 37],
];

const AFRICA = [
  [-17, 21], [-16.5, 16], [-17.5, 14.7], [-15, 11], [-13, 8.5], [-10, 6], [-7.5, 4.5],
  [-4, 5.2], [1, 6], [5, 6], [8.5, 4.5], [9.5, 1], [9, -2], [11.5, -5], [13.5, -9],
  [12, -17], [14.5, -22.5], [15, -27], [18, -32.5], [20, -35], [25, -34], [28, -32.5],
  [32.5, -28.5], [35, -24], [35, -20], [40, -15], [40.5, -11], [39, -6], [41, -2],
  [44, 1.5], [48, 5], [51, 11.5], [47, 11], [43.3, 12], [41, 15], [38.5, 18],
  [37, 21.5], [35, 25], [33, 28], [32.5, 30], [29, 31], [25, 31.7], [20, 32.5],
  [15, 32], [11, 33.3], [10, 37], [3, 36.8], [-2, 35.2], [-6, 35.8], [-9.5, 32],
  [-10, 29], [-13, 27.5], [-15.5, 24], [-17, 21],
];

const ISLANDS = [
  // Madagascar, Sicily, Sri Lanka
  [[49.3, -12], [50.5, -15.5], [49.5, -18], [47.5, -24.5], [45, -25.5], [43.5, -22], [44.5, -17], [47, -15], [49.3, -12]],
  [[12.5, 38], [15.6, 38.2], [15, 36.7], [12.5, 37.6], [12.5, 38]],
  [[79.8, 9.8], [81.8, 7.5], [81, 6.2], [80, 6], [79.8, 8], [79.8, 9.8]],
  // Great Britain, Ireland, Iceland
  [[-5.7, 50.1], [-3.5, 50.3], [1.4, 51], [1.7, 52.7], [0.2, 53.4], [-1.8, 55], [-2.3, 56.2], [-1.8, 57.5], [-3.5, 57.7], [-3, 58.6], [-5, 58.6], [-5.8, 57.5], [-5.7, 56], [-4.8, 55.5], [-3.3, 54.9], [-3, 53.6], [-4.6, 53.3], [-4.2, 52.2], [-5.2, 51.7], [-3, 51.4], [-4.5, 51.2], [-5.7, 50.1]],
  [[-6, 52.2], [-6, 54], [-5.5, 54.5], [-6.5, 55.2], [-8.5, 55], [-10, 54], [-10, 52], [-8, 51.6], [-6, 52.2]],
  [[-22.5, 64], [-18, 63.4], [-14, 64.5], [-14.5, 65.7], [-18, 66.2], [-22.5, 66.4], [-24, 65.5], [-22.5, 64]],
  // Cuba, Hispaniola
  [[-85, 22], [-81, 23.2], [-77, 21.5], [-74.2, 20.2], [-77.5, 19.9], [-81, 22], [-85, 22]],
  [[-74.4, 18.5], [-72.8, 19.9], [-69, 19.3], [-68.5, 18.5], [-71, 17.8], [-74.4, 18.5]],
  // Honshu, Hokkaido, Kyushu, Taiwan
  [[130.9, 33.9], [132, 35.5], [135.5, 35.7], [137.3, 37], [139.5, 38.2], [140, 40.5], [141.5, 41.4], [142, 39.5], [141, 37], [140.8, 35.7], [139.8, 35], [137, 34.6], [135.8, 33.5], [134.5, 34.3], [132.5, 34], [130.9, 33.9]],
  [[140, 42], [141.5, 45.4], [145.4, 43.5], [143, 42], [140, 42]],
  [[130, 33.5], [131.8, 33.5], [131.5, 31.4], [130.2, 31.2], [129.8, 32.5], [130, 33.5]],
  [[120.2, 23], [121.5, 25.2], [122, 24], [120.8, 22], [120.2, 23]],
  // Luzon, Mindanao
  [[120.3, 18.5], [122.2, 18.4], [122.2, 16.5], [121.6, 14.2], [124, 12.7], [122.5, 13.5], [120.6, 13.8], [120, 16], [120.3, 18.5]],
  [[122, 7], [125.5, 9.5], [126.5, 7], [125.5, 5.9], [123.5, 7.5], [122, 7]],
  // Sumatra, Java, Borneo, Sulawesi, New Guinea
  [[95.3, 5.6], [98.5, 3.8], [100.5, 2.2], [103.5, 0.5], [104.5, -1.5], [106, -3.5], [105.8, -5.9], [103, -4.8], [101, -2.5], [99, 0.5], [97, 2.5], [95.3, 5.6]],
  [[105.2, -6.8], [106.5, -6], [108.5, -6.6], [111, -6.5], [112.7, -6.9], [114.5, -7.7], [114.4, -8.7], [111, -8.3], [108, -7.8], [106, -7.3], [105.2, -6.8]],
  [[109, 1.5], [111, 2.2], [113, 3.2], [115, 5], [117, 7], [119, 5.2], [117.5, 4], [118, 1], [117.5, -0.8], [116, -3.8], [114, -4], [111.5, -3.3], [110.2, -2.8], [109, -0.5], [109, 1.5]],
  [[119.5, -5.5], [120.5, -2.8], [121, 1], [125, 1.5], [123, -0.5], [122, -4.5], [121, -3], [120, -5.5], [119.5, -5.5]],
  [[131, -0.8], [135, -3.3], [138, -1.7], [141, -2.6], [145.5, -5.3], [147.5, -6], [150.5, -10.5], [147, -10], [143, -9], [141, -9.1], [138, -8.3], [137.5, -5.5], [133, -4], [131, -0.8]],
  // Australia, Tasmania, New Zealand (north, south)
  [[113.5, -22], [114, -26], [115, -34], [118, -35], [123.5, -34], [129, -31.5], [132, -32], [135.5, -34.8], [137.5, -33], [138, -35.5], [140.5, -38], [144, -38.5], [146.5, -39], [150, -37.5], [153, -31], [153.5, -26], [152, -24.5], [149, -21], [146, -18.5], [145.5, -15], [143.5, -14], [142.5, -10.8], [141.5, -13.5], [140, -17.5], [136.5, -15.5], [135.5, -12.5], [132.5, -11.5], [130, -12.2], [129.5, -15], [126, -14], [123, -17], [121, -19.5], [117, -20.5], [113.5, -22]],
  [[145, -41], [148.2, -41], [147, -43.5], [145, -42.5], [145, -41]],
  [[172.7, -34.5], [175, -36.5], [178, -37.7], [176.5, -39.5], [175, -41.5], [173.8, -39.3], [174.7, -37], [172.7, -34.5]],
  [[172.7, -40.5], [174.3, -41.7], [172.5, -43.8], [170.7, -45.8], [168, -46.5], [166.5, -45.5], [168.5, -44], [171, -42], [172.7, -40.5]],
];

const land = {
  type: "FeatureCollection",
  features: [NORTH_AMERICA, GREENLAND, SOUTH_AMERICA, EURASIA, AFRICA, ...ISLANDS].map(poly),
};

// --- Layout ------------------------------------------------------------
const mapExtent = [[24, 92], [width - 24, height - 24]];
const projection = d3.geoEqualEarth().fitExtent(mapExtent, land);
const path = d3.geoPath(projection);

// --- SVG mount -----------------------------------------------------------
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);

// Landmasses — neutral fill, quieter than the bubbles
svg
  .selectAll("path.land")
  .data(land.features)
  .join("path")
  .attr("class", "land")
  .attr("d", path)
  .attr("fill", MUTED)
  .attr("fill-opacity", 0.4)
  .attr("stroke", t.inkSoft)
  .attr("stroke-width", 0.6)
  .attr("stroke-opacity", 0.5);

// --- Size scale — bubble AREA (not radius) proportional to population -----
// The range starts at 0, so radius² is exactly proportional to the value.
const maxPop = d3.max(data, (d) => d[POP]);
const radius = d3.scaleSqrt().domain([0, maxPop]).range([0, 34]);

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

// Bubbles — largest first so smaller cities stay visible on top; alpha handles
// the overlap in dense regions (South/East Asia)
svg
  .selectAll("circle.bubble")
  .data(data.filter((d) => d[POP] != null).sort((a, b) => b[POP] - a[POP]))
  .join("circle")
  .attr("class", "bubble")
  .attr("cx", (d) => projection([d[LON], d[LAT]])[0])
  .attr("cy", (d) => projection([d[LON], d[LAT]])[1])
  .attr("r", (d) => radius(d[POP]))
  .attr("fill", BRAND)
  .attr("fill-opacity", 0.6)
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 1.2)
  .style("cursor", "pointer")
  .on("mouseenter", function () {
    d3.select(this).attr("stroke", t.ink).attr("stroke-width", 2);
    tooltip.style("opacity", 1);
  })
  .on("mousemove", (event, d) => {
    tooltip
      .style("left", `${event.clientX + 16}px`)
      .style("top", `${event.clientY + 16}px`)
      .html(
        `<strong>${d[CITY]}</strong><br>` +
          `${POP}: ${d[POP].toFixed(1)}<br>` +
          `${d[LAT].toFixed(2)}°, ${d[LON].toFixed(2)}°`,
      );
  })
  .on("mouseleave", function () {
    d3.select(this).attr("stroke", t.pageBg).attr("stroke-width", 1.2);
    tooltip.style("opacity", 0);
  });

// --- Size legend — inset panel over open ocean -----------------------------
// Anchored bottom-left, over the empty South Pacific, clear of every landmass.
const legendW = 220;
const legendH = 128;
const legendX = mapExtent[0][0] + 16;
const legendY = mapExtent[1][1] - legendH - 8;
// The top reference value must be >= the largest population so the legend
// never under-represents the largest marker on the map.
const legendValues = [10, 20, 40];
const legendMaxR = radius(d3.max(legendValues));

const legendG = svg.append("g").attr("transform", `translate(${legendX},${legendY})`);
legendG
  .append("rect")
  .attr("width", legendW)
  .attr("height", legendH)
  .attr("rx", 8)
  .attr("fill", t.elevatedBg)
  .attr("stroke", t.grid)
  .attr("stroke-width", 1)
  .attr("opacity", 0.95);

legendG
  .append("text")
  .attr("x", legendW / 2)
  .attr("y", 26)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .style("font-weight", "600")
  .text(POP);

const legendCx = legendMaxR + 14;
const legendBaseline = legendH - 14;
let lastLabelY = -Infinity; // labels run top-down; keep a minimum gap between them
[...legendValues].reverse().forEach((v) => {
  const r = radius(v);
  const cy = legendBaseline - r;
  const labelY = Math.max(cy - r + 4, lastLabelY + 20);
  lastLabelY = labelY;
  // Reference bubble drawn like the data marks
  legendG
    .append("circle")
    .attr("cx", legendCx)
    .attr("cy", cy)
    .attr("r", r)
    .attr("fill", BRAND)
    .attr("fill-opacity", 0.6)
    .attr("stroke", t.pageBg)
    .attr("stroke-width", 1.2);
  legendG
    .append("line")
    .attr("x1", legendCx)
    .attr("y1", cy - r)
    .attr("x2", legendCx + legendMaxR + 10)
    .attr("y2", cy - r)
    .attr("stroke", t.inkSoft)
    .attr("stroke-opacity", 0.6)
    .attr("stroke-width", 1);
  legendG
    .append("line")
    .attr("x1", legendCx + legendMaxR + 10)
    .attr("y1", cy - r)
    .attr("x2", legendCx + legendMaxR + 24)
    .attr("y2", labelY - 4)
    .attr("stroke", t.inkSoft)
    .attr("stroke-opacity", 0.6)
    .attr("stroke-width", 1);
  legendG
    .append("text")
    .attr("x", legendCx + legendMaxR + 30)
    .attr("y", labelY)
    .attr("fill", t.inkSoft)
    .style("font-size", "14px")
    .text(`${v}M`);
});

// --- Title + subtitle --------------------------------------------------
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 44)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text("World Megacities by Population · bubble-map-geographic · javascript · d3 · anyplot.ai");

svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 72)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "14px")
  .text("Bubble area ∝ metro-area population · fewer, larger markers avoid overplotting");
