// anyplot.ai
// stereonet-equal-area: Structural Geology Stereonet (Equal-Area Projection)
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

const DEG = Math.PI / 180;
const cx = width / 2;
const cy = height / 2 + 18;
const R = 455; // radius of the primitive (horizontal) circle

// --- Vector helpers (right-handed: x=North, y=East, z=Down) -----------------
// A line is a downward unit vector; planes are handled through their pole.
function vecTP(trendDeg, plungeDeg) {
  const tr = trendDeg * DEG;
  const pl = plungeDeg * DEG;
  return [Math.cos(pl) * Math.cos(tr), Math.cos(pl) * Math.sin(tr), Math.sin(pl)];
}
function cross(a, b) {
  return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
}
function norm(a) {
  const m = Math.hypot(a[0], a[1], a[2]) || 1;
  return [a[0] / m, a[1] / m, a[2] / m];
}
function poleVec(dipDirection, dip) {
  // Pole (normal) plunges 90-dip opposite the dip direction.
  return vecTP(dipDirection + 180, 90 - dip);
}

// Lower-hemisphere equal-area (Schmidt) projection of a unit vector to screen px.
function project(v) {
  let [n, e, d] = v;
  // Flip only clearly-upper vectors: a horizon point (d ~ 0) must stay on its own rim end.
  if (d < -1e-9) {
    n = -n;
    e = -e;
    d = -d;
  }
  const trend = Math.atan2(e, n);
  const phi = Math.acos(Math.max(-1, Math.min(1, d))); // colatitude from down-vertical
  const r = R * Math.SQRT2 * Math.sin(phi / 2);
  return [cx + r * Math.sin(trend), cy - r * Math.cos(trend)];
}

// Sample a parametric curve t->unit vector; flag points on the lower hemisphere
// so the polyline breaks where the great/small circle leaves the net.
function sampleCurve(fn, steps) {
  const pts = [];
  for (let i = 0; i <= steps; i++) {
    const v = fn((i / steps) * 2 * Math.PI);
    const [x, y] = project(v);
    pts.push({ x, y, def: v[2] >= -1e-9 });
  }
  return pts;
}
function greatCircle(pole) {
  const P = norm(pole);
  const ref = Math.abs(P[2]) < 0.9 ? [0, 0, 1] : [1, 0, 0];
  const u1 = norm(cross(P, ref));
  const u2 = cross(P, u1);
  return sampleCurve(
    (a) => [
      u1[0] * Math.cos(a) + u2[0] * Math.sin(a),
      u1[1] * Math.cos(a) + u2[1] * Math.sin(a),
      u1[2] * Math.cos(a) + u2[2] * Math.sin(a),
    ],
    256,
  );
}
function smallCircle(axis, alphaDeg) {
  const A = norm(axis);
  const al = alphaDeg * DEG;
  const ref = Math.abs(A[2]) < 0.9 ? [0, 0, 1] : [1, 0, 0];
  const u1 = norm(cross(A, ref));
  const u2 = cross(A, u1);
  const c = Math.cos(al);
  const s = Math.sin(al);
  return sampleCurve(
    (a) => [
      c * A[0] + s * (Math.cos(a) * u1[0] + Math.sin(a) * u2[0]),
      c * A[1] + s * (Math.cos(a) * u1[1] + Math.sin(a) * u2[1]),
      c * A[2] + s * (Math.cos(a) * u1[2] + Math.sin(a) * u2[2]),
    ],
    256,
  );
}

// Columns: set these to your measurements' column names
const STRIKE = "Strike (°)"; // role: strike
const DIP = "Dip (°)"; // role: dip
const DIP_DIRECTION = "Dip direction (°)"; // role: dip_direction
const FEATURE_TYPE = "Feature type"; // role: feature_type

// Data: simulated field campaign, three structural sets. Replace this block with
// your own records, one object per measurement.
// Deterministic LCG + Box-Muller for reproducible Gaussian scatter (no network loads).
let seed = 42 >>> 0;
function rnd() {
  seed = (seed * 1664525 + 1013904223) >>> 0;
  return seed / 4294967296;
}
function gauss() {
  const u = Math.max(rnd(), 1e-9);
  const v = rnd();
  return Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * v);
}
const campaign = [
  { name: "Bedding", strike: 42, dip: 28, sStrike: 12, sDip: 6, n: 44 },
  { name: "Joint set 1", strike: 122, dip: 74, sStrike: 9, sDip: 6, n: 36 },
  { name: "Joint set 2", strike: 340, dip: 56, sStrike: 13, sDip: 8, n: 30 },
];
const data = campaign.flatMap((s) =>
  Array.from({ length: s.n }, () => {
    const strike = s.strike + gauss() * s.sStrike;
    const dip = Math.max(2, Math.min(89, s.dip + gauss() * s.sDip));
    return {
      [STRIKE]: ((strike % 360) + 360) % 360,
      [DIP]: dip,
      [DIP_DIRECTION]: (((strike + 90) % 360) + 360) % 360,
      [FEATURE_TYPE]: s.name,
    };
  }),
);

// Plot: reads only data and the constants above
const line = d3
  .line()
  .defined((d) => d.def)
  .x((d) => d.x)
  .y((d) => d.y);

// Feature types and their order come from the records; each takes a palette position.
const types = Array.from(new Set(data.map((d) => d[FEATURE_TYPE])));
const typeColor = d3.scaleOrdinal().domain(types).range(t.palette);
const poles = data.map((d) => {
  const [x, y] = project(poleVec(d[DIP_DIRECTION], d[DIP]));
  return { x, y, color: typeColor(d[FEATURE_TYPE]) };
});
// Mean plane of each feature type: the normalised mean of its pole vectors.
const sets = types.map((name) => {
  const sum = [0, 0, 0];
  for (const d of data.filter((r) => r[FEATURE_TYPE] === name)) {
    const v = poleVec(d[DIP_DIRECTION], d[DIP]);
    for (let k = 0; k < 3; k++) sum[k] += v[k];
  }
  return { name, color: typeColor(name), pole: norm(sum) };
});

// --- SVG mount --------------------------------------------------------------
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const defs = svg.append("defs");
defs.append("clipPath").attr("id", "primitive").append("circle").attr("cx", cx).attr("cy", cy).attr("r", R);

// --- Equal-area net grid (subtle): meridians + parallels --------------------
const netCurves = [];
for (const strike of [0, 180]) {
  for (const dip of [10, 20, 30, 40, 50, 60, 70, 80]) netCurves.push(greatCircle(poleVec(strike + 90, dip)));
}
netCurves.push(greatCircle(poleVec(90, 90))); // vertical N–S meridian
for (const alpha of [10, 20, 30, 40, 50, 60, 70, 80, 90, 100, 110, 120, 130, 140, 150, 160, 170]) {
  netCurves.push(smallCircle([1, 0, 0], alpha)); // parallels about the N–S axis
}
svg
  .append("g")
  .attr("clip-path", "url(#primitive)")
  .selectAll("path")
  .data(netCurves)
  .join("path")
  .attr("fill", "none")
  .attr("stroke", t.grid)
  .attr("stroke-width", 1)
  .attr("d", line);

// --- Kamb density contours over all poles -----------------------------------
// Kamb (1959) counting: at every grid node, count the poles inside a counting
// circle of area fraction A = k²/(N+k²) (k = 3) of the hemisphere; poles are
// axial, so a pole and its antipode count alike. Contours are drawn in
// multiples of sigma above the count expected for a uniform distribution.
const poleVecs = data.map((d) => poleVec(d[DIP_DIRECTION], d[DIP]));
const nPoles = poleVecs.length;
const kambK = 3;
const kambA = (kambK * kambK) / (nPoles + kambK * kambK);
const cosAlpha = 1 - kambA;
const expected = nPoles * kambA;
const sigma = Math.sqrt(nPoles * kambA * (1 - kambA));
const step = 6;
const gx = Math.ceil(width / step) + 1;
const gy = Math.ceil(height / step) + 1;
const grid = new Float64Array(gx * gy);
for (let j = 0; j < gy; j++) {
  for (let i = 0; i < gx; i++) {
    const dx = i * step - cx;
    const dy = cy - j * step;
    const rr = Math.hypot(dx, dy);
    if (rr > R * 1.0) continue;
    const phi = 2 * Math.asin(Math.min(1, rr / (R * Math.SQRT2)));
    const tr = Math.atan2(dx, dy);
    const g0 = [Math.sin(phi) * Math.cos(tr), Math.sin(phi) * Math.sin(tr), Math.cos(phi)];
    let count = 0;
    for (const v of poleVecs) {
      if (Math.abs(v[0] * g0[0] + v[1] * g0[1] + v[2] * g0[2]) >= cosAlpha) count++;
    }
    grid[j * gx + i] = (count - expected) / sigma;
  }
}
const sigmaMax = d3.max(grid) || 1;
const sigmaLevels = d3.range(2, sigmaMax, 2);
const contours = d3.contours().size([gx, gy]).thresholds(sigmaLevels)(grid);
const toScreen = d3.geoPath(
  d3.geoTransform({
    point(x, y) {
      this.stream.point(x * step, y * step);
    },
  }),
);
// Graduated neutral shading: denser inner contours read darker so the three
// "preferred orientation" focal points pop, while strokes stay crisp.
const densityFill = d3.scaleLinear().domain([0, sigmaMax]).range([0.03, 0.26]);
svg
  .append("g")
  .attr("clip-path", "url(#primitive)")
  .selectAll("path")
  .data(contours)
  .join("path")
  .attr("d", toScreen)
  .attr("fill", t.inkSoft)
  .attr("fill-opacity", (c) => densityFill(c.value))
  .attr("stroke", t.inkSoft)
  .attr("stroke-opacity", 0.6)
  .attr("stroke-width", 1.4);

// --- Primitive circle + perimeter degree ticks (every 10°) ------------------
svg
  .append("circle")
  .attr("cx", cx)
  .attr("cy", cy)
  .attr("r", R)
  .attr("fill", "none")
  .attr("stroke", t.inkSoft)
  .attr("stroke-width", 2.4);

const ticks = svg.append("g");
for (let az = 0; az < 360; az += 10) {
  const a = az * DEG;
  const len = az % 90 === 0 ? 18 : az % 30 === 0 ? 12 : 7;
  ticks
    .append("line")
    .attr("x1", cx + R * Math.sin(a))
    .attr("y1", cy - R * Math.cos(a))
    .attr("x2", cx + (R + len) * Math.sin(a))
    .attr("y2", cy - (R + len) * Math.cos(a))
    .attr("stroke", t.inkSoft)
    .attr("stroke-width", az % 90 === 0 ? 2.2 : 1);
}

// --- One great circle per measured plane (thin, translucent) ---------------
svg
  .append("g")
  .attr("clip-path", "url(#primitive)")
  .selectAll("path")
  .data(data)
  .join("path")
  .attr("fill", "none")
  .attr("stroke", (d) => typeColor(d[FEATURE_TYPE]))
  .attr("stroke-width", 1.1)
  .attr("opacity", 0.3)
  .attr("d", (d) => line(greatCircle(poleVec(d[DIP_DIRECTION], d[DIP]))));

// --- Mean plane of each set (heavier line) ---------------------------------
svg
  .append("g")
  .attr("clip-path", "url(#primitive)")
  .selectAll("path")
  .data(sets)
  .join("path")
  .attr("fill", "none")
  .attr("stroke", (s) => s.color)
  .attr("stroke-width", 2.8)
  .attr("opacity", 0.85)
  .attr("d", (s) => line(greatCircle(s.pole)));

// --- Poles to planes (points) -----------------------------------------------
svg
  .append("g")
  .selectAll("circle")
  .data(poles)
  .join("circle")
  .attr("cx", (d) => d.x)
  .attr("cy", (d) => d.y)
  .attr("r", 6)
  .attr("fill", (d) => d.color)
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 1.3);

// --- North arrow + cardinal labels ------------------------------------------
svg
  .append("path")
  .attr("d", `M ${cx} ${cy - R - 30} L ${cx - 9} ${cy - R - 13} L ${cx + 9} ${cy - R - 13} Z`)
  .attr("fill", t.ink);
const cardinals = [
  ["N", 0, R + 52],
  ["E", 90, R + 40],
  ["S", 180, R + 40],
  ["W", 270, R + 40],
];
for (const [label, az, rr] of cardinals) {
  const a = az * DEG;
  svg
    .append("text")
    .attr("x", cx + rr * Math.sin(a))
    .attr("y", cy - rr * Math.cos(a))
    .attr("text-anchor", "middle")
    .attr("dominant-baseline", "central")
    .attr("fill", t.ink)
    .style("font-size", "20px")
    .style("font-weight", "600")
    .text(label);
}

// --- Legend (top-left corner, on an elevated panel) -------------------------
const legendItems = [
  ...sets.map((s) => ({ label: s.name, color: s.color, kind: "plane" })),
  { label: "Pole density (Kamb, σ)", color: t.inkSoft, kind: "contour" },
];
const legend = svg.append("g").attr("transform", "translate(44, 110)");
legend
  .append("rect")
  .attr("x", -20)
  .attr("y", -26)
  .attr("width", 290)
  .attr("height", legendItems.length * 40 + 8)
  .attr("rx", 10)
  .attr("fill", t.elevatedBg)
  .attr("stroke", t.grid)
  .attr("stroke-width", 1);
legendItems.forEach((it, i) => {
  const row = legend.append("g").attr("transform", `translate(0, ${i * 40})`);
  if (it.kind === "plane") {
    row.append("line").attr("x1", 0).attr("x2", 32).attr("y1", 0).attr("y2", 0).attr("stroke", it.color).attr("stroke-width", 2.8);
    row
      .append("circle")
      .attr("cx", 16)
      .attr("cy", 0)
      .attr("r", 6)
      .attr("fill", it.color)
      .attr("stroke", t.elevatedBg)
      .attr("stroke-width", 1.3);
  } else {
    row.append("line").attr("x1", 0).attr("x2", 32).attr("y1", 0).attr("y2", 0).attr("stroke", it.color).attr("stroke-width", 1).attr("opacity", 0.6);
  }
  row
    .append("text")
    .attr("x", 44)
    .attr("y", 0)
    .attr("dominant-baseline", "central")
    .attr("fill", t.ink)
    .style("font-size", "18px")
    .text(it.label);
});

// --- Title ------------------------------------------------------------------
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 52)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text("stereonet-equal-area · javascript · d3 · anyplot.ai");
