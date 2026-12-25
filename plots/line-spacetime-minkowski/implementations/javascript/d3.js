// anyplot.ai
// line-spacetime-minkowski: Spacetime Diagram with Light Cone and Moving Observer (Minkowski Diagram)
// Library: d3 7.9.2 | JavaScript 22.24.0
// Quality: pending | Created: 2026-12-25
//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 96, right: 70, bottom: 84, left: 96 };
const BRAND = t.palette[0]; // Imprint position 1: reserved for the moving observer's frame
const LIGHT_COLOR = t.palette[3]; // Imprint ochre: the light lines

// Constants
const BETA = 0.5; // speed of the moving observer, v/c, in the positive x direction
const EVENT_KIND = "event";
const WORLDLINE_KIND = "worldline";
const SAME_TIME = 1e-6; // ct′ values closer than this count as simultaneous

// Columns: set these to your data's column names
const OBJECT = "Object"; // role: object
const KIND = "Kind"; // role: kind
const STEP = "Step"; // role: step
const POSITION = "Position x (light-years)"; // role: x
const TIME = "Time ct (light-years)"; // role: ct

// Data: replace this block with your own records, one object per row
const courierTimes = d3.range(-5, 9);
const data = [
  ...courierTimes.map((ct, i) => ({
    [OBJECT]: "Courier ship", [KIND]: "worldline", [STEP]: i + 1, [POSITION]: 0.5 * ct, [TIME]: ct,
  })),
  { [OBJECT]: "Outpost West", [KIND]: "worldline", [STEP]: 1, [POSITION]: -5, [TIME]: -5 },
  { [OBJECT]: "Outpost West", [KIND]: "worldline", [STEP]: 2, [POSITION]: -5, [TIME]: 8 },
  { [OBJECT]: "Outpost East", [KIND]: "worldline", [STEP]: 1, [POSITION]: 5, [TIME]: -5 },
  { [OBJECT]: "Outpost East", [KIND]: "worldline", [STEP]: 2, [POSITION]: 5, [TIME]: 8 },
  { [OBJECT]: "Flare West", [KIND]: "event", [STEP]: 1, [POSITION]: -5, [TIME]: -0.5 },
  { [OBJECT]: "Flare East", [KIND]: "event", [STEP]: 1, [POSITION]: 5, [TIME]: 4.5 },
  { [OBJECT]: "Relay ping", [KIND]: "event", [STEP]: 1, [POSITION]: -1, [TIME]: 5 },
];

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[POSITION] != null && d[TIME] != null);
const gamma = 1 / Math.sqrt(1 - BETA * BETA);
const toPrimed = (x, ct) => [gamma * (x - BETA * ct), gamma * (ct - BETA * x)];
const fmt = d3.format(".2~f");

// Equal scales on a square plot area, origin inside with room on every side
const side = Math.min(width - margin.left - margin.right, height - margin.top - margin.bottom);
const xExt = d3.extent([0, ...rows.map((d) => d[POSITION])]);
const ctExt = d3.extent([0, ...rows.map((d) => d[TIME])]);
const span = Math.max(xExt[1] - xExt[0], ctExt[1] - ctExt[0], 1) * 1.16;
const xMid = (xExt[0] + xExt[1]) / 2;
const ctMid = (ctExt[0] + ctExt[1]) / 2;
const xDom = [Math.min(xMid - span / 2, -0.12 * span), Math.max(xMid + span / 2, 0.12 * span)];
const ctDom = [Math.min(ctMid - span / 2, -0.12 * span), Math.max(ctMid + span / 2, 0.12 * span)];
const fullSpan = Math.max(xDom[1] - xDom[0], ctDom[1] - ctDom[0]);
xDom[1] = xDom[0] + fullSpan;
ctDom[1] = ctDom[0] + fullSpan;
const x = d3.scaleLinear().domain(xDom).range([0, side]);
const y = d3.scaleLinear().domain(ctDom).range([side, 0]);
const far = fullSpan * 4;

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height)
  .style("font-family", "Inter, 'Helvetica Neue', Arial, sans-serif");
const g = svg.append("g")
  .attr("transform", `translate(${margin.left + (width - margin.left - margin.right - side) / 2},${margin.top})`);
g.append("clipPath").attr("id", "plot-area").append("rect").attr("width", side).attr("height", side);
const plot = g.append("g").attr("clip-path", "url(#plot-area)");

// Light cone: future and past in one neutral tint, elsewhere unfilled
const cone = d3.line().x((p) => x(p[0])).y((p) => y(p[1]));
for (const sign of [1, -1]) {
  plot.append("path").attr("d", cone([[0, 0], [far, sign * far], [-far, sign * far]]) + "Z")
    .attr("fill", t.ink).attr("fill-opacity", 0.06);
}

// Tilted ticks (spacing grows by √((1+β²)/(1−β²)) on the page) and upright ticks share one step
const step = d3.tickStep(xDom[0], xDom[1], 8);
const inside = (px, pct) => px > xDom[0] && px < xDom[1] && pct > ctDom[0] && pct < ctDom[1];

// Upright axes through the origin in the neutral ink
const xAxis = g.append("g").attr("transform", `translate(0,${y(0)})`)
  .call(d3.axisBottom(x).tickValues(d3.range(Math.ceil(xDom[0] / step) * step, xDom[1], step).filter((v) => Math.abs(v) > 1e-9)).tickSize(8).tickFormat(d3.format("~g")));
const ctAxis = g.append("g").attr("transform", `translate(${x(0)},0)`)
  .call(d3.axisLeft(y).tickValues(d3.range(Math.ceil(ctDom[0] / step) * step, ctDom[1], step).filter((v) => Math.abs(v) > 1e-9)).tickSize(8).tickFormat(d3.format("~g")));
for (const ax of [xAxis, ctAxis]) {
  ax.select(".domain").attr("stroke", t.ink).attr("stroke-width", 1.6);
  ax.selectAll(".tick line").attr("stroke", t.ink).attr("stroke-width", 1.4);
  ax.selectAll(".tick text").attr("fill", t.inkSoft).style("font-size", "15px");
}
g.append("text").attr("x", side - 6).attr("y", y(0) - 12).attr("text-anchor", "end")
  .attr("fill", t.ink).style("font-size", "20px").style("font-style", "italic").text("x");
g.append("text").attr("x", x(0) - 14).attr("y", 22).attr("text-anchor", "end")
  .attr("fill", t.ink).style("font-size", "20px").style("font-style", "italic").text("ct");

// Light lines x = ct and x = −ct
for (const sign of [1, -1]) {
  plot.append("line").attr("x1", x(-far)).attr("y1", y(-sign * far)).attr("x2", x(far)).attr("y2", y(sign * far))
    .attr("stroke", LIGHT_COLOR).attr("stroke-width", 3).attr("stroke-dasharray", "14 8");
}
const lightAt = Math.min(xDom[1], ctDom[1]) * 0.9;
g.append("text").attr("transform", `translate(${x(lightAt) - 9},${y(lightAt) - 9}) rotate(-45)`)
  .attr("text-anchor", "end").attr("fill", LIGHT_COLOR).style("font-size", "17px").style("font-weight", "600")
  .text("light: x = ct");

// Region labels
const regionLabel = (px, pct, text) => g.append("text").attr("x", x(px)).attr("y", y(pct))
  .attr("text-anchor", "middle").attr("fill", t.inkSoft).style("font-size", "19px")
  .style("letter-spacing", "0.2em").style("font-weight", "600").text(text);
regionLabel(0.2 * ctDom[1], 0.86 * ctDom[1], "FUTURE");
regionLabel(-0.32 * ctDom[0], 0.84 * ctDom[0], "PAST");
regionLabel(0.84 * xDom[0], 0.25 * ctDom[1], "ELSEWHERE");

// Tilted axes: ct′ is the line x = β·ct, x′ is the line ct = β·x
const exitAt = (dx, dct) => Math.min(dx > 0 ? xDom[1] / dx : Infinity, dct > 0 ? ctDom[1] / dct : Infinity);
const tiltedAxes = [
  { name: "x′", dir: [1, BETA], unit: (k) => [gamma * k, gamma * BETA * k], normal: [-BETA, 1] },
  { name: "ct′", dir: [BETA, 1], unit: (k) => [gamma * BETA * k, gamma * k], normal: [1, -BETA] },
];
for (const axis of tiltedAxes) {
  const [dx, dct] = axis.dir;
  plot.append("line").attr("x1", x(-far * dx)).attr("y1", y(-far * dct)).attr("x2", x(far * dx)).attr("y2", y(far * dct))
    .attr("stroke", BRAND).attr("stroke-width", 2);
  const len = Math.hypot(...axis.normal);
  const [nx, ny] = [axis.normal[0] / len, -axis.normal[1] / len]; // page-space normal (y flipped)
  const ticks = d3.range(-40, 41).map((k) => k * step).filter((k) => Math.abs(k) > 1e-9 && inside(...axis.unit(k)));
  for (const k of ticks) {
    const [px, py] = [x(axis.unit(k)[0]), y(axis.unit(k)[1])];
    g.append("line").attr("x1", px - nx * 7).attr("y1", py - ny * 7).attr("x2", px + nx * 7).attr("y2", py + ny * 7)
      .attr("stroke", BRAND).attr("stroke-width", 2);
    g.append("text").attr("x", px + nx * 22).attr("y", py + ny * 22 + 5).attr("text-anchor", "middle")
      .attr("fill", BRAND).style("font-size", "15px").style("font-weight", "600").text(d3.format("~g")(k));
  }
  const end = exitAt(dx, dct) * 0.97;
  g.append("text").attr("x", x(end * dx) + nx * 26).attr("y", y(end * dct) + ny * 26 + 7).attr("text-anchor", "middle")
    .attr("fill", BRAND).style("font-size", "22px").style("font-style", "italic").style("font-weight", "700").text(axis.name);
}
const ctEnd = exitAt(BETA, 1) * 0.97;
g.append("text").attr("x", x(ctEnd * BETA) + 26).attr("y", y(ctEnd) + 40)
  .attr("fill", BRAND).style("font-size", "19px").style("font-weight", "700").text(`v = ${fmt(BETA)}c`);

// Worldlines in step order; the one on x = β·ct is the moving observer (brand green, thicker than its axis)
const worldlines = d3.groups(rows.filter((d) => d[KIND] === WORLDLINE_KIND), (d) => d[OBJECT])
  .map(([name, pts]) => [name, pts.slice().sort((a, b) => a[STEP] - b[STEP])]);
const isObserver = (pts) => pts.every((d) => Math.abs(d[POSITION] - BETA * d[TIME]) < 1e-6 * fullSpan);
const others = worldlines.filter(([, pts]) => !isObserver(pts)).map(([name]) => name);
const lineColor = (name, pts) => (isObserver(pts) ? BRAND : t.palette[[1, 2, 4, 5, 6, 7][others.indexOf(name)]]);
const path = d3.line().x((d) => x(d[POSITION])).y((d) => y(d[TIME]));
for (const [name, pts] of worldlines) {
  const color = lineColor(name, pts);
  plot.append("path").attr("d", path(pts)).attr("fill", "none").attr("stroke", color)
    .attr("stroke-width", isObserver(pts) ? 6 : 4.5).attr("stroke-linecap", "round");
  const [first, last] = [pts[0], pts[pts.length - 1]];
  const angle = (Math.atan2(y(last[TIME]) - y(first[TIME]), x(last[POSITION]) - x(first[POSITION])) * 180) / Math.PI;
  const [lx, ly] = [x(first[POSITION]) * 0.1 + x(last[POSITION]) * 0.9, y(first[TIME]) * 0.1 + y(last[TIME]) * 0.9];
  g.append("text").attr("transform", `translate(${lx},${ly}) rotate(${angle}) translate(0,-14)`)
    .attr("text-anchor", "middle").attr("fill", color)
    .style("font-size", "17px").style("font-weight", "600").text(name);
}

// Events, their coordinates for the moving observer, and simultaneity for that observer
const events = rows.filter((d) => d[KIND] === EVENT_KIND)
  .map((d) => ({ name: d[OBJECT], x: d[POSITION], ct: d[TIME], primed: toPrimed(d[POSITION], d[TIME]) }));
const sameTime = d3.groups(events, (e) => Math.round(e.primed[1] / SAME_TIME)).map(([, es]) => es).filter((es) => es.length > 1);
for (const group of sameTime) {
  const e0 = group[0];
  plot.append("line")
    .attr("x1", x(e0.x - far)).attr("y1", y(e0.ct - BETA * far)).attr("x2", x(e0.x + far)).attr("y2", y(e0.ct + BETA * far))
    .attr("stroke", BRAND).attr("stroke-width", 2.2).attr("stroke-opacity", 0.75);
  const lx = d3.max(group, (e) => e.x) + 0.02 * fullSpan; // right of the last event, clear of the axes
  g.append("text").attr("transform", `translate(${x(lx)},${y(e0.ct + BETA * (lx - e0.x)) - 10}) rotate(${(-Math.atan(BETA) * 180) / Math.PI})`)
    .attr("fill", BRAND).style("font-size", "15px").style("font-weight", "600")
    .text(`simultaneous: ct′ = ${fmt(e0.primed[1])}`);
}

// Projection event: the first one off all four axes and alone on its line of simultaneity
const offAxes = (e) => [e.x, e.ct, ...e.primed].every((v) => Math.abs(v) > 1e-6 * fullSpan);
const grouped = new Set(sameTime.flat());
const focus = events.find((e) => offAxes(e) && !grouped.has(e)) ?? events.find(offAxes);
if (focus) {
  const [xp, ctp] = focus.primed;
  const dashed = (x2, ct2, color) => g.append("line").attr("x1", x(focus.x)).attr("y1", y(focus.ct))
    .attr("x2", x(x2)).attr("y2", y(ct2)).attr("stroke", color).attr("stroke-width", 2.2).attr("stroke-dasharray", "8 6");
  dashed(focus.x, 0, t.inkSoft);
  dashed(0, focus.ct, t.inkSoft);
  dashed(gamma * BETA * ctp, gamma * ctp, BRAND); // parallel to x′, ends on ct′ at the event's ct′
  dashed(gamma * xp, gamma * BETA * xp, BRAND); // parallel to ct′, ends on x′ at the event's x′
  for (const [px, pct] of [[gamma * BETA * ctp, gamma * ctp], [gamma * xp, gamma * BETA * xp]]) {
    g.append("circle").attr("cx", x(px)).attr("cy", y(pct)).attr("r", 5).attr("fill", BRAND);
  }
}

// Event markers and labels
for (const e of events) {
  g.append("circle").attr("cx", x(e.x)).attr("cy", y(e.ct)).attr("r", 10)
    .attr("fill", t.ink).attr("stroke", t.pageBg).attr("stroke-width", 2.5);
  const right = e.x > BETA * e.ct; // label on the side away from the ct′ axis
  // A west event on a simultaneity line sits mid-way between that line and the x′ axis, to its left
  const inBand = grouped.has(e) && !right && e.ct - BETA * e.x > 0;
  const labelY = inBand ? y(e.ct - 0.6 * (e.ct - BETA * e.x)) + 5 : y(e.ct) + (e === focus ? -50 : 34);
  const label = g.append("text").attr("x", x(e.x) + (right ? 18 : -18)).attr("y", labelY)
    .attr("text-anchor", right ? "start" : "end").style("font-size", "17px");
  label.append("tspan").attr("fill", t.ink).style("font-weight", "700").text(e.name);
  if (e === focus) {
    label.append("tspan").attr("x", label.attr("x")).attr("dy", 22).attr("fill", t.ink)
      .text(`(x, ct) = (${fmt(e.x)}, ${fmt(e.ct)})`);
    label.append("tspan").attr("x", label.attr("x")).attr("dy", 22).attr("fill", BRAND).style("font-weight", "600")
      .text(`(x′, ct′) = (${fmt(e.primed[0])}, ${fmt(e.primed[1])})`);
  }
}

// Axis titles and title
g.append("text").attr("x", side / 2).attr("y", side + 58).attr("text-anchor", "middle")
  .attr("fill", t.ink).style("font-size", "18px").text(POSITION);
g.append("text").attr("transform", "rotate(-90)").attr("x", -side / 2).attr("y", -62).attr("text-anchor", "middle")
  .attr("fill", t.ink).style("font-size", "18px").text(TIME);
svg.append("text").attr("x", width / 2).attr("y", 52).attr("text-anchor", "middle")
  .attr("fill", t.ink).style("font-size", "22px").style("font-weight", "600")
  .text("line-spacetime-minkowski · javascript · d3 · anyplot.ai");

// A page-coloured halo keeps every label readable where it crosses a line
svg.selectAll("text").attr("stroke", t.pageBg).attr("stroke-width", 5)
  .attr("stroke-linejoin", "round").attr("paint-order", "stroke");
