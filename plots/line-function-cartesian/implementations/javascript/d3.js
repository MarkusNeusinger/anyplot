// anyplot.ai
// line-function-cartesian: Function Graph on a Cartesian Plane with Key Points and Asymptotes
// Library: d3 7.9.2 | JavaScript 22.24.0
// Quality: pending | Created: 2026-12-24
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 84, right: 70, bottom: 40, left: 40 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;
const BRAND = t.palette[0]; // Imprint palette position 1, the single curve

// Constants
// f(x) = ln|x² − A|: vertical asymptotes at x = ±√A, where each piece runs off the bottom edge
const A = 4;
const f = (v) => Math.log(Math.abs(v * v - A));
const XLIM = [-5.2, 5.2];
const YLIM = [-1.25, 3.6];
const ASYMPTOTES = [-Math.sqrt(A), Math.sqrt(A)];
const ROOT = "root";
const INTERCEPT = "y-intercept";
const MAXIMUM = "local maximum";

// Columns: set these to your data's column names
const SEGMENT = "Segment"; // role: segment
const X = "x"; // role: x
const Y = "y"; // role: y
const POINT = "Point"; // role: point

// Data: replace this block with your own records, one object per row
const SAMPLES = 300;
const NEAR = d3.range(40).map((k) => 1e-6 * Math.pow(10, (4 * k) / 39)); // distances from an asymptote
const round = (v) => Math.round(v * 1e9) / 1e9;
const edges = [XLIM[0], ...ASYMPTOTES, XLIM[1]];
const data = edges.slice(1).flatMap((hi, i) => {
  const lo = edges[i];
  const loAsym = i > 0;
  const hiAsym = i < edges.length - 2;
  const keys = new Map();
  const add = (v, name) => {
    if (v < lo - 1e-9 || v > hi + 1e-9) return;
    keys.set(round(v), [...(keys.get(round(v)) || []), name]);
  };
  for (const c of [A - 1, A + 1]) if (c > 0) for (const s of [-1, 1]) add(s * Math.sqrt(c), ROOT); // |c − A| = 1
  add(0, INTERCEPT);
  add(0, MAXIMUM); // f'(x) = 2x / (x² − A) is zero at x = 0, where the middle arch peaks
  const grid = d3.range(SAMPLES + 1).map((k) => lo + ((hi - lo) * k) / SAMPLES);
  const near = [...(loAsym ? NEAR.map((d) => lo + d) : []), ...(hiAsym ? NEAR.map((d) => hi - d) : [])];
  const inside = (v) => (loAsym ? v > lo + 1e-9 : true) && (hiAsym ? v < hi - 1e-9 : true);
  const xs = [...new Set([...[...grid, ...near].filter(inside).map(round), ...keys.keys()])].sort((u, v) => u - v);
  return xs.map((v) => ({
    [SEGMENT]: i + 1,
    [X]: v,
    [Y]: keys.get(v)?.includes(ROOT) ? 0 : f(v),
    [POINT]: keys.has(v) ? keys.get(v).join(", ") : null,
  }));
});

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[X] != null && d[Y] != null);
const segments = d3.groups(rows, (d) => d[SEGMENT]).map(([, r]) => r.sort((u, v) => u[X] - v[X]));
const x = d3.scaleLinear().domain(d3.extent(rows, (d) => d[X])).range([0, iw]);
const y = d3.scaleLinear().domain(YLIM).range([ih, 0]);
const ox = x(0);
const oy = y(0);

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height)
  .style("font-family", "Inter, 'Helvetica Neue', Arial, sans-serif");
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// Arrowhead for the positive ends of both axes; the clip keeps the curve inside the plot area
const defs = svg.append("defs");
defs.append("marker").attr("id", "arrow").attr("viewBox", "0 0 12 12")
  .attr("refX", 10).attr("refY", 6).attr("markerWidth", 12).attr("markerHeight", 12)
  .attr("markerUnits", "userSpaceOnUse").attr("orient", "auto")
  .append("path").attr("d", "M0,0 L12,6 L0,12 L3,6 Z").attr("fill", t.ink);
defs.append("clipPath").attr("id", "plot-area").append("rect").attr("width", iw).attr("height", ih);

// Light grid
const xTicks = x.ticks(10).filter((v) => v !== 0 && !ASYMPTOTES.some((a) => Math.abs(a - v) < 1e-9));
const yTicks = y.ticks(5).filter((v) => v !== 0);
const grid = g.append("g");
grid.selectAll(".gx").data(x.ticks(10).filter((v) => v !== 0)).join("line").attr("x1", x).attr("x2", x).attr("y1", 0).attr("y2", ih)
  .attr("stroke", t.grid).attr("stroke-width", 1);
grid.selectAll(".gy").data(yTicks).join("line").attr("y1", y).attr("y2", y).attr("x1", 0).attr("x2", iw)
  .attr("stroke", t.grid).attr("stroke-width", 1);

// Axes through the origin, each across the whole plot area
g.append("line").attr("x1", 0).attr("x2", iw).attr("y1", oy).attr("y2", oy)
  .attr("stroke", t.ink).attr("stroke-width", 2).attr("marker-end", "url(#arrow)");
g.append("line").attr("x1", ox).attr("x2", ox).attr("y1", ih).attr("y2", 0)
  .attr("stroke", t.ink).attr("stroke-width", 2).attr("marker-end", "url(#arrow)");
const ticks = g.append("g");
ticks.selectAll(".tx").data(xTicks).join("line").attr("x1", x).attr("x2", x).attr("y1", oy - 5).attr("y2", oy + 5)
  .attr("stroke", t.ink).attr("stroke-width", 1.5);
ticks.selectAll(".ty").data(yTicks).join("line").attr("y1", y).attr("y2", y).attr("x1", ox - 5).attr("x2", ox + 5)
  .attr("stroke", t.ink).attr("stroke-width", 1.5);
const fmtTick = d3.format("~g");
const minus = (s) => s.replace("-", "−");
const xLabels = g.append("g").selectAll("text").data(xTicks).join("text")
  .attr("x", x).attr("y", oy + 26).attr("text-anchor", "middle")
  .attr("fill", t.inkSoft).style("font-size", "15px").text((v) => minus(fmtTick(v)));
const yLabels = g.append("g").selectAll("text").data(yTicks).join("text")
  .attr("x", ox - 12).attr("y", y).attr("dy", "0.35em").attr("text-anchor", "end")
  .attr("fill", t.inkSoft).style("font-size", "15px").text((v) => minus(fmtTick(v)));
g.append("text").attr("x", ox - 10).attr("y", oy + 24).attr("text-anchor", "end")
  .attr("fill", t.inkSoft).style("font-size", "15px").text("0");

// Axis names beside the arrowheads
const xName = g.append("text").attr("x", iw + 18).attr("y", oy).attr("dy", "0.35em")
  .attr("fill", t.ink).style("font-size", "19px").style("font-style", "italic").style("font-weight", "500").text(X);
const yName = g.append("text").attr("x", ox + 16).attr("y", 6).attr("dy", "0.35em")
  .attr("fill", t.ink).style("font-size", "19px").style("font-style", "italic").style("font-weight", "500").text(Y);

// Asymptotes: dashed, lighter than the curve, each labeled with its equation at the top
g.append("g").selectAll("line").data(ASYMPTOTES).join("line")
  .attr("x1", (a) => x(a)).attr("x2", (a) => x(a)).attr("y1", 0).attr("y2", ih)
  .attr("stroke", t.inkSoft).attr("stroke-opacity", 0.75).attr("stroke-width", 2.5).attr("stroke-dasharray", "12 9");
const asymLabels = g.append("g").selectAll("text").data(ASYMPTOTES).join("text")
  .attr("x", (a) => x(a) + (a < 0 ? -12 : 12)).attr("y", y(YLIM[1] - 0.3))
  .attr("text-anchor", (a) => (a < 0 ? "end" : "start")).attr("fill", t.inkSoft).style("font-size", "17px")
  .attr("paint-order", "stroke").attr("stroke", t.pageBg).attr("stroke-width", 5).attr("stroke-linejoin", "round")
  .text((a) => `x = ${minus(String(Math.round(a * 100) / 100))}`);

// Curve: each segment its own line, never joined across an asymptote, clipped at the plot edge
const line = d3.line().x((d) => x(d[X])).y((d) => y(d[Y]));
g.append("g").attr("clip-path", "url(#plot-area)").selectAll("path").data(segments).join("path").attr("d", line)
  .attr("fill", "none").attr("stroke", BRAND).attr("stroke-width", 4)
  .attr("stroke-linejoin", "round").attr("stroke-linecap", "round");

// Key points: filled markers on top of the axes
const fmtNum = (v) => {
  const a = Math.abs(v);
  if (Math.abs(v - Math.round(v)) < 1e-9) return minus(String(Math.round(v)));
  const s = a < 0.01 ? v.toPrecision(2) : String(Math.round(v * 100) / 100);
  return minus(s);
};
const keyRows = rows.filter((d) => d[POINT] != null);
g.append("g").selectAll("circle").data(keyRows).join("circle")
  .attr("cx", (d) => x(d[X])).attr("cy", (d) => y(d[Y])).attr("r", 8)
  .attr("fill", BRAND).attr("stroke", t.pageBg).attr("stroke-width", 2);

// Label side from the point's role: a maximum's label goes right of the y axis above the curve,
// a root's label below the tick labels on a leader, on the side away from the nearest asymptote
const placed = keyRows.map((d) => {
  const names = d[POINT].split(", ");
  const nameText = names.length > 1 ? `${names.slice(0, -1).join(", ")} and ${names.at(-1)}` : names[0];
  const coords = `(${fmtNum(d[X])}, ${fmtNum(d[Y])})`;
  const nearest = d3.least(ASYMPTOTES, (a) => Math.abs(a - d[X]));
  if (names.includes(MAXIMUM)) return { d, lines: [nameText, coords], dx: 20, dy: -26, anchor: "start", leader: false };
  const away = d[X] > nearest ? 1 : -1;
  return { d, lines: [`${nameText} ${coords}`], dx: 6 * away, dy: 64, anchor: away > 0 ? "start" : "end", leader: true };
});
g.append("g").selectAll("line").data(placed.filter((p) => p.leader)).join("line")
  .attr("x1", (p) => x(p.d[X])).attr("x2", (p) => x(p.d[X]))
  .attr("y1", (p) => y(p.d[Y]) + 11).attr("y2", (p) => y(p.d[Y]) + p.dy - 18)
  .attr("stroke", t.inkSoft).attr("stroke-width", 1.5);
const pointLabels = g.append("g").selectAll("text").data(placed).join("text")
  .attr("x", (p) => x(p.d[X]) + p.dx).attr("y", (p) => y(p.d[Y]) + p.dy)
  .attr("text-anchor", (p) => p.anchor).attr("fill", t.ink).style("font-size", "16px")
  .attr("paint-order", "stroke").attr("stroke", t.pageBg).attr("stroke-width", 5).attr("stroke-linejoin", "round");
pointLabels.each(function (p) {
  const el = d3.select(this);
  p.lines.forEach((s, i) => el.append("tspan").attr("x", x(p.d[X]) + p.dx).attr("dy", i ? "1.3em" : `${-1.3 * (p.lines.length - 1)}em`).text(s));
});

// Formula once, in one line above the middle arch, right of the y axis
const formula = g.append("text").attr("x", ox + 16).attr("y", y(2.75)).attr("fill", t.ink).style("font-size", "21px");
formula.append("tspan").style("font-style", "italic").text("f(x) = ");
formula.append("tspan").text(`ln|x² − ${A}|`);

// Tick labels: move a label the curve runs through to the other side of its axis, drop it if
// both sides are taken or it meets a label or an axis name
const pts = rows.map((d) => [x(d[X]), y(d[Y])]);
const boxOf = (node) => node.getBBox();
const hits = (b, pad) => pts.some(([px, py]) => px >= b.x - pad && px <= b.x + b.width + pad && py >= b.y - pad && py <= b.y + b.height + pad);
const overlaps = (a, b) => a.x < b.x + b.width && b.x < a.x + a.width && a.y < b.y + b.height && b.y < a.y + a.height;
const blockers = [...pointLabels.nodes(), ...asymLabels.nodes(), xName.node(), yName.node(), formula.node()].map(boxOf);
xLabels.each(function () {
  const el = d3.select(this);
  if (hits(boxOf(this), 4)) el.attr("y", oy - 14);
  if (hits(boxOf(this), 4) || blockers.some((b) => overlaps(b, boxOf(this)))) el.remove();
});
yLabels.each(function () {
  const el = d3.select(this);
  if (hits(boxOf(this), 4)) el.attr("x", ox + 12).attr("text-anchor", "start");
  if (hits(boxOf(this), 4) || blockers.some((b) => overlaps(b, boxOf(this)))) el.remove();
});

// Title
svg.append("text").attr("x", width / 2).attr("y", 46).attr("text-anchor", "middle")
  .attr("fill", t.ink).style("font-size", "24px").style("font-weight", "600")
  .text("line-function-cartesian · javascript · d3 · anyplot.ai");
