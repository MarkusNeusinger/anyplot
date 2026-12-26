// anyplot.ai
// scatter-3d: 3D Scatter Plot
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Columns: set these to your data's column names
const SPEED = "Speed (km/h)"; // role: x
const SLOPE = "Slope (%)"; // role: y
const HEART = "Heart rate (beats per minute)"; // role: z

// Data: invented running intervals, heart rate rising with speed and slope and leveling off
function mulberry32(seed) {
  return function () {
    seed |= 0;
    seed = (seed + 0x6d2b79f5) | 0;
    let x = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    x = (x + Math.imul(x ^ (x >>> 7), 61 | x)) ^ x;
    return ((x ^ (x >>> 14)) >>> 0) / 4294967296;
  };
}
const random = mulberry32(42);
function gaussian() {
  const u1 = Math.max(random(), 1e-9);
  const u2 = random();
  return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
}
// Stretch values linearly so that they span exactly lo to hi
function rescale(values, lo, hi) {
  const [mn, mx] = d3.extent(values);
  return values.map((v) => lo + ((v - mn) / (mx - mn)) * (hi - lo));
}

const N = 200;
const speeds = rescale(Array.from({ length: N }, () => random()), 8, 18);
const slopes = rescale(Array.from({ length: N }, () => random()), -4, 10);
const effort = speeds.map((s, i) => 0.62 * ((s - 8) / 10) + 0.38 * ((slopes[i] + 4) / 14));
const hearts = rescale(effort.map((e) => 1 - Math.exp(-3.2 * e) + 0.03 * gaussian()), 110, 185);

const data = speeds.map((s, i) => ({
  [SPEED]: s,
  [SLOPE]: slopes[i],
  [HEART]: hearts[i],
}));

// Plot: reads only data and the constants above
const rows = data.filter((d) => [SPEED, SLOPE, HEART].every((c) => d[c] != null));
const num = d3.format(".0f");

// Normalize each quantity into a [-1, 1] cube; z is the vertical axis
const normX = d3.scaleLinear().domain(d3.extent(rows, (d) => d[SPEED])).range([-1, 1]);
const normY = d3.scaleLinear().domain(d3.extent(rows, (d) => d[SLOPE])).range([-1, 1]);
const normZ = d3.scaleLinear().domain(d3.extent(rows, (d) => d[HEART])).range([-1, 1]);

// Axonometric projection: yaw about the vertical axis, then a tilt that looks from above.
// D3 has no 3D scene graph, so the rotation is done by hand; `near` is the closeness to the viewer.
const yaw = (-32 * Math.PI) / 180;
const pitch = (24 * Math.PI) / 180;
function project(x, y, z) {
  const x1 = x * Math.cos(yaw) - y * Math.sin(yaw);
  const y1 = x * Math.sin(yaw) + y * Math.cos(yaw);
  return {
    sx: x1,
    sy: z * Math.cos(pitch) + y1 * Math.sin(pitch),
    near: -y1 * Math.cos(pitch) + z * Math.sin(pitch),
    far: y1,
  };
}

// Frame the view from the 8 cube corners so the projection is data-independent
const corners = [];
for (const cx of [-1, 1]) for (const cy of [-1, 1]) for (const cz of [-1, 1]) corners.push(project(cx, cy, cz));
const margin = { top: 96, right: 300, bottom: 110, left: 190 };
const screenX = d3.scaleLinear().domain(d3.extent(corners, (c) => c.sx)).range([margin.left, width - margin.right]);
const screenY = d3.scaleLinear().domain(d3.extent(corners, (c) => c.sy)).range([height - margin.bottom, margin.top]);
const px = (x, y, z) => screenX(project(x, y, z).sx);
const py = (x, y, z) => screenY(project(x, y, z).sy);

const projected = rows.map((d) => ({ d, ...project(normX(d[SPEED]), normY(d[SLOPE]), normZ(d[HEART])) }));
const nearExtent = d3.extent(projected, (p) => p.near);
const radius = d3.scaleLinear().domain(nearExtent).range([6, 13]);

// Heart rate colour: the Imprint marks ramp, positions kept
const [hMin, hMax] = d3.extent(rows, (d) => d[HEART]);
const heartColor = d3
  .scaleLinear()
  .domain(t.seqMarks.map(([p]) => hMin + p * (hMax - hMin)))
  .range(t.seqMarks.map(([, c]) => c))
  .clamp(true);

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);

// --- Far walls and floor: a faint grid, no near box edges -------------------
// The far corner of the floor decides which two walls stand behind the points.
const floorCorners = [[-1, -1], [-1, 1], [1, -1], [1, 1]];
const farCorner = d3.greatest(floorCorners, ([cx, cy]) => project(cx, cy, -1).far);
const [fx, fy] = farCorner;
const ticksX = d3.ticks(...normX.domain(), 5).map((v) => ({ v, n: normX(v) }));
const ticksY = d3.ticks(...normY.domain(), 7).map((v) => ({ v, n: normY(v) }));
const ticksZ = d3.ticks(...normZ.domain(), 4).map((v) => ({ v, n: normZ(v) }));
const edge = [-1, 1];

const gridGroup = svg.append("g").attr("stroke", t.grid).attr("stroke-width", 1.3).attr("fill", "none");
const seg = (a, b) =>
  gridGroup.append("line").attr("x1", px(...a)).attr("y1", py(...a)).attr("x2", px(...b)).attr("y2", py(...b));
// floor (z = -1): lines along y at each x tick, along x at each y tick, plus its two far edges
for (const { n } of ticksX) seg([n, -1, -1], [n, 1, -1]);
for (const { n } of ticksY) seg([-1, n, -1], [1, n, -1]);
// wall x = fx: lines along y at each z tick, along z at each y tick
for (const { n } of ticksZ) seg([fx, -1, n], [fx, 1, n]);
for (const { n } of ticksY) seg([fx, n, -1], [fx, n, 1]);
// wall y = fy: lines along x at each z tick, along z at each x tick
for (const { n } of ticksZ) seg([-1, fy, n], [1, fy, n]);
for (const { n } of ticksX) seg([n, fy, -1], [n, fy, 1]);
// outlines of the two walls (their edges are all far edges of the box)
for (const z of edge) {
  seg([fx, -1, z], [fx, 1, z]);
  seg([-1, fy, z], [1, fy, z]);
}
for (const e of edge) {
  seg([fx, e, -1], [fx, e, 1]);
  seg([e, fy, -1], [e, fy, 1]);
}

// --- Tick labels and titles outside the box ---------------------------------
const floorCenter = { x: px(0, 0, -1), y: py(0, 0, -1) };
const labelGroup = svg.append("g");
const anchorFor = (vx) => (vx > 0.4 ? "start" : vx < -0.4 ? "end" : "middle");
function placeAxis({ ticks, point, title, titleOffset, rotate }) {
  const a = point(-1);
  const b = point(1);
  const mid = { x: (a[0] + b[0]) / 2, y: (a[1] + b[1]) / 2 };
  const ov = { x: mid.x - floorCenter.x, y: mid.y - floorCenter.y };
  const len = Math.hypot(ov.x, ov.y) || 1;
  const out = { x: ov.x / len, y: ov.y / len };
  for (const { v, n } of ticks) {
    const [x, y] = point(n);
    labelGroup
      .append("text")
      .attr("x", x + out.x * 30)
      .attr("y", y + out.y * 30)
      .attr("dy", "0.32em")
      .attr("text-anchor", anchorFor(out.x))
      .attr("fill", t.inkSoft)
      .style("font-size", "17px")
      .text(num(v));
  }
  const tx = mid.x + out.x * titleOffset;
  const ty = mid.y + out.y * titleOffset;
  labelGroup
    .append("text")
    .attr("transform", `translate(${tx}, ${ty}) rotate(${rotate})`)
    .attr("dy", "0.32em")
    .attr("text-anchor", "middle")
    .attr("fill", t.ink)
    .style("font-size", "20px")
    .style("font-weight", "600")
    .text(title);
}
const slopeAngle = (from, to) => (Math.atan2(to[1] - from[1], to[0] - from[0]) * 180) / Math.PI;
const edgeAngle = (point) => {
  const a = slopeAngle(point(-1), point(1));
  return a > 90 ? a - 180 : a < -90 ? a + 180 : a;
};
// x axis along the near floor edge (y = -fy), y axis along the other near floor edge (x = -fx)
const xPoint = (n) => [px(n, -fy, -1), py(n, -fy, -1)];
const yPoint = (n) => [px(-fx, n, -1), py(-fx, n, -1)];
placeAxis({ ticks: ticksX, point: xPoint, title: SPEED, titleOffset: 78, rotate: edgeAngle(xPoint) });
placeAxis({ ticks: ticksY, point: yPoint, title: SLOPE, titleOffset: 78, rotate: edgeAngle(yPoint) });
// z axis on the left-hand vertical edge of the far walls
const zCorner = d3.least(
  floorCorners.filter(([cx, cy]) => (cx === fx) !== (cy === fy)),
  ([cx, cy]) => project(cx, cy, -1).sx,
);
const zPoint = (n) => [px(zCorner[0], zCorner[1], n), py(zCorner[0], zCorner[1], n)];
placeAxis({ ticks: ticksZ, point: zPoint, title: HEART, titleOffset: 110, rotate: -90 });

// --- Points: opaque, far to near, size grows with nearness -------------------
svg
  .append("g")
  .selectAll("circle.point")
  .data([...projected].sort((a, b) => a.near - b.near))
  .join("circle")
  .attr("class", "point")
  .attr("cx", (p) => screenX(p.sx))
  .attr("cy", (p) => screenY(p.sy))
  .attr("r", (p) => radius(p.near))
  .attr("fill", (p) => heartColor(p.d[HEART]))
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 1)
  .append("title")
  .text(
    (p) =>
      `Speed: ${d3.format(".1f")(p.d[SPEED])} km/h\nSlope: ${d3.format(".1f")(p.d[SLOPE])} %\nHeart rate: ${num(p.d[HEART])} beats per minute`,
  );

// --- Color bar for the heart rate ----------------------------------------------
const barX = width - margin.right + 110;
const barW = 30;
const barTop = margin.top + 70;
const barH = height - margin.bottom - barTop - 90;
const defs = svg.append("defs");
const gradient = defs.append("linearGradient").attr("id", "heart-ramp").attr("x1", 0).attr("y1", 1).attr("x2", 0).attr("y2", 0);
for (const [p, c] of t.seqMarks) gradient.append("stop").attr("offset", p).attr("stop-color", c);
svg
  .append("rect")
  .attr("x", barX)
  .attr("y", barTop)
  .attr("width", barW)
  .attr("height", barH)
  .attr("fill", "url(#heart-ramp)")
  .attr("stroke", t.grid)
  .attr("stroke-width", 1);
const barScale = d3.scaleLinear().domain([hMin, hMax]).range([barTop + barH, barTop]);
const barTicks = [hMin, ...d3.ticks(hMin, hMax, 3).filter((v) => v - hMin > 12 && hMax - v > 12), hMax];
for (const v of barTicks) {
  svg
    .append("line")
    .attr("x1", barX + barW)
    .attr("x2", barX + barW + 6)
    .attr("y1", barScale(v))
    .attr("y2", barScale(v))
    .attr("stroke", t.inkSoft);
  svg
    .append("text")
    .attr("x", barX + barW + 12)
    .attr("y", barScale(v))
    .attr("dy", "0.32em")
    .attr("fill", t.inkSoft)
    .style("font-size", "17px")
    .text(num(v));
}
const barTitle = svg.append("text").attr("x", barX - 20).attr("y", barTop - 40).attr("fill", t.ink).style("font-size", "18px").style("font-weight", "600");
barTitle.append("tspan").attr("x", barX - 20).text("Heart rate");
barTitle.append("tspan").attr("x", barX - 20).attr("dy", "1.25em").text("(beats per minute)");
svg
  .append("text")
  .attr("x", barX - 20)
  .attr("y", barTop + barH + 38)
  .attr("fill", t.inkSoft)
  .style("font-size", "17px")
  .text("Larger = nearer");

// --- Title --------------------------------------------------------------------
const titleText = "Running Intervals · scatter-3d · javascript · d3 · anyplot.ai";
const titleFontSize = Math.max(15, Math.round(26 * Math.min(1, 67 / titleText.length)));
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 50)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", `${titleFontSize}px`)
  .style("font-weight", "600")
  .text(titleText);
