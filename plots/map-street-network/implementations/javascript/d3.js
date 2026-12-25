// anyplot.ai
// map-street-network: City Street Network Map by Road Class
// Library: d3 7.9.2 | JavaScript 22.24.0
// Quality: pending | Created: 2026-12-24
//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 96, right: 60, bottom: 120, left: 60 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Constants
const ROAD_CLASSES = ["residential", "tertiary", "secondary", "primary"]; // low → high, drawn in this order
const ROAD_WIDTHS = { residential: 1.2, tertiary: 2.4, secondary: 3.8, primary: 6 }; // CSS px
const AREA_COLORS = { water: "#4467A3", park: "#009E73" }; // Imprint, semantic: water → blue, park → green
const AREA_OPACITY = window.ANYPLOT_THEME === "dark" ? 0.45 : 0.32; // quiet fills, still visible on the dark page
const label = (s) => s.charAt(0).toUpperCase() + s.slice(1);

// Columns: set these to your data's column names
const FEATURE = "Feature ID"; // role: feature_id
const VERTEX = "Vertex order"; // role: vertex_order
const EAST = "East (m)"; // role: x_m
const NORTH = "North (m)"; // role: y_m
const CLASS = "Feature class"; // role: feature_class

// Data: replace this block with your own records, one object per vertex
// An invented city of 3 km × 3 km, surveyed for a new housing quarter
const data = (() => {
  let seed = 20261224;
  const rand = () => ((seed = (seed * 1664525 + 1013904223) % 4294967296) / 4294967296);
  const rows = [];
  let nextId = 1000;
  const SIZE = 3000;
  const center = [1850, 1750];
  const ringR = (a) => 500 + 35 * Math.sin(3 * a);
  const riverY = (x) => 650 + 120 * Math.sin(x / 520 + 0.5);
  const riverHalf = 55;
  const northRoad = (x) => riverY(x) + riverHalf + 45;
  const southRoad = (x) => riverY(x) - riverHalf - 45;
  const dist = (p) => Math.hypot(p[0] - center[0], p[1] - center[1]);
  const angle = (p) => Math.atan2(p[1] - center[1], p[0] - center[0]);
  const deg = Math.PI / 180;

  const emit = (pts, cls) => {
    const id = nextId++;
    pts.forEach((p, i) => rows.push({ [FEATURE]: id, [VERTEX]: i + 1, [EAST]: Math.round(p[0]), [NORTH]: Math.round(p[1]), [CLASS]: cls }));
  };

  // Areas: the river, a block park in the grid quarter, the market square, a riverside park
  const water = [];
  for (let x = 0; x <= SIZE; x += 60) water.push([x, riverY(x) + riverHalf]);
  for (let x = SIZE; x >= 0; x -= 60) water.push([x, riverY(x) - riverHalf]);
  const blockPark = [[712, 1992], [1018, 1992], [1018, 2298], [712, 2298]];
  const square = d3.range(0, 360, 20).map((a) => [center[0] + 80 * Math.cos(a * deg), center[1] + 80 * Math.sin(a * deg)]);
  const riverPark = [];
  for (let x = 2050; x <= 2650; x += 50) riverPark.push([x, northRoad(x) + 14]);
  for (let x = 2650; x >= 2050; x -= 50) riverPark.push([x, northRoad(x) + 170 + 30 * Math.sin(x / 90)]);
  const parks = [blockPark, square, riverPark];
  [[water, "water"], [blockPark, "park"], [square, "park"], [riverPark, "park"]].forEach(([poly, cls]) => emit([...poly, poly[0]], cls));
  const inPark = (p) => parks.some((poly) => d3.polygonContains(poly, p));

  // One line of nodes (null = no node) becomes streets of `maxEdges` edges each
  const addLine = (nodes, cls, maxEdges, keepEdge = () => true) => {
    let run = [];
    const flush = () => {
      let i = 0;
      while (i < run.length - 1) {
        const n = maxEdges === 0 ? 1 + Math.floor(rand() * 3) : maxEdges;
        emit(run.slice(i, i + n + 1), cls);
        i += n;
      }
      run = [];
    };
    nodes.forEach((p, i) => {
      const prev = nodes[i - 1];
      const ok = p && prev && keepEdge(p, prev) && ![p, prev, [(p[0] + prev[0]) / 2, (p[1] + prev[1]) / 2]].some(inPark);
      if (!ok) flush();
      if (p) run.push(p);
    });
    flush();
  };

  // Rectangular grid quarter in the west, down to the embankment; every fourth street a tertiary road
  const gx = d3.range(10).map((k) => 150 + 110 * k);
  const gy = d3.range(19).map((k) => 880 + 110 * k);
  gy.forEach((y, j) => addLine(gx.map((x) => (y > northRoad(x) + 40 ? [x, y] : null)), j % 4 === 2 ? "tertiary" : "residential", j % 4 === 2 ? 39 : 0));
  gx.forEach((x, k) => {
    const col = gy.filter((y) => y > northRoad(x) + 40).map((y) => [x, y]);
    addLine([[x, northRoad(x)], ...col], k % 4 === 0 ? "tertiary" : "residential", k % 4 === 0 ? 39 : 0);
  });

  // Grid quarter south of the river
  const sx = d3.range(24).map((k) => 110 + 120 * k);
  const sy = d3.range(5).map((k) => 80 + 110 * k);
  sy.forEach((y) => addLine(sx.map((x) => (y < southRoad(x) - 30 ? [x, y] : null)), "residential", 0));
  sx.forEach((x, k) => {
    const col = sy.filter((y) => y < southRoad(x) - 30).map((y) => [x, y]);
    addLine([...col, [x, southRoad(x)]], k % 4 === 0 ? "tertiary" : "residential", k % 4 === 0 ? 39 : 0);
  });

  // Embankment roads on both banks
  addLine(d3.range(0, SIZE + 1, 100).map((x) => [x, northRoad(x)]), "secondary", 39);
  addLine(d3.range(0, SIZE + 1, 100).map((x) => [x, southRoad(x)]), "secondary", 39);

  // Two tertiary bridges continue grid streets across the river
  addLine([[590, southRoad(590)], [590, northRoad(590)]], "tertiary", 39);
  addLine([[2510, southRoad(2510)], [2510, northRoad(2510)]], "tertiary", 39);

  // Irregular old center: a jittered, rotated lattice with missing links and short, bent streets
  const rot = 0.35;
  const lattice = d3.range(-9, 10).map((i) => d3.range(-9, 10).map((j) => {
    const u = i * 66 + (rand() - 0.5) * 34;
    const v = j * 66 + (rand() - 0.5) * 34;
    return [center[0] + u * Math.cos(rot) - v * Math.sin(rot), center[1] + u * Math.sin(rot) + v * Math.cos(rot)];
  }));
  const insideRing = (p) => dist(p) < ringR(angle(p));
  // Keep the nodes inside the ring road and cut every lane exactly where it meets the ring
  const clipToRing = (line) => line.flatMap((p, i) => {
    const prev = line[i - 1];
    const next = line[i + 1];
    if (!insideRing(p)) return [null];
    const out = [p];
    [prev, next].forEach((q) => {
      if (!q || insideRing(q)) return;
      let [a, b] = [p, q]; // a inside the ring, b outside
      for (let s = 0; s < 24; s++) {
        const m = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2];
        if (insideRing(m)) a = m; else b = m;
      }
      out[q === prev ? "unshift" : "push"](Object.assign([...a], { onRing: true }));
    });
    return out;
  });
  const laneEdge = (p, q) => p.onRing || q.onRing || rand() < 0.8; // a lane always reaches the ring road
  lattice.forEach((col) => addLine(clipToRing(col), "residential", 2, laneEdge));
  lattice[0].forEach((_, j) => addLine(clipToRing(lattice.map((col) => col[j])), "residential", 2, laneEdge));

  // Curved streets in rings around the center, east and north of it
  const arcAngles = d3.range(-15, 156, 5);
  const GRID_EAST = d3.max(gx); // the four outer arcs run on to the grid quarter's east edge
  const inArcs = (p, minX = 1200) => p[0] > minX && p[0] < SIZE && p[1] < SIZE && p[1] > northRoad(p[0]) + 60;
  [640, 740, 840, 940, 1040].forEach((r) => {
    const toGrid = r > center[0] - GRID_EAST;
    const aEnd = toGrid ? Math.acos((GRID_EAST - center[0]) / r) / deg : 155;
    const angles = toGrid ? [...d3.range(-15, aEnd, 5), aEnd] : arcAngles;
    const nodes = angles.map((a) => [center[0] + r * Math.cos(a * deg), center[1] + r * Math.sin(a * deg)]);
    addLine(nodes.map((p) => (inArcs(p, toGrid ? GRID_EAST - 1 : 1200) ? p : null)), r === 840 ? "tertiary" : "residential", r === 840 ? 39 : 3);
  });
  d3.range(-15, 156, 10).forEach((a) => {
    const nodes = [ringR(a * deg), 640, 740, 840, 940, 1040].map((r) => [center[0] + r * Math.cos(a * deg), center[1] + r * Math.sin(a * deg)]);
    addLine(nodes.map((p) => (inArcs(p) ? p : null)), "residential", 0);
  });

  // Riverside quarter between the embankment and the ring road
  const freeRiverside = (p) => dist(p) > ringR(angle(p)) + 40 && !(angle(p) > -20 * deg && dist(p) < 1080);
  const rx = d3.range(1300, SIZE + 1, 100);
  [120, 230, 340].forEach((off) => addLine(rx.map((x) => [x, northRoad(x) + off]).map((p) => (freeRiverside(p) ? p : null)), "residential", 0));
  rx.forEach((x) => addLine([0, 120, 230, 340].map((off) => [x, northRoad(x) + off]).map((p) => (freeRiverside(p) || p[1] < northRoad(x) + 1 ? p : null)), "residential", 0));

  // Ring road around the old center, in four pieces
  d3.range(4).forEach((q) => addLine(d3.range(q * 90, q * 90 + 91, 5).map((a) => [center[0] + ringR(a * deg) * Math.cos(a * deg), center[1] + ringR(a * deg) * Math.sin(a * deg)]), "secondary", 39));

  // Radial main roads from the market square to the edge; the southern one bridges the river
  [175, 95, 35, -25, -100].forEach((a0) => {
    const nodes = [];
    for (let s = 100; ; s += 100) {
      const a = a0 * deg + 0.12 * Math.sin(s / 500);
      const p = [center[0] + s * Math.cos(a), center[1] + s * Math.sin(a)];
      const inside = p[0] >= 0 && p[0] <= SIZE && p[1] >= 0 && p[1] <= SIZE;
      nodes.push(inside ? p : [Math.min(SIZE, Math.max(0, p[0])), Math.min(SIZE, Math.max(0, p[1]))]);
      if (!inside) break;
    }
    addLine(nodes, "primary", 39);
  });
  return rows;
})();

// Plot: reads only data and the constants above
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);

const rows = data.filter((d) => d[FEATURE] != null && d[EAST] != null && d[NORTH] != null && d[CLASS] != null);
const features = d3.groups(rows, (d) => d[FEATURE]).map(([id, pts]) => ({
  id,
  cls: pts[0][CLASS],
  pts: d3.sort(pts, (d) => d[VERTEX]).map((d) => [d[EAST], d[NORTH]]),
}));
const classes = [...new Set(rows.map((d) => d[CLASS]))];
const areaClasses = classes.filter((c) => c in AREA_COLORS);
const roadClasses = d3.sort(classes.filter((c) => !(c in AREA_COLORS)), (c) => (ROAD_CLASSES.includes(c) ? ROAD_CLASSES.indexOf(c) : -1));
const roadWidth = (c) => ROAD_WIDTHS[c] ?? d3.min(Object.values(ROAD_WIDTHS));
const areaColor = (c) => AREA_COLORS[c] ?? t.palette[(areaClasses.indexOf(c) + 2) % t.palette.length];

// Equal scale in both directions: one meter is the same number of pixels east and north
const [x0, x1] = d3.extent(rows, (d) => d[EAST]);
const [y0, y1] = d3.extent(rows, (d) => d[NORTH]);
const k = Math.min(iw / Math.max(x1 - x0, 1), ih / Math.max(y1 - y0, 1));
const ox = margin.left + (iw - (x1 - x0) * k) / 2;
const oy = margin.top + (ih - (y1 - y0) * k) / 2;
const line = d3.line().x((p) => ox + (p[0] - x0) * k).y((p) => oy + (y1 - p[1]) * k);
const map = svg.append("g");

// Areas below the streets
map.append("g").selectAll("path")
  .data(features.filter((f) => areaClasses.includes(f.cls)))
  .join("path")
  .attr("d", (f) => `${line(f.pts)}Z`)
  .attr("fill", (f) => areaColor(f.cls))
  .attr("fill-opacity", AREA_OPACITY)
  .attr("stroke", "none");

// Streets in one ink, wider and later for higher classes; no casing, so crossings stay joined
roadClasses.forEach((c) => {
  map.append("g").attr("fill", "none").attr("stroke-linecap", "round").attr("stroke-linejoin", "round")
    .selectAll("path").data(features.filter((f) => f.cls === c && f.pts.length > 1)).join("path")
    .attr("d", (f) => line(f.pts)).attr("stroke", t.ink).attr("stroke-width", roadWidth(c));
});

// Title and caption
const title = "Velmarsh Street Plan · map-street-network · javascript · d3 · anyplot.ai";
svg.append("text").attr("x", width / 2).attr("y", 44).attr("text-anchor", "middle")
  .attr("fill", t.ink).style("font-size", `${Math.round(22 * Math.min(1, 67 / title.length))}px`).style("font-weight", "600")
  .text(title);
const kmFmt = d3.format(".1~f");
svg.append("text").attr("x", width / 2).attr("y", 74).attr("text-anchor", "middle")
  .attr("fill", t.inkSoft).style("font-size", "15px")
  .text(`An invented city, generated from a fixed random seed: ${features.filter((f) => !areaClasses.includes(f.cls)).length} streets on ${kmFmt((x1 - x0) / 1000)} km × ${kmFmt((y1 - y0) / 1000)} km`);

// Key: road classes by line width, areas by color
const keyY = height - margin.bottom + 52;
const key = svg.append("g").attr("transform", `translate(${margin.left},${keyY})`);
key.append("text").attr("x", 0).attr("y", -26).attr("fill", t.ink).style("font-size", "15px").style("font-weight", "600").text("Road class");
let kx = 0;
[...roadClasses].reverse().forEach((c) => {
  key.append("line").attr("x1", kx).attr("x2", kx + 40).attr("y1", 0).attr("y2", 0)
    .attr("stroke", t.ink).attr("stroke-width", roadWidth(c)).attr("stroke-linecap", "round");
  const txt = key.append("text").attr("x", kx + 52).attr("y", 5).attr("fill", t.inkSoft).style("font-size", "15px").text(label(c));
  kx += 52 + txt.node().getComputedTextLength() + 28;
});
kx += 16;
key.append("text").attr("x", kx).attr("y", -26).attr("fill", t.ink).style("font-size", "15px").style("font-weight", "600").text("Area");
areaClasses.forEach((c) => {
  key.append("rect").attr("x", kx).attr("y", -11).attr("width", 34).attr("height", 22).attr("rx", 3)
    .attr("fill", areaColor(c)).attr("fill-opacity", AREA_OPACITY);
  const txt = key.append("text").attr("x", kx + 44).attr("y", 5).attr("fill", t.inkSoft).style("font-size", "15px").text(label(c));
  kx += 44 + txt.node().getComputedTextLength() + 28;
});

// Scale bar: a round length near a fifth of the map's width
const target = (x1 - x0) / 5;
const magnitude = 10 ** Math.floor(Math.log10(target));
const barM = [1, 2, 5].map((m) => m * magnitude).filter((v) => v <= target).pop();
const barPx = barM * k;
const fmtM = (m) => (m >= 1000 ? `${kmFmt(m / 1000)} km` : `${m} m`);
const bar = svg.append("g").attr("transform", `translate(${width - margin.right - barPx},${keyY})`);
[0, 1].forEach((i) => bar.append("rect").attr("x", (i * barPx) / 2).attr("y", -5).attr("width", barPx / 2).attr("height", 10)
  .attr("fill", i === 0 ? t.ink : t.pageBg).attr("stroke", t.ink).attr("stroke-width", 1.5));
[0, barM / 2, barM].forEach((m) => bar.append("text").attr("x", m * k).attr("y", 30).attr("text-anchor", "middle")
  .attr("fill", t.inkSoft).style("font-size", "14px").text(m === 0 ? "0" : fmtM(m)));
bar.append("text").attr("x", barPx).attr("y", -26).attr("text-anchor", "end").attr("fill", t.ink)
  .style("font-size", "15px").style("font-weight", "600").text("Scale");
