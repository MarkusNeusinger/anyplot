// anyplot.ai
// line-3d-trajectory: 3D Line Plot for Trajectory Visualization
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 120, right: 170, bottom: 50, left: 60 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;
const cx0 = margin.left + iw / 2;
const cy0 = margin.top + ih / 2;

// Columns: set these to your data's column names
const X = "X (state)"; // role: x
const Y = "Y (state)"; // role: y
const Z = "Z (state)"; // role: z
const TIME = "Time (t)"; // role: color

// Data: Lorenz attractor integrated with RK4 (in-memory, deterministic); replace
// this block with your own records, one object per trajectory point in path order
const data = (() => {
  const SIGMA = 10;
  const RHO = 28;
  const BETA = 8 / 3;
  const SIM_DT = 0.005;
  const SIM_STEPS = 8000; // t = 0..40 — long enough to switch between both wings
  const DOWNSAMPLE = 5; // 1601 plotted points — within the spec's 100-2000 range
  const deriv = (p) => [SIGMA * (p[1] - p[0]), p[0] * (RHO - p[2]) - p[1], p[0] * p[1] - BETA * p[2]];
  const shift = (p, k, h) => p.map((v, j) => v + k[j] * h);
  const rows = [];
  let p = [1, 1, 1];
  for (let i = 0; i <= SIM_STEPS; i++) {
    if (i % DOWNSAMPLE === 0) rows.push({ [X]: p[0], [Y]: p[1], [Z]: p[2], [TIME]: i * SIM_DT });
    const k1 = deriv(p);
    const k2 = deriv(shift(p, k1, SIM_DT / 2));
    const k3 = deriv(shift(p, k2, SIM_DT / 2));
    const k4 = deriv(shift(p, k3, SIM_DT));
    p = p.map((v, j) => v + (SIM_DT / 6) * (k1[j] + 2 * k2[j] + 2 * k3[j] + k4[j]));
  }
  return rows;
})();

// Plot: reads only data and the constants above
const points = data.map((d) => ({ x: d[X], y: d[Y], z: d[Z] }));
const timeExtent = d3.extent(data, (d) => d[TIME]);

// --- 3D -> 2D projection: normalize, rotate (drag), zoom (wheel), then
// perspective-divide. "up" on screen is data z (classic Lorenz convention),
// "right" is data x, "depth" is data y.
const xExtent = d3.extent(points, (p) => p.x);
const yExtent = d3.extent(points, (p) => p.y);
const zExtent = d3.extent(points, (p) => p.z);
const xMid = (xExtent[0] + xExtent[1]) / 2;
const yMid = (yExtent[0] + yExtent[1]) / 2;
const zMid = (zExtent[0] + zExtent[1]) / 2;
const maxRange = Math.max(xExtent[1] - xExtent[0], yExtent[1] - yExtent[0], zExtent[1] - zExtent[0]) / 2 || 1;

const toUVW = (p) => ({ u: (p.x - xMid) / maxRange, v: (p.z - zMid) / maxRange, w: (p.y - yMid) / maxRange });

// Oblique start view: both wings open up, the loop planes are not edge-on
const view = { yaw: 0.95, pitch: 0.38, zoom: 1 };
const CAM_DIST = 3.4; // perspective camera distance, in normalized units

const toScreen = (p, { yaw, pitch }) => {
  const u1 = p.u * Math.cos(yaw) + p.w * Math.sin(yaw);
  const w1 = -p.u * Math.sin(yaw) + p.w * Math.cos(yaw);
  const v2 = p.v * Math.cos(pitch) - w1 * Math.sin(pitch);
  const w2 = p.v * Math.sin(pitch) + w1 * Math.cos(pitch);
  const k = CAM_DIST / (CAM_DIST + w2);
  return { sx: u1 * k, sy: -v2 * k, depth: w2 };
};

// Reference frame: the floor box of the data, with the three axes from one corner
const [uLo, uHi] = xExtent.map((v) => (v - xMid) / maxRange);
const [vLo, vHi] = zExtent.map((v) => (v - zMid) / maxRange);
const [wLo, wHi] = yExtent.map((v) => (v - yMid) / maxRange);
const origin = { u: uLo, v: vLo, w: wLo };
const frameCorners = [origin, { ...origin, u: uHi }, { ...origin, v: vHi }, { ...origin, w: wHi }];
const axisSpecs = [
  { key: "u", end: { ...origin, u: uHi }, extent: xExtent, mid: xMid, label: X },
  { key: "w", end: { ...origin, w: wHi }, extent: yExtent, mid: yMid, label: Y },
  { key: "v", end: { ...origin, v: vHi }, extent: zExtent, mid: zMid, label: Z },
];
const tickMarks = axisSpecs.flatMap((spec) =>
  d3
    .scaleLinear()
    .domain(spec.extent)
    .ticks(4)
    .filter((val) => (val - spec.extent[0]) / (spec.extent[1] - spec.extent[0]) > 0.25)
    .map((val) => ({ val, point: { ...origin, [spec.key]: (val - spec.mid) / maxRange } })),
);
const GRID_LINES = 6;
const floorSegments = d3.range(GRID_LINES + 1).flatMap((i) => {
  const u = uLo + ((uHi - uLo) * i) / GRID_LINES;
  const w = wLo + ((wHi - wLo) * i) / GRID_LINES;
  return [
    [{ ...origin, u }, { ...origin, u, w: wHi }],
    [{ ...origin, w }, { ...origin, w, u: uHi }],
  ];
});

// Fit trajectory + frame into the plot area for the current view; refit on every drag/zoom
let project;
let trajectoryPixels;
function refit() {
  const cam = (p) => toScreen(p, view);
  const raw = points.map((p) => cam(toUVW(p)));
  const all = raw.concat(frameCorners.map(cam));
  const sxE = d3.extent(all, (p) => p.sx);
  const syE = d3.extent(all, (p) => p.sy);
  const scale = 0.84 * view.zoom * Math.min(iw / (sxE[1] - sxE[0] || 1), ih / (syE[1] - syE[0] || 1));
  const toPixel = (s) => ({
    x: cx0 + (s.sx - (sxE[0] + sxE[1]) / 2) * scale,
    y: cy0 + (s.sy - (syE[0] + syE[1]) / 2) * scale,
    depth: s.depth,
  });
  project = (p) => toPixel(cam(p));
  trajectoryPixels = raw.map(toPixel);
}
refit();

// --- SVG mount: every layer is joined once, `updaters` re-set its attributes on rotate/zoom
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const updaters = [];

svg
  .append("g")
  .selectAll("line")
  .data(floorSegments)
  .join("line")
  .attr("stroke", t.grid)
  .attr("stroke-width", 1)
  .call((sel) =>
    updaters.push(() =>
      sel
        .attr("x1", (d) => project(d[0]).x)
        .attr("y1", (d) => project(d[0]).y)
        .attr("x2", (d) => project(d[1]).x)
        .attr("y2", (d) => project(d[1]).y),
    ),
  );

const axisLines = svg
  .append("g")
  .selectAll("line")
  .data(axisSpecs)
  .join("line")
  .attr("stroke", t.inkSoft)
  .attr("stroke-width", 2);
updaters.push(() =>
  axisLines
    .attr("x1", project(origin).x)
    .attr("y1", project(origin).y)
    .attr("x2", (d) => project(d.end).x)
    .attr("y2", (d) => project(d.end).y),
);

// Tick labels sit outside the frame: pushed away from the scene centre, clear of the axis line
const tickGroups = svg.append("g").selectAll("g").data(tickMarks).join("g");
tickGroups.append("circle").attr("r", 2.5).attr("fill", t.inkSoft);
tickGroups
  .append("text")
  .attr("fill", t.inkSoft)
  .style("font-size", "15px")
  .text((d) => d3.format(".0f")(d.val));
updaters.push(() => {
  const c = project({ u: 0, v: 0, w: 0 });
  tickGroups.each(function (d) {
    const p = project(d.point);
    const len = Math.hypot(p.x - c.x, p.y - c.y) || 1;
    const nx = (p.x - c.x) / len;
    const ny = (p.y - c.y) / len;
    d3.select(this).select("circle").attr("cx", p.x).attr("cy", p.y);
    d3.select(this)
      .select("text")
      .attr("x", p.x + nx * 16)
      .attr("y", p.y + ny * 16 + 5)
      .attr("text-anchor", Math.abs(nx) < 0.35 ? "middle" : nx > 0 ? "start" : "end");
  });
});

const axisTitles = svg
  .append("g")
  .selectAll("text")
  .data(axisSpecs)
  .join("text")
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "20px")
  .style("font-weight", "600")
  .text((d) => d.label);
updaters.push(() => {
  const p0 = project(origin);
  axisTitles.each(function (d) {
    const p1 = project(d.end);
    const len = Math.hypot(p1.x - p0.x, p1.y - p0.y) || 1;
    // the X title hangs below its axis end, where no strand passes
    const below = d.key === "u";
    d3.select(this)
      .attr("text-anchor", below ? "end" : "middle")
      .attr("x", below ? p1.x + 10 : p1.x + ((p1.x - p0.x) / len) * 50)
      .attr("y", below ? p1.y + 40 : p1.y + ((p1.y - p0.y) / len) * 50 + 6);
  });
});

// Trajectory: one continuous Catmull-Rom line cut into short time-coloured chunks,
// with stroke width and opacity scaled by camera depth (near bold, far faint)
const seqRamp = d3.scaleLinear().domain(t.seqMarks.map(([p]) => p)).range(t.seqMarks.map(([, c]) => c)).clamp(true);
const line = d3.line().x((p) => p.x).y((p) => p.y).curve(d3.curveCatmullRom.alpha(0.5));
const CHUNK = 8;
const chunks = d3.range(0, points.length - 1, CHUNK).map((start) => ({ start, end: Math.min(start + CHUNK, points.length - 1) }));
const trajectory = svg
  .append("g")
  .attr("fill", "none")
  .selectAll("path")
  .data(chunks)
  .join("path")
  .attr("stroke", (c) => seqRamp((c.start + c.end) / 2 / (points.length - 1)))
  .attr("stroke-linecap", "round")
  .attr("stroke-linejoin", "round");
updaters.push(() => {
  const depthExtent = d3.extent(trajectoryPixels, (p) => p.depth);
  const opacity = d3.scaleLinear().domain(depthExtent).range([1, 0.5]);
  const strokeWidth = d3.scaleLinear().domain(depthExtent).range([3.4, 1.8]);
  trajectory.each(function (c) {
    const pts = trajectoryPixels.slice(c.start, c.end + 1);
    const depth = d3.mean(pts, (p) => p.depth);
    d3.select(this).attr("d", line(pts)).attr("stroke-opacity", opacity(depth)).attr("stroke-width", strokeWidth(depth));
  });
});

const redraw = () => updaters.forEach((update) => update());
redraw();

// --- Interaction: drag rotates, wheel zooms (both re-project the whole scene)
svg
  .style("cursor", "grab")
  .call(
    d3
      .drag()
      .on("start", () => svg.style("cursor", "grabbing"))
      .on("drag", (event) => {
        view.yaw += event.dx * 0.006;
        view.pitch = Math.max(-1.4, Math.min(1.4, view.pitch - event.dy * 0.006));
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

// --- Colorbar: time along the trajectory, with round ticks from a linear time scale
const barX = width - margin.right + 40;
const barHeight = ih * 0.5;
const timeScale = d3.scaleLinear().domain(timeExtent).range([barHeight, 0]);
const legend = svg.append("g").attr("transform", `translate(${barX},${margin.top})`);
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
  .call(d3.axisRight(timeScale).tickValues(d3.range(timeExtent[0], timeExtent[1] + 1, 10)).tickSize(5));
timeAxis.select(".domain").remove();
timeAxis.selectAll("line").attr("stroke", t.inkSoft);
timeAxis.selectAll("text").attr("fill", t.inkSoft).style("font-size", "15px");
legend.append("text").attr("x", 0).attr("y", -20).attr("fill", t.ink).style("font-size", "17px").style("font-weight", "600").text(TIME);

// --- Title
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 50)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text("Lorenz Attractor · line-3d-trajectory · javascript · d3 · anyplot.ai");
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 78)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "15px")
  .text("Drag to rotate, scroll to zoom");
