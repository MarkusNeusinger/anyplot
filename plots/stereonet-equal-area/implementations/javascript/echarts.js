// anyplot.ai
// stereonet-equal-area: Structural Geology Stereonet (Equal-Area Projection)
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14
//# anyplot-orientation: square
//
// Schmidt lower-hemisphere equal-area net rendered idiomatically in ECharts.
// ECharts has no native stereonet, so we build the projection ourselves on a
// hidden square cartesian2d grid: the equal-area net (meridians + small circles)
// and the great circles / poles are computed in data coords [-1,1] and drawn with
// `custom` series + `scatter`. Imprint palette throughout; only chrome flips with
// the theme.

const t = window.ANYPLOT_TOKENS;
const ink = t.ink;
const inkSoft = t.inkSoft;
const grid = t.grid;

const DEG = Math.PI / 180;
const SQRT2 = Math.SQRT2;

// Deterministic RNG (LCG + Box-Muller)
let _seed = 20260616 >>> 0;
function rand() {
  _seed = (_seed * 1664525 + 1013904223) >>> 0;
  return _seed / 4294967296;
}
function gauss() {
  let u = 0, v = 0;
  while (u === 0) u = rand();
  while (v === 0) v = rand();
  return Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * v);
}
const clamp = (x, lo, hi) => Math.min(hi, Math.max(lo, x));

// Imprint ramp sampler: [position, hex] stops, low -> high
function rampAt(stops, v) {
  const x = clamp(v, 0, 1);
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
}

// --- Equal-area (Schmidt) projection helpers -------------------------------
// Convention: vectors are [E(east), N(north), D(down)]; lower hemisphere is D>=0.
// The net centre is the vertical line (plunge 90); the primitive circle (r=1) is
// the horizontal plane. Azimuth (trend) is measured clockwise from North (top).
function vecToXY(v) {
  let [E, N, D] = v;
  if (D < 0) { E = -E; N = -N; D = -D; } // force lower hemisphere
  const horiz = Math.hypot(E, N);
  const theta = Math.acos(clamp(D, -1, 1)); // angular distance from centre
  const r = SQRT2 * Math.sin(theta / 2);    // equal-area radius (=1 at horizon)
  if (horiz < 1e-9) return [0, 0];
  return [r * (E / horiz), r * (N / horiz)];
}

// Pole (normal) to a plane given strike & dip (right-hand rule: dip dir = strike+90)
function poleVec(strike, dip) {
  const dipDir = strike + 90;
  const pTrend = (dipDir + 180) * DEG; // pole azimuth
  const pPlunge = (90 - dip) * DEG;    // pole plunge below horizontal
  const cp = Math.cos(pPlunge);
  return [cp * Math.sin(pTrend), cp * Math.cos(pTrend), Math.sin(pPlunge)];
}

function norm(v) {
  const m = Math.hypot(v[0], v[1], v[2]) || 1;
  return [v[0] / m, v[1] / m, v[2] / m];
}
function cross(a, b) {
  return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
}

// Great-circle arc of the plane whose pole is `n` (lower-hemisphere half).
function greatCircleArc(n) {
  n = norm(n);
  const u = norm(cross(n, [0, 0, 1])); // horizontal in-plane direction
  let v = cross(n, u);                 // completes the in-plane basis
  if (v[2] < 0) v = v.map((c) => -c);  // point v down so phi in [0, pi] is the lower half
  const pts = [];
  for (let k = 0; k <= 180; k++) {
    const phi = (k / 180) * Math.PI; // full lower-hemisphere half-circle, end to end
    pts.push(vecToXY([
      Math.cos(phi) * u[0] + Math.sin(phi) * v[0],
      Math.cos(phi) * u[1] + Math.sin(phi) * v[1],
      Math.cos(phi) * u[2] + Math.sin(phi) * v[2],
    ]));
  }
  return pts;
}

// --- The equal-area net (subtle background grid) ---------------------------
const netLines = [];
// Meridians: great circles sharing the N-S axis, dipping E and W every 10 deg.
for (let d = 10; d <= 80; d += 10) {
  netLines.push(greatCircleArc(poleVec(0, d)));   // east-dipping
  netLines.push(greatCircleArc(poleVec(180, d))); // west-dipping
}
netLines.push(greatCircleArc(poleVec(0, 90)));    // N-S diameter
// Small circles: cones about the horizontal N-S axis every 10 deg.
const nAxis = [0, 1, 0], e1 = [1, 0, 0], e2 = [0, 0, 1];
for (let a = 10; a <= 170; a += 10) {
  const ca = Math.cos(a * DEG), sa = Math.sin(a * DEG);
  const arc = [];
  for (let k = 0; k <= 180; k++) {
    const tt = (k / 180) * Math.PI;
    const vec = [
      ca * nAxis[0] + sa * (Math.cos(tt) * e1[0] + Math.sin(tt) * e2[0]),
      ca * nAxis[1] + sa * (Math.cos(tt) * e1[1] + Math.sin(tt) * e2[1]),
      ca * nAxis[2] + sa * (Math.cos(tt) * e1[2] + Math.sin(tt) * e2[2]),
    ];
    if (vec[2] < -1e-9) continue;
    arc.push(vecToXY(vec));
  }
  if (arc.length > 1) netLines.push(arc);
}
// Primitive circle (horizon) + perimeter ticks + cardinal labels.
const primitive = [];
for (let k = 0; k <= 360; k++) primitive.push([Math.sin(k * DEG), Math.cos(k * DEG)]);
const ticks = [];
for (let az = 0; az < 360; az += 10) {
  const outer = az % 90 === 0 ? 1.05 : az % 30 === 0 ? 1.035 : 1.022;
  const s = Math.sin(az * DEG), c = Math.cos(az * DEG);
  ticks.push([[s, c], [outer * s, outer * c]]);
}
const cardinals = [
  { t: "N", a: 0 }, { t: "E", a: 90 }, { t: "S", a: 180 }, { t: "W", a: 270 },
];

// Columns: set these to your data's column names
const STRIKE = "strike";  // role: strike
const DIP = "dip";  // role: dip
const DIP_DIRECTION = "dip_direction";  // role: dip_direction
const FEATURE_TYPE = "feature_type";  // role: feature_type

// Data: replace this block with your own records, one object per measurement
const data = [
  { name: "Bedding", strike: 42, dip: 24, sS: 11, sD: 7, n: 38 },
  { name: "Joint set 1", strike: 118, dip: 78, sS: 9, sD: 8, n: 32 },
  { name: "Joint set 2", strike: 205, dip: 66, sS: 12, sD: 9, n: 27 },
  { name: "Fault", strike: 302, dip: 52, sS: 14, sD: 10, n: 14 },
].flatMap((set) => Array.from({ length: set.n }, () => {
  const strike = (((set.strike + gauss() * set.sS) % 360) + 360) % 360;
  const dip = clamp(set.dip + gauss() * set.sD, 2, 88);
  return { [STRIKE]: strike, [DIP]: dip, [DIP_DIRECTION]: (strike + 90) % 360, [FEATURE_TYPE]: set.name };
}));

// Plot: reads only data and the constants above
// Poles to planes by feature type; faults keep the matte-red semantic anchor,
// the other types take the Imprint palette in order.
const SEMANTIC = { Fault: t.palette[4] };
const freeColors = t.palette.filter((c) => !Object.values(SEMANTIC).includes(c));
const featureTypes = [...new Set(data.map((d) => d[FEATURE_TYPE]))];
let nextFree = 0;
const allPoles = []; // projected [x,y] for density
const poleSeries = featureTypes.map((name) => {
  const color = SEMANTIC[name] ?? freeColors[nextFree++ % freeColors.length];
  const pts = [];
  const arcs = [];
  let mean = [0, 0, 0];
  for (const d of data) {
    if (d[FEATURE_TYPE] !== name || d[STRIKE] == null || d[DIP] == null) continue;
    const pv = poleVec(d[STRIKE], d[DIP]);
    mean = [mean[0] + pv[0], mean[1] + pv[1], mean[2] + Math.abs(pv[2])];
    const xy = vecToXY(pv);
    pts.push(xy);
    arcs.push(greatCircleArc(pv));
    allPoles.push(xy);
  }
  return { name, color, data: pts, arcs, mean: norm(mean) };
});

// --- Kamb-style density (Gaussian KDE in the projection plane) -------------
const N = 110, H = 0.13, INV = 1 / (2 * H * H);
const gx = [], gy = [];
for (let i = 0; i <= N; i++) {
  const c = -1 + (2 * i) / N;
  gx.push(c); gy.push(c);
}
const Z = [];
let maxD = 0;
for (let j = 0; j <= N; j++) {
  Z[j] = [];
  for (let i = 0; i <= N; i++) {
    const x = gx[i], y = gy[j];
    if (x * x + y * y > 1.0) { Z[j][i] = NaN; continue; }
    let s = 0;
    for (const p of allPoles) {
      const dx = x - p[0], dy = y - p[1];
      s += Math.exp(-(dx * dx + dy * dy) * INV);
    }
    Z[j][i] = s;
    if (s > maxD) maxD = s;
  }
}
// Marching squares -> contour segments coloured along imprint_seq marks (low->high).
const LEVF = [0.12, 0.25, 0.4, 0.55, 0.7, 0.85];
// start well along the ramp so no contour reuses the Bedding green
const LEVEL_COLOR = (li) => 0.45 + 0.55 * (li / (LEVF.length - 1));
const contours = [];
for (let li = 0; li < LEVF.length; li++) {
  const L = LEVF[li] * maxD;
  const col = rampAt(t.seqMarks, LEVEL_COLOR(li));
  const lw = 1.4 + 1.4 * (li / (LEVF.length - 1));
  for (let j = 0; j < N; j++) {
    for (let i = 0; i < N; i++) {
      const v0 = Z[j][i], v1 = Z[j][i + 1], v2 = Z[j + 1][i + 1], v3 = Z[j + 1][i];
      if (isNaN(v0) || isNaN(v1) || isNaN(v2) || isNaN(v3)) continue;
      const pts = [];
      if ((v0 >= L) !== (v1 >= L)) { const tA = (L - v0) / (v1 - v0); pts.push([gx[i] + tA * (gx[i + 1] - gx[i]), gy[j]]); }
      if ((v1 >= L) !== (v2 >= L)) { const tA = (L - v1) / (v2 - v1); pts.push([gx[i + 1], gy[j] + tA * (gy[j + 1] - gy[j])]); }
      if ((v3 >= L) !== (v2 >= L)) { const tA = (L - v3) / (v2 - v3); pts.push([gx[i] + tA * (gx[i + 1] - gx[i]), gy[j + 1]]); }
      if ((v0 >= L) !== (v3 >= L)) { const tA = (L - v0) / (v3 - v0); pts.push([gx[i], gy[j] + tA * (gy[j + 1] - gy[j])]); }
      if (pts.length === 2) contours.push({ p1: pts[0], p2: pts[1], col, lw });
      else if (pts.length === 4) {
        contours.push({ p1: pts[0], p2: pts[1], col, lw });
        contours.push({ p1: pts[2], p2: pts[3], col, lw });
      }
    }
  }
}

// --- Mean great circle per feature type (planar orientation) ---------------
const meanCircles = poleSeries.map((s) => ({ points: greatCircleArc(s.mean), color: s.color }));
const planeCircles = poleSeries.flatMap((s) => s.arcs.map((points) => ({ points, color: s.color })));

// --- Init & render ----------------------------------------------------------
const chart = echarts.init(document.getElementById("container"));
chart.on("finished", () => { window.__anyplotReady = true; });

const AX = { type: "value", min: -1.16, max: 1.16, show: false };

const netRender = (params, api) => {
  const children = [];
  // primitive circle
  children.push({ type: "polyline", silent: true,
    shape: { points: primitive.map((p) => api.coord(p)) },
    style: { stroke: inkSoft, lineWidth: 2.4, fill: "none" } });
  // net meridians + small circles
  for (const ln of netLines) {
    children.push({ type: "polyline", silent: true,
      shape: { points: ln.map((p) => api.coord(p)) },
      style: { stroke: grid, lineWidth: 1, fill: "none" } });
  }
  // perimeter ticks
  for (const tk of ticks) {
    children.push({ type: "line", silent: true,
      shape: { x1: api.coord(tk[0])[0], y1: api.coord(tk[0])[1], x2: api.coord(tk[1])[0], y2: api.coord(tk[1])[1] },
      style: { stroke: inkSoft, lineWidth: 1.6 } });
  }
  // cardinal labels
  for (const cd of cardinals) {
    const pos = api.coord([1.12 * Math.sin(cd.a * DEG), 1.12 * Math.cos(cd.a * DEG)]);
    children.push({ type: "text", silent: true,
      style: { text: cd.t, x: pos[0], y: pos[1], fill: cd.t === "N" ? ink : inkSoft,
        fontSize: cd.t === "N" ? 26 : 20, fontWeight: cd.t === "N" ? "bold" : "normal",
        align: "center", verticalAlign: "middle", fontFamily: "sans-serif" } });
  }
  // North arrow (small triangle above N)
  const nb = api.coord([0, 1.04]), nt = api.coord([0, 1.10]);
  children.push({ type: "polygon", silent: true,
    shape: { points: [[nt[0], nt[1]], [nb[0] - 8, nb[1]], [nb[0] + 8, nb[1]]] },
    style: { fill: ink } });
  return { type: "group", children };
};

const option = {
  animation: false,
  backgroundColor: "transparent",
  color: t.palette,
  title: {
    text: "stereonet-equal-area · javascript · echarts · anyplot.ai",
    subtext: "Lower-hemisphere equal-area (Schmidt) net · poles to planes, Kamb density & mean great circles",
    left: "center", top: 18,
    textStyle: { color: ink, fontSize: 22, fontWeight: "bold" },
    subtextStyle: { color: inkSoft, fontSize: 15 },
  },
  legend: {
    data: featureTypes,
    orient: "vertical", left: 36, top: 110,
    itemWidth: 20, itemHeight: 14, itemGap: 14,
    icon: "circle",
    textStyle: { color: ink, fontSize: 17 },
  },
  // equal left/right and top/bottom spans keep the net round
  grid: { left: 85, right: 85, top: 120, bottom: 50 },
  xAxis: AX,
  yAxis: AX,
  graphic: [
    { type: "text", left: 36, top: 1000, style: { text: "Pole density (share of peak)", fill: ink, font: "bold 16px sans-serif" } },
    ...LEVF.flatMap((lv, li) => [
      { type: "line", left: 36, top: 1040 + li * 26,
        shape: { x1: 0, y1: 0, x2: 44, y2: 0 },
        style: { stroke: rampAt(t.seqMarks, LEVEL_COLOR(li)), lineWidth: 1.4 + 1.4 * (li / (LEVF.length - 1)) } },
      { type: "text", left: 90, top: 1031 + li * 26,
        style: { text: Math.round(lv * 100) + " %", fill: inkSoft, font: "15px sans-serif" } },
    ]),
  ],
  series: [
    // 1. equal-area net (background)
    { type: "custom", coordinateSystem: "cartesian2d", silent: true, z: 1,
      data: [0], renderItem: netRender },
    // 2. Kamb density contours (imprint_seq, low->high)
    { type: "custom", coordinateSystem: "cartesian2d", silent: true, z: 2,
      data: [0],
      renderItem: (params, api) => ({
        type: "group", silent: true,
        children: contours.map((c) => {
          const a = api.coord(c.p1), b = api.coord(c.p2);
          return { type: "line", silent: true,
            shape: { x1: a[0], y1: a[1], x2: b[0], y2: b[1] },
            style: { stroke: c.col, lineWidth: c.lw, opacity: 0.85 } };
        }),
      }) },
    // 3a. one thin translucent great circle per measured plane
    { type: "custom", coordinateSystem: "cartesian2d", silent: true, z: 2.5,
      data: [0],
      renderItem: (params, api) => ({
        type: "group", silent: true,
        children: planeCircles.map((pc) => ({
          type: "polyline",
          shape: { points: pc.points.map((p) => api.coord(p)) },
          style: { stroke: pc.color, lineWidth: 1.2, fill: "none", opacity: 0.3 },
        })),
      }) },
    // 3b. mean great circle per feature type
    { type: "custom", coordinateSystem: "cartesian2d", silent: true, z: 3,
      data: [0],
      renderItem: (params, api) => ({
        type: "group", silent: true,
        children: meanCircles.map((mc) => ({
          type: "polyline",
          shape: { points: mc.points.map((p) => api.coord(p)) },
          style: { stroke: mc.color, lineWidth: 3, fill: "none", opacity: 0.9, lineCap: "round" },
        })),
      }) },
    // 4. poles to planes (points), one series per feature type -> legend
    ...poleSeries.map((s) => ({
      name: s.name, type: "scatter", coordinateSystem: "cartesian2d", z: 4,
      data: s.data, symbolSize: 14,
      itemStyle: { color: s.color, borderColor: t.pageBg, borderWidth: 1.2, opacity: 0.95 },
    })),
  ],
};

chart.setOption(option);
