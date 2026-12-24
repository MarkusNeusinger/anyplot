// anyplot.ai
// map-street-network: City Street Network Map by Road Class
// Library: highcharts 13.1.1 | JavaScript 22.24.0
// Quality: pending | Created: 2026-12-24
//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;

// Constants: road classes from thin to wide (line width in CSS px), area classes by their semantic colour
const ROAD_WIDTH = { residential: 1.3, tertiary: 2.6, secondary: 4.2, primary: 6.5 };
const AREA_COLOR = { water: t.palette[2], park: t.palette[0] };
const AREA_OPACITY = { water: 0.42, park: 0.26 };

// Columns: set these to your data's column names
const FEATURE_ID = "Feature";  // role: feature_id
const VERTEX_ORDER = "Vertex order";  // role: vertex_order
const X_M = "East (m)";  // role: x_m
const Y_M = "North (m)";  // role: y_m
const FEATURE_CLASS = "Feature class";  // role: feature_class

// Data: replace this block with your own records, one object per vertex
// An invented riverside town of 3 km by 3 km, generated with a fixed seed
const rand = (() => {
  let s = 20261224;
  return () => (s = (s * 1664525 + 1013904223) % 4294967296) / 4294967296;
})();
const jitter = (amount) => (rand() - 0.5) * 2 * amount;
const SIZE = 3000;
const CENTER = [1250, 1700];
const riverY = (x) => 430 + 110 * Math.sin((2 * Math.PI * x) / 2600 + 0.5);
const RIVER_HALF = 55;
const inPoly = ([px, py], poly) => {
  let inside = false;
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
    const [xi, yi] = poly[i];
    const [xj, yj] = poly[j];
    if (yi > py !== yj > py && px < ((xj - xi) * (py - yi)) / (yj - yi) + xi) inside = !inside;
  }
  return inside;
};
const cross = (a, b, c, d) => {
  const den = (b[0] - a[0]) * (d[1] - c[1]) - (b[1] - a[1]) * (d[0] - c[0]);
  if (Math.abs(den) < 1e-9) return null;
  const tt = ((c[0] - a[0]) * (d[1] - c[1]) - (c[1] - a[1]) * (d[0] - c[0])) / den;
  const uu = ((c[0] - a[0]) * (b[1] - a[1]) - (c[1] - a[1]) * (b[0] - a[0])) / den;
  return tt < -1e-9 || tt > 1 + 1e-9 || uu < -1e-9 || uu > 1 + 1e-9 ? null : { tt, uu };
};
// cut a street where it first crosses a closed outline, keeping its part outside (or inside) the outline
const cutAt = (pts, poly, keepInside = false) => {
  const outside = inPoly(pts[0], poly) === keepInside;
  const path = outside ? pts : [...pts].reverse();
  for (let i = 0; i < path.length - 1; i++) {
    for (let k = 0; k < poly.length - 1; k++) {
      const hit = cross(path[i], path[i + 1], poly[k], poly[k + 1]);
      if (hit && hit.tt > 1e-6) {
        const p = [path[i][0] + hit.tt * (path[i + 1][0] - path[i][0]), path[i][1] + hit.tt * (path[i + 1][1] - path[i][1])];
        const kept = [...path.slice(0, i + 1), p];
        return outside ? kept : kept.reverse();
      }
    }
  }
  return pts;
};

const ringR = (a) => 470 + 35 * Math.sin(3 * a + 0.8) + 20 * Math.cos(5 * a);
const ring = Array.from({ length: 72 }, (_, i) => {
  const a = (i * 2 * Math.PI) / 72;
  return [CENTER[0] + ringR(a) * Math.cos(a), CENTER[1] + ringR(a) * Math.sin(a)];
});
const ringClosed = [...ring, ring[0]];
const GX = Array.from({ length: 9 }, (_, k) => 2080 + 110 * k);
const GY = Array.from({ length: 27 }, (_, k) => 900 + 80 * k);
const gridRect = [[GX[0], GY[0]], [GX[8], GY[0]], [GX[8], GY[26]], [GX[0], GY[26]], [GX[0], GY[0]]];
const box = [[0, 0], [SIZE, 0], [SIZE, SIZE], [0, SIZE], [0, 0]];

const parks = [
  [[GX[1] + 10, GY[10] + 10], [GX[3] - 10, GY[10] + 10], [GX[3] - 10, GY[13] - 10], [GX[1] + 10, GY[13] - 10]],
  [
    ...Array.from({ length: 11 }, (_, i) => [150 + 75 * i, riverY(150 + 75 * i) + RIVER_HALF + 22]),
    ...Array.from({ length: 11 }, (_, i) => [900 - 75 * i, riverY(900 - 75 * i) + RIVER_HALF + 200 + 50 * Math.sin(i)]),
  ],
  Array.from({ length: 14 }, (_, i) => {
    const a = (i * 2 * Math.PI) / 14;
    const r = 150 + 30 * Math.sin(2 * a + 1) + jitter(12);
    return [1120 + r * 1.3 * Math.cos(a), 2620 + r * Math.sin(a)];
  }),
].map((p) => [...p, p[0]]);
const water = [
  ...Array.from({ length: 61 }, (_, i) => [50 * i, riverY(50 * i) + RIVER_HALF]),
  ...Array.from({ length: 61 }, (_, i) => [SIZE - 50 * i, riverY(SIZE - 50 * i) - RIVER_HALF]),
];
water.push(water[0]);

const streets = [];
const touchesRiver = (pts) =>
  pts.some((p) => Math.abs(p[1] - riverY(p[0])) < RIVER_HALF + 18) ||
  pts.some((p, i) => i > 0 && Math.sign(p[1] - riverY(p[0])) !== Math.sign(pts[i - 1][1] - riverY(pts[i - 1][0])));
const inAnyPark = (pts) => parks.some((park) => pts.some((p) => inPoly(p, park)));

// rotated outer suburbs, cut back to the ring road and the grid quarter
const SUB_ANGLE = -0.38;
const SUB_STEP = 108;
const sub = new Map();
for (let i = -21; i <= 21; i++) {
  for (let j = -21; j <= 21; j++) {
    const x = 1500 + SUB_STEP * (i * Math.cos(SUB_ANGLE) - j * Math.sin(SUB_ANGLE)) + jitter(16);
    const y = 1500 + SUB_STEP * (i * Math.sin(SUB_ANGLE) + j * Math.cos(SUB_ANGLE)) + jitter(16);
    sub.set(`${i},${j}`, [x, y]);
  }
}
for (const [key, a] of sub) {
  const [i, j] = key.split(",").map(Number);
  for (const [di, dj] of [[1, 0], [0, 1]]) {
    const b = sub.get(`${i + di},${j + dj}`);
    const collector = (dj === 0 && j % 6 === 0) || (di === 0 && i % 6 === 0);
    if (!b || (!collector && rand() > 0.86)) continue;
    const bend = [(a[0] + b[0]) / 2 + jitter(9), (a[1] + b[1]) / 2 + jitter(9)];
    let pts = [a, bend, b];
    const inBox = pts.map((p) => inPoly(p, box));
    if (!inBox[0] && !inBox[2]) continue;
    if (!inBox[0] || !inBox[2]) pts = cutAt(pts, box, true);
    for (const outline of [ringClosed, gridRect]) {
      const inside = pts.map((p) => inPoly(p, outline));
      if (inside.every(Boolean)) pts = [];
      else if (inside.some(Boolean)) pts = cutAt(pts, outline);
      if (!pts.length) break;
    }
    if (pts.length < 2 || touchesRiver(pts) || inAnyPark(pts)) continue;
    streets.push({ cls: collector ? "tertiary" : "residential", pts });
  }
}

// irregular old centre inside the ring: short, bent lanes on a jittered, sparse lattice
const OLD_ANGLE = 0.2;
const OLD_STEP = 66;
const old = new Map();
for (let i = -9; i <= 9; i++) {
  for (let j = -9; j <= 9; j++) {
    const x = CENTER[0] + OLD_STEP * (i * Math.cos(OLD_ANGLE) - j * Math.sin(OLD_ANGLE)) + jitter(21);
    const y = CENTER[1] + OLD_STEP * (i * Math.sin(OLD_ANGLE) + j * Math.cos(OLD_ANGLE)) + jitter(21);
    old.set(`${i},${j}`, [x, y]);
  }
}
for (const [key, a] of old) {
  const [i, j] = key.split(",").map(Number);
  for (const [di, dj] of [[1, 0], [0, 1]]) {
    const b = old.get(`${i + di},${j + dj}`);
    const main = (dj === 0 && j === 0) || (di === 0 && i === 1);
    if (!b || (!main && rand() > 0.72)) continue;
    let pts = [a, [(a[0] + b[0]) / 2 + jitter(14), (a[1] + b[1]) / 2 + jitter(14)], b];
    const inside = pts.map((p) => inPoly(p, ringClosed));
    if (!inside[0] && !inside[2]) continue;
    if (!inside.every(Boolean)) pts = cutAt(pts, ringClosed, true);
    streets.push({ cls: main ? "tertiary" : "residential", pts });
  }
}

// rectangular grid quarter in the east, with a park cut out of three by three blocks
const gridLines = [
  ...GX.map((x, k) => ({ cls: k === 4 ? "secondary" : k % 4 === 0 ? "tertiary" : "residential", pts: GY.map((y) => [x, y]) })),
  ...GY.map((y, k) => ({ cls: k === 13 ? "secondary" : k % 6 === 0 || k === 26 ? "tertiary" : "residential", pts: GX.map((x) => [x, y]) })),
];
for (const line of gridLines) {
  let run = [line.pts[0]];
  for (let k = 1; k < line.pts.length; k++) {
    const a = line.pts[k - 1];
    const b = line.pts[k];
    if (parks.some((park) => inPoly([(a[0] + b[0]) / 2, (a[1] + b[1]) / 2], park))) {
      if (run.length > 1) streets.push({ cls: line.cls, pts: run });
      run = [b];
    } else run.push(b);
  }
  if (run.length > 1) streets.push({ cls: line.cls, pts: run });
}
// the quarter's main avenue bends south-east and bridges the river well east of the primary road
streets.push({ cls: "secondary", pts: [[GX[4], GY[0]], [2650, 720], [2790, 640], [2830, 520], [2850, 380], [2930, 170], [2975, 0]] });

// ring road, split at the radial main roads that leave it
const RADIAL_INDEX = [3, 16, 29, 40, 51, 62];
RADIAL_INDEX.forEach((start, k) => {
  const end = RADIAL_INDEX[(k + 1) % RADIAL_INDEX.length];
  const idx = [];
  for (let i = start; i !== end; i = (i + 1) % ring.length) idx.push(i);
  idx.push(end);
  streets.push({ cls: "secondary", pts: idx.map((i) => ring[i]) });
});
for (const start of RADIAL_INDEX) {
  const a = (start * 2 * Math.PI) / ring.length + 0.08;
  const pts = [ring[start]];
  for (let s = 140; s < 3000; s += 140) {
    const bendOff = 70 * Math.sin(s / 650);
    const p = [ring[start][0] + s * Math.cos(a) - bendOff * Math.sin(a), ring[start][1] + s * Math.sin(a) + bendOff * Math.cos(a)];
    pts.push(p);
    if (!inPoly(p, box)) break;
  }
  streets.push({ cls: "primary", pts: cutAt(pts, box, true) });
}

// streets that cross get a shared vertex at the crossing
const add = streets.map(() => []);
const bbox = streets.map(({ pts }) => [
  Math.min(...pts.map((p) => p[0])), Math.min(...pts.map((p) => p[1])),
  Math.max(...pts.map((p) => p[0])), Math.max(...pts.map((p) => p[1])),
]);
for (let i = 0; i < streets.length; i++) {
  for (let j = i + 1; j < streets.length; j++) {
    if (bbox[i][0] > bbox[j][2] || bbox[j][0] > bbox[i][2] || bbox[i][1] > bbox[j][3] || bbox[j][1] > bbox[i][3]) continue;
    const pi = streets[i].pts;
    const pj = streets[j].pts;
    for (let a = 0; a < pi.length - 1; a++) {
      for (let b = 0; b < pj.length - 1; b++) {
        const hit = cross(pi[a], pi[a + 1], pj[b], pj[b + 1]);
        if (!hit) continue;
        const endI = hit.tt < 1e-6 || hit.tt > 1 - 1e-6;
        const endJ = hit.uu < 1e-6 || hit.uu > 1 - 1e-6;
        if (endI && endJ) continue;
        const p = endI ? pi[hit.tt < 0.5 ? a : a + 1] : endJ ? pj[hit.uu < 0.5 ? b : b + 1]
          : [pi[a][0] + hit.tt * (pi[a + 1][0] - pi[a][0]), pi[a][1] + hit.tt * (pi[a + 1][1] - pi[a][1])];
        if (!endI) add[i].push({ seg: a, at: hit.tt, p });
        if (!endJ) add[j].push({ seg: b, at: hit.uu, p });
      }
    }
  }
}
const features = [];
streets.forEach(({ cls, pts }, i) => {
  const noded = pts.flatMap((p, k) => [p, ...add[i].filter((h) => h.seg === k).sort((u, v) => u.at - v.at).map((h) => h.p)]);
  for (let k = 0; k < noded.length - 1; k += 29) features.push({ cls, pts: noded.slice(k, k + 30) });
});
features.unshift({ cls: "water", pts: water }, ...parks.map((pts) => ({ cls: "park", pts })));

const data = features.flatMap(({ cls, pts }, f) =>
  pts.map((p, k) => ({
    [FEATURE_ID]: 1001 + f,
    [VERTEX_ORDER]: k + 1,
    [X_M]: Math.round(p[0] * 10) / 10,
    [Y_M]: Math.round(p[1] * 10) / 10,
    [FEATURE_CLASS]: cls,
  })),
);

// Plot: reads only data and the constants above
const byFeature = new Map();
for (const d of data) {
  if (d[FEATURE_ID] == null || !Number.isFinite(d[X_M]) || !Number.isFinite(d[Y_M])) continue;
  if (!byFeature.has(d[FEATURE_ID])) byFeature.set(d[FEATURE_ID], { cls: String(d[FEATURE_CLASS]), rows: [] });
  byFeature.get(d[FEATURE_ID]).rows.push(d);
}
const shapes = [...byFeature.values()].map(({ cls, rows }) => {
  const pts = rows.sort((a, b) => a[VERTEX_ORDER] - b[VERTEX_ORDER]).map((d) => [d[X_M], d[Y_M]]);
  const first = pts[0];
  const last = pts[pts.length - 1];
  const closed = pts.length > 3 && first[0] === last[0] && first[1] === last[1];
  return { cls, pts, area: cls in AREA_COLOR || (!(cls in ROAD_WIDTH) && closed) };
});
const label = (cls) => cls.charAt(0).toUpperCase() + cls.slice(1);

// streets: one null-separated line per road class, thin classes first so wider ones lie on top
const roadClasses = [...new Set(shapes.filter((s) => !s.area).map((s) => s.cls))];
const widthOf = (cls) => ROAD_WIDTH[cls] ?? Math.min(...Object.values(ROAD_WIDTH));
roadClasses.sort((a, b) => widthOf(a) - widthOf(b));
const roadSeries = roadClasses.map((cls, k) => ({
  type: "line",
  name: label(cls),
  color: t.ink,
  lineWidth: widthOf(cls),
  zIndex: 10 + k,
  legendIndex: roadClasses.length - k,
  data: shapes.filter((s) => s.cls === cls).flatMap((s) => [...s.pts, null]),
}));

// areas: each outline is one filled area series, linked to the first of its class for the key
const areaClasses = [...new Set(shapes.filter((s) => s.area).map((s) => s.cls))];
const areaSeries = shapes.filter((s) => s.area).map((s, k, all) => {
  const c = areaClasses.indexOf(s.cls);
  const color = AREA_COLOR[s.cls] ?? t.palette[(c + 3) % t.palette.length];
  const firstOfClass = all.findIndex((o) => o.cls === s.cls) === k;
  return {
    type: "area",
    name: label(s.cls),
    id: firstOfClass ? `area-${s.cls}` : undefined,
    linkedTo: firstOfClass ? undefined : `area-${s.cls}`,
    color,
    fillOpacity: AREA_OPACITY[s.cls] ?? 0.3,
    lineWidth: 0,
    threshold: s.pts[0][1],
    zIndex: 1,
    legendIndex: 20 + c,
    enableMouseTracking: false,
    data: s.pts,
  };
});

// equal scale in both directions: the plot area takes the aspect of the data's extent
const xs = shapes.flatMap((s) => s.pts.map((p) => p[0]));
const ys = shapes.flatMap((s) => s.pts.map((p) => p[1]));
const [minX, maxX, minY, maxY] = [Math.min(...xs), Math.max(...xs), Math.min(...ys), Math.max(...ys)];
const spanX = maxX - minX || 1;
const spanY = maxY - minY || 1;
const { width: W, height: H } = window.ANYPLOT_SIZE;
const TOP = 92;
const BOTTOM = 96;
const pxPerM = Math.min((W - 80) / spanX, (H - TOP - BOTTOM) / spanY);
const plotW = spanX * pxPerM;
const plotH = spanY * pxPerM;
const marginLeft = (W - plotW) / 2;

// scale bar below the map: a round 1-2-5 length near a fifth of the width
const raw = spanX / 5;
const pow = 10 ** Math.floor(Math.log10(raw));
const barLen = [5, 2, 1].map((m) => m * pow).find((v) => v <= raw);
const barY = minY - 38 / pxPerM;
const tick = 7 / pxPerM;
const fmtLen = (m) => (m >= 1000 ? `${m / 1000} km` : `${m} m`);
const barTicks = [0, barLen / 2, barLen];
const scaleBar = {
  type: "line",
  name: "Scale",
  color: t.inkSoft,
  lineWidth: 2.5,
  clip: false,
  showInLegend: false,
  enableMouseTracking: false,
  zIndex: 30,
  data: [
    [minX, barY], [minX + barLen, barY],
    ...barTicks.flatMap((d) => [null, [minX + d, barY - tick], [minX + d, barY + tick]]),
  ],
};

const chart = Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    marginTop: TOP,
    marginLeft,
    marginRight: W - marginLeft - plotW,
    marginBottom: H - TOP - plotH,
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "map-street-network · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: "An invented town, generated in code: not a real place · line width shows the road class",
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: { visible: false, min: minX, max: maxX, minPadding: 0, maxPadding: 0, startOnTick: false, endOnTick: false },
  yAxis: { visible: false, min: minY, max: maxY, minPadding: 0, maxPadding: 0, startOnTick: false, endOnTick: false },
  legend: {
    align: "right",
    verticalAlign: "bottom",
    layout: "horizontal",
    y: -14,
    symbolWidth: 44,
    itemDistance: 26,
    itemStyle: { color: t.inkSoft, fontSize: "14px", fontWeight: "400" },
    itemHoverStyle: { color: t.ink },
  },
  tooltip: { headerFormat: "", pointFormat: "<b>{series.name}</b>", snap: 8 },
  plotOptions: {
    series: {
      animation: false,
      cropThreshold: Infinity,
      stickyTracking: false,
      findNearestPointBy: "xy",
      turboThreshold: 0,
      marker: { enabled: false },
      states: { hover: { enabled: false }, inactive: { enabled: false } },
      linecap: "round",
    },
  },
  series: [...areaSeries, ...roadSeries, scaleBar],
});

// scale bar labels sit outside the plot area, where series data labels are not drawn
for (const d of barTicks) {
  chart.renderer
    .text(d === 0 ? "0" : fmtLen(d), chart.xAxis[0].toPixels(minX + d), chart.yAxis[0].toPixels(barY) - 14)
    .attr({ align: "center", zIndex: 8 })
    .css({ color: t.inkSoft, fontSize: "14px" })
    .add();
}
