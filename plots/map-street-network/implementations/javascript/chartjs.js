// anyplot.ai
// map-street-network: City Street Network Map by Road Class
// Library: chartjs 4.6.1 | JavaScript 22.24.0
// Quality: pending | Created: 2026-12-24
//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;

// Constants: road classes from widest to thinnest, and the quiet fills of the area classes
const ROAD_WIDTHS = { primary: 6, secondary: 3.8, tertiary: 2.4, residential: 1.2 };
const AREA_FILLS = { water: "#4467A3", park: "#009E73" };

// Columns: set these to your data's column names
const FEATURE_ID = "Feature";  // role: feature_id
const VERTEX_ORDER = "Vertex order";  // role: vertex_order
const EAST = "East (m)";  // role: x_m
const NORTH = "North (m)";  // role: y_m
const FEATURE_CLASS = "Feature class";  // role: feature_class

// Data: replace this block with your own records, one object per vertex
// Ferrowick, an invented mill town on a flat 3 km x 3 km grid, generated with a fixed seed
const rand = (() => {
  let s = 20261224;
  return () => ((s = (s * 1664525 + 1013904223) >>> 0) / 4294967296);
})();
const jitter = (a) => (rand() - 0.5) * 2 * a;
const riverY = (x) => 2280 + 110 * Math.sin(x / 380) + 60 * Math.sin(x / 900 + 1);
const RIVER_HALF = 55;
const CENTER = [1150, 1250];
const RING = 480;
const nearRiver = ([x, y], pad) => Math.abs(y - riverY(x)) < RIVER_HALF + pad;
const inDisk = ([x, y], r) => Math.hypot(x - CENTER[0], y - CENTER[1]) < r;
const inPoly = ([x, y], poly) => {
  let inside = false;
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
    const [xi, yi] = poly[i];
    const [xj, yj] = poly[j];
    if (yi > y !== yj > y && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) inside = !inside;
  }
  return inside;
};
const features = [];

// water: the river as one band across the town
const bankX = Array.from({ length: 41 }, (_, i) => -40 + i * 77);
features.push({ cls: "water", pts: [...bankX.map((x) => [x, riverY(x) - RIVER_HALF]), ...bankX.slice().reverse().map((x) => [x, riverY(x) + RIVER_HALF])] });

// parks: three blocks of the works grid, a round common in the west, a strip on the north bank
const GX0 = 1850, GY0 = 160, GDX = 120, GDY = 90;
const gridPark = [[GX0 + 3 * GDX, GY0 + 5 * GDY], [GX0 + 6 * GDX, GY0 + 5 * GDY], [GX0 + 6 * GDX, GY0 + 8 * GDY], [GX0 + 3 * GDX, GY0 + 8 * GDY]];
const common = Array.from({ length: 16 }, (_, i) => {
  const a = (i / 16) * 2 * Math.PI;
  const r = 210 + jitter(35);
  return [430 + r * 1.25 * Math.cos(a), 640 + r * Math.sin(a)];
});
const stripX = Array.from({ length: 11 }, (_, i) => 250 + i * 70);
const bankPark = [...stripX.map((x) => [x, riverY(x) + RIVER_HALF + 34]), ...stripX.slice().reverse().map((x) => [x, riverY(x) + RIVER_HALF + 200])];
const parks = [gridPark, common, bankPark];
parks.forEach((pts) => features.push({ cls: "park", pts }));
const blocked = (p) => nearRiver(p, 20) || parks.some((poly) => inPoly(p, poly));
const addEdge = (a, b, cls) => {
  const mid = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2];
  if (![a, b, mid].some(blocked)) features.push({ cls, pts: [a, b] });
};
// a street leaving its district ends where it meets the bounding road, so districts join up
const meet = (p, q, ok) => {
  let [a, b] = [p, q];
  for (let n = 0; n < 24; n++) {
    const m = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2];
    if (ok(m)) a = m;
    else b = m;
  }
  return a;
};
const linkEdge = (p, q, ok, cls) => {
  if (ok(p) && ok(q)) addEdge(p, q, cls);
  else if (ok(p) !== ok(q)) addEdge(ok(p) ? p : q, meet(ok(p) ? p : q, ok(p) ? q : p, ok), cls);
};
const SOUTH_ROAD = (x) => riverY(x) - RIVER_HALF - 22;
const NORTH_ROAD = (x) => riverY(x) + RIVER_HALF + 22;

// works quarter: a rectangular grid east of the old town, every fourth line a tertiary road, running up to the river road
const inWorks = ([x, y]) => y >= GY0 && y <= SOUTH_ROAD(x);
for (let i = 0; i <= 9; i++) {
  for (let j = 0; GY0 + j * GDY < SOUTH_ROAD(GX0 + i * GDX); j++) {
    linkEdge([GX0 + i * GDX, GY0 + j * GDY], [GX0 + i * GDX, GY0 + (j + 1) * GDY], inWorks, i % 4 === 0 ? "tertiary" : "residential");
    if (i < 9) addEdge([GX0 + i * GDX, GY0 + j * GDY], [GX0 + (i + 1) * GDX, GY0 + j * GDY], j % 4 === 0 ? "tertiary" : "residential");
  }
}

// south-west suburbs: a jittered lattice with some links missing, filling the land up to the ring road, the works grid and the river road
const LAT = 105;
const lattice = new Map();
for (let i = 0; i * LAT < 1900; i++) {
  for (let j = 0; j * LAT < 2300; j++) lattice.set(`${i},${j}`, [60 + i * LAT + jitter(28), GY0 + j * LAT + jitter(28)]);
}
const inSuburb = (p) => !inDisk(p, RING) && p[0] <= GX0 && p[1] <= SOUTH_ROAD(p[0]);
lattice.forEach((p, key) => {
  const [i, j] = key.split(",").map(Number);
  [[i + 1, j], [i, j + 1]].forEach(([a, b]) => {
    const q = lattice.get(`${a},${b}`);
    if (q && rand() > 0.16) linkEdge(p, q, inSuburb, "residential");
  });
});

// north of the river: a grid turned by 18 degrees, its streets ending on the north embankment road
const ROT = (18 * Math.PI) / 180;
const turned = (u, v) => [1500 + u * Math.cos(ROT) - v * Math.sin(ROT), 2650 + u * Math.sin(ROT) + v * Math.cos(ROT)];
const inTown = ([x, y]) => x > 0 && x < 3000 && y > NORTH_ROAD(x) && y < 3000;
for (let u = -16; u <= 16; u++) {
  for (let v = -8; v <= 8; v++) {
    const p = turned(u * 110, v * 95);
    [turned((u + 1) * 110, v * 95), turned(u * 110, (v + 1) * 95)].forEach((q, k) => {
      linkEdge(p, q, inTown, (k === 0 ? v : u) % 5 === 0 ? "tertiary" : "residential");
    });
  }
}

// old town: bent lanes on irregular rings and spokes inside the ring road
const SPOKES = 24;
const rings = [0, 60, 120, 180, 240, 300, 360, 420];
const node = rings.map((r) => Array.from({ length: SPOKES }, (_, k) => {
  const a = (k / SPOKES) * 2 * Math.PI + jitter(0.07);
  return r === 0 ? CENTER : [CENTER[0] + (r + jitter(9)) * Math.cos(a), CENTER[1] + (r + jitter(9)) * Math.sin(a)];
}));
const bent = (a, b) => [a, [(a[0] + b[0]) / 2 + jitter(8), (a[1] + b[1]) / 2 + jitter(8)], b];
for (let r = 1; r < rings.length; r++) {
  for (let k = 0; k < SPOKES; k++) {
    if (rand() > 0.12) features.push({ cls: r === 1 ? "tertiary" : "residential", pts: bent(node[r][k], node[r][(k + 1) % SPOKES]) });
    if (rand() > 0.3) features.push({ cls: "residential", pts: bent(node[r - 1][k], node[r][k]) });
  }
}
node[rings.length - 1].forEach(([x, y]) => {
  const a = Math.atan2(y - CENTER[1], x - CENTER[0]);
  if (rand() > 0.25) features.push({ cls: "residential", pts: bent([x, y], [CENTER[0] + RING * Math.cos(a), CENTER[1] + RING * Math.sin(a)]) });
});

// ring road around the old town, and the main roads radiating out of it, the northern ones over bridges
features.push({ cls: "secondary", pts: Array.from({ length: 37 }, (_, i) => [CENTER[0] + RING * Math.cos((i / 36) * 2 * Math.PI), CENTER[1] + RING * Math.sin((i / 36) * 2 * Math.PI)]) });
[15, 70, 118, 165, 215, 268, 320].forEach((deg) => {
  const a0 = (deg * Math.PI) / 180;
  const pts = [];
  for (let r = RING; ; r += 60) {
    const a = a0 + 0.12 * Math.sin(r / 420);
    const p = [CENTER[0] + r * Math.cos(a), CENTER[1] + r * Math.sin(a)];
    if (p[0] < 0 || p[0] > 3000 || p[1] < 0 || p[1] > 3000) break;
    pts.push(p);
  }
  features.push({ cls: "primary", pts });
});
features.push({ cls: "secondary", pts: Array.from({ length: 31 }, (_, i) => [GX0 + 4 * GDX, i * 100]) });
features.push({ cls: "secondary", pts: bankX.filter((x) => x > 0 && x < 3000).map((x) => [x, SOUTH_ROAD(x)]) });
features.push({ cls: "tertiary", pts: bankX.filter((x) => x > 0 && x < 3000).map((x) => [x, NORTH_ROAD(x)]) });

const data = features.flatMap((f, id) => f.pts.map(([x, y], k) => ({
  [FEATURE_ID]: 1000 + id,
  [VERTEX_ORDER]: k + 1,
  [EAST]: Math.round(x * 10) / 10,
  [NORTH]: Math.round(y * 10) / 10,
  [FEATURE_CLASS]: f.cls,
})));

// Plot: reads only data and the constants above
const placed = data.filter((d) => Number.isFinite(d[EAST]) && Number.isFinite(d[NORTH]) && d[FEATURE_CLASS] != null);
const byFeature = new Map();
placed.forEach((d) => {
  if (!byFeature.has(d[FEATURE_ID])) byFeature.set(d[FEATURE_ID], []);
  byFeature.get(d[FEATURE_ID]).push(d);
});
byFeature.forEach((rows) => rows.sort((a, b) => a[VERTEX_ORDER] - b[VERTEX_ORDER]));
const featureClass = (rows) => String(rows[0][FEATURE_CLASS]);
const isArea = (cls) => cls in AREA_FILLS;
const classes = [...new Set([...byFeature.values()].map(featureClass))];
const roadClasses = classes.filter((c) => !isArea(c)).sort((a, b) => (ROAD_WIDTHS[b] ?? 0.9) - (ROAD_WIDTHS[a] ?? 0.9));
const areaClasses = classes.filter(isArea);
const toPoint = (d) => ({ x: d[EAST], y: d[NORTH] });
const areaAlpha = window.ANYPLOT_THEME === "dark" ? "66" : "55";

// every road class is one line series; a NaN point ends one street, so streets never join up
const roadSets = roadClasses.map((cls, i) => ({
  label: cls[0].toUpperCase() + cls.slice(1),
  data: [...byFeature.values()].filter((rows) => featureClass(rows) === cls).flatMap((rows) => [...rows.map(toPoint), { x: NaN, y: NaN }]),
  showLine: true,
  spanGaps: false,
  borderColor: t.ink,
  backgroundColor: t.ink,
  borderWidth: ROAD_WIDTHS[cls] ?? 0.9,
  borderCapStyle: "round",
  borderJoinStyle: "round",
  pointRadius: 0,
  pointHitRadius: 4,
  pointStyle: "line",
  order: 1 + i,
}));

// every area is one filled outline below the streets; the legend keeps one entry per class
const areaSets = [...byFeature.values()].filter((rows) => isArea(featureClass(rows))).map((rows) => ({
  label: featureClass(rows)[0].toUpperCase() + featureClass(rows).slice(1),
  data: [...rows.map(toPoint), toPoint(rows[0])],
  showLine: true,
  fill: "shape",
  borderWidth: 0,
  borderColor: AREA_FILLS[featureClass(rows)] + areaAlpha,
  backgroundColor: AREA_FILLS[featureClass(rows)] + areaAlpha,
  pointRadius: 0,
  pointStyle: "rect",
  order: 50 + areaClasses.indexOf(featureClass(rows)),
}));

// scale bar: a round 1-2-5 length of about a fifth of the town's width, in a strip below the streets
const xs = placed.map((d) => d[EAST]);
const ys = placed.map((d) => d[NORTH]);
const [xMin, xMax, yMin, yMax] = [Math.min(...xs), Math.max(...xs), Math.min(...ys), Math.max(...ys)];
const span = Math.max(xMax - xMin, yMax - yMin) || 1;
const magnitude = 10 ** Math.floor(Math.log10(span / 5));
const barLength = [5, 2, 1].map((f) => f * magnitude).find((len) => len <= span / 5);
const barY = yMin - 0.05 * span;
const tick = 0.012 * span;
const scaleSet = {
  label: "Scale bar",
  data: [{ x: xMin, y: barY + tick }, { x: xMin, y: barY }, { x: xMin + barLength, y: barY }, { x: xMin + barLength, y: barY + tick }],
  showLine: true,
  borderColor: t.ink,
  borderWidth: 2.5,
  borderJoinStyle: "miter",
  pointRadius: 0,
  pointHitRadius: 0,
  order: 0,
};
const barLabel = barLength >= 1000 ? `${barLength / 1000} km` : `${barLength} m`;

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

const chart = new Chart(canvas, {
  type: "scatter",
  data: { datasets: [...roadSets, ...areaSets, scaleSet] },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { left: 24, right: 24, top: 4, bottom: 8 } },
    plugins: {
      title: {
        display: true,
        text: "map-street-network · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "600" },
        padding: { top: 10, bottom: 4 },
      },
      subtitle: {
        display: true,
        text: "Ferrowick, an invented mill town: streets drawn by road class, generated from a fixed random seed",
        color: t.inkSoft,
        font: { size: 15 },
        padding: { bottom: 10 },
      },
      legend: {
        position: "bottom",
        // one key entry stands for every dataset of its class, so Park switches all three parks together
        onClick: (_e, item, legend) => {
          const label = legend.chart.data.datasets[item.datasetIndex].label;
          const show = !legend.chart.isDatasetVisible(item.datasetIndex);
          legend.chart.data.datasets.forEach((ds, i) => {
            if (ds.label === label) legend.chart.setDatasetVisibility(i, show);
          });
          legend.chart.update();
        },
        labels: {
          color: t.inkSoft,
          font: { size: 15 },
          usePointStyle: true,
          pointStyleWidth: 44,
          boxHeight: 14,
          padding: 22,
          filter: (item, chartData) => {
            const ds = chartData.datasets[item.datasetIndex];
            return ds !== scaleSet && chartData.datasets.findIndex((other) => other.label === ds.label) === item.datasetIndex;
          },
        },
      },
      tooltip: { filter: (item) => item.dataset !== scaleSet, callbacks: { label: (item) => item.dataset.label } },
    },
    scales: {
      x: { type: "linear", display: false, min: xMin, max: xMax },
      y: { type: "linear", display: false, min: barY - tick, max: yMax },
    },
  },
  plugins: [
    {
      id: "scaleBarLabel",
      afterDatasetsDraw: (c) => {
        const { ctx, scales } = c;
        ctx.save();
        ctx.fillStyle = t.ink;
        ctx.font = "600 15px sans-serif";
        ctx.textBaseline = "middle";
        ctx.fillText(barLabel, scales.x.getPixelForValue(xMin + barLength) + 12, scales.y.getPixelForValue(barY + tick / 2));
        ctx.restore();
      },
    },
  ],
});

// equal scale in both directions: widen the shorter range to the proportions of the drawing area
const area = chart.chartArea;
const metresPerPx = Math.max((xMax - xMin) / area.width, (yMax - barY + tick) / area.height);
const [midX, midY] = [(xMin + xMax) / 2, (yMax + barY - tick) / 2];
chart.options.scales.x.min = midX - (metresPerPx * area.width) / 2;
chart.options.scales.x.max = midX + (metresPerPx * area.width) / 2;
chart.options.scales.y.min = midY - (metresPerPx * area.height) / 2;
chart.options.scales.y.max = midY + (metresPerPx * area.height) / 2;
chart.update();
