// anyplot.ai
// scatter-ashby-material: Ashby Material Selection Chart
// Library: d3 7.9.2 | JavaScript 22.24.0
// Quality: pending | Updated: 2026-12-24

//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 72, right: 60, bottom: 92, left: 110 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Constants: performance indices E/rho (GPa·m³/kg) drawn as guide lines
const GUIDES = [
  { k: 5e-6, label: "E/ρ = 5×10⁻⁶ GPa·m³/kg" },
  { k: 5e-5, label: "E/ρ = 5×10⁻⁵ GPa·m³/kg" },
  { k: 5e-4, label: "E/ρ = 5×10⁻⁴ GPa·m³/kg" },
];

// Columns: set these to your data's column names
const MATERIAL = "Material";  // role: material
const FAMILY = "Family";  // role: family
const DENSITY = "Density (kg/m³)";  // role: property_x
const MODULUS = "Young's modulus (GPa)";  // role: property_y
const LANDMARK = "Landmark";  // role: landmark

// Data: replace this block with your own records, one object per row
const data = [
  { [MATERIAL]: "Steel", [FAMILY]: "Metals", [DENSITY]: 7800, [MODULUS]: 200, [LANDMARK]: true },
  { [MATERIAL]: "Aluminium", [FAMILY]: "Metals", [DENSITY]: 2700, [MODULUS]: 70, [LANDMARK]: true },
  { [MATERIAL]: "Titanium", [FAMILY]: "Metals", [DENSITY]: 4500, [MODULUS]: 110, [LANDMARK]: false },
  { [MATERIAL]: "Copper", [FAMILY]: "Metals", [DENSITY]: 8900, [MODULUS]: 120, [LANDMARK]: false },
  { [MATERIAL]: "Magnesium", [FAMILY]: "Metals", [DENSITY]: 1740, [MODULUS]: 45, [LANDMARK]: false },
  { [MATERIAL]: "Nickel", [FAMILY]: "Metals", [DENSITY]: 8900, [MODULUS]: 200, [LANDMARK]: false },
  { [MATERIAL]: "Cast iron", [FAMILY]: "Metals", [DENSITY]: 7200, [MODULUS]: 170, [LANDMARK]: false },
  { [MATERIAL]: "Tungsten", [FAMILY]: "Metals", [DENSITY]: 19300, [MODULUS]: 400, [LANDMARK]: false },
  { [MATERIAL]: "Lead", [FAMILY]: "Metals", [DENSITY]: 11300, [MODULUS]: 18, [LANDMARK]: false },
  { [MATERIAL]: "Zinc", [FAMILY]: "Metals", [DENSITY]: 7100, [MODULUS]: 100, [LANDMARK]: false },
  { [MATERIAL]: "Ti-6Al-4V", [FAMILY]: "Metals", [DENSITY]: 4430, [MODULUS]: 115, [LANDMARK]: false },
  { [MATERIAL]: "Aluminium (annealed)", [FAMILY]: "Metals", [DENSITY]: 2700, [MODULUS]: 70, [LANDMARK]: false },
  { [MATERIAL]: "Alumina", [FAMILY]: "Ceramics", [DENSITY]: 3900, [MODULUS]: 390, [LANDMARK]: false },
  { [MATERIAL]: "Silicon carbide", [FAMILY]: "Ceramics", [DENSITY]: 3210, [MODULUS]: 420, [LANDMARK]: false },
  { [MATERIAL]: "Soda glass", [FAMILY]: "Ceramics", [DENSITY]: 2500, [MODULUS]: 70, [LANDMARK]: false },
  { [MATERIAL]: "Silicon nitride", [FAMILY]: "Ceramics", [DENSITY]: 3200, [MODULUS]: 300, [LANDMARK]: false },
  { [MATERIAL]: "Concrete", [FAMILY]: "Ceramics", [DENSITY]: 2400, [MODULUS]: 30, [LANDMARK]: false },
  { [MATERIAL]: "Zirconia", [FAMILY]: "Ceramics", [DENSITY]: 5600, [MODULUS]: 200, [LANDMARK]: false },
  { [MATERIAL]: "Boron carbide", [FAMILY]: "Ceramics", [DENSITY]: 2500, [MODULUS]: 450, [LANDMARK]: false },
  { [MATERIAL]: "Beryllia", [FAMILY]: "Ceramics", [DENSITY]: 3000, [MODULUS]: 340, [LANDMARK]: false },
  { [MATERIAL]: "PET", [FAMILY]: "Polymers", [DENSITY]: 1320, [MODULUS]: 3.7, [LANDMARK]: false },
  { [MATERIAL]: "PMMA", [FAMILY]: "Polymers", [DENSITY]: 1200, [MODULUS]: 2.4, [LANDMARK]: false },
  { [MATERIAL]: "Nylon", [FAMILY]: "Polymers", [DENSITY]: 1140, [MODULUS]: 3.0, [LANDMARK]: false },
  { [MATERIAL]: "PTFE", [FAMILY]: "Polymers", [DENSITY]: 2200, [MODULUS]: 0.5, [LANDMARK]: false },
  { [MATERIAL]: "HDPE", [FAMILY]: "Polymers", [DENSITY]: 950, [MODULUS]: 0.7, [LANDMARK]: false },
  { [MATERIAL]: "Polycarbonate", [FAMILY]: "Polymers", [DENSITY]: 1200, [MODULUS]: 3.5, [LANDMARK]: false },
  { [MATERIAL]: "Polypropylene", [FAMILY]: "Polymers", [DENSITY]: 900, [MODULUS]: 1.5, [LANDMARK]: false },
  { [MATERIAL]: "PVC", [FAMILY]: "Polymers", [DENSITY]: 1400, [MODULUS]: 2.5, [LANDMARK]: false },
  { [MATERIAL]: "Polystyrene", [FAMILY]: "Polymers", [DENSITY]: 1050, [MODULUS]: 2.8, [LANDMARK]: false },
  { [MATERIAL]: "Epoxy", [FAMILY]: "Polymers", [DENSITY]: 1380, [MODULUS]: 3.1, [LANDMARK]: false },
  { [MATERIAL]: "CFRP (quasi-isotropic)", [FAMILY]: "Composites", [DENSITY]: 1600, [MODULUS]: 150, [LANDMARK]: true },
  { [MATERIAL]: "GFRP", [FAMILY]: "Composites", [DENSITY]: 1900, [MODULUS]: 25, [LANDMARK]: false },
  { [MATERIAL]: "Aramid FRP", [FAMILY]: "Composites", [DENSITY]: 1400, [MODULUS]: 75, [LANDMARK]: false },
  { [MATERIAL]: "CFRP (unidirectional)", [FAMILY]: "Composites", [DENSITY]: 2000, [MODULUS]: 200, [LANDMARK]: false },
  { [MATERIAL]: "Glass/epoxy", [FAMILY]: "Composites", [DENSITY]: 1750, [MODULUS]: 70, [LANDMARK]: false },
  { [MATERIAL]: "Boron/epoxy", [FAMILY]: "Composites", [DENSITY]: 1550, [MODULUS]: 100, [LANDMARK]: false },
  { [MATERIAL]: "Natural rubber", [FAMILY]: "Elastomers", [DENSITY]: 920, [MODULUS]: 0.002, [LANDMARK]: true },
  { [MATERIAL]: "Polyurethane elastomer", [FAMILY]: "Elastomers", [DENSITY]: 1200, [MODULUS]: 0.005, [LANDMARK]: false },
  { [MATERIAL]: "Neoprene", [FAMILY]: "Elastomers", [DENSITY]: 1100, [MODULUS]: 0.04, [LANDMARK]: false },
  { [MATERIAL]: "Butyl rubber", [FAMILY]: "Elastomers", [DENSITY]: 1240, [MODULUS]: 0.02, [LANDMARK]: false },
  { [MATERIAL]: "Silicone rubber", [FAMILY]: "Elastomers", [DENSITY]: 960, [MODULUS]: 0.001, [LANDMARK]: false },
  { [MATERIAL]: "EPDM", [FAMILY]: "Elastomers", [DENSITY]: 1050, [MODULUS]: 0.01, [LANDMARK]: false },
  { [MATERIAL]: "Polystyrene foam", [FAMILY]: "Foams", [DENSITY]: 25, [MODULUS]: 0.005, [LANDMARK]: false },
  { [MATERIAL]: "Polyethylene foam", [FAMILY]: "Foams", [DENSITY]: 50, [MODULUS]: 0.0005, [LANDMARK]: false },
  { [MATERIAL]: "Polyurethane foam", [FAMILY]: "Foams", [DENSITY]: 100, [MODULUS]: 0.001, [LANDMARK]: false },
  { [MATERIAL]: "Phenolic foam", [FAMILY]: "Foams", [DENSITY]: 200, [MODULUS]: 0.005, [LANDMARK]: false },
  { [MATERIAL]: "Cork foam", [FAMILY]: "Foams", [DENSITY]: 300, [MODULUS]: 0.05, [LANDMARK]: false },
  { [MATERIAL]: "Rigid PVC foam", [FAMILY]: "Foams", [DENSITY]: 400, [MODULUS]: 0.3, [LANDMARK]: false },
  { [MATERIAL]: "Cork", [FAMILY]: "Natural Materials", [DENSITY]: 200, [MODULUS]: 0.03, [LANDMARK]: true },
  { [MATERIAL]: "Pine (along grain)", [FAMILY]: "Natural Materials", [DENSITY]: 600, [MODULUS]: 8, [LANDMARK]: false },
  { [MATERIAL]: "Oak (along grain)", [FAMILY]: "Natural Materials", [DENSITY]: 700, [MODULUS]: 11, [LANDMARK]: false },
  { [MATERIAL]: "Bamboo", [FAMILY]: "Natural Materials", [DENSITY]: 900, [MODULUS]: 20, [LANDMARK]: false },
  { [MATERIAL]: "Leather", [FAMILY]: "Natural Materials", [DENSITY]: 960, [MODULUS]: 0.1, [LANDMARK]: false },
  { [MATERIAL]: "Horn", [FAMILY]: "Natural Materials", [DENSITY]: 1250, [MODULUS]: 2, [LANDMARK]: false },
  { [MATERIAL]: "Cortical bone", [FAMILY]: "Natural Materials", [DENSITY]: 1900, [MODULUS]: 20, [LANDMARK]: false },
];

// Plot: reads only data and the constants above
// Rows without a family or a positive value cannot sit on log axes
const rows = data.filter((d) => d[FAMILY] != null && d[DENSITY] > 0 && d[MODULUS] > 0);
const families = Array.from(new Set(rows.map((d) => d[FAMILY])));
const colorScale = d3.scaleOrdinal().domain(families).range(t.palette);

// Log-log scales: the data's extent with room around the outer regions
const [rhoMin, rhoMax] = d3.extent(rows, (d) => d[DENSITY]);
const [eMin, eMax] = d3.extent(rows, (d) => d[MODULUS]);
const xDomain = [rhoMin / 2, rhoMax * 1.3];
const yDomain = [eMin / 2, eMax * 1.8];
const x = d3.scaleLog().domain(xDomain).range([0, iw]);
const y = d3.scaleLog().domain(yDomain).range([ih, 0]);

// SVG
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// Clip path for data area
svg.append("defs").append("clipPath").attr("id", "plot-area")
  .append("rect").attr("width", iw).attr("height", ih);

// Tick values: 1 and 3 per decade on x, one per decade on y
const decades = (lo, hi) => d3.range(Math.floor(Math.log10(lo)), Math.ceil(Math.log10(hi)) + 1);
const inside = ([lo, hi]) => (v) => v >= lo && v <= hi;
const xTickVals = decades(...xDomain).flatMap((p) => [10 ** p, 3 * 10 ** p]).filter(inside(xDomain));
const yTickVals = decades(...yDomain).map((p) => 10 ** p).filter(inside(yDomain));

// Grid lines
g.selectAll(".xg").data(xTickVals).join("line")
  .attr("x1", (d) => x(d)).attr("x2", (d) => x(d))
  .attr("y1", 0).attr("y2", ih)
  .attr("stroke", t.grid).attr("stroke-width", 0.8);

g.selectAll(".yg").data(yTickVals).join("line")
  .attr("x1", 0).attr("x2", iw)
  .attr("y1", (d) => y(d)).attr("y2", (d) => y(d))
  .attr("stroke", t.grid).attr("stroke-width", 0.8);

// Guide lines: E/ρ = const is a straight line of slope 1 on log-log axes
const guideGroup = g.append("g").attr("clip-path", "url(#plot-area)");
const guideLabelRho = xDomain[1] * 0.93;
for (const { k, label } of GUIDES) {
  guideGroup.append("line")
    .attr("x1", x(xDomain[0])).attr("y1", y(k * xDomain[0]))
    .attr("x2", x(xDomain[1])).attr("y2", y(k * xDomain[1]))
    .attr("stroke", t.inkSoft).attr("stroke-width", 1)
    .attr("stroke-dasharray", "5,4").attr("opacity", 0.3);
  // The label runs along its line, just above it, so the line never strikes through the text
  const angle = Math.atan2(y(k * xDomain[1]) - y(k * xDomain[0]), x(xDomain[1]) - x(xDomain[0])) * 180 / Math.PI;
  guideGroup.append("text")
    .attr("transform", `translate(${x(guideLabelRho)},${y(k * guideLabelRho)}) rotate(${angle})`)
    .attr("dy", -9)
    .attr("text-anchor", "end").attr("fill", t.inkSoft)
    .style("font-size", "14px").style("font-style", "italic")
    .text(label);
}

// Hull regions: the family's convex hull, grown a little and drawn as a smooth closed curve
function expandHull(hull, factor) {
  const cx = d3.mean(hull, (p) => p[0]);
  const cy = d3.mean(hull, (p) => p[1]);
  return hull.map(([px, py]) => [cx + (px - cx) * factor, cy + (py - cy) * factor]);
}

const blobLine = d3.line().curve(d3.curveCatmullRomClosed.alpha(0.5));
const byFamily = d3.group(rows, (d) => d[FAMILY]);
const hullGroup = g.append("g").attr("clip-path", "url(#plot-area)");

const hulls = new Map();
const hullPaths = [];
for (const [fam, pts] of byFamily) {
  const sc = pts.map((d) => [x(d[DENSITY]), y(d[MODULUS])]);
  const hull = expandHull(d3.polygonHull(sc) ?? sc, 1.14);
  hulls.set(fam, hull);
  const col = colorScale(fam);
  hullPaths.push(hullGroup.append("path")
    .datum(hull).attr("d", blobLine)
    .attr("fill", col).attr("fill-opacity", 0.13)
    .attr("stroke", col).attr("stroke-width", 2).attr("stroke-opacity", 0.7)
    .attr("stroke-linejoin", "round").node());
}

// Scatter points
g.append("g").attr("clip-path", "url(#plot-area)")
  .selectAll("circle").data(rows).join("circle")
  .attr("cx", (d) => x(d[DENSITY])).attr("cy", (d) => y(d[MODULUS]))
  .attr("r", 5)
  .attr("fill", (d) => colorScale(d[FAMILY]))
  .attr("fill-opacity", 0.9)
  .attr("stroke", t.pageBg).attr("stroke-width", 1.2);

// Family labels sit at the emptiest spot inside each family's envelope: the candidate
// whose text box stays farthest (in box units) from every point and earlier label.
// Multi-word names wrap.
const allPoints = rows.map((d) => [x(d[DENSITY]), y(d[MODULUS])]);
// Every envelope outline, sampled along the drawn curve, is an obstacle too
const outline = hullPaths.flatMap((p) =>
  d3.range(0, p.getTotalLength(), 5).map((s) => {
    const { x: ox, y: oy } = p.getPointAtLength(s);
    return [ox, oy];
  })
);
const placed = [];
for (const [fam] of byFamily) {
  const lines = fam.split(" ");
  const w = Math.max(...lines.map((l) => l.length)) * 10.5;
  const h = lines.length * 19;
  const hull = hulls.get(fam);
  const [[x0, x1], [y0, y1]] = [d3.extent(hull, (p) => p[0]), d3.extent(hull, (p) => p[1])];
  const clearance = (px, py, [qx, qy, qw, qh]) =>
    Math.max(Math.abs(px - qx) / ((w + qw) / 2 + 6), Math.abs(py - qy) / ((h + qh) / 2 + 6));
  let best = { score: -Infinity, cx: (x0 + x1) / 2, cy: (y0 + y1) / 2 };
  // Narrow envelopes have no clear room inside: the label may sit just beside them
  for (let px = Math.max(x0 - w, w / 2); px <= Math.min(x1 + w, iw - w / 2); px += 4) {
    for (let py = Math.max(y0 - h, h / 2); py <= Math.min(y1 + h, ih - h / 2); py += 4) {
      const corners = [[-1, -1], [1, -1], [-1, 1], [1, 1]];
      const inside = corners.every(([sx, sy]) => d3.polygonContains(hull, [px + sx * w / 2, py + sy * h / 2]));
      const spill = d3.polygonContains(hull, [px, py]) ? 0.3 : 0.6;
      const away = Math.min(...hull.map(([hx, hy]) => Math.hypot(px - hx, py - hy)));
      const score = Math.min(
        2,
        ...allPoints.map(([qx, qy]) => clearance(px, py, [qx, qy, 10, 10])),
        ...outline.map(([qx, qy]) => clearance(px, py, [qx, qy, 4, 4])),
        ...placed.map((q) => clearance(px, py, q))
      ) - (inside ? 0 : spill + away / 150);
      if (score > best.score) best = { score, cx: px, cy: py };
    }
  }
  const { cx, cy } = best;
  placed.push([cx, cy, w, h]);
  const label = g.append("text")
    .attr("x", cx).attr("text-anchor", "middle")
    .attr("fill", colorScale(fam)).style("font-size", "16px").style("font-weight", "700")
    .attr("stroke", t.pageBg).attr("stroke-width", 4).attr("stroke-linejoin", "round")
    .style("paint-order", "stroke");
  lines.forEach((line, i) =>
    label.append("tspan")
      .attr("x", cx).attr("y", cy + 6 + (i - (lines.length - 1) / 2) * 19)
      .text(line)
  );
}

// Landmark materials: named at their points, in tick-label size, at the clearest side of the point
for (const d of rows.filter((r) => r[LANDMARK])) {
  const [px, py] = [x(d[DENSITY]), y(d[MODULUS])];
  const w = d[MATERIAL].length * 7.6;
  const h = 17;
  let best = { score: -Infinity, cx: px, cy: py - 14 };
  for (const gap of [12, 20, 30]) {
    for (let a = 0; a < 360; a += 15) {
      const dx = Math.cos(a * Math.PI / 180);
      const dy = Math.sin(a * Math.PI / 180);
      const cx = px + dx * (gap + (w / 2) * Math.abs(dx));
      const cy = py + dy * (gap + (h / 2) * Math.abs(dy));
      if (cx - w / 2 < 0 || cx + w / 2 > iw || cy - h / 2 < 0 || cy + h / 2 > ih) continue;
      const clear = (px2, py2, [qx, qy, qw, qh]) =>
        Math.max(Math.abs(px2 - qx) / ((w + qw) / 2 + 3), Math.abs(py2 - qy) / ((h + qh) / 2 + 3));
      const score = Math.min(
        1,
        ...allPoints.map(([qx, qy]) => clear(cx, cy, [qx, qy, 11, 11])),
        ...outline.map(([qx, qy]) => clear(cx, cy, [qx, qy, 4, 4])),
        ...placed.map((q) => clear(cx, cy, q))
      ) - gap / 60;
      if (score > best.score) best = { score, cx, cy };
    }
  }
  placed.push([best.cx, best.cy, w, h]);
  g.append("text")
    .attr("x", best.cx).attr("y", best.cy + 5).attr("text-anchor", "middle")
    .attr("fill", t.ink).style("font-size", "14px")
    .attr("stroke", t.pageBg).attr("stroke-width", 3).attr("stroke-linejoin", "round")
    .style("paint-order", "stroke")
    .text(d[MATERIAL].replace(" (quasi-isotropic)", ""));
}

// Axes
const xAxis = g.append("g").attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(x).tickValues(xTickVals)
    .tickFormat((d) => (d >= 1000 ? `${d / 1000}k` : String(d))).tickSize(5));
const yAxis = g.append("g")
  .call(d3.axisLeft(y).tickValues(yTickVals)
    .tickFormat(d3.format("~g")).tickSize(5));

for (const ax of [xAxis, yAxis]) {
  ax.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
  ax.selectAll("line").attr("stroke", t.inkSoft);
  ax.select(".domain").attr("stroke", t.inkSoft);
}

// Axis labels
g.append("text")
  .attr("x", iw / 2).attr("y", ih + 66)
  .attr("text-anchor", "middle").attr("fill", t.ink)
  .style("font-size", "16px").style("font-weight", "500")
  .text(DENSITY);

g.append("text")
  .attr("transform", "rotate(-90)")
  .attr("x", -ih / 2).attr("y", -86)
  .attr("text-anchor", "middle").attr("fill", t.ink)
  .style("font-size", "16px").style("font-weight", "500")
  .text(MODULUS);

// Title
svg.append("text")
  .attr("x", width / 2).attr("y", 46)
  .attr("text-anchor", "middle").attr("fill", t.ink)
  .style("font-size", "22px").style("font-weight", "600")
  .text("scatter-ashby-material · javascript · d3 · anyplot.ai");
