// anyplot.ai
// line-supply-demand: Supply and Demand Diagram with Market Equilibrium and Surplus Areas
// Library: d3 7.9.2 | JavaScript 22.24.0
// Quality: 87/100 | Created: 2026-12-24
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const dark = window.ANYPLOT_THEME === "dark";
const margin = { top: 90, right: 290, bottom: 90, left: 100 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Columns: set these to your data's column names
const CURVE = "Curve"; // role: curve
const QUANTITY = "Quantity (thousand seats per month)"; // role: quantity
const PRICE = "Price (dollars per seat)"; // role: price

// Data: replace this block with your own records, one object per row
// A coastal whale-watching tour market: demand P = 90 − 1.8Q, supply P = 15 + 1.2Q,
// and the supply once new protection rules cap boat trips and raise operating costs
const curveSpecs = [
  { name: "Demand", p0: 90, slope: -1.8 },
  { name: "Supply", p0: 15, slope: 1.2 },
  { name: "Supply under protection rules", p0: 33, slope: 1.2 },
];
const data = curveSpecs.flatMap((c) =>
  d3.range(0, 40.25, 0.25).map((q) => ({ [CURVE]: c.name, [QUANTITY]: q, [PRICE]: c.p0 + c.slope * q })),
);

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[CURVE] != null && d[QUANTITY] != null && d[PRICE] != null);
const curves = Array.from(d3.group(rows, (d) => d[CURVE]), ([name, pts]) => {
  const sorted = pts.slice().sort((a, b) => a[QUANTITY] - b[QUANTITY]);
  return { name, pts: sorted, falling: sorted[sorted.length - 1][PRICE] < sorted[0][PRICE] };
});
const demand = curves.find((c) => c.falling);
const supply = curves.find((c) => !c.falling);
for (const c of curves) {
  c.color = c.falling ? t.palette[0] : t.palette[1];
  c.shifted = c !== demand && c !== supply;
}

// Linear interpolation of a curve's price at quantity q
const priceAt = (pts, q) => {
  const i = Math.min(Math.max(d3.bisector((d) => d[QUANTITY]).left(pts, q), 1), pts.length - 1);
  const a = pts[i - 1];
  const b = pts[i];
  const f = b[QUANTITY] === a[QUANTITY] ? 0 : (q - a[QUANTITY]) / (b[QUANTITY] - a[QUANTITY]);
  return a[PRICE] + f * (b[PRICE] - a[PRICE]);
};
// First crossing of two curves, interpolated between rows
const crossing = (a, b) => {
  const lo = b.pts[0][QUANTITY];
  const hi = b.pts[b.pts.length - 1][QUANTITY];
  const pts = a.pts.filter((d) => d[QUANTITY] >= lo && d[QUANTITY] <= hi);
  for (let i = 1; i < pts.length; i++) {
    const d0 = pts[i - 1][PRICE] - priceAt(b.pts, pts[i - 1][QUANTITY]);
    const d1 = pts[i][PRICE] - priceAt(b.pts, pts[i][QUANTITY]);
    if (d0 === 0 || d0 * d1 < 0) {
      const q = pts[i - 1][QUANTITY] + (d0 / (d0 - d1)) * (pts[i][QUANTITY] - pts[i - 1][QUANTITY]);
      return { q, p: priceAt(a.pts, q) };
    }
  }
  return null;
};

// Units from the axis titles: dollars per seat × thousand seats per month → thousand dollars per month
const unitOf = (title) => (title.match(/\(([^)]+)\)\s*$/) || [])[1];
const pUnit = unitOf(PRICE);
const qUnit = unitOf(QUANTITY);
const [money, per] = (pUnit ?? "").split(/\s+per\s+/);
const perWord = per && new RegExp(`\\b${per.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")}s?\\b`);
const moneyUnit =
  perWord && qUnit && perWord.test(qUnit)
    ? qUnit.replace(perWord, money)
    : [pUnit, qUnit].filter(Boolean).join(" × ");
const fmt = d3.format(",.3~r");
// toPrecision(12) drops float noise first, so an area of 562.4999… prints as 563
const withUnit = (v, unit) => (unit ? `${fmt(+v.toPrecision(12))} ${unit}` : fmt(+v.toPrecision(12)));

// Scales
const x = d3.scaleLinear().domain([0, d3.max(rows, (d) => d[QUANTITY])]).range([0, iw]);
const y = d3.scaleLinear().domain([0, d3.max(rows, (d) => d[PRICE]) * 1.08]).nice().range([ih, 0]);

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);
const halo = (sel) =>
  sel.attr("stroke", t.pageBg).attr("stroke-width", 5).attr("stroke-linejoin", "round").attr("paint-order", "stroke");

// Axes
const xAxis = g.append("g").attr("transform", `translate(0,${ih})`).call(d3.axisBottom(x).ticks(8).tickSizeOuter(0));
const yAxis = g.append("g").call(d3.axisLeft(y).ticks(6).tickSizeOuter(0));
for (const ax of [xAxis, yAxis]) {
  ax.selectAll("text").attr("fill", t.inkSoft).style("font-size", "15px");
  ax.selectAll("line").attr("stroke", t.inkSoft);
  ax.select(".domain").attr("stroke", t.inkSoft);
}
g.append("text").attr("x", iw / 2).attr("y", ih + 62).attr("text-anchor", "middle")
  .attr("fill", t.ink).style("font-size", "17px").text(QUANTITY);
g.append("text").attr("transform", "rotate(-90)").attr("x", -ih / 2).attr("y", -66)
  .attr("text-anchor", "middle").attr("fill", t.ink).style("font-size", "17px").text(PRICE);

// Equilibrium, surplus areas and guides
const eq = demand && supply ? crossing(demand, supply) : null;
if (eq) {
  const surpluses = [
    { curve: demand, name: "Consumer surplus" },
    { curve: supply, name: "Producer surplus" },
  ];
  for (const s of surpluses) {
    const pts = s.curve.pts.filter((d) => d[QUANTITY] < eq.q).map((d) => [d[QUANTITY], d[PRICE]]);
    pts.push([eq.q, eq.p]);
    const polygon = [...pts, [pts[0][0], eq.p]];
    g.append("path").datum(pts)
      .attr("d", d3.area().x((d) => x(d[0])).y0(y(eq.p)).y1((d) => y(d[1])))
      .attr("fill", s.curve.color).attr("fill-opacity", dark ? 0.3 : 0.24);
    const [cq, cp] = d3.polygonCentroid(polygon);
    const label = g.append("text").attr("x", x(cq)).attr("y", y(cp)).attr("text-anchor", "middle")
      .attr("fill", t.ink).style("font-size", "16px").call(halo);
    label.append("tspan").attr("x", x(cq)).attr("dy", "-0.35em").style("font-weight", "700").text(s.name);
    label.append("tspan").attr("x", x(cq)).attr("dy", "1.25em")
      .text(withUnit(Math.abs(d3.polygonArea(polygon)), moneyUnit));
  }

  const guide = g.append("g").attr("stroke", t.ink).attr("stroke-width", 1.6).attr("stroke-dasharray", "7 6");
  guide.append("line").attr("x1", x(eq.q)).attr("x2", x(eq.q)).attr("y1", y(eq.p)).attr("y2", ih);
  guide.append("line").attr("x1", 0).attr("x2", x(eq.q)).attr("y1", y(eq.p)).attr("y2", y(eq.p));
  g.append("text").attr("x", 10).attr("y", y(eq.p) - 10).attr("fill", t.ink).style("font-size", "15px")
    .style("font-weight", "600").call(halo).text(withUnit(eq.p, pUnit));
  g.append("text").attr("x", x(eq.q) + 10).attr("y", ih - 12).attr("fill", t.ink).style("font-size", "15px")
    .style("font-weight", "600").call(halo).text(withUnit(eq.q, qUnit));
}

// Curves, each named at its right end
const line = d3.line().x((d) => x(d[QUANTITY])).y((d) => y(d[PRICE]));
for (const c of curves) {
  g.append("path").datum(c.pts).attr("d", line).attr("fill", "none").attr("stroke", c.color)
    .attr("stroke-width", c.shifted ? 3.5 : 4.5).attr("stroke-opacity", c.shifted ? 0.75 : 1)
    .attr("stroke-dasharray", c.shifted ? "14 9" : null).attr("stroke-linecap", "round");
  const end = c.pts[c.pts.length - 1];
  g.append("text").attr("x", x(end[QUANTITY]) + 14).attr("y", y(end[PRICE])).attr("dy", "0.35em")
    .attr("fill", t.ink).style("font-size", "17px").style("font-weight", c.shifted ? "400" : "700").text(c.name);
}

// Equilibrium markers: the original one, and one per shifted curve on its crossing with the other original
if (eq) {
  g.append("circle").attr("cx", x(eq.q)).attr("cy", y(eq.p)).attr("r", 9)
    .attr("fill", t.ink).attr("stroke", t.pageBg).attr("stroke-width", 2.5);
  g.append("text").attr("x", x(eq.q) + 16).attr("y", y(eq.p)).attr("dy", "0.35em").attr("fill", t.ink)
    .style("font-size", "16px").style("font-weight", "700").call(halo).text("Equilibrium");
}
for (const c of curves.filter((d) => d.shifted)) {
  const other = c.falling ? supply : demand;
  const shiftEq = other ? crossing(c, other) : null;
  if (!shiftEq) continue;
  g.append("circle").attr("cx", x(shiftEq.q)).attr("cy", y(shiftEq.p)).attr("r", 8)
    .attr("fill", t.pageBg).attr("stroke", t.ink).attr("stroke-width", 3);
  // Label sits above the marker, where the falling and rising curves open a wedge, with a leader down to it
  g.append("line").attr("x1", x(shiftEq.q)).attr("x2", x(shiftEq.q)).attr("y1", y(shiftEq.p) - 12)
    .attr("y2", y(shiftEq.p) - 66).attr("stroke", t.inkSoft).attr("stroke-width", 1.5);
  const label = g.append("text").attr("text-anchor", "middle").attr("fill", t.ink).style("font-size", "15px").call(halo);
  ["New equilibrium", withUnit(shiftEq.q, qUnit), withUnit(shiftEq.p, pUnit)]
    .forEach((text, i, all) => {
      label.append("tspan").attr("x", x(shiftEq.q)).attr("y", y(shiftEq.p) - 74 - (all.length - 1 - i) * 19)
        .style("font-weight", i === 0 ? "700" : "400").text(text);
    });
}

// Title
const title = "Whale-Watching Tour Market · line-supply-demand · javascript · d3 · anyplot.ai";
svg.append("text").attr("x", width / 2).attr("y", 50).attr("text-anchor", "middle").attr("fill", t.ink)
  .style("font-size", `${Math.max(15, Math.round(22 * Math.min(1, 67 / title.length)))}px`)
  .style("font-weight", "600").text(title);
