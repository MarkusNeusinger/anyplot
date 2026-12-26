// anyplot.ai
// line-3d-trajectory: 3D Line Plot for Trajectory Visualization
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;
const size = window.ANYPLOT_SIZE;

// Columns: one survey station per row, from the surface down to the bit
const EAST = "East (m)"; // role: x
const NORTH = "North (m)"; // role: y
const DEPTH = "Depth (m)"; // role: z
const SPEED = "Drilling speed (m/h)"; // role: color

// Constants: borehole plan (all lengths in metres, angles in degrees)
const HOLE_LENGTH = 2700;
const STATION = 10;
const KICKOFF_DEPTH = 250;
const LEVEL_DEPTH = 830;
const LEVEL_INCLINATION = 87.8;
const START_AZIMUTH = 87;
const END_AZIMUTH = -150;
const TURN_SHAPE = 0.88;
const SPEED_MIN = 12;
const SPEED_MAX = 52;

// Data: a straight start, a bend to nearly level, then a wide turn back to the west
const data = (() => {
  const level = (LEVEL_INCLINATION * Math.PI) / 180;
  const radius = (LEVEL_DEPTH - KICKOFF_DEPTH) / Math.sin(level);
  const bendEnd = KICKOFF_DEPTH + radius * level;
  const smooth = (u) => u * u * (3 - 2 * u);
  let seed = 7;
  const noise = () => {
    seed = (seed * 1664525 + 1013904223) >>> 0;
    return seed / 4294967296 - 0.5;
  };
  const stations = [{ md: 0, e: 0, n: 0, d: 0 }];
  let e = 0;
  let n = 0;
  let d = 0;
  for (let md = 1; md <= HOLE_LENGTH; md += 1) {
    const inclination = Math.min(level, Math.max(0, (md - KICKOFF_DEPTH) / radius));
    const turn = Math.min(1, Math.max(0, (md - bendEnd) / (HOLE_LENGTH - bendEnd)));
    const azimuth = START_AZIMUTH + (END_AZIMUTH - START_AZIMUTH) * smooth(turn ** TURN_SHAPE);
    const a = (azimuth * Math.PI) / 180;
    e += Math.sin(inclination) * Math.sin(a);
    n += Math.sin(inclination) * Math.cos(a);
    d += Math.cos(inclination);
    if (md % STATION === 0) stations.push({ md, e, n, d });
  }
  // Drilling slows with depth and drops while the bit builds angle
  const raw = stations.map((s) => {
    const u = s.md / HOLE_LENGTH;
    return 1 - 0.55 * u ** 0.8 - 0.3 * Math.exp(-(((s.md - 700) / 260) ** 2)) + 0.07 * noise();
  });
  const lo = Math.min(...raw);
  const hi = Math.max(...raw);
  return stations.map((s, i) => ({
    [EAST]: s.e,
    [NORTH]: s.n,
    [DEPTH]: s.d,
    [SPEED]: SPEED_MIN + ((raw[i] - lo) / (hi - lo)) * (SPEED_MAX - SPEED_MIN),
  }));
})();

// Plot: reads only data and the constants above
const points = data.map((d) => [d[EAST], d[NORTH], d[DEPTH]]);
const speeds = data.map((d) => d[SPEED]);
const eMax = Math.ceil(Math.max(...points.map((p) => p[0])) / 10) * 10;
const nMax = Math.ceil(Math.max(...points.map((p) => p[1])) / 10) * 10;
const dMax = Math.ceil(Math.max(...points.map((p) => p[2])) / 10) * 10;
const TICK_STEP = 200;
const ticksTo = (max) => Array.from({ length: Math.floor(max / TICK_STEP) + 1 }, (_, k) => k * TICK_STEP);
const eTicks = ticksTo(eMax);
const nTicks = ticksTo(nMax);
const dTicks = ticksTo(dMax);
const AXIS_GAP = 36; // metres between the box and its axis lines
const TICK_LEN = 26; // metres
const centre = [eMax / 2, nMax / 2, dMax / 2];

// Continuous colour: the theme's marks ramp for the speed along the line
const rampAt = (stops, v) => {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};
const speedRamp = Array.from({ length: 256 }, (_, k) => rampAt(t.seqMarks, k / 255));

// Camera: orthographic view from above, one scale for all three axes
let azimuth = (30 * Math.PI) / 180;
let elevation = (27 * Math.PI) / 180;
let zoom = 1;
let scale = 1;
let originX = 0;
let originY = 0;
const MARGIN = { left: 140, right: 110, top: 100, bottom: 190 };

function viewOf(e, n, d) {
  const x = e - centre[0];
  const y = n - centre[1];
  const h = -(d - centre[2]);
  const across = x * Math.cos(azimuth) + y * Math.sin(azimuth);
  const away = -x * Math.sin(azimuth) + y * Math.cos(azimuth);
  return { sx: across, sy: h * Math.cos(elevation) + away * Math.sin(elevation), away };
}

function toPixel(e, n, d) {
  const v = viewOf(e, n, d);
  return [originX + v.sx * scale, originY - v.sy * scale];
}

function fitView() {
  const corners = [0, eMax].flatMap((e) => [0, nMax].flatMap((n) => [0, dMax].map((d) => viewOf(e, n, d))));
  const xs = corners.map((c) => c.sx);
  const ys = corners.map((c) => c.sy);
  const w = Math.max(...xs) - Math.min(...xs);
  const h = Math.max(...ys) - Math.min(...ys);
  const availW = size.width - MARGIN.left - MARGIN.right;
  const availH = size.height - MARGIN.top - MARGIN.bottom;
  scale = zoom * Math.min(availW / w, availH / h);
  originX = MARGIN.left + availW / 2 - ((Math.max(...xs) + Math.min(...xs)) / 2) * scale;
  originY = MARGIN.top + availH / 2 + ((Math.max(...ys) + Math.min(...ys)) / 2) * scale;
}

// Catmull-Rom through the stations: one smooth curve that passes through every point
function smoothSegment(i) {
  const p = (k) => points[Math.min(points.length - 1, Math.max(0, k))];
  const out = [];
  const STEPS = 8;
  for (let s = 0; s <= STEPS; s += 1) {
    const u = s / STEPS;
    const c = [0, 1, 2].map((a) => {
      const [p0, p1, p2, p3] = [p(i - 1)[a], p(i)[a], p(i + 1)[a], p(i + 2)[a]];
      return 0.5 * (2 * p1 + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u + (-p0 + 3 * p1 - 3 * p2 + p3) * u ** 3);
    });
    out.push(toPixel(...c));
  }
  return out;
}

// Back-to-front order of the segments for the current view
function segmentItems() {
  return points
    .slice(0, -1)
    .map((p, i) => {
      const q = points[i + 1];
      const mid = viewOf((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, (p[2] + q[2]) / 2).away;
      return { value: [i, (speeds[i] + speeds[i + 1]) / 2, ...p], away: mid };
    })
    .sort((a, b) => b.away - a.away);
}

const lineStyle = (color, width) => ({ stroke: color, lineWidth: width, fill: "none", lineCap: "round", lineJoin: "round" });
const text3 = (str, x, y, opts) => ({
  type: "text",
  silent: true,
  style: { text: str, x, y, fill: t.inkSoft, fontSize: 14, align: "center", verticalAlign: "middle", ...opts },
});
const polyline = (pts, style) => ({ type: "polyline", silent: true, shape: { points: pts }, style });
const polygon = (pts, style) => ({ type: "polygon", silent: true, shape: { points: pts }, style });

// Beyond a tick tip, along the screen direction of the tick itself
function beyond(base, tip, px) {
  const a = toPixel(...base);
  const b = toPixel(...tip);
  const len = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1;
  return [b[0] + ((b[0] - a[0]) / len) * px, b[1] + ((b[1] - a[1]) / len) * px];
}

// Floor, the two walls behind the line, their grid, and the three axes
function sceneChildren() {
  const kids = [];
  const wallStyle = { fill: t.elevatedBg, opacity: 0.55, stroke: t.grid, lineWidth: 1.5 };
  const floorStyle = { fill: t.elevatedBg, opacity: 0.8, stroke: t.grid, lineWidth: 1.5 };
  const gridStyle = lineStyle(t.grid, 1.5);
  const walls = [
    { fixed: 0, value: 0, away: viewOf(0, centre[1], centre[2]).away },
    { fixed: 0, value: eMax, away: viewOf(eMax, centre[1], centre[2]).away },
    { fixed: 1, value: 0, away: viewOf(centre[0], 0, centre[2]).away },
    { fixed: 1, value: nMax, away: viewOf(centre[0], nMax, centre[2]).away },
  ]
    .sort((a, b) => b.away - a.away)
    .slice(0, 2);

  kids.push(polygon([[0, 0], [eMax, 0], [eMax, nMax], [0, nMax]].map(([e, n]) => toPixel(e, n, dMax)), floorStyle));
  eTicks.forEach((e) => kids.push(polyline([toPixel(e, 0, dMax), toPixel(e, nMax, dMax)], gridStyle)));
  nTicks.forEach((n) => kids.push(polyline([toPixel(0, n, dMax), toPixel(eMax, n, dMax)], gridStyle)));

  walls.forEach(({ fixed, value }) => {
    const at = (along, d) => (fixed === 0 ? toPixel(value, along, d) : toPixel(along, value, d));
    const span = fixed === 0 ? nMax : eMax;
    const alongTicks = fixed === 0 ? nTicks : eTicks;
    kids.push(polygon([at(0, 0), at(span, 0), at(span, dMax), at(0, dMax)], wallStyle));
    alongTicks.forEach((v) => kids.push(polyline([at(v, 0), at(v, dMax)], gridStyle)));
    dTicks.forEach((d) => kids.push(polyline([at(0, d), at(span, d)], gridStyle)));
  });

  // Axes sit on the two floor edges nearest the viewer and on the outer left vertical edge
  const front = [0, eMax]
    .flatMap((e) => [0, nMax].map((n) => ({ e, n, away: viewOf(e, n, dMax).away })))
    .sort((a, b) => a.away - b.away)[0];
  const outE = front.n === 0 ? -1 : 1;
  const outN = front.e === 0 ? -1 : 1;
  const eEdge = front.n + outE * AXIS_GAP;
  const nEdge = front.e + outN * AXIS_GAP;
  const axisStyle = lineStyle(t.inkSoft, 2.5);

  const eMid = eMax / 2;
  kids.push(polyline([toPixel(0, eEdge, dMax), toPixel(eMax, eEdge, dMax)], axisStyle));
  eTicks.forEach((e) => {
    kids.push(polyline([toPixel(e, eEdge, dMax), toPixel(e, eEdge + outE * TICK_LEN, dMax)], axisStyle));
    const [x, y] = beyond([e, eEdge, dMax], [e, eEdge + outE * TICK_LEN, dMax], 22);
    kids.push(text3(String(e), x, y));
  });
  const eTitle = beyond([eMid, eEdge, dMax], [eMid, eEdge + outE * TICK_LEN, dMax], 70);
  kids.push(text3(EAST, eTitle[0], eTitle[1], { fill: t.ink, fontSize: 17, fontWeight: "bold" }));

  const nMid = nMax / 2;
  kids.push(polyline([toPixel(nEdge, 0, dMax), toPixel(nEdge, nMax, dMax)], axisStyle));
  nTicks.forEach((n) => {
    kids.push(polyline([toPixel(nEdge, n, dMax), toPixel(nEdge + outN * TICK_LEN, n, dMax)], axisStyle));
    const [x, y] = beyond([nEdge, n, dMax], [nEdge + outN * TICK_LEN, n, dMax], 22);
    kids.push(text3(String(n), x, y));
  });
  const nTitle = beyond([nEdge, nMid, dMax], [nEdge + outN * TICK_LEN, nMid, dMax], 70);
  kids.push(text3(NORTH, nTitle[0], nTitle[1], { fill: t.ink, fontSize: 17, fontWeight: "bold" }));

  // Depth axis: the outer vertical edge that lies farthest left on screen
  const left = [0, eMax]
    .flatMap((e) => [0, nMax].map((n) => ({ e, n, sx: viewOf(e, n, 0).sx })))
    .sort((a, b) => a.sx - b.sx)[0];
  const dE = left.e + (left.e === 0 ? -1 : 1) * AXIS_GAP;
  const dN = left.n + (left.n === 0 ? -1 : 1) * AXIS_GAP;
  const dOut = [left.e === 0 ? -1 : 1, left.n === 0 ? -1 : 1];
  kids.push(polyline([toPixel(dE, dN, 0), toPixel(dE, dN, dMax)], axisStyle));
  dTicks.forEach((d) => {
    const tip = [dE + dOut[0] * TICK_LEN, dN + dOut[1] * TICK_LEN, d];
    kids.push(polyline([toPixel(dE, dN, d), toPixel(...tip)], axisStyle));
    const [x, y] = beyond([dE, dN, d], tip, 22);
    kids.push(text3(String(d), x, y));
  });
  const dTip = [dE + dOut[0] * TICK_LEN, dN + dOut[1] * TICK_LEN, dMax / 2];
  const dTitle = beyond([dE, dN, dMax / 2], dTip, 66);
  kids.push(text3(DEPTH, dTitle[0], dTitle[1], { fill: t.ink, fontSize: 17, fontWeight: "bold" }));

  // Colour key for the drilling speed, centred under the drawing
  const keyW = 460;
  const keyX = (size.width - keyW) / 2;
  const keyY = size.height - 78;
  kids.push(text3(SPEED, size.width / 2, keyY - 26, { fill: t.ink, fontSize: 17, fontWeight: "bold" }));
  kids.push({
    type: "rect",
    silent: true,
    shape: { x: keyX, y: keyY, width: keyW, height: 16 },
    style: {
      fill: { type: "linear", x: 0, y: 0, x2: 1, y2: 0, colorStops: t.seqMarks.map(([offset, color]) => ({ offset, color })) },
    },
  });
  [20, 30, 40, 50].forEach((v) => {
    const x = keyX + ((v - SPEED_MIN) / (SPEED_MAX - SPEED_MIN)) * keyW;
    kids.push(polyline([[x, keyY + 16], [x, keyY + 24]], lineStyle(t.inkSoft, 2)));
    kids.push(text3(String(v), x, keyY + 38));
  });
  return kids;
}

// "Start" and "End" markers, with their names placed to the side of the line
function markerChildren() {
  const kids = [];
  const pixels = points.map((p) => toPixel(...p));
  [
    ["Start", 0],
    ["End", points.length - 1],
  ].forEach(([name, i]) => {
    const [x, y] = pixels[i];
    kids.push({
      type: "circle",
      silent: true,
      shape: { cx: x, cy: y, r: 9 },
      style: { fill: t.pageBg, stroke: t.ink, lineWidth: 4 },
    });
    // name goes in the free direction: the one whose label centre lies farthest from the line
    const spots = Array.from({ length: 16 }, (_, k) => {
      const ang = (k / 16) * 2 * Math.PI;
      const lx = x + Math.cos(ang) * 62;
      const ly = y + Math.sin(ang) * 62;
      const clear = Math.min(...pixels.map(([px, py]) => Math.hypot(px - lx, (py - ly) * 1.6)));
      return { lx, ly, clear };
    }).sort((a, b) => b.clear - a.clear);
    kids.push(text3(name, spots[0].lx, spots[0].ly, { fill: t.ink, fontSize: 18, fontWeight: "bold" }));
  });
  return kids;
}

fitView();

const container = document.getElementById("container");
const chart = echarts.init(container);
const option = {
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: "Borehole Course · line-3d-trajectory · javascript · echarts · anyplot.ai",
    left: "center",
    top: 24,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: 500 },
  },
  tooltip: {
    trigger: "item",
    backgroundColor: t.elevatedBg,
    borderColor: t.grid,
    textStyle: { color: t.ink, fontSize: 15 },
    formatter: ({ value }) =>
      `<b>${SPEED}: ${Math.round(value[1])}</b><br>${EAST}: ${Math.round(value[2])}<br>${NORTH}: ${Math.round(value[3])}<br>${DEPTH}: ${Math.round(value[4])}`,
  },
  visualMap: {
    show: false,
    type: "continuous",
    seriesIndex: 1,
    dimension: 1,
    min: SPEED_MIN,
    max: SPEED_MAX,
    inRange: { color: speedRamp },
  },
  series: [
    {
      id: "scene",
      type: "custom",
      coordinateSystem: "none",
      silent: true,
      data: [[0]],
      renderItem: () => ({ type: "group", children: sceneChildren() }),
    },
    {
      id: "path",
      type: "custom",
      coordinateSystem: "none",
      name: "Borehole",
      data: segmentItems(),
      renderItem: (params, api) => {
        const i = api.value(0);
        return {
          type: "polyline",
          shape: { points: smoothSegment(i) },
          style: { ...lineStyle(api.visual("color"), 6), opacity: 1 },
        };
      },
    },
    {
      id: "marks",
      type: "custom",
      coordinateSystem: "none",
      silent: true,
      data: [[0]],
      renderItem: () => ({ type: "group", children: markerChildren() }),
    },
  ],
};
chart.setOption(option);
chart.on("finished", () => {
  window.__anyplotReady = true;
});

// Drag to rotate, wheel to zoom (HTML output only; the PNG is taken before any input)
let dragging = false;
let lastX = 0;
let lastY = 0;
let framePending = false;
container.style.cursor = "grab";

function redraw() {
  if (framePending) return;
  framePending = true;
  requestAnimationFrame(() => {
    framePending = false;
    fitView();
    option.series[1].data = segmentItems();
    chart.setOption(option, { notMerge: true });
  });
}

container.addEventListener("mousedown", (e) => {
  dragging = true;
  lastX = e.clientX;
  lastY = e.clientY;
  container.style.cursor = "grabbing";
});
window.addEventListener("mousemove", (e) => {
  if (!dragging) return;
  azimuth += (e.clientX - lastX) * 0.006;
  elevation = Math.max(-1.45, Math.min(1.45, elevation + (e.clientY - lastY) * 0.006));
  lastX = e.clientX;
  lastY = e.clientY;
  redraw();
});
window.addEventListener("mouseup", () => {
  dragging = false;
  container.style.cursor = "grab";
});
container.addEventListener(
  "wheel",
  (e) => {
    e.preventDefault();
    zoom = Math.max(0.5, Math.min(4, zoom * Math.exp(-e.deltaY * 0.001)));
    redraw();
  },
  { passive: false }
);
