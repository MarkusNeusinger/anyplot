// anyplot.ai
// line-function-cartesian: Function Graph on a Cartesian Plane with Key Points and Asymptotes
// Library: d3 7.9.2 | JavaScript 22.24.0
// Quality: 87/100 | Created: 2026-12-24
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 84, right: 70, bottom: 40, left: 40 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;
const BRAND = t.palette[0]; // Imprint palette position 1, the single curve

// Constants
// Monthly profit of a machining line: one machine up to its capacity of 50 thousand parts,
// above that a second machine adds its fixed cost, so the profit jumps down at q = 50.
const PIECES = [
  { a: -0.04, b: 2.8, c: -19, from: 0, to: 50, closedFrom: true, closedTo: true },
  { a: -0.03, b: 4.2, c: -131, from: 50, to: 100, closedFrom: false, closedTo: true },
];
const profitAt = (p, q) => (p.a * q + p.b) * q + p.c;
const OPEN_END = "open end";
const FILLED_END = "filled end";
const MAXIMUM = "maximum";
const MINIMUM = "minimum";

// Columns: set these to your data's column names
const SEGMENT = "Segment"; // role: segment
const OUTPUT = "Output q (thousand parts/month)"; // role: x
const PROFIT = "Profit P (thousand USD/month)"; // role: y
const POINT = "Point"; // role: point

// Data: replace this block with your own records, one object per row
const SAMPLES = 400;
const data = PIECES.flatMap((p, i) => {
  const keys = new Map();
  const add = (q, name) => {
    if (q < p.from - 1e-9 || q > p.to + 1e-9) return;
    const k = Math.round(q * 1e6) / 1e6;
    keys.set(k, [...(keys.get(k) || []), name]);
  };
  if (p.from <= 0 && p.to >= 0) add(0, "y-intercept");
  const disc = p.b * p.b - 4 * p.a * p.c;
  if (disc >= 0) for (const s of [-1, 1]) add((-p.b + s * Math.sqrt(disc)) / (2 * p.a), "root");
  add(-p.b / (2 * p.a), p.a < 0 ? MAXIMUM : MINIMUM);
  if (i > 0) add(p.from, p.closedFrom ? FILLED_END : OPEN_END);
  if (i < PIECES.length - 1) add(p.to, p.closedTo ? FILLED_END : OPEN_END);
  const qs = d3.range(SAMPLES).map((k) => p.from + ((p.to - p.from) * k) / (SAMPLES - 1));
  const all = [...new Set([...qs.map((q) => Math.round(q * 1e6) / 1e6), ...keys.keys()])].sort((u, v) => u - v);
  return all.map((q) => ({
    [SEGMENT]: i + 1,
    [OUTPUT]: q,
    [PROFIT]: keys.get(q)?.includes("root") ? 0 : profitAt(p, q),
    [POINT]: keys.has(q) ? keys.get(q).join(", ") : null,
  }));
});

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[OUTPUT] != null && d[PROFIT] != null);
const segments = d3.groups(rows, (d) => d[SEGMENT]).map(([, r]) => r.sort((u, v) => u[OUTPUT] - v[OUTPUT]));
const [x0, x1] = d3.extent([0, ...rows.map((d) => d[OUTPUT])]);
const [y0, y1] = d3.extent([0, ...rows.map((d) => d[PROFIT])]);
const x = d3.scaleLinear().domain([x0 - 0.06 * (x1 - x0), x1 + 0.13 * (x1 - x0)]).range([0, iw]);
const y = d3.scaleLinear().domain([y0 - 0.16 * (y1 - y0), y1 + 0.3 * (y1 - y0)]).range([ih, 0]);
const ox = x(0);
const oy = y(0);

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height)
  .style("font-family", "Inter, 'Helvetica Neue', Arial, sans-serif");
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// Arrowhead for the positive ends of both axes
svg.append("defs").append("marker").attr("id", "arrow").attr("viewBox", "0 0 12 12")
  .attr("refX", 10).attr("refY", 6).attr("markerWidth", 12).attr("markerHeight", 12)
  .attr("markerUnits", "userSpaceOnUse").attr("orient", "auto")
  .append("path").attr("d", "M0,0 L12,6 L0,12 L3,6 Z").attr("fill", t.ink);

// Light grid
const xTicks = x.ticks(12).filter((v) => v !== 0);
const yTicks = y.ticks(10).filter((v) => v !== 0);
const grid = g.append("g");
grid.selectAll(".gx").data(xTicks).join("line").attr("x1", x).attr("x2", x).attr("y1", 0).attr("y2", ih)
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
// The x name goes in two lines (name, then unit) so it fits in the short space past the data
const xName = g.append("text").attr("y", oy + 50).attr("text-anchor", "end")
  .attr("fill", t.ink).style("font-size", "17px").style("font-weight", "500");
OUTPUT.split(/ (?=\()/).forEach((part, i) => {
  xName.append("tspan").attr("x", iw).attr("dy", i ? "1.25em" : 0).text(part);
});
const yName = g.append("text").attr("x", ox + 16).attr("y", 6).attr("dy", "0.35em")
  .attr("fill", t.ink).style("font-size", "17px").style("font-weight", "500").text(PROFIT);

// Curve: each segment its own line, never joined across the jump
const line = d3.line().x((d) => x(d[OUTPUT])).y((d) => y(d[PROFIT]));
g.append("g").selectAll("path").data(segments).join("path").attr("d", line)
  .attr("fill", "none").attr("stroke", BRAND).attr("stroke-width", 4)
  .attr("stroke-linejoin", "round").attr("stroke-linecap", "round");

// Key points: filled markers, one hollow ring for the end that does not belong to the graph
const fmtNum = (v) => {
  const a = Math.abs(v);
  if (Math.abs(v - Math.round(v)) < 1e-9) return minus(String(Math.round(v)));
  const s = a < 0.01 ? v.toPrecision(2) : String(Math.round(v * 100) / 100);
  return minus(s);
};
const keyRows = segments.flatMap((seg) => seg.map((d, k) => ({ d, k, seg })).filter((r) => r.d[POINT] != null));
const isOpen = (d) => d[POINT].includes(OPEN_END);
g.append("g").selectAll("circle").data(keyRows).join("circle")
  .attr("cx", (r) => x(r.d[OUTPUT])).attr("cy", (r) => y(r.d[PROFIT])).attr("r", 8)
  .attr("fill", (r) => (isOpen(r.d) ? t.pageBg : BRAND))
  .attr("stroke", (r) => (isOpen(r.d) ? BRAND : t.pageBg)).attr("stroke-width", (r) => (isOpen(r.d) ? 3.5 : 2));

// Label side from the curve's shape at the point: above a maximum, below a minimum,
// away from its own piece at a jump end, and off the rising or falling curve elsewhere
const placed = keyRows.map((r) => {
  const names = r.d[POINT].split(",").map((s) => s.trim()).filter((s) => s !== OPEN_END && s !== FILLED_END);
  const coords = `(${fmtNum(r.d[OUTPUT])}, ${fmtNum(r.d[PROFIT])})`;
  const nameText = names.length > 1 ? `${names.slice(0, -1).join(", ")} and ${names.at(-1)}` : names[0];
  const text = names.length ? `${nameText} ${coords}` : coords;
  const prev = r.seg[Math.max(r.k - 1, 0)];
  const next = r.seg[Math.min(r.k + 1, r.seg.length - 1)];
  const slope = (y(next[PROFIT]) - y(prev[PROFIT])) / (x(next[OUTPUT]) - x(prev[OUTPUT]) || 1);
  let dx = 0, dy = 0, anchor = "middle";
  if (names.includes(MAXIMUM)) dy = -24;
  else if (names.includes(MINIMUM)) dy = 36;
  else if (r.k === 0 && r.seg.length > 1 && isOpen(r.d)) { dx = -18; dy = 6; anchor = "end"; }
  else if (r.k === r.seg.length - 1 && r.seg.length > 1 && r.d[POINT].includes(FILLED_END)) { dx = 18; dy = 6; anchor = "start"; }
  else if (slope < 0) { dx = 16; dy = Math.abs(y(r.d[PROFIT]) - oy) < 2 ? 58 : 30; anchor = "start"; } // rising on screen: label lower right, below the tick labels on the x axis
  else { dx = 16; dy = -18; anchor = "start"; } // falling on screen: label upper right
  return { r, text, dx, dy, anchor };
});
const pointLabels = g.append("g").selectAll("text").data(placed).join("text")
  .attr("x", (p) => x(p.r.d[OUTPUT]) + p.dx).attr("y", (p) => y(p.r.d[PROFIT]) + p.dy)
  .attr("text-anchor", (p) => p.anchor).attr("fill", t.ink).style("font-size", "16px")
  .attr("paint-order", "stroke").attr("stroke", t.pageBg).attr("stroke-width", 5).attr("stroke-linejoin", "round")
  .text((p) => p.text);

// Formula once, in the top corner the curve stays furthest from
const formulaLines = PIECES.map((p, i) => {
  const term = (v, s) => `${v < 0 ? "−" : "+"} ${fmtNum(Math.abs(v))}${s}`;
  const first = `${p.a < 0 ? "−" : ""}${fmtNum(Math.abs(p.a))}q²`;
  const lo = `${fmtNum(p.from)} ${p.closedFrom || i === 0 ? "≤" : "<"} q`;
  const hi = `${p.closedTo || i === PIECES.length - 1 ? "≤" : "<"} ${fmtNum(p.to)}`;
  return `${first} ${term(p.b, "q")} ${term(p.c, "")}   for ${lo} ${hi}`;
});
const highIn = (a, b) => d3.min(rows.filter((d) => x(d[OUTPUT]) >= a && x(d[OUTPUT]) <= b), (d) => y.invert(0) - d[PROFIT]);
const rightFree = (highIn(iw * 0.6, iw) ?? Infinity) >= (highIn(0, iw * 0.4) ?? Infinity);
const formula = g.append("text").attr("x", rightFree ? iw - 10 : ox + 40).attr("y", 60)
  .attr("text-anchor", rightFree ? "end" : "start").attr("fill", t.ink).style("font-size", "19px");
formula.append("tspan").attr("x", rightFree ? iw - 10 : ox + 40).attr("dy", 0)
  .style("font-style", "italic").text("P(q) =");
formulaLines.forEach((s) => {
  formula.append("tspan").attr("x", rightFree ? iw - 10 : ox + 40).attr("dy", "1.45em").text(s);
});

// Tick labels: move a label the curve runs through to the other side of its axis, drop it if
// both sides are taken or it meets a point label or an axis name
const pts = rows.map((d) => [x(d[OUTPUT]), y(d[PROFIT])]);
const boxOf = (node) => node.getBBox();
const hits = (b, pad) => pts.some(([px, py]) => px >= b.x - pad && px <= b.x + b.width + pad && py >= b.y - pad && py <= b.y + b.height + pad);
const overlaps = (a, b) => a.x < b.x + b.width && b.x < a.x + a.width && a.y < b.y + b.height && b.y < a.y + a.height;
const blockers = [...pointLabels.nodes(), xName.node(), yName.node(), formula.node()].map(boxOf);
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
