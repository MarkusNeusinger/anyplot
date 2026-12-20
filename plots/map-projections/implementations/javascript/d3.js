// anyplot.ai
// map-projections: World Map with Different Projections
// Library: d3 7.9.2 | JavaScript 22.24.0
// Quality: pending | Updated: 2026-12-20

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const THEME = window.ANYPLOT_THEME;
const BRAND = t.palette[0];
const MUTED = THEME === "dark" ? "#A8A79F" : "#6B6A63";

// --- Simplified world landmasses (hand-simplified coastlines, lon/lat rings) ---
// d3-geo always clips against the antimeridian, which depends on the right-hand
// winding rule — normalize each hand-authored ring via its signed geoArea rather
// than trust hand-derived orientation (a flipped ring fills "everything but the
// shape", ~4π−area, instead of the shape itself).
const poly = (ring) => {
  const f = { type: "Feature", geometry: { type: "Polygon", coordinates: [ring] } };
  return d3.geoArea(f) > 2 * Math.PI
    ? { type: "Feature", geometry: { type: "Polygon", coordinates: [ring.slice().reverse()] } }
    : f;
};

const NORTH_AMERICA = [
  [-165, 68], [-165, 60], [-150, 58], [-135, 58], [-125, 49], [-124, 40],
  [-117, 32], [-105, 20], [-97, 16], [-92, 14], [-84, 9], [-77, 8],
  [-80, 25], [-81, 30], [-75, 35], [-70, 41], [-67, 45], [-60, 47],
  [-55, 51], [-65, 58], [-75, 62], [-85, 67], [-95, 70], [-110, 72],
  [-125, 70], [-140, 70], [-155, 71], [-165, 68],
];

const SOUTH_AMERICA = [
  [-77, 8], [-72, -2], [-80, -5], [-81, -15], [-75, -20], [-70, -30],
  [-71, -40], [-73, -50], [-68, -55], [-65, -53], [-58, -52], [-57, -38],
  [-48, -25], [-40, -15], [-35, -8], [-40, 0], [-50, 5], [-60, 9],
  [-70, 10], [-77, 8],
];

const GREENLAND = [
  [-45, 60], [-55, 65], [-55, 70], [-45, 75], [-30, 75], [-20, 70],
  [-25, 65], [-40, 60], [-45, 60],
];

const EURASIA = [
  [-9, 43], [-5, 48], [-1, 51], [5, 51], [8, 54], [10, 57], [5, 58],
  [6, 62], [10, 66], [20, 70], [30, 70], [40, 68], [60, 68], [70, 72],
  [90, 73], [110, 73], [130, 72], [140, 70], [160, 68], [170, 65],
  [178, 65], [178, 60], [160, 55], [155, 50], [142, 45], [135, 42],
  [122, 30], [115, 22], [108, 15], [103, 5], [98, 10], [92, 20],
  [80, 15], [77, 8], [72, 20], [68, 24], [60, 25], [56, 26], [50, 30],
  [45, 15], [43, 12], [40, 15], [35, 29], [33, 31], [28, 36], [22, 38],
  [15, 40], [5, 43], [-2, 37], [-9, 37], [-9, 43],
];

const AFRICA = [
  [-17, 15], [-16, 12], [-10, 10], [-5, 5], [5, 4], [8, 2], [9, -2],
  [12, -6], [13, -13], [12, -18], [15, -22], [18, -27], [20, -30],
  [25, -34], [30, -30], [33, -25], [35, -20], [40, -15], [42, -10],
  [44, -2], [42, 4], [45, 10], [43, 12], [38, 15], [35, 20], [32, 25],
  [30, 31], [25, 32], [10, 37], [-6, 35], [-10, 33], [-15, 25],
  [-17, 20], [-17, 15],
];

const MADAGASCAR = [[43, -12], [47, -16], [47, -22], [45, -25], [44, -20], [43, -16], [43, -12]];

const AUSTRALIA = [
  [113, -22], [114, -28], [115, -32], [118, -35], [122, -34], [126, -32],
  [129, -31], [132, -32], [136, -35], [140, -38], [143, -39], [146, -38],
  [150, -37], [150, -33], [153, -28], [153, -25], [150, -22], [147, -19],
  [145, -16], [142, -11], [137, -12], [132, -12], [129, -15], [126, -14],
  [123, -17], [121, -18], [117, -20], [113, -22],
];

const NEW_ZEALAND = [[172, -41], [174, -42], [178, -40], [177, -37], [174, -36], [172, -38], [172, -41]];

const JAPAN = [
  [130, 31], [132, 33], [135, 34], [138, 35], [140, 36], [141, 38],
  [141, 40], [140, 43], [142, 45], [144, 41], [141, 39], [140, 37],
  [136, 35], [133, 34], [131, 33], [130, 31],
];

const BRITISH_ISLES = [[-8, 51], [-6, 52], [-5, 55], [-6, 58], [-3, 58], [-1, 55], [0, 52], [1, 51], [-1, 50], [-5, 50], [-8, 51]];

const ANTARCTICA = [
  [-180, -63], [-150, -65], [-120, -66], [-90, -68], [-60, -70], [-30, -72],
  [0, -74], [30, -72], [60, -70], [90, -68], [120, -66], [150, -65],
  [180, -63], [180, -90], [-180, -90], [-180, -63],
];

// Mercator has no pole-aware clipping (unlike .clipAngle() on Orthographic), so a
// ring enclosing the south-pole singularity renders inverted once .clipExtent()
// clips it to a finite rectangle. Clamp Antarctica's southern edge to the same
// latitude as mercatorBounds (-82) for the Mercator panel so the ring never spans
// the pole there.
const ANTARCTICA_MERCATOR = [
  [-180, -63], [-150, -65], [-120, -66], [-90, -68], [-60, -70], [-30, -72],
  [0, -74], [30, -72], [60, -70], [90, -68], [120, -66], [150, -65],
  [180, -63], [180, -82], [-180, -82], [-180, -63],
];

const baseLandRings = [
  NORTH_AMERICA, SOUTH_AMERICA, GREENLAND, EURASIA, AFRICA, MADAGASCAR,
  AUSTRALIA, NEW_ZEALAND, JAPAN, BRITISH_ISLES,
];

const landFeatures = [...baseLandRings, ANTARCTICA].map(poly);
const landFeaturesMercator = [...baseLandRings, ANTARCTICA_MERCATOR].map(poly);

// --- Simplified country borders (hand-traced polylines of the major land borders) ---
const BORDER_LINES = [
  // North and Central America
  [[-123, 49], [-95, 49], [-89, 48], [-84.5, 46.5], [-82.5, 45.3], [-82.5, 42.5], [-79, 43.3], [-76.5, 44.2], [-75, 45], [-71.5, 45], [-70.8, 47.3], [-68, 47.3], [-67.8, 45.7], [-67, 44.8]],
  [[-141, 69.6], [-141, 60.3], [-139, 60], [-130, 55]],
  [[-117.1, 32.5], [-114.7, 32.7], [-111, 31.3], [-108.2, 31.3], [-106.5, 31.8], [-104.5, 29.6], [-103, 29], [-101, 29.8], [-99.5, 27.5], [-97.2, 25.9]],
  [[-92.2, 14.5], [-91.7, 17.8], [-89.2, 17.8], [-88.3, 18.4]],
  [[-77.3, 8.7], [-77.9, 7.2]],
  // South America
  [[-72.4, 11.1], [-72.2, 7], [-67.5, 6.2], [-67.8, 1.7], [-64, 4.2], [-60.5, 5.2], [-57, 2], [-54, 2.2]],
  [[-80.3, -3.4], [-78.5, -4.5], [-75.5, -1.5], [-70, -4.2], [-73.5, -7.3], [-73, -9.5], [-70.5, -11], [-69, -11], [-65, -9.7], [-60.5, -13.5], [-58, -16.3], [-58, -20], [-55.8, -22.3], [-54.6, -25.5], [-53.7, -26.2], [-57.6, -30.2], [-53.4, -33.7]],
  [[-69, -11], [-69.5, -17.5], [-68.5, -22], [-67, -23], [-68.5, -27], [-70.5, -33], [-71.5, -40], [-72, -47], [-72.5, -52], [-68.5, -52.5]],
  [[-68.5, -22], [-62.5, -22], [-58, -20]],
  [[-62.5, -22], [-57.6, -25.5], [-54.6, -25.5]],
  // Europe
  [[-1.8, 43.4], [3.1, 42.4]],
  [[-8.9, 42.1], [-7, 41.9], [-7, 38.2], [-7.4, 37.2]],
  [[2.5, 51.1], [6, 49.5], [8.2, 49], [7.6, 47.6], [6.1, 46.3], [7, 45.9], [7.5, 43.8]],
  [[14.2, 53.9], [14.6, 51], [12.1, 50.3], [13.8, 48.8], [13, 47.5], [10, 47.5], [7.6, 47.6]],
  [[14.2, 53.9], [18.5, 54.4], [23.5, 54.2], [23.5, 52], [24, 50.5], [22.5, 49], [19, 49.4], [14.6, 51]],
  [[7, 45.9], [10.5, 46.8], [13.7, 46.5], [13.7, 45.6], [19, 46], [22, 48], [24, 50.5]],
  [[19, 46], [22.5, 44.5], [23, 41.5], [20, 40]],
  [[22, 48], [26.5, 48.2], [28, 45.5], [28.5, 43.7]],
  [[11.2, 59], [12, 61], [14, 65], [18, 69], [20.5, 69.1], [23.5, 68], [24, 65.8]],
  [[28, 60.5], [30, 63.5], [29.5, 66], [28.5, 69.3], [30.8, 69.8]],
  // Russia, Central and East Asia
  [[23.5, 54.2], [28, 56], [31, 53.5], [33, 52], [35, 52], [38, 50], [40, 49.5], [40, 47.5], [37.5, 47]],
  [[48, 47], [50, 51.5], [55, 50.5], [61, 50.8], [70, 55], [76, 54], [80, 51], [84, 50.5], [87, 49], [90, 47.8], [96, 50], [99, 52], [106, 50.4], [116, 49.5], [118, 48], [120, 52.5], [127, 50], [134.5, 48.5], [131, 43], [130.5, 42.5]],
  [[90, 47.8], [95, 44], [105, 41.8], [112, 43.5], [118, 47]],
  [[53, 42], [56, 45], [61, 44], [67, 42], [71, 42.5], [80, 42.8], [80.2, 45]],
  [[74, 37], [78.5, 35.5], [79, 32], [81, 30], [88, 27.8], [92, 28], [97, 28], [98.5, 24.5], [101, 21.5], [105, 23], [108, 21.5]],
  [[74, 37], [75, 35], [75, 32], [72, 28], [71, 24.7], [68.2, 23.7]],
  [[74, 37], [71, 36.5], [69, 33], [66, 30], [62, 29.5], [61.3, 25.2]],
  [[53.8, 37.3], [56, 38], [61, 36.5], [61, 34], [60.8, 31.5], [62, 29.5]],
  [[98.5, 24.5], [100, 20.3], [101.5, 19], [105, 18], [106.5, 14], [107.5, 12], [105, 10.5]],
  [[98.5, 24.5], [98, 18], [99, 11.5]],
  [[102.5, 12.5], [105.5, 14.5]],
  // Middle East
  [[44, 39.5], [44.5, 37], [46, 35], [48, 30], [48.5, 29.9]],
  [[36, 36], [40, 37], [44.5, 37]],
  [[35, 29.3], [39, 32.2], [48, 29]],
  [[43, 17], [47, 17], [52, 19], [55, 22.5], [56, 25]],
  // Africa
  [[-1.7, 35], [-1.3, 32], [-5.5, 30], [-8.7, 28.7], [-13.2, 27.7]],
  [[8.5, 37], [8.3, 34], [10, 33.5], [9.5, 30.2], [10, 25], [12, 23.5], [16, 23.5], [24, 20], [25, 22], [25, 31.6]],
  [[25, 22], [37, 22]],
  [[12, 23.5], [4, 19], [-4, 25], [-5.5, 25.5], [-8.7, 27.3], [-8.7, 28.7]],
  [[24, 20], [22, 15], [22.5, 12], [24, 9.5], [28, 9.5], [34, 9.5], [36.5, 14.4], [37, 22]],
  [[16, 23.5], [15, 20], [15, 13], [14.2, 12.8], [8, 13], [3.6, 11.7], [2.8, 6.4]],
  [[4, 19], [4, 15], [0, 15], [-4, 14.5], [-5.3, 10.4]],
  [[-12.2, 14.9], [-5, 16], [-4, 25]],
  [[42.5, 12], [44, 9], [48, 8], [42, 4], [41, -1.7]],
  [[34, 4.5], [38, 3.5], [41, 4]],
  [[34, -1], [37.7, -3.1], [39.2, -4.7]],
  [[29.5, -1.3], [30.5, -2.5], [29.3, -6], [30.5, -8.2], [28.5, -9], [30, -10], [28.5, -12.5], [24, -13]],
  [[12.2, -6], [16.5, -7.5], [21.5, -7.5], [24, -11], [24, -13]],
  [[12, -17.2], [20, -17.8], [22, -16.5], [23, -13]],
  [[20, -17.8], [20, -22], [20, -24.7], [20, -28.4], [16.5, -28.6]],
  [[20, -24.7], [25, -25.7], [27, -23.5], [29.5, -22.2], [33, -22]],
  [[25.3, -17.8], [28.8, -16], [31, -15.7], [33, -14], [35.5, -14], [34.5, -11.5], [40.5, -10.5]],
  [[8.5, 4.6], [9.5, 6.5], [12, 7.5], [14, 10], [14.2, 12.8]],
  [[-3, 5.2], [-2.8, 9], [0.5, 11], [1.2, 6]],
  [[9.5, 2.2], [14, 2.2], [16, 2], [18.5, 3.5], [18, 0], [14, -2.3], [11.5, -3.8]],
];
const borders = { type: "Feature", geometry: { type: "MultiLineString", coordinates: BORDER_LINES } };

// --- Graticule + Tissot indicatrices (equal angular-radius circles, reveal distortion) ---
const graticule = d3.geoGraticule().step([30, 30]);

const tissotLons = [-135, -90, -45, 0, 45, 90, 135];
const tissotLats = [-60, -30, 0, 30, 60];
const tissotCenters = tissotLons.flatMap((lon) => tissotLats.map((lat) => [lon, lat]));
const tissotFeatures = tissotCenters.map(([lon, lat]) => d3.geoCircle().center([lon, lat]).radius(6)());

const mercatorBounds = { type: "Polygon", coordinates: [[[-180, -82], [180, -82], [180, 82], [-180, 82], [-180, -82]]] };

// --- Panel layout: three projections side by side ---
const panels = [
  {
    key: "mercator", name: "Mercator",
    note: "Conformal — true shapes, area inflated near poles",
    make: () => d3.geoMercator(),
  },
  {
    key: "orthographic", name: "Orthographic",
    note: "True-globe view — one hemisphere, edges compressed",
    make: () => d3.geoOrthographic().clipAngle(90).rotate([-15, -20, 0]),
  },
  {
    key: "equalearth", name: "Equal Earth",
    note: "Equal-area — true sizes, shapes stretch at poles",
    make: () => d3.geoEqualEarth(),
  },
];

// Layout: the globe takes the full-height right column; Mercator and Equal Earth
// stack in the left column, so each map is sized by its own aspect ratio.
const contentTop = 100;
const contentBottom = height - 16;
const captionH = 64;
const outerX = 46;
const colGap = 40;
const rowH = (contentBottom - contentTop) / 2;
const globeW = contentBottom - contentTop - captionH;
const leftW = width - 2 * outerX - colGap - globeW;
const mapH = rowH - captionH;
const boxes = {
  mercator: [[outerX, contentTop], [outerX + 400, contentTop + mapH]],
  equalearth: [[outerX, contentTop + rowH], [outerX + leftW, contentTop + rowH + mapH]],
  orthographic: [[width - outerX - globeW, contentTop], [width - outerX, contentBottom - captionH]],
};

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);

panels.forEach((p) => {
  const box = boxes[p.key];
  const projection = p.make();
  let path;
  let outline;
  if (p.key === "mercator") {
    projection.fitExtent(box, mercatorBounds);
    const [[bx0, by0], [bx1, by1]] = d3.geoPath(projection).bounds(mercatorBounds);
    projection.clipExtent([[bx0, by0], [bx1, by1]]);
    path = d3.geoPath(projection);
    outline = [[bx0, by0], [bx1, by1]];
  } else {
    projection.fitExtent(box, { type: "Sphere" });
    path = d3.geoPath(projection);
    outline = path.bounds({ type: "Sphere" });
  }

  const g = svg.append("g").attr("class", `panel-${p.key}`);

  // Panel background / outline
  if (p.key === "mercator") {
    g.append("rect")
      .attr("x", outline[0][0]).attr("y", outline[0][1])
      .attr("width", outline[1][0] - outline[0][0]).attr("height", outline[1][1] - outline[0][1])
      .attr("fill", t.elevatedBg).attr("stroke", t.inkSoft)
      .attr("stroke-width", 1.2).attr("opacity", 0.6);
  } else {
    g.append("path").datum({ type: "Sphere" }).attr("d", path)
      .attr("fill", t.elevatedBg).attr("stroke", t.inkSoft)
      .attr("stroke-width", 1.2).attr("opacity", 0.6);
  }

  // Graticule (30° lat/lon grid)
  g.append("path").datum(graticule()).attr("d", path)
    .attr("fill", "none").attr("stroke", t.grid).attr("stroke-width", 1);

  // Landmasses (neutral fill — not a data-driven color)
  const landData = p.key === "mercator" ? landFeaturesMercator : landFeatures;
  g.selectAll("path.land").data(landData).join("path")
    .attr("class", "land").attr("d", path)
    .attr("fill", MUTED).attr("fill-opacity", 0.55)
    .attr("stroke", t.inkSoft).attr("stroke-width", 0.5);

  // Country borders (thinner and fainter than the coastlines)
  g.append("path").datum(borders).attr("d", path)
    .attr("fill", "none").attr("stroke", t.inkSoft).attr("stroke-width", 0.6)
    .attr("stroke-opacity", 0.7).attr("stroke-dasharray", "3 2");

  // Tissot indicatrices — equal angular radius on the globe, distortion is visible
  // as they become unequal ellipses under each projection
  g.selectAll("path.tissot").data(tissotFeatures).join("path")
    .attr("class", "tissot").attr("d", path)
    .attr("fill", BRAND).attr("fill-opacity", 0.3)
    .attr("stroke", BRAND).attr("stroke-width", 1).attr("stroke-opacity", 0.85);

  // Panel caption
  const cx = (outline[0][0] + outline[1][0]) / 2;
  const capY = outline[1][1] + 28;
  g.append("text")
    .attr("x", cx).attr("y", capY).attr("text-anchor", "middle")
    .attr("fill", t.ink).style("font-size", "20px").style("font-weight", "700")
    .text(p.name);
  g.append("text")
    .attr("x", cx).attr("y", capY + 24).attr("text-anchor", "middle")
    .attr("fill", t.inkSoft).style("font-size", "15px").style("font-style", "italic")
    .text(p.note);
});

// Key beside the Mercator map: what the three kinds of marks mean
const keyX = boxes.mercator[0][0] + 400 + 50;
const keyY = contentTop + 40;
const key = svg.append("g").attr("class", "key");
key.append("text").attr("x", keyX).attr("y", keyY)
  .attr("fill", t.ink).style("font-size", "20px").style("font-weight", "700").text("How to read the maps");
const keyRows = [
  { y: keyY + 52, label: "Tissot indicatrix: a 6° circle on the globe",
    draw: (gy) => gy.append("circle").attr("cx", keyX + 12).attr("cy", 0).attr("r", 11)
      .attr("fill", BRAND).attr("fill-opacity", 0.3).attr("stroke", BRAND).attr("stroke-opacity", 0.85) },
  { y: keyY + 100, label: "Land and country borders (simplified)",
    draw: (gy) => gy.append("rect").attr("x", keyX).attr("y", -10).attr("width", 24).attr("height", 20)
      .attr("fill", MUTED).attr("fill-opacity", 0.55).attr("stroke", t.inkSoft).attr("stroke-width", 0.8) },
  { y: keyY + 148, label: "Graticule every 30° of latitude and longitude",
    draw: (gy) => gy.append("line").attr("x1", keyX).attr("x2", keyX + 24).attr("y1", 0).attr("y2", 0)
      .attr("stroke", t.grid).attr("stroke-width", 2.5) },
];
keyRows.forEach((r) => {
  const gy = key.append("g").attr("transform", `translate(0,${r.y})`);
  r.draw(gy);
  gy.append("text").attr("x", keyX + 40).attr("y", 5)
    .attr("fill", t.inkSoft).style("font-size", "15px").text(r.label);
});

// Title (scaled for length) + subtitle
const titleStr = "World Map Projections Compared · map-projections · javascript · d3 · anyplot.ai";
const titleSize = Math.max(14, Math.round(22 * Math.min(1, 67 / titleStr.length)));

svg.append("text")
  .attr("x", width / 2).attr("y", 40).attr("text-anchor", "middle")
  .attr("fill", t.ink).style("font-size", `${titleSize}px`).style("font-weight", "600")
  .text(titleStr);

svg.append("text")
  .attr("x", width / 2).attr("y", 66).attr("text-anchor", "middle")
  .attr("fill", t.inkSoft).style("font-size", "16px")
  .text("Same-angular-radius circles (Tissot indicatrices) reveal how each projection distorts shape and area");
