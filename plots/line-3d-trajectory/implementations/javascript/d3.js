// anyplot.ai
// line-3d-trajectory: 3D Line Plot for Trajectory Visualization
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 100, right: 200, bottom: 40, left: 40 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;
const cx0 = margin.left + iw / 2;
const cy0 = margin.top + ih / 2;

// Columns: set these to your data's column names
const X = "East of the hive (m)"; // role: x
const Y = "North of the hive (m)"; // role: y
const Z = "Height (m)"; // role: z
const TIME = "Flight time (s)"; // role: color

// Data: a bee's search flight, five widening loops to different sides of the hive and then
// down to the flowers (deterministic, in memory); replace this block with your own records,
// one object per trajectory point in path order
const data = (() => {
  const DURATION = 34;
  const N_POINTS = 680;
  const Z_RANGE = [0.4, 6.4];
  const loops = [
    { angle: 0.35, reach: 3.6 },
    { angle: 2.45, reach: 5.6 },
    { angle: 4.3, reach: 7.6 },
    { angle: 1.35, reach: 9.4 },
    { angle: 3.5, reach: 10.6 },
  ];
  const lerp = (a, b, s) => a.map((v, i) => v + (b[i] - v) * s);
  const knot = (a, b) => Math.hypot(...a.map((v, i) => v - b[i])) ** 0.5;
  // Waypoints: the hive, then each loop as an ellipse that passes the hive and reaches out
  const waypoints = [[0, 0, 1.4]];
  const LOOP_STEPS = 12;
  loops.forEach((lp, k) => {
    const ax = (1.12 * lp.reach) / 2;
    const bx = 0.5 * lp.reach;
    const centre = 0.44 * lp.reach;
    const first = k === 0 ? 1 : 0;
    const last = k === loops.length - 1 ? LOOP_STEPS - 2 : LOOP_STEPS;
    for (let j = first; j < last; j++) {
      const phi = Math.PI + (2 * Math.PI * j) / LOOP_STEPS;
      const u = centre + ax * Math.cos(phi);
      const v = bx * Math.sin(phi);
      const f = (k + j / LOOP_STEPS) / loops.length;
      const alt = 1.4 + 3.4 * f + 1.1 * Math.sin(2 * Math.PI * 5 * f + 0.4);
      waypoints.push([
        u * Math.cos(lp.angle) - v * Math.sin(lp.angle),
        u * Math.sin(lp.angle) + v * Math.cos(lp.angle),
        alt,
      ]);
    }
  });
  // Descent to the flowers: a short spiral down to the blossom
  const FLOWERS = [8.5, -6.5];
  const DESCENT_STEPS = 8;
  const from = waypoints[waypoints.length - 1];
  for (let j = 1; j <= DESCENT_STEPS; j++) {
    const f = j / DESCENT_STEPS;
    const phi = 2 * Math.PI * 1.1 * f;
    const spiral = 0.5 * Math.sin(Math.PI * f);
    waypoints.push([
      from[0] * (1 - f) + FLOWERS[0] * f + spiral * Math.cos(phi),
      from[1] * (1 - f) + FLOWERS[1] * f + spiral * Math.sin(phi),
      from[2] * (1 - f) ** 1.3,
    ]);
  }
  // Centripetal Catmull-Rom through the waypoints: one smooth curve, no corners
  const dense = [];
  const PER_SEGMENT = 40;
  for (let i = 0; i < waypoints.length - 1; i++) {
    const p1 = waypoints[i];
    const p2 = waypoints[i + 1];
    const p0 = i > 0 ? waypoints[i - 1] : p1.map((v, c) => 2 * v - p2[c]);
    const p3 = i < waypoints.length - 2 ? waypoints[i + 2] : p2.map((v, c) => 2 * v - p1[c]);
    const t1 = knot(p0, p1);
    const t2 = t1 + knot(p1, p2);
    const t3 = t2 + knot(p2, p3);
    for (let s = 0; s < PER_SEGMENT; s++) {
      const tt = t1 + ((t2 - t1) * s) / PER_SEGMENT;
      const a1 = lerp(p0, p1, tt / t1);
      const a2 = lerp(p1, p2, (tt - t1) / (t2 - t1));
      const a3 = lerp(p2, p3, (tt - t2) / (t3 - t2));
      const b1 = lerp(a1, a2, tt / t2);
      const b2 = lerp(a2, a3, (tt - t1) / (t3 - t1));
      dense.push(lerp(b1, b2, (tt - t1) / (t2 - t1)));
    }
  }
  dense.push(waypoints[waypoints.length - 1]);
  // Height from 0.4 m (at the flowers) to 6.4 m (the highest swing)
  const zLow = d3.min(dense, (p) => p[2]);
  const zHigh = d3.max(dense, (p) => p[2]);
  dense.forEach((p) => {
    p[2] = Z_RANGE[0] + ((p[2] - zLow) / (zHigh - zLow)) * (Z_RANGE[1] - Z_RANGE[0]);
  });
  // Speed along the path varies between about 2 and 5 m/s; the total time is fixed
  const arc = [0];
  for (let i = 1; i < dense.length; i++) arc.push(arc[i - 1] + Math.hypot(...dense[i].map((v, c) => v - dense[i - 1][c])));
  const pathLength = arc[arc.length - 1];
  const SPEED_SWING = 0.2;
  const shape = (s) => 1 + SPEED_SWING * Math.sin((2 * Math.PI * 7 * s) / pathLength + 0.8);
  const clock = [0];
  for (let i = 1; i < dense.length; i++) clock.push(clock[i - 1] + (arc[i] - arc[i - 1]) / shape((arc[i] + arc[i - 1]) / 2));
  const baseSpeed = clock[clock.length - 1] / DURATION;
  const elapsed = clock.map((c) => c / baseSpeed);
  // Resample at equal time steps
  const bisect = d3.bisector((e) => e).left;
  return d3.range(N_POINTS).map((i) => {
    const time = (DURATION * i) / (N_POINTS - 1);
    const j = Math.min(Math.max(bisect(elapsed, time), 1), dense.length - 1);
    const f = (time - elapsed[j - 1]) / (elapsed[j] - elapsed[j - 1] || 1);
    const p = lerp(dense[j - 1], dense[j], f);
    return { [X]: p[0], [Y]: p[1], [Z]: p[2], [TIME]: time };
  });
})();

// Plot: reads only data and the constants above
const points = data.map((d) => ({ x: d[X], y: d[Y], z: d[Z] }));
const timeExtent = d3.extent(data, (d) => d[TIME]);

// --- The box: whole metres around the path, one scale on all three axes (all are lengths)
const [xLo, xHi] = d3.extent(points, (p) => p.x).map((v, i) => (i ? Math.ceil(v) : Math.floor(v)));
const [yLo, yHi] = d3.extent(points, (p) => p.y).map((v, i) => (i ? Math.ceil(v) : Math.floor(v)));
const zLo = 0;
const zHi = Math.ceil(d3.max(points, (p) => p.z));
const xTicks = d3.ticks(xLo, xHi, 5);
const yTicks = d3.ticks(yLo, yHi, 5);
const zTicks = d3.ticks(zLo, zHi, 4).filter((v) => v > zLo);
const withEnds = (lo, hi, ticks) => [...new Set([lo, ...ticks, hi])];
const xc = (xLo + xHi) / 2;
const yc = (yLo + yHi) / 2;
const zc = (zLo + zHi) / 2;
const half = Math.max(xHi - xLo, yHi - yLo, zHi - zLo) / 2;

// --- 3D -> 2D projection: rotate (drag), zoom (wheel), then a mild perspective divide.
// Screen right is data east, screen up is height, depth is north (a right-handed view from the south).
const toUVW = (p) => ({ u: (p.x - xc) / half, v: (p.z - zc) / half, w: (p.y - yc) / half });
const view = { yaw: 0.6, pitch: -0.5, zoom: 1 };
const CAM_DIST = 5;

const toScreen = (p, { yaw, pitch }) => {
  const u1 = p.u * Math.cos(yaw) + p.w * Math.sin(yaw);
  const w1 = -p.u * Math.sin(yaw) + p.w * Math.cos(yaw);
  const v2 = p.v * Math.cos(pitch) - w1 * Math.sin(pitch);
  const w2 = p.v * Math.sin(pitch) + w1 * Math.cos(pitch);
  const k = CAM_DIST / (CAM_DIST + w2);
  return { sx: u1 * k, sy: -v2 * k, depth: w2 };
};

// Fit the box into the plot area for the current view and lay out the reference frame:
// floor and the two far walls, axes on the near floor edges, tick labels outside
let project;
let trajectoryPixels;
let scene;
function refit() {
  const cam = (p) => toScreen(toUVW(p), view);
  const boxCorners = d3.cross([xLo, xHi], [yLo, yHi], [zLo, zHi]).map(([x, y, z]) => ({ x, y, z }));
  const all = boxCorners.map(cam);
  const sxE = d3.extent(all, (p) => p.sx);
  const syE = d3.extent(all, (p) => p.sy);
  const scale = 0.8 * view.zoom * Math.min(iw / (sxE[1] - sxE[0] || 1), ih / (syE[1] - syE[0] || 1));
  const toPixel = (s) => ({
    x: cx0 + (s.sx - (sxE[0] + sxE[1]) / 2) * scale,
    y: cy0 + (s.sy - (syE[0] + syE[1]) / 2) * scale,
    depth: s.depth,
  });
  project = (p) => toPixel(cam(p));
  trajectoryPixels = points.map(project);

  const floorDepth = (x, y) => cam({ x, y, z: zLo }).depth;
  const yNear = floorDepth(xLo, yLo) + floorDepth(xHi, yLo) <= floorDepth(xLo, yHi) + floorDepth(xHi, yHi) ? yLo : yHi;
  const xNear = floorDepth(xLo, yLo) + floorDepth(xLo, yHi) <= floorDepth(xHi, yLo) + floorDepth(xHi, yHi) ? xLo : xHi;
  const xFar = xNear === xLo ? xHi : xLo;
  const yFar = yNear === yLo ? yHi : yLo;
  const [zx, zy] = d3.least(d3.cross([xLo, xHi], [yLo, yHi]), ([x, y]) => cam({ x, y, z: zLo }).sx);
  const gx = withEnds(xLo, xHi, xTicks);
  const gy = withEnds(yLo, yHi, yTicks);
  const gz = withEnds(zLo, zHi, zTicks);
  const floor = [
    ...gx.map((x) => [{ x, y: yLo, z: zLo }, { x, y: yHi, z: zLo }]),
    ...gy.map((y) => [{ x: xLo, y, z: zLo }, { x: xHi, y, z: zLo }]),
  ];
  const wallEast = [
    ...gy.map((y) => [{ x: xFar, y, z: zLo }, { x: xFar, y, z: zHi }]),
    ...gz.map((z) => [{ x: xFar, y: yLo, z }, { x: xFar, y: yHi, z }]),
  ];
  const wallNorth = [
    ...gx.map((x) => [{ x, y: yFar, z: zLo }, { x, y: yFar, z: zHi }]),
    ...gz.map((z) => [{ x: xLo, y: yFar, z }, { x: xHi, y: yFar, z }]),
  ];
  const axes = [
    { label: X, a: { x: xLo, y: yNear, z: zLo }, b: { x: xHi, y: yNear, z: zLo } },
    { label: Y, a: { x: xNear, y: yLo, z: zLo }, b: { x: xNear, y: yHi, z: zLo } },
    { label: Z, a: { x: zx, y: zy, z: zLo }, b: { x: zx, y: zy, z: zHi } },
  ];
  const atCorner = (p) => p.x === zx && p.y === zy;
  const ticks = [
    ...xTicks.map((val) => ({ val, p: { x: val, y: yNear, z: zLo } })),
    ...yTicks.map((val) => ({ val, p: { x: xNear, y: val, z: zLo } })),
    ...zTicks.map((val) => ({ val, p: { x: zx, y: zy, z: val } })),
  ].filter((d) => !(atCorner(d.p) && d.p.z === zLo));
  scene = { grid: [...floor, ...wallEast, ...wallNorth], axes, ticks };
}
refit();

// --- SVG mount: every layer is joined once, `updaters` re-set its attributes on rotate/zoom
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const updaters = [];

// Unit direction from the scene centre to a pixel, used to push labels outward
const outward = (p) => {
  const c = project({ x: xc, y: yc, z: zc });
  const len = Math.hypot(p.x - c.x, p.y - c.y) || 1;
  return { nx: (p.x - c.x) / len, ny: (p.y - c.y) / len };
};
const anchorFor = (nx) => (Math.abs(nx) < 0.35 ? "middle" : nx > 0 ? "start" : "end");

const gridLayer = svg.append("g").attr("stroke", t.grid).attr("stroke-width", 1.2);
updaters.push(() =>
  gridLayer
    .selectAll("line")
    .data(scene.grid)
    .join("line")
    .attr("x1", (d) => project(d[0]).x)
    .attr("y1", (d) => project(d[0]).y)
    .attr("x2", (d) => project(d[1]).x)
    .attr("y2", (d) => project(d[1]).y),
);

const axisLayer = svg.append("g").attr("stroke", t.inkSoft).attr("stroke-width", 2);
updaters.push(() =>
  axisLayer
    .selectAll("line")
    .data(scene.axes)
    .join("line")
    .attr("x1", (d) => project(d.a).x)
    .attr("y1", (d) => project(d.a).y)
    .attr("x2", (d) => project(d.b).x)
    .attr("y2", (d) => project(d.b).y),
);

// Tick labels sit outside the frame: pushed away from the scene centre, clear of the axis line
const tickLayer = svg.append("g");
updaters.push(() => {
  const groups = tickLayer
    .selectAll("g")
    .data(scene.ticks)
    .join((enter) => {
      const g = enter.append("g");
      g.append("circle").attr("r", 2.5).attr("fill", t.inkSoft);
      g.append("text").attr("fill", t.inkSoft).style("font-size", "15px");
      return g;
    });
  groups.each(function (d) {
    const p = project(d.p);
    const { nx, ny } = outward(p);
    d3.select(this).select("circle").attr("cx", p.x).attr("cy", p.y);
    d3.select(this)
      .select("text")
      .attr("x", p.x + nx * 17)
      .attr("y", p.y + ny * 17 + 5)
      .attr("text-anchor", anchorFor(nx))
      .text(d3.format(".0f")(d.val));
  });
});

const titleLayer = svg.append("g").attr("fill", t.ink).style("font-size", "20px").style("font-weight", "600");
updaters.push(() =>
  titleLayer
    .selectAll("text")
    .data(scene.axes)
    .join("text")
    .each(function (d) {
      const a = project(d.a);
      const b = project(d.b);
      const mid = { x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 };
      const { nx, ny } = outward(mid);
      d3.select(this)
        .attr("x", mid.x + nx * 66)
        .attr("y", mid.y + ny * 66 + 6)
        .attr("text-anchor", anchorFor(nx))
        .text(d.label);
    }),
);

// Trajectory: one opaque line, drawn as short cubic pieces whose tangents match their
// neighbours (Catmull-Rom), coloured by flight time; far pieces first so near ones cover them
const seqRamp = d3.scaleLinear().domain(t.seqMarks.map(([p]) => p)).range(t.seqMarks.map(([, c]) => c)).clamp(true);
const pieces = d3.range(points.length - 1).map((i) => ({ i, depth: 0 }));
const trajectory = svg
  .append("g")
  .attr("fill", "none")
  .attr("stroke-linecap", "round")
  .selectAll("path")
  .data(pieces)
  .join("path")
  .attr("stroke", (c) => seqRamp((data[c.i][TIME] + data[c.i + 1][TIME]) / 2 / timeExtent[1]));
updaters.push(() => {
  const at = (i) => trajectoryPixels[Math.min(Math.max(i, 0), trajectoryPixels.length - 1)];
  const depthExtent = d3.extent(trajectoryPixels, (p) => p.depth);
  const strokeWidth = d3.scaleLinear().domain(depthExtent).range([4.2, 2.6]);
  trajectory.each(function (c) {
    const p0 = at(c.i - 1);
    const p1 = at(c.i);
    const p2 = at(c.i + 1);
    const p3 = at(c.i + 2);
    c.depth = (p1.depth + p2.depth) / 2;
    const d = `M${p1.x},${p1.y}C${p1.x + (p2.x - p0.x) / 6},${p1.y + (p2.y - p0.y) / 6},${p2.x - (p3.x - p1.x) / 6},${p2.y - (p3.y - p1.y) / 6},${p2.x},${p2.y}`;
    d3.select(this).attr("d", d).attr("stroke-width", strokeWidth(c.depth));
  });
  trajectory.sort((a, b) => b.depth - a.depth);
});

// Start and end marks, named in the clearest free spot beside them
const ends = [
  { name: "Start", index: 0, fill: t.pageBg },
  { name: "End", index: points.length - 1, fill: t.ink },
];
const endMarks = svg
  .append("g")
  .selectAll("g")
  .data(ends)
  .join("g");
endMarks.append("line").attr("stroke", t.ink).attr("stroke-width", 1.5);
endMarks.append("circle").attr("r", 8).attr("stroke", t.ink).attr("stroke-width", 3).attr("fill", (d) => d.fill);
endMarks
  .append("text")
  .attr("fill", t.ink)
  .attr("text-anchor", "middle")
  .attr("paint-order", "stroke")
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 6)
  .style("font-size", "20px")
  .style("font-weight", "700")
  .text((d) => d.name);
const HALF_W = 32;
const HALF_H = 14;
const offsets = d3.cross(d3.range(16), [55, 85, 120]).map(([k, r]) => ({ dx: Math.cos((k * Math.PI) / 8) * r, dy: Math.sin((k * Math.PI) / 8) * r, r }));
updaters.push(() => {
  const obstacles = [...trajectoryPixels, ...tickLayer.selectAll("text").nodes().map((n) => ({ x: +n.getAttribute("x"), y: +n.getAttribute("y") })), ...titleLayer.selectAll("text").nodes().map((n) => ({ x: +n.getAttribute("x"), y: +n.getAttribute("y") }))];
  const placed = [];
  endMarks.each(function (d) {
    const a = trajectoryPixels[d.index];
    const clearance = (c) => d3.min(obstacles.concat(placed), (o) => Math.hypot(Math.max(Math.abs(o.x - c.x) - HALF_W, 0), Math.max(Math.abs(o.y - c.y) - HALF_H, 0)));
    const inside = (c) => c.x - HALF_W > margin.left && c.x + HALF_W < width - margin.right - 20 && c.y - HALF_H > margin.top - 40 && c.y + HALF_H < height - 12;
    const best = d3.greatest(
      offsets.map((o) => ({ x: a.x + o.dx, y: a.y + o.dy, r: o.r })).filter(inside),
      (c) => Math.min(clearance(c), 24) * 10 - c.r,
    );
    placed.push(best);
    const len = Math.hypot(best.x - a.x, best.y - a.y) || 1;
    const sel = d3.select(this);
    sel.select("circle").attr("cx", a.x).attr("cy", a.y);
    sel.select("line").attr("x1", a.x).attr("y1", a.y).attr("x2", best.x - ((best.x - a.x) / len) * 22).attr("y2", best.y - ((best.y - a.y) / len) * 22);
    sel.select("text").attr("x", best.x).attr("y", best.y + 7);
  });
});

const redraw = () => updaters.forEach((update) => update());
redraw();

// --- Hover: the nearest point of the path shows its flight time and position
const hoverMark = svg.append("circle").attr("r", 7).attr("fill", "none").attr("stroke", t.ink).attr("stroke-width", 3).style("display", "none");
const tip = svg.append("g").style("display", "none").style("pointer-events", "none");
const tipBox = tip.append("rect").attr("rx", 6).attr("fill", t.elevatedBg).attr("stroke", t.inkSoft).attr("stroke-width", 1);
const tipLines = tip.selectAll("text").data([TIME, X, Y, Z]).join("text").attr("fill", t.ink).style("font-size", "16px").attr("x", 12).attr("y", (_, i) => 24 + i * 22);
svg.on("pointermove", (event) => {
  const [mx, my] = d3.pointer(event, svg.node());
  const i = d3.leastIndex(trajectoryPixels, (p) => Math.hypot(p.x - mx, p.y - my));
  const p = trajectoryPixels[i];
  if (Math.hypot(p.x - mx, p.y - my) > 28) {
    hoverMark.style("display", "none");
    tip.style("display", "none");
    return;
  }
  hoverMark.style("display", null).attr("cx", p.x).attr("cy", p.y);
  tipLines.text((name) => `${name}: ${data[i][name].toFixed(1)}`);
  tipBox.attr("width", 290).attr("height", 100);
  tip
    .style("display", null)
    .attr("transform", `translate(${Math.min(p.x + 16, width - 300)},${Math.max(Math.min(p.y - 110, height - 110), 8)})`);
});

// --- Interaction: drag rotates, wheel zooms (both re-project the whole scene)
svg
  .style("cursor", "grab")
  .call(
    d3
      .drag()
      .on("start", () => svg.style("cursor", "grabbing"))
      .on("drag", (event) => {
        view.yaw += event.dx * 0.006;
        view.pitch = Math.max(-1.4, Math.min(-0.05, view.pitch - event.dy * 0.006));
        refit();
        redraw();
      })
      .on("end", () => svg.style("cursor", "grab")),
  )
  .call(
    d3
      .zoom()
      .scaleExtent([0.5, 6])
      .filter((event) => event.type === "wheel")
      .on("zoom", (event) => {
        view.zoom = event.transform.k;
        refit();
        redraw();
      }),
  );

// --- Colorbar: flight time along the path, with round ticks from a linear time scale
const barX = width - 170;
const barHeight = ih * 0.5;
const timeScale = d3.scaleLinear().domain(timeExtent).range([barHeight, 0]);
const legend = svg.append("g").attr("transform", `translate(${barX},${margin.top + 20})`);
const gradient = svg
  .append("defs")
  .append("linearGradient")
  .attr("id", "time-gradient")
  .attr("x1", "0")
  .attr("x2", "0")
  .attr("y1", "1")
  .attr("y2", "0");
gradient
  .selectAll("stop")
  .data(d3.range(0, 1.001, 0.1))
  .join("stop")
  .attr("offset", (d) => `${d * 100}%`)
  .attr("stop-color", (d) => seqRamp(d));
legend
  .append("rect")
  .attr("width", 16)
  .attr("height", barHeight)
  .attr("fill", "url(#time-gradient)")
  .attr("stroke", t.inkSoft)
  .attr("stroke-width", 1);
const timeAxis = legend
  .append("g")
  .attr("transform", "translate(16,0)")
  .call(d3.axisRight(timeScale).tickValues(d3.range(0, timeExtent[1] + 1, 10)).tickSize(5));
timeAxis.select(".domain").remove();
timeAxis.selectAll("line").attr("stroke", t.inkSoft);
timeAxis.selectAll("text").attr("fill", t.inkSoft).style("font-size", "15px");
legend.append("text").attr("x", 0).attr("y", -20).attr("fill", t.ink).style("font-size", "17px").style("font-weight", "600").text(TIME);

// --- Title
const TITLE = "Search Flight of a Bee · line-3d-trajectory · javascript · d3 · anyplot.ai";
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 44)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", `${Math.round(22 * Math.min(1, 67 / TITLE.length))}px`)
  .style("font-weight", "600")
  .text(TITLE);
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 72)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "15px")
  .text("Drag to rotate, scroll to zoom, hover the line for time and position");
