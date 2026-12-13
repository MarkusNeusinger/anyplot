// anyplot.ai
// phase-diagram-pt: Thermodynamic Phase Diagram (Pressure-Temperature)
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

const margin = { top: 90, right: 140, bottom: 90, left: 140 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Unicode superscript digits for axis tick labels
const SUP_DIGITS = "⁰¹²³⁴⁵⁶⁷⁸⁹";
const toSup = (n) => String(n).split("").map((c) => SUP_DIGITS[+c]).join("");

// Columns: set these to your data's column names
const TEMPERATURE = "Temperature (K)";  // role: temperature
const PRESSURE = "Pressure (Pa)";  // role: pressure
const BOUNDARY = "Phase boundary";  // role: phase_boundary

// Data: replace this block with your own records, one object per row. Boundaries
// appear in the order solid-liquid, liquid-gas, solid-gas; the liquid-gas curve
// runs from the triple point to the critical point.
// Water: triple point 273.16 K / 611.73 Pa, critical point 647.1 K / 22.064 MPa
const T_TRIPLE = 273.16, P_TRIPLE = 611.73;
const T_CRIT = 647.1, P_CRIT = 2.2064e7;
const MELT_SLOPE = -1.346e7;  // Pa/K, negative: water expands on freezing
const L_SUB_R = 6141;  // sublimation Clausius-Clapeyron L/R (K)
// Vaporization L/R calibrated so the curve ends exactly at the critical point
const L_VAP_R = Math.log(P_CRIT / P_TRIPLE) / (1 / T_TRIPLE - 1 / T_CRIT);
const data = [
  ...d3.range(Math.log10(P_TRIPLE), 9.001, 0.04).map((lP) => {
    const P = Math.pow(10, lP);
    return { [TEMPERATURE]: T_TRIPLE + (P - P_TRIPLE) / MELT_SLOPE, [PRESSURE]: P, [BOUNDARY]: "Solid–Liquid (Melting)" };
  }),
  ...d3.range(T_TRIPLE, T_CRIT, 0.9).concat([T_CRIT]).map((Tv) => ({
    [TEMPERATURE]: Tv, [PRESSURE]: P_TRIPLE * Math.exp(L_VAP_R * (1 / T_TRIPLE - 1 / Tv)), [BOUNDARY]: "Liquid–Gas (Vaporization)",
  })),
  ...d3.range(215, T_TRIPLE + 0.001, 0.3).map((Tv) => ({
    [TEMPERATURE]: Tv, [PRESSURE]: P_TRIPLE * Math.exp(L_SUB_R * (1 / T_TRIPLE - 1 / Tv)), [BOUNDARY]: "Solid–Gas (Sublimation)",
  })),
];

// Plot: reads only data and the constants above
const boundaries = Array.from(new Set(data.map((d) => d[BOUNDARY])));
const curveRows = (name) => data.filter((d) => d[BOUNDARY] === name && d[TEMPERATURE] != null && d[PRESSURE] != null);
// Triple point: where the liquid-gas curve starts; critical point: where it ends
const vapRows = curveRows(boundaries[1]);
const triple = vapRows[0];
const crit = vapRows[vapRows.length - 1];  // undefined when the curve has no rows

// --- SVG ---
const svg = d3.select("#container").append("svg")
  .attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// --- Scales ---
const [tLo, tHi] = d3.extent(data, (d) => d[TEMPERATURE]);
const [pLo, pHi] = d3.extent(data, (d) => d[PRESSURE]);
const x = d3.scaleLinear().domain([tLo * 0.9, tHi * 1.11]).range([0, iw]);
const y = d3.scaleLog().base(10)
  .domain([Math.pow(10, Math.floor(Math.log10(pLo))), Math.pow(10, Math.ceil(Math.log10(pHi)))])
  .range([ih, 0]);
const xTicks = x.ticks(11);
const yTicks = d3.range(Math.round(Math.log10(y.domain()[0])), Math.round(Math.log10(y.domain()[1])) + 1)
  .map((k) => Math.pow(10, k));

// --- Gridlines ---
yTicks.forEach((p) => {
  g.append("line")
    .attr("x1", 0).attr("x2", iw).attr("y1", y(p)).attr("y2", y(p))
    .attr("stroke", t.grid).attr("stroke-width", 1);
});
xTicks.forEach((temp) => {
  g.append("line")
    .attr("x1", x(temp)).attr("x2", x(temp)).attr("y1", 0).attr("y2", ih)
    .attr("stroke", t.grid).attr("stroke-width", 1);
});

// --- Axes ---
const xAx = g.append("g").attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(x).tickValues(xTicks).tickSize(6));
const yAx = g.append("g")
  .call(d3.axisLeft(y)
    .tickValues(yTicks)
    .tickFormat((d) => "10" + toSup(Math.round(Math.log10(d))))
    .tickSize(6));
for (const ax of [xAx, yAx]) {
  ax.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
  ax.selectAll("line").attr("stroke", t.inkSoft);
  ax.select(".domain").attr("stroke", t.inkSoft);
}

// --- Clip path for boundary curves ---
g.append("clipPath").attr("id", "plot-clip")
  .append("rect").attr("width", iw).attr("height", ih);

// --- Boundary curves: Imprint palette order, sublimation dashed for redundancy ---
const DASHES = [null, null, "8,4"];
const mkLine = d3.line().x((d) => x(d[TEMPERATURE])).y((d) => y(d[PRESSURE]));
const curves = g.append("g").attr("clip-path", "url(#plot-clip)");
boundaries.forEach((name, i) => {
  const path = curves.append("path").datum(curveRows(name))
    .attr("fill", "none")
    .attr("stroke", t.palette[i])
    .attr("stroke-width", i === 2 ? 3 : 3.5)
    .attr("d", mkLine);
  if (DASHES[i]) path.attr("stroke-dasharray", DASHES[i]);
});

// --- Triple point and critical point markers with annotations ---
const fmtP = (p) => (p >= 1e6 ? `${d3.format(".1f")(p / 1e6)} MPa` : `${d3.format(".0f")(p)} Pa`);
[
  { row: triple, fill: t.ink,        name: "Triple point",   dx: 14,  anchor: "start", dec: 2, nameDy: -12, valDy: 6 },
  // Critical point: both lines above the marker, clear of the curve arriving from the lower left
  { row: crit,   fill: t.palette[3], name: "Critical point", dx: -14, anchor: "end",   dec: 1, nameDy: -34, valDy: -14 },
].filter((m) => m.row).forEach((m) => {
  const cx = x(m.row[TEMPERATURE]), cy = y(m.row[PRESSURE]);
  g.append("circle").attr("cx", cx).attr("cy", cy).attr("r", 9)
    .attr("fill", m.fill).attr("stroke", t.pageBg).attr("stroke-width", 3);
  g.append("text").attr("x", cx + m.dx).attr("y", cy + m.nameDy)
    .attr("text-anchor", m.anchor).attr("fill", t.ink)
    .style("font-size", "14px").style("font-weight", "600").text(m.name);
  g.append("text").attr("x", cx + m.dx).attr("y", cy + m.valDy)
    .attr("text-anchor", m.anchor).attr("fill", t.inkSoft)
    .style("font-size", "14px")
    .text(`${d3.format(`.${m.dec}f`)(m.row[TEMPERATURE])} K · ${fmtP(m.row[PRESSURE])}`);
});

// --- Phase region labels (placed by fractions of the plot area, inside each region) ---
[
  { fx: 0.10, fy: 0.63, text: ["SOLID"] },
  { fx: 0.40, fy: 0.61, text: ["LIQUID"] },
  { fx: 0.58, fy: 0.26, text: ["GAS"] },
  { fx: 0.92, fy: 0.90, text: ["SUPERCRITICAL", "FLUID"] },
].forEach((r) => {
  const el = g.append("text")
    .attr("text-anchor", "middle").attr("fill", t.inkSoft)
    .style("font-size", "16px").style("font-weight", "700")
    .style("font-style", "italic").style("opacity", "0.85");
  r.text.forEach((line, i) => {
    el.append("tspan").attr("x", iw * r.fx).attr("y", ih * (1 - r.fy))
      .attr("dy", `${i * 1.3}em`).text(line);
  });
});

// --- Legend (placed in open gas region, lower right) ---
const lx = iw - 20;
const ly0 = ih - 5 * 28 - 20;
boundaries.forEach((name, i) => {
  const ly = ly0 + i * 28;
  const seg = g.append("line")
    .attr("x1", lx - 28).attr("x2", lx).attr("y1", ly).attr("y2", ly)
    .attr("stroke", t.palette[i]).attr("stroke-width", 3.5);
  if (DASHES[i]) seg.attr("stroke-dasharray", "6,3");
  g.append("text").attr("x", lx - 34).attr("y", ly + 5)
    .attr("text-anchor", "end").attr("fill", t.inkSoft)
    .style("font-size", "14px").text(name);
});
[
  { fill: t.ink,        label: "Triple point"   },
  { fill: t.palette[3], label: "Critical point" },
].forEach((d, i) => {
  const ly = ly0 + (boundaries.length + i) * 28;
  g.append("circle").attr("cx", lx - 14).attr("cy", ly).attr("r", 6)
    .attr("fill", d.fill).attr("stroke", t.pageBg).attr("stroke-width", 2);
  g.append("text").attr("x", lx - 24).attr("y", ly + 5)
    .attr("text-anchor", "end").attr("fill", t.inkSoft)
    .style("font-size", "14px").text(d.label);
});

// --- Axis labels ---
svg.append("text")
  .attr("x", margin.left + iw / 2).attr("y", height - 22)
  .attr("text-anchor", "middle").attr("fill", t.ink).style("font-size", "16px")
  .text(TEMPERATURE);

svg.append("text")
  .attr("transform", `translate(30,${margin.top + ih / 2})rotate(-90)`)
  .attr("text-anchor", "middle").attr("fill", t.ink).style("font-size", "16px")
  .text(PRESSURE);

// --- Title ---
const TITLE = "Water Phase Diagram · phase-diagram-pt · javascript · d3 · anyplot.ai";
const titleFs = Math.max(14, Math.round(22 * Math.min(1.0, 67 / TITLE.length)));
svg.append("text")
  .attr("x", width / 2).attr("y", 50)
  .attr("text-anchor", "middle").attr("fill", t.ink)
  .style("font-size", `${titleFs}px`).style("font-weight", "600")
  .text(TITLE);
