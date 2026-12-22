// anyplot.ai
// contour-map-geographic: Contour Lines on Geographic Map
// Library: echarts 6.1.0 | JavaScript 22.24.0
// Quality: pending | Updated: 2026-12-22
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Imprint ramp: sample [position, hex] stops at 256 even steps for visualMap
const rampAt = (stops, v) => {
  if (!Number.isFinite(v)) return 'transparent';
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return '#' + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, '0')).join('');
};
const even = (stops) => Array.from({ length: 256 }, (_, k) => rampAt(stops, k / 255));

// Constants
const CONTOUR_INTERVAL = 4; // hPa between isobars
const INDEX_EVERY = 20; // hPa between bold, labeled index isobars
const REFERENCE = 1013; // hPa, midpoint of the diverging ramp (standard atmosphere)
const TITLE = 'Sea-Level Pressure · contour-map-geographic · javascript · echarts · anyplot.ai';

// Generalized coastlines (lon, lat) of Europe and North Africa, drawn as the basemap
const COASTLINES = [
  // European mainland: Greece, Adriatic, Italy, Riviera, Iberia, Atlantic seaboard, North Sea, Norway
  [[24, 38], [23.2, 37], [22.4, 36.4], [21.6, 37], [21.1, 38.3], [20.2, 39.4], [19.5, 40.4], [19.4, 41.8], [18.5, 42.4],
    [17.7, 42.8], [16.5, 43.4], [15.2, 44.2], [14.3, 45.2], [13.6, 45.1], [13.7, 45.6], [12.3, 45.2], [12.3, 44.2],
    [13.6, 43.6], [14, 42.5], [15.9, 41.9], [16.2, 41.5], [17.2, 40.8], [18.5, 40.1], [16.9, 40.4], [16.6, 39.7],
    [17.1, 39], [16.5, 38.4], [15.7, 38], [16.1, 38.9], [15.6, 40], [14, 40.8], [12.5, 41.5], [11.8, 42], [10.5, 42.9],
    [10.2, 43.9], [8.8, 44.4], [7.5, 43.8], [6, 43.1], [4.5, 43.4], [3.2, 42.4], [3, 41.9], [0.8, 40.9], [-0.3, 39.5],
    [0, 38.7], [-0.7, 37.6], [-2, 36.7], [-5.4, 36.1], [-6.3, 36.5], [-7.5, 37.2], [-8.9, 37], [-9.5, 38.7],
    [-8.9, 41.5], [-9.3, 43], [-8, 43.7], [-3, 43.4], [-1.5, 43.4], [-1.2, 45.5], [-2.2, 47.2], [-4.7, 48.4],
    [-1.6, 48.7], [-1.3, 49.7], [1.5, 50.5], [3.5, 51.4], [4.7, 52.9], [7, 53.6], [8.6, 54.9], [8.1, 56.6],
    [10.5, 57.7], [8.5, 58], [5.5, 59], [5, 60.5], [5.5, 62], [8, 63.5], [12, 65.5], [15, 67]],
  // Baltic south coast, Jutland east coast and the eastern Baltic shore
  [[10.5, 57.7], [10.2, 56.5], [9.7, 55.5], [9.9, 54.8], [10, 54.2], [11.5, 54], [13.5, 54.4], [14.2, 53.9],
    [16.5, 54.5], [18.7, 54.6], [19.5, 54.4], [21, 55.3], [21, 56.5], [21.2, 57.5], [22.5, 57.7], [24, 57.1], [25, 58]],
  // Sweden: Oslofjord, west coast, east coast and the Gulf of Bothnia
  [[8.5, 58], [9.5, 58.9], [10.6, 59.6], [11.2, 58.9], [11.9, 57.7], [12.8, 56.6], [12.8, 55.6], [13.5, 55.4],
    [14.3, 55.5], [14.2, 56.1], [16.4, 56.6], [16.6, 57.6], [16.6, 58.7], [17.8, 58.9], [18.8, 59.8], [17.2, 60.7],
    [17.2, 61.6], [17.8, 62.5], [18.8, 63.4], [21.5, 64.5], [21.3, 65.4], [22.2, 65.7], [25.3, 65.8]],
  // Finland: Gulf of Bothnia east shore and Gulf of Finland
  [[25, 64.6], [23.5, 63.7], [21.5, 62.5], [21.3, 61.2], [21.5, 60.7], [22.9, 59.9], [25, 60.1]],
  // Zealand
  [[11.2, 55.7], [12.3, 56.1], [12.6, 55.6], [12.1, 55], [11.2, 55.2], [11.2, 55.7]],
  // Sicily
  [[12.4, 37.9], [13.4, 38.2], [15.6, 38.2], [15.1, 36.7], [14.3, 37], [12.5, 37.7], [12.4, 37.9]],
  // Sardinia
  [[8.2, 41], [9.7, 41], [9.6, 39.2], [8.4, 39], [8.4, 40.7], [8.2, 41]],
  // Corsica
  [[8.6, 42.5], [9.4, 43], [9.5, 41.4], [8.7, 41.6], [8.6, 42.5]],
  // North Africa: Morocco, Algeria and Tunisia
  [[-6.9, 34.5], [-5.9, 35.8], [-2, 35.1], [0, 35.8], [3, 36.8], [6, 37], [8.6, 36.9], [10.2, 37.2], [11, 36.9],
    [10.3, 35.5], [11, 35]],
  // Great Britain
  [[-5.7, 50.1], [1.4, 51.2], [1.7, 52.7], [-0.1, 53.7], [-1.8, 55.6], [-2.1, 57.5], [-3.1, 58.6], [-5, 58.6],
    [-6.2, 56.8], [-5, 55.2], [-3.1, 54.8], [-3.2, 53.4], [-4.7, 52.2], [-5.2, 51.7], [-3.2, 51.4], [-5.7, 50.1]],
  // Ireland
  [[-10, 51.7], [-6, 52.2], [-6, 54.2], [-5.5, 55.2], [-7.3, 55.3], [-9.8, 54], [-10.2, 52.2], [-10, 51.7]],
  // Iceland
  [[-22.7, 64], [-21, 63.4], [-18, 63.4], [-14.5, 64.4], [-13.6, 65.5], [-15.5, 66.4], [-18.5, 66.1],
    [-21.5, 65.6], [-24, 65.5], [-22.7, 64]],
];

// Columns: set these to your data's column names
const LON = 'Longitude'; // role: x (degrees east)
const LAT = 'Latitude'; // role: y (degrees north)
const PRESSURE = 'Sea-level pressure (hPa)'; // role: value

// Data: a 100 x 64 grid (0.5 degree spacing) of sea-level pressure, one record per grid point.
// A smooth synthetic synoptic field: Icelandic Low, Azores High, a continental
// high over eastern Europe and a shallow Mediterranean low.
const SYSTEMS = [
  { lon: -21, lat: 62, amp: -32, sd: 8 },
  { lon: -20, lat: 38, amp: 20, sd: 10 },
  { lon: 17, lat: 54, amp: 16, sd: 8 },
  { lon: 10, lat: 42, amp: -9, sd: 5 },
];
const pressureAt = (lon, lat) =>
  SYSTEMS.reduce((p, s) => p + s.amp * Math.exp(-((lon - s.lon) ** 2 + (lat - s.lat) ** 2) / (2 * s.sd * s.sd)), 1015);
const data = Array.from({ length: 64 }, (_, j) =>
  Array.from({ length: 100 }, (_, i) => {
    const lon = -25 + i * 0.5;
    const lat = 35 + j * 0.5;
    return { [LON]: lon, [LAT]: lat, [PRESSURE]: Math.round(pressureAt(lon, lat) * 10) / 10 };
  })
).flat();

// Plot: reads only data and the constants above
const lonVals = [...new Set(data.map((d) => d[LON]))].sort((a, b) => a - b);
const latVals = [...new Set(data.map((d) => d[LAT]))].sort((a, b) => a - b);
const NX = lonVals.length;
const NY = latVals.length;
const lonIndex = new Map(lonVals.map((v, i) => [v, i]));
const latIndex = new Map(latVals.map((v, j) => [v, j]));

// Flat grid of pressures in index space (NaN where a value is missing) + heatmap cells
const gridZ = new Array(NX * NY).fill(NaN);
const gridData = [];
for (const d of data) {
  const v = d[PRESSURE];
  if (v == null || !Number.isFinite(v)) continue;
  const i = lonIndex.get(d[LON]);
  const j = latIndex.get(d[LAT]);
  gridZ[j * NX + i] = v;
  gridData.push([i, j, v]);
}
const finite = gridData.map((g) => g[2]);
const minVal = Math.min(...finite);
const maxVal = Math.max(...finite);
const halfRange = Math.max(maxVal - REFERENCE, REFERENCE - minVal);

const lonLabels = lonVals.map((v) => `${Math.abs(v).toFixed(0)}°${v < 0 ? 'W' : v > 0 ? 'E' : ''}`);
const latLabels = latVals.map((v) => `${v.toFixed(0)}°N`);
// Ticks only at round degrees: every 10° of longitude, every 5° of latitude
const LON_TICK_STEP = 10;
const LAT_TICK_STEP = 5;

// Coastlines in index space; the series clips whatever lies outside the grid
const coastPaths = COASTLINES.map((line) =>
  line.map(([lon, lat]) => [
    ((lon - lonVals[0]) / (lonVals[NX - 1] - lonVals[0])) * (NX - 1),
    ((lat - latVals[0]) / (latVals[NY - 1] - latVals[0])) * (NY - 1),
  ])
);

const lerp = (a, b, va, vb, threshold) => a + ((b - a) * (threshold - va)) / (vb - va);

// Marching squares: isoline segments for one threshold
function contourSegments(threshold) {
  const segs = [];
  for (let j = 0; j < NY - 1; j++) {
    for (let i = 0; i < NX - 1; i++) {
      const vbl = gridZ[j * NX + i];
      const vbr = gridZ[j * NX + (i + 1)];
      const vtr = gridZ[(j + 1) * NX + (i + 1)];
      const vtl = gridZ[(j + 1) * NX + i];
      if (![vbl, vbr, vtr, vtl].every(Number.isFinite)) continue;

      const abl = vbl >= threshold;
      const abr = vbr >= threshold;
      const atr = vtr >= threshold;
      const atl = vtl >= threshold;
      if (abl === abr && abr === atr && atr === atl) continue;

      const pts = [];
      if (abl !== abr) pts.push([lerp(i, i + 1, vbl, vbr, threshold), j]);
      if (abr !== atr) pts.push([i + 1, lerp(j, j + 1, vbr, vtr, threshold)]);
      if (atr !== atl) pts.push([lerp(i, i + 1, vtl, vtr, threshold), j + 1]);
      if (atl !== abl) pts.push([i, lerp(j, j + 1, vbl, vtl, threshold)]);

      if (pts.length === 2) {
        segs.push([pts[0], pts[1]]);
      } else if (pts.length === 4) {
        const center = (vbl + vbr + vtr + vtl) / 4;
        const code5 = abl && atr && !abr && !atl;
        const swapped = code5 ? center < threshold : center >= threshold;
        if (swapped) {
          segs.push([pts[0], pts[3]]);
          segs.push([pts[1], pts[2]]);
        } else {
          segs.push([pts[0], pts[1]]);
          segs.push([pts[2], pts[3]]);
        }
      }
    }
  }
  return segs;
}

const pointKey = (p) => `${p[0].toFixed(5)},${p[1].toFixed(5)}`;

function takeNeighbor(pointMap, used, key, currentIdx) {
  for (const c of pointMap.get(key) || []) {
    if (c.idx !== currentIdx && !used[c.idx]) return c;
  }
  return null;
}

// Chain raw segments (which share exact endpoints) into closed loops or open
// chains, so the smoothing and the labels work on whole paths.
function chainSegments(segs) {
  const pointMap = new Map();
  segs.forEach((seg, idx) => {
    [0, 1].forEach((end) => {
      const k = pointKey(seg[end]);
      if (!pointMap.has(k)) pointMap.set(k, []);
      pointMap.get(k).push({ idx, end });
    });
  });

  const used = new Array(segs.length).fill(false);
  const chains = [];
  for (let start = 0; start < segs.length; start++) {
    if (used[start]) continue;
    used[start] = true;
    const chain = [segs[start][0], segs[start][1]];

    let next = takeNeighbor(pointMap, used, pointKey(chain[chain.length - 1]), start);
    while (next) {
      chain.push(segs[next.idx][next.end === 0 ? 1 : 0]);
      used[next.idx] = true;
      next = takeNeighbor(pointMap, used, pointKey(chain[chain.length - 1]), next.idx);
    }
    let prev = takeNeighbor(pointMap, used, pointKey(chain[0]), -1);
    while (prev) {
      chain.unshift(segs[prev.idx][prev.end === 0 ? 1 : 0]);
      used[prev.idx] = true;
      prev = takeNeighbor(pointMap, used, pointKey(chain[0]), prev.idx);
    }
    chains.push(chain);
  }
  return chains;
}

// Chaikin corner cutting. `points` holds the distinct vertices of a closed ring
// without the repeated closing point (a duplicate would leave a sharp corner).
function chaikinSmooth(points, iterations, closed) {
  let pts = points;
  for (let it = 0; it < iterations; it++) {
    const next = [];
    const n = pts.length;
    const edgeCount = closed ? n : n - 1;
    if (!closed) next.push(pts[0]);
    for (let i = 0; i < edgeCount; i++) {
      const p0 = pts[i];
      const p1 = pts[(i + 1) % n];
      next.push([p0[0] * 0.75 + p1[0] * 0.25, p0[1] * 0.75 + p1[1] * 0.25]);
      next.push([p0[0] * 0.25 + p1[0] * 0.75, p0[1] * 0.25 + p1[1] * 0.75]);
    }
    if (!closed) next.push(pts[pts.length - 1]);
    pts = next;
  }
  return pts;
}

// Isobars every CONTOUR_INTERVAL; every INDEX_EVERY a bold line labeled along its path
const levels = [];
for (let lvl = Math.ceil(minVal / CONTOUR_INTERVAL) * CONTOUR_INTERVAL; lvl <= maxVal; lvl += CONTOUR_INTERVAL) {
  levels.push(lvl);
}

const CHAIKIN_ITERATIONS = 4;
const RAW_LABEL_SPACING = 70;
const contourPaths = [];
levels.forEach((threshold) => {
  const bold = threshold % INDEX_EVERY === 0;
  chainSegments(contourSegments(threshold)).forEach((chain) => {
    if (chain.length < 2) return;
    const closed =
      chain.length > 2 &&
      Math.abs(chain[0][0] - chain[chain.length - 1][0]) < 1e-4 &&
      Math.abs(chain[0][1] - chain[chain.length - 1][1]) < 1e-4;
    const smoothed = chaikinSmooth(closed ? chain.slice(0, -1) : chain, CHAIKIN_ITERATIONS, closed);
    if (closed) smoothed.push(smoothed[0]);

    const labels = [];
    if (bold && chain.length >= 12) {
      const count = Math.max(1, Math.round(chain.length / RAW_LABEL_SPACING));
      for (let k = 0; k < count; k++) {
        const at = Math.min(smoothed.length - 1, Math.floor(((k + 0.5) * smoothed.length) / count));
        labels.push({ text: `${threshold} hPa`, at });
      }
    }
    contourPaths.push({ points: smoothed, labels, bold });
  });
});

// api.coord() on a category axis rounds fractional values to whole grid lines, so
// read the two integer axis ends and interpolate fractional positions ourselves.
function projectPoint(api, pt) {
  const origin = api.coord([0, 0]);
  const xEnd = api.coord([NX - 1, 0]);
  const yEnd = api.coord([0, NY - 1]);
  return [origin[0] + (pt[0] * (xEnd[0] - origin[0])) / (NX - 1), origin[1] + (pt[1] * (yEnd[1] - origin[1])) / (NY - 1)];
}

// Colorbar drawn as graphic elements so it can carry round tick values (visualMap only shows its ends)
const { width: W, height: H } = window.ANYPLOT_SIZE;
const BAR = { x: W - 130, y: Math.round(H / 2 - 190), w: 24, h: 380 };
const barLo = REFERENCE - halfRange;
const barHi = REFERENCE + halfRange;
const barY = (v) => BAR.y + BAR.h - ((v - barLo) / (barHi - barLo)) * BAR.h;
const barTicks = [];
for (let v = Math.ceil(barLo / 10) * 10; v <= barHi; v += 10) barTicks.push(v);
const colorbar = [
  {
    type: 'rect',
    shape: { x: BAR.x, y: BAR.y, width: BAR.w, height: BAR.h },
    style: {
      fill: {
        type: 'linear', x: 0, y: 0, x2: 0, y2: 1,
        colorStops: Array.from({ length: 12 }, (_, k) => ({ offset: k / 11, color: rampAt(t.divFields, 1 - k / 11) })),
      },
      stroke: t.inkSoft,
      lineWidth: 1,
    },
    silent: true,
  },
  ...barTicks.flatMap((v) => [
    { type: 'line', shape: { x1: BAR.x + BAR.w, y1: barY(v), x2: BAR.x + BAR.w + 6, y2: barY(v) }, style: { stroke: t.inkSoft, lineWidth: 1.5 }, silent: true },
    { type: 'text', x: BAR.x + BAR.w + 10, y: barY(v), style: { text: String(v), fill: t.inkSoft, fontSize: 14, textVerticalAlign: 'middle' }, silent: true },
  ]),
];

const chart = echarts.init(document.getElementById('container'));

chart.setOption({
  animation: false,
  backgroundColor: 'transparent',
  title: [
    {
      text: TITLE,
      left: 'center',
      top: 24,
      textStyle: { color: t.ink, fontSize: Math.round(24 * Math.min(1, 67 / TITLE.length)), fontWeight: 'bold' },
    },
    {
      text: 'Sea-level\npressure (hPa)',
      left: BAR.x - 6,
      top: BAR.y - 56,
      textStyle: { color: t.ink, fontSize: 15, fontWeight: 'bold', lineHeight: 19 },
    },
  ],
  grid: { left: 110, right: 175, top: 100, bottom: 100 },
  xAxis: {
    type: 'category',
    data: lonLabels,
    name: 'Longitude',
    nameLocation: 'middle',
    nameGap: 50,
    nameTextStyle: { color: t.inkSoft, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14, interval: (i) => lonVals[i] % LON_TICK_STEP === 0 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: false },
  },
  yAxis: {
    type: 'category',
    data: latLabels,
    name: 'Latitude',
    nameLocation: 'middle',
    nameGap: 60,
    nameTextStyle: { color: t.inkSoft, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14, interval: (j) => latVals[j] % LAT_TICK_STEP === 0 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: false },
  },
  graphic: colorbar,
  visualMap: {
    show: false,
    min: barLo,
    max: barHi,
    seriesIndex: [0],
    inRange: { color: even(t.divFields) },
  },
  series: [
    {
      // Filled pressure field
      type: 'heatmap',
      data: gridData,
      progressive: 0,
      emphasis: { disabled: true },
      z: 2,
    },
    {
      // Coastline basemap
      type: 'custom',
      coordinateSystem: 'cartesian2d',
      clip: true,
      renderItem(params, api) {
        return {
          type: 'polyline',
          shape: { points: coastPaths[params.dataIndex].map((p) => projectPoint(api, p)) },
          style: { stroke: t.inkSoft, lineWidth: 1.4, opacity: 0.65, fill: 'none' },
        };
      },
      data: coastPaths.map((_, idx) => [idx, 0]),
      encode: { x: 0, y: 1 },
      z: 5,
      silent: true,
    },
    {
      // Isobars (marching squares, chained and Chaikin-smoothed); index lines are bold and labeled
      type: 'custom',
      coordinateSystem: 'cartesian2d',
      renderItem(params, api) {
        const path = contourPaths[params.dataIndex];
        const coords = path.points.map((p) => projectPoint(api, p));
        const lineEl = {
          type: 'polyline',
          shape: { points: coords },
          style: { stroke: t.ink, lineWidth: path.bold ? 2.8 : 1.2, opacity: path.bold ? 0.95 : 0.4, fill: 'none' },
        };
        if (!path.labels.length) return lineEl;

        const labelEls = path.labels.flatMap((lbl) => {
          const [mx, my] = coords[lbl.at];
          return [
            {
              type: 'rect',
              shape: { x: mx - 34, y: my - 18, width: 68, height: 20, r: 3 },
              style: { fill: t.pageBg, opacity: 0.85 },
            },
            {
              type: 'text',
              x: mx,
              y: my - 8,
              style: { text: lbl.text, fill: t.ink, fontSize: 13, fontFamily: 'sans-serif', textAlign: 'center', textVerticalAlign: 'middle' },
            },
          ];
        });
        return { type: 'group', children: [lineEl, ...labelEls] };
      },
      data: contourPaths.map((_, idx) => [idx, 0]),
      encode: { x: 0, y: 1 },
      z: 10,
      silent: true,
    },
  ],
});
