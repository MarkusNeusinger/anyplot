// anyplot.ai
// scatter-ashby-material: Ashby Material Selection Chart
// Library: d3 7.9.0 | JavaScript 22.22.3
// Quality: pending | Created: 2026-06-03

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

// Data: replace this block with your own records, one object per row
const data = [
  { [MATERIAL]: "Steel", [FAMILY]: "Metals", [DENSITY]: 7800, [MODULUS]: 200 },
  { [MATERIAL]: "Aluminium", [FAMILY]: "Metals", [DENSITY]: 2700, [MODULUS]: 70 },
  { [MATERIAL]: "Titanium", [FAMILY]: "Metals", [DENSITY]: 4500, [MODULUS]: 110 },
  { [MATERIAL]: "Copper", [FAMILY]: "Metals", [DENSITY]: 8900, [MODULUS]: 120 },
  { [MATERIAL]: "Magnesium", [FAMILY]: "Metals", [DENSITY]: 1740, [MODULUS]: 45 },
  { [MATERIAL]: "Nickel", [FAMILY]: "Metals", [DENSITY]: 8900, [MODULUS]: 200 },
  { [MATERIAL]: "Cast iron", [FAMILY]: "Metals", [DENSITY]: 7200, [MODULUS]: 170 },
  { [MATERIAL]: "Tungsten", [FAMILY]: "Metals", [DENSITY]: 19300, [MODULUS]: 400 },
  { [MATERIAL]: "Lead", [FAMILY]: "Metals", [DENSITY]: 11300, [MODULUS]: 18 },
  { [MATERIAL]: "Zinc", [FAMILY]: "Metals", [DENSITY]: 7100, [MODULUS]: 100 },
  { [MATERIAL]: "Ti-6Al-4V", [FAMILY]: "Metals", [DENSITY]: 4430, [MODULUS]: 115 },
  { [MATERIAL]: "Aluminium (annealed)", [FAMILY]: "Metals", [DENSITY]: 2700, [MODULUS]: 26 },
  { [MATERIAL]: "Alumina", [FAMILY]: "Ceramics", [DENSITY]: 3900, [MODULUS]: 390 },
  { [MATERIAL]: "Silicon carbide", [FAMILY]: "Ceramics", [DENSITY]: 3210, [MODULUS]: 420 },
  { [MATERIAL]: "Soda glass", [FAMILY]: "Ceramics", [DENSITY]: 2500, [MODULUS]: 70 },
  { [MATERIAL]: "Silicon nitride", [FAMILY]: "Ceramics", [DENSITY]: 3200, [MODULUS]: 300 },
  { [MATERIAL]: "Concrete", [FAMILY]: "Ceramics", [DENSITY]: 2400, [MODULUS]: 30 },
  { [MATERIAL]: "Zirconia", [FAMILY]: "Ceramics", [DENSITY]: 5600, [MODULUS]: 200 },
  { [MATERIAL]: "Boron carbide", [FAMILY]: "Ceramics", [DENSITY]: 2500, [MODULUS]: 450 },
  { [MATERIAL]: "Beryllia", [FAMILY]: "Ceramics", [DENSITY]: 3000, [MODULUS]: 340 },
  { [MATERIAL]: "PET", [FAMILY]: "Polymers", [DENSITY]: 1320, [MODULUS]: 3.7 },
  { [MATERIAL]: "PMMA", [FAMILY]: "Polymers", [DENSITY]: 1200, [MODULUS]: 2.4 },
  { [MATERIAL]: "Nylon", [FAMILY]: "Polymers", [DENSITY]: 1140, [MODULUS]: 3.0 },
  { [MATERIAL]: "PTFE", [FAMILY]: "Polymers", [DENSITY]: 2200, [MODULUS]: 0.5 },
  { [MATERIAL]: "HDPE", [FAMILY]: "Polymers", [DENSITY]: 950, [MODULUS]: 0.7 },
  { [MATERIAL]: "Polycarbonate", [FAMILY]: "Polymers", [DENSITY]: 1200, [MODULUS]: 3.5 },
  { [MATERIAL]: "Polypropylene", [FAMILY]: "Polymers", [DENSITY]: 900, [MODULUS]: 1.5 },
  { [MATERIAL]: "PVC", [FAMILY]: "Polymers", [DENSITY]: 1400, [MODULUS]: 2.5 },
  { [MATERIAL]: "Polystyrene", [FAMILY]: "Polymers", [DENSITY]: 1050, [MODULUS]: 2.8 },
  { [MATERIAL]: "Epoxy", [FAMILY]: "Polymers", [DENSITY]: 1380, [MODULUS]: 3.1 },
  { [MATERIAL]: "CFRP (quasi-isotropic)", [FAMILY]: "Composites", [DENSITY]: 1600, [MODULUS]: 150 },
  { [MATERIAL]: "GFRP", [FAMILY]: "Composites", [DENSITY]: 1900, [MODULUS]: 25 },
  { [MATERIAL]: "Aramid FRP", [FAMILY]: "Composites", [DENSITY]: 1400, [MODULUS]: 75 },
  { [MATERIAL]: "CFRP (unidirectional)", [FAMILY]: "Composites", [DENSITY]: 2000, [MODULUS]: 200 },
  { [MATERIAL]: "Glass/epoxy", [FAMILY]: "Composites", [DENSITY]: 1750, [MODULUS]: 70 },
  { [MATERIAL]: "Boron/epoxy", [FAMILY]: "Composites", [DENSITY]: 1550, [MODULUS]: 100 },
  { [MATERIAL]: "Natural rubber", [FAMILY]: "Elastomers", [DENSITY]: 920, [MODULUS]: 0.05 },
  { [MATERIAL]: "Polyurethane elastomer", [FAMILY]: "Elastomers", [DENSITY]: 1200, [MODULUS]: 0.005 },
  { [MATERIAL]: "Neoprene", [FAMILY]: "Elastomers", [DENSITY]: 1100, [MODULUS]: 0.04 },
  { [MATERIAL]: "Butyl rubber", [FAMILY]: "Elastomers", [DENSITY]: 1240, [MODULUS]: 0.02 },
  { [MATERIAL]: "Silicone rubber", [FAMILY]: "Elastomers", [DENSITY]: 960, [MODULUS]: 0.001 },
  { [MATERIAL]: "EPDM", [FAMILY]: "Elastomers", [DENSITY]: 1050, [MODULUS]: 0.01 },
  { [MATERIAL]: "Polystyrene foam", [FAMILY]: "Foams", [DENSITY]: 25, [MODULUS]: 0.00025 },
  { [MATERIAL]: "Polyethylene foam", [FAMILY]: "Foams", [DENSITY]: 50, [MODULUS]: 0.0005 },
  { [MATERIAL]: "Polyurethane foam", [FAMILY]: "Foams", [DENSITY]: 100, [MODULUS]: 0.001 },
  { [MATERIAL]: "Phenolic foam", [FAMILY]: "Foams", [DENSITY]: 200, [MODULUS]: 0.005 },
  { [MATERIAL]: "Cork foam", [FAMILY]: "Foams", [DENSITY]: 300, [MODULUS]: 0.05 },
  { [MATERIAL]: "Rigid PVC foam", [FAMILY]: "Foams", [DENSITY]: 400, [MODULUS]: 3.0 },
  { [MATERIAL]: "Cork", [FAMILY]: "Natural Materials", [DENSITY]: 200, [MODULUS]: 0.03 },
  { [MATERIAL]: "Pine (along grain)", [FAMILY]: "Natural Materials", [DENSITY]: 600, [MODULUS]: 8 },
  { [MATERIAL]: "Oak (along grain)", [FAMILY]: "Natural Materials", [DENSITY]: 700, [MODULUS]: 11 },
  { [MATERIAL]: "Bamboo", [FAMILY]: "Natural Materials", [DENSITY]: 900, [MODULUS]: 20 },
  { [MATERIAL]: "Leather", [FAMILY]: "Natural Materials", [DENSITY]: 960, [MODULUS]: 0.1 },
  { [MATERIAL]: "Horn", [FAMILY]: "Natural Materials", [DENSITY]: 1250, [MODULUS]: 2 },
  { [MATERIAL]: "Cortical bone", [FAMILY]: "Natural Materials", [DENSITY]: 1900, [MODULUS]: 20 },
];

// Plot: reads only data and the constants above
// Rows without a family or a positive value cannot sit on log axes
const rows = data.filter((d) => d[FAMILY] != null && d[DENSITY] > 0 && d[MODULUS] > 0);
const families = Array.from(new Set(rows.map((d) => d[FAMILY])));
const colorScale = d3.scaleOrdinal().domain(families).range(t.palette);

// Log-log scales: the data's extent with room around the outer regions
const [rhoMin, rhoMax] = d3.extent(rows, (d) => d[DENSITY]);
const [eMin, eMax] = d3.extent(rows, (d) => d[MODULUS]);
const xDomain = [rhoMin / 1.4, rhoMax * 1.3];
const yDomain = [eMin * 0.8, eMax * 1.8];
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
  guideGroup.append("text")
    .attr("x", x(guideLabelRho)).attr("y", y(k * guideLabelRho) + 20)
    .attr("text-anchor", "end").attr("fill", t.inkSoft)
    .style("font-size", "13px").style("font-style", "italic")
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

for (const [fam, pts] of byFamily) {
  const sc = pts.map((d) => [x(d[DENSITY]), y(d[MODULUS])]);
  const hull = d3.polygonHull(sc) ?? sc;
  const col = colorScale(fam);
  hullGroup.append("path")
    .datum(expandHull(hull, 1.14)).attr("d", blobLine)
    .attr("fill", col).attr("fill-opacity", 0.13)
    .attr("stroke", col).attr("stroke-width", 2).attr("stroke-opacity", 0.7)
    .attr("stroke-linejoin", "round");
}

// Scatter points
g.append("g").attr("clip-path", "url(#plot-area)")
  .selectAll("circle").data(rows).join("circle")
  .attr("cx", (d) => x(d[DENSITY])).attr("cy", (d) => y(d[MODULUS]))
  .attr("r", 5)
  .attr("fill", (d) => colorScale(d[FAMILY]))
  .attr("fill-opacity", 0.9)
  .attr("stroke", t.pageBg).attr("stroke-width", 1.2);

// Family labels at the centroid of each family's points; multi-word names wrap
for (const [fam, pts] of byFamily) {
  const cx = d3.mean(pts, (d) => x(d[DENSITY]));
  const cy = d3.mean(pts, (d) => y(d[MODULUS]));
  const lines = fam.split(" ");
  const label = g.append("text")
    .attr("x", cx).attr("text-anchor", "middle")
    .attr("fill", colorScale(fam)).style("font-size", "16px").style("font-weight", "700");
  lines.forEach((line, i) =>
    label.append("tspan")
      .attr("x", cx).attr("y", cy + (i - (lines.length - 1) / 2) * 19)
      .text(line)
  );
}

// Axes
const xAxis = g.append("g").attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(x).tickValues(xTickVals)
    .tickFormat((d) => (d >= 1000 ? `${d / 1000}k` : String(d))).tickSize(5));
const yAxis = g.append("g")
  .call(d3.axisLeft(y).tickValues(yTickVals)
    .tickFormat(d3.format("~g")).tickSize(5));

for (const ax of [xAxis, yAxis]) {
  ax.selectAll("text").attr("fill", t.inkSoft).style("font-size", "13px");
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
