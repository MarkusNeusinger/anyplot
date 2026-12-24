// anyplot.ai
// map-street-network: City Street Network Map by Road Class
// Library: echarts 6.1.0 | JavaScript 22.24.0
// Quality: pending | Created: 2026-12-24
//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;

// Constants
const ROAD_WIDTHS = { residential: 1.3, tertiary: 2.4, secondary: 3.8, primary: 6.2 }; // line width (CSS px) per road class
const AREA_STYLE = {
  water: { color: "#4467A3", opacity: 0.34 }, // Imprint blue: water
  park: { color: "#009E73", opacity: 0.24 }, // Imprint green: parks
};

// Columns: set these to your data's column names
const FEATURE = "Feature ID"; // role: feature_id
const VERTEX = "Vertex order"; // role: vertex_order
const EAST = "East (m)"; // role: x_m
const NORTH = "North (m)"; // role: y_m
const FEATURE_CLASS = "Feature class"; // role: feature_class

// Data: replace this block with your own records, one object per vertex
let seed = 4207;
const rand = () => (seed = (seed * 1664525 + 1013904223) % 4294967296) / 4294967296;
const rows = [];
let nextId = 1000;
const addFeature = (cls, pts) => {
  nextId += 1;
  pts.forEach(([x, y], i) =>
    rows.push({ [FEATURE]: nextId, [VERTEX]: i + 1, [EAST]: Math.round(x), [NORTH]: Math.round(y), [FEATURE_CLASS]: cls }),
  );
};
// a line of candidate nodes becomes streets of at most six vertices; a dropped node may snap onto a road it touches
const addStreets = (nodes, cls) => {
  let run = [];
  nodes.forEach((n, k) => {
    if (n.ok) {
      if (run.length === 0 && k > 0 && nodes[k - 1].snap) run.push(nodes[k - 1].snap);
      run.push(n.p);
      if (run.length === 6) {
        addFeature(cls, run);
        run = [n.p];
      }
    } else {
      if (run.length > 0 && n.snap) run.push(n.snap);
      if (run.length > 1) addFeature(cls, run);
      run = [];
    }
  });
  if (run.length > 1) addFeature(cls, run);
};
const nearest = (pts, [x, y]) => pts.reduce((a, b) => (Math.hypot(b[0] - x, b[1] - y) < Math.hypot(a[0] - x, a[1] - y) ? b : a));

const SIZE = 3000;
const CENTER = [1250, 1800];
const RIVER_HALF = 55;
const river = (x) => 900 + 100 * Math.sin(x / 650) + 40 * Math.sin(x / 260 + 1);
const northBank = (x) => river(x) + RIVER_HALF + 30;
const southBank = (x) => river(x) - RIVER_HALF - 30;

// River, crossing the town from west to east
const riverXs = Array.from({ length: 41 }, (_, k) => k * 75);
addFeature("water", [...riverXs.map((x) => [x, river(x) + RIVER_HALF]), ...[...riverXs].reverse().map((x) => [x, river(x) - RIVER_HALF])]);

// Parks: a riverside park on the north bank and a square in the grid quarter
const parkXs = Array.from({ length: 16 }, (_, k) => 150 + k * 50);
addFeature("park", [...parkXs.map((x) => [x, northBank(x) + 14]), ...[...parkXs].reverse().map((x) => [x, northBank(x) + 270])]);
const SQUARE = [1150, 160, 1450, 360];
addFeature("park", [[SQUARE[0], SQUARE[1]], [SQUARE[2], SQUARE[1]], [SQUARE[2], SQUARE[3]], [SQUARE[0], SQUARE[3]]]);
const inPark = ([x, y]) =>
  (x > 150 && x < 900 && y > northBank(x) && y < northBank(x) + 270) ||
  (x > SQUARE[0] && x < SQUARE[2] && y > SQUARE[1] && y < SQUARE[3]);

// Ring road around the old center
const ring = Array.from({ length: 36 }, (_, k) => {
  const a = (2 * Math.PI * k) / 36;
  const r = 560 + 25 * Math.sin(3 * a);
  return [CENTER[0] + r * Math.cos(a), CENTER[1] + r * Math.sin(a)];
});
addFeature("primary", [...ring, ring[0]]);

// Irregular old center: bent lanes on wobbly rings and short connecting alleys
const centerRings = [120, 230, 340, 450].map((radius, q) => {
  const n = [6, 11, 16, 22][q];
  const offset = rand() * Math.PI;
  return Array.from({ length: n }, (_, k) => {
    const a = offset + (2 * Math.PI * (k + 0.35 * (rand() - 0.5))) / n;
    const r = radius + 40 * (rand() - 0.5);
    return [CENTER[0] + r * Math.cos(a), CENTER[1] + r * Math.sin(a)];
  });
});
centerRings.forEach((nodes, q) => {
  nodes.forEach((p, k) => {
    const next = nodes[(k + 1) % nodes.length];
    if (rand() < 0.85) {
      const mid = [(p[0] + next[0]) / 2 + 40 * (rand() - 0.5), (p[1] + next[1]) / 2 + 40 * (rand() - 0.5)];
      addFeature(q === 1 ? "tertiary" : "residential", [p, mid, next]);
    }
    const outer = q < 3 ? nearest(centerRings[q + 1], p) : nearest(ring, p);
    if (rand() < 0.8) {
      const mid = [(p[0] + outer[0]) / 2 + 30 * (rand() - 0.5), (p[1] + outer[1]) / 2 + 30 * (rand() - 0.5)];
      addFeature("residential", [p, mid, outer]);
    }
  });
});

// Riverside roads, with vertices where the streets meet them
const gridXs = Array.from({ length: 30 }, (_, k) => 50 + k * 100);
const northRoad = [0, ...gridXs, SIZE].map((x) => [x, northBank(x)]);
addFeature("secondary", northRoad);
const gridYs = [0, 60, 160, 260, 360, 460];
const southRoad = [[0, southBank(0)], ...gridXs.map((x) => [x, southBank(x)]), [SIZE, southBank(SIZE)]];
addFeature("tertiary", southRoad);

// Radial main roads leaving the ring to the north, east and west
[[90, "primary"], [195, "primary"], [345, "primary"], [30, "secondary"], [150, "secondary"]].forEach(([deg, cls]) => {
  const start = ring[Math.round(deg / 10) % 36];
  const pts = [start];
  let a = (deg * Math.PI) / 180;
  let [x, y] = start;
  while (x > 0 && x < SIZE && y > 0 && y < SIZE) {
    a += 0.12 * (rand() - 0.5);
    x = Math.min(SIZE, Math.max(0, x + 160 * Math.cos(a)));
    y = Math.min(SIZE, Math.max(0, y + 160 * Math.sin(a)));
    pts.push([x, y]);
  }
  addFeature(cls, pts);
});

// Main roads that cross the river as bridges and run on as avenues through the grid quarter
const BRIDGES = [[650, "primary"], [1850, "primary"], [2550, "secondary"]];
BRIDGES.forEach(([bx, cls]) => {
  const avenue = [[bx, southBank(bx)], ...[...gridYs].reverse().map((y) => [bx, y])].reverse();
  const bank = [bx, northBank(bx)];
  const end = cls === "primary" ? nearest(ring, [bx, CENTER[1] - 560]) : [bx + 80, SIZE];
  const ctrl = [bx, (bank[1] + end[1]) / 2];
  const curve = Array.from({ length: 9 }, (_, k) => {
    const s = (k + 1) / 9;
    return [0, 1].map((i) => (1 - s) ** 2 * bank[i] + 2 * (1 - s) * s * ctrl[i] + s ** 2 * end[i]);
  });
  addFeature(cls, [...avenue, bank, ...curve]);
});

// Rectangular grid quarter south of the river, every fourth street a little wider
gridYs.slice(1).forEach((y) => {
  const nodes = [0, ...gridXs, SIZE].map((x) => ({ p: [x, y], ok: !inPark([x, y]) }));
  addStreets(nodes, y === 260 ? "secondary" : "residential");
});
gridXs.forEach((x, k) => {
  if (BRIDGES.some(([bx]) => bx === x)) return;
  const nodes = [...gridYs.map((y) => [x, y]), [x, southBank(x)]].map((p) => ({ p, ok: !inPark(p) }));
  addStreets(nodes, k % 4 === 0 ? "tertiary" : "residential");
});

// Newer quarters north of the river: a skewed, slightly irregular block pattern
const TILT = 0.3;
const BLOCK = 135;
const lattice = Array.from({ length: 33 }, (_, i) =>
  Array.from({ length: 33 }, (_, j) => {
    const u = (i - 16) * BLOCK + 30 * (rand() - 0.5);
    const v = (j - 16) * BLOCK + 30 * (rand() - 0.5);
    const p = [CENTER[0] + u * Math.cos(TILT) - v * Math.sin(TILT), CENTER[1] + u * Math.sin(TILT) + v * Math.cos(TILT)];
    const fromCenter = Math.hypot(p[0] - CENTER[0], p[1] - CENTER[1]);
    const inside = p[0] >= 0 && p[0] <= SIZE && p[1] <= SIZE;
    const south = p[1] < northBank(p[0]) + 40;
    const ok = inside && !south && fromCenter > 620 && !inPark(p) && rand() > 0.04;
    let snap = null;
    if (inside && fromCenter <= 620 && fromCenter > 420) snap = nearest(ring, p);
    if (inside && south && p[1] > southBank(p[0])) snap = nearest(northRoad, p);
    return { p, ok, snap };
  }),
);
lattice.forEach((line, i) => addStreets(line, i % 5 === 0 ? "tertiary" : "residential"));
lattice[0].forEach((_, j) => addStreets(lattice.map((line) => line[j]), j % 5 === 0 ? "tertiary" : "residential"));

const data = rows;

// Plot: reads only data and the constants above
const features = new Map();
data.forEach((d) => {
  if (d[EAST] == null || d[NORTH] == null) return;
  if (!features.has(d[FEATURE])) features.set(d[FEATURE], { cls: d[FEATURE_CLASS], rows: [] });
  features.get(d[FEATURE]).rows.push(d);
});
const shapes = [...features.values()].map((f) => ({
  cls: f.cls,
  coords: f.rows.sort((a, b) => a[VERTEX] - b[VERTEX]).map((d) => [d[EAST], d[NORTH]]),
})).filter((s) => s.coords.length >= (s.cls in AREA_STYLE ? 3 : 2));
const classes = [...new Set(shapes.map((s) => s.cls))];
const areaClasses = classes.filter((c) => c in AREA_STYLE);
const minWidth = Math.min(...Object.values(ROAD_WIDTHS));
const widthOf = (c) => ROAD_WIDTHS[c] ?? minWidth;
const roadClasses = classes.filter((c) => !(c in AREA_STYLE)).sort((a, b) => widthOf(a) - widthOf(b));

// Equal scale: one square map frame over the larger of the two extents
const xs = shapes.flatMap((s) => s.coords.map((c) => c[0]));
const ys = shapes.flatMap((s) => s.coords.map((c) => c[1]));
const [xMin, xMax, yMin, yMax] = [Math.min(...xs), Math.max(...xs), Math.min(...ys), Math.max(...ys)];
const span = Math.max(xMax - xMin, yMax - yMin) * 1.02;
const [cx, cy] = [(xMin + xMax) / 2, (yMin + yMax) / 2];
const { width: W, height: H } = window.ANYPLOT_SIZE;
const mapPx = Math.min(W - 160, H - 220);
const mapLeft = (W - mapPx) / 2;
const mapTop = 100;

// Scale bar: a round 1-2-5 length near a sixth of the map width
const rawStep = span / 6;
const magnitude = 10 ** Math.floor(Math.log10(rawStep));
const barMeters = [5, 2, 1].map((m) => m * magnitude).find((m) => m <= rawStep);
const barPx = (barMeters * mapPx) / span;
const barLabel = barMeters >= 1000 ? `${barMeters / 1000} km` : `${barMeters} m`;
const barTop = mapTop + mapPx + 42;

const chart = echarts.init(document.getElementById("container"));
chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  textStyle: { color: t.inkSoft },
  title: {
    text: "map-street-network · javascript · echarts · anyplot.ai",
    subtext: "Street network of Corvenna, an invented river town generated from a fixed seed — not real map data",
    left: "center",
    top: 18,
    itemGap: 10,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: 600 },
    subtextStyle: { color: t.inkSoft, fontSize: 15 },
  },
  tooltip: { trigger: "item", formatter: (p) => p.seriesName },
  grid: { left: mapLeft, top: mapTop, width: mapPx, height: mapPx },
  xAxis: { type: "value", name: EAST, min: cx - span / 2, max: cx + span / 2, show: false },
  yAxis: { type: "value", name: NORTH, min: cy - span / 2, max: cy + span / 2, show: false },
  legend: {
    // road keys: a bar as thick as the road line; the two bare move-to points keep the icon box at its full height
    data: [
      ...[...roadClasses].reverse().map((cls) => {
        const h = widthOf(cls) / 2;
        return {
          name: cls,
          icon: `path://M0,0 M0,${7 - h}L34,${7 - h}L34,${7 + h}L0,${7 + h}Z M34,14`,
        };
      }),
      ...areaClasses,
    ],
    right: mapLeft,
    top: barTop - 12,
    itemWidth: 34,
    itemHeight: 14,
    itemGap: 22,
    // no outline on the key icons: a stroke would make each bar thicker than its road class
    itemStyle: { borderWidth: 0 },
    lineStyle: { width: 0 },
    textStyle: { color: t.inkSoft, fontSize: 15 },
  },
  graphic: [
    {
      type: "group",
      left: mapLeft,
      top: barTop - 6,
      children: [
        { type: "rect", shape: { x: 0, y: 6, width: barPx, height: 5 }, style: { fill: t.ink } },
        { type: "rect", shape: { x: 0, y: 0, width: 2, height: 17 }, style: { fill: t.ink } },
        { type: "rect", shape: { x: barPx - 2, y: 0, width: 2, height: 17 }, style: { fill: t.ink } },
        { type: "text", x: barPx + 12, y: 1, style: { text: barLabel, fill: t.inkSoft, fontSize: 15 } },
      ],
    },
  ],
  series: [
    ...areaClasses.map((cls) => {
      const areas = shapes.filter((s) => s.cls === cls);
      return {
        type: "custom",
        name: cls,
        coordinateSystem: "cartesian2d",
        clip: true,
        z: 1,
        itemStyle: { color: AREA_STYLE[cls].color, opacity: AREA_STYLE[cls].opacity },
        data: areas.map((s) => s.coords[0]),
        renderItem: (params, api) => ({
          type: "polygon",
          shape: { points: areas[params.dataIndex].coords.map((c) => api.coord(c)) },
          style: { fill: AREA_STYLE[cls].color, opacity: AREA_STYLE[cls].opacity },
        }),
      };
    }),
    ...roadClasses.map((cls, i) => ({
      type: "lines",
      name: cls,
      coordinateSystem: "cartesian2d",
      polyline: true,
      clip: true,
      z: 2 + i,
      itemStyle: { color: t.ink },
      lineStyle: { color: t.ink, width: widthOf(cls), opacity: 1, cap: "round", join: "round" },
      data: shapes.filter((s) => s.cls === cls).map((s) => ({ coords: s.coords })),
    })),
  ],
});
