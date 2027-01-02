// anyplot.ai
// contour-basic: Basic Contour Plot
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
// Square field (975 px on the 1200 px mount = 1950 px on the 2400 px canvas): both axes span 6 km, so the scale is equal
const margin = { top: 110, right: 135, bottom: 115, left: 90 };
const side = Math.min(width - margin.left - margin.right, height - margin.top - margin.bottom);
const iw = side;
const ih = side;

// Columns: set these to your data's column names
const X = "Easting (km)";  // role: x
const Y = "Northing (km)";  // role: y
const Z = "Elevation (m)";  // role: z

// Data: terrain surface (the "peaks" function) on a regular 80 x 80 grid over [-3, 3] x [-3, 3] km, one record per grid point
const data = d3.cross(d3.range(80), d3.range(80)).map(([j, i]) => {
  const x = -3 + (6 * i) / 79;
  const y = -3 + (6 * j) / 79;
  return {
    [X]: x,
    [Y]: y,
    [Z]:
      3 * (1 - x) * (1 - x) * Math.exp(-x * x - (y + 1) * (y + 1)) -
      10 * (x / 5 - x ** 3 - y ** 5) * Math.exp(-x * x - y * y) -
      (1 / 3) * Math.exp(-(x + 1) * (x + 1) - y * y),
  };
});

// Plot: reads only data and the constants above
const xs = Array.from(new Set(data.map((d) => d[X]))).sort(d3.ascending);
const ys = Array.from(new Set(data.map((d) => d[Y]))).sort(d3.descending); // first row = top
const nx = xs.length, ny = ys.length;
const xIndex = new Map(xs.map((v, i) => [v, i]));
const yIndex = new Map(ys.map((v, j) => [v, j]));
const values = new Float64Array(nx * ny).fill(NaN);
for (const d of data) values[yIndex.get(d[Y]) * nx + xIndex.get(d[X])] = d[Z];
const absMax = d3.max(values, Math.abs);

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const defs = svg.append("defs");
defs.append("clipPath").attr("id", "pc").append("rect").attr("width", iw).attr("height", ih);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// Contours: evenly stepped levels, symmetric around zero
const numLevels = 18;
const thresholds = d3.range(numLevels + 1).map((i) => -absMax + (2 * absMax * i) / numLevels);
const contoursData = d3.contours().size([nx, ny]).thresholds(thresholds)(values);

// Grid cells [0..nx-1] x [0..ny-1] map onto the plot area (cell centres on the data coordinates)
const xScale = d3.scaleLinear().domain(d3.extent(xs)).range([0, iw]);
const yScale = d3.scaleLinear().domain(d3.extent(ys)).range([ih, 0]);
const geoProj = d3.geoTransform({
  point(px, py) {
    this.stream.point(xScale(xs[0] + ((px - 0.5) / (nx - 1)) * (xs[nx - 1] - xs[0])),
      yScale(ys[0] - ((py - 0.5) / (ny - 1)) * (ys[0] - ys[ny - 1])));
  },
});
const pathGen = d3.geoPath(geoProj);

// Imprint diverging ramp for fields, midpoint on zero
const colorScale = d3.scaleLinear()
  .domain(t.divFields.map(([p]) => -absMax + p * 2 * absMax))
  .range(t.divFields.map(([, c]) => c))
  .clamp(true);

// Filled bands and isolines, clipped to the plot area
const cg = g.append("g").attr("clip-path", "url(#pc)");
cg.selectAll(".cf").data(contoursData).join("path")
  .attr("class", "cf").attr("d", pathGen)
  .attr("fill", (d) => colorScale(d.value)).attr("stroke", "none")
  .append("title").text((d) => `${Z}: from ${d3.format(".1f")(d.value)} up to the next level`);
cg.selectAll(".cl").data(contoursData).join("path")
  .attr("class", "cl").attr("d", pathGen)
  .attr("fill", "none").attr("stroke", t.ink)
  .attr("stroke-width", 1.2).attr("stroke-opacity", 0.4);

// Plot border
g.append("rect").attr("width", iw).attr("height", ih)
  .attr("fill", "none").attr("stroke", t.inkSoft).attr("stroke-width", 1);

// Axes
const xAx = g.append("g").attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(xScale).ticks(7).tickSize(5).tickPadding(6));
const yAx = g.append("g").call(d3.axisLeft(yScale).ticks(7).tickSize(5).tickPadding(6));
for (const ax of [xAx, yAx]) {
  ax.select(".domain").remove();
  ax.selectAll(".tick line").attr("stroke", t.inkSoft);
  ax.selectAll(".tick text").attr("fill", t.inkSoft).style("font-size", "14px");
}
g.append("text").attr("x", iw / 2).attr("y", ih + 58).attr("text-anchor", "middle")
  .attr("fill", t.ink).style("font-size", "16px").text(X);
g.append("text").attr("transform", `translate(-56,${ih / 2}) rotate(-90)`).attr("text-anchor", "middle")
  .attr("fill", t.ink).style("font-size", "16px").text(Y);

// Colorbar
const cbW = 18, cbX = iw + 32;
const cbGrad = defs.append("linearGradient").attr("id", "cbg")
  .attr("x1", "0%").attr("y1", "100%").attr("x2", "0%").attr("y2", "0%");
for (let s = 0; s <= 30; s++) {
  cbGrad.append("stop").attr("offset", `${((s / 30) * 100).toFixed(1)}%`)
    .attr("stop-color", colorScale(-absMax + (2 * absMax * s) / 30));
}
g.append("rect").attr("x", cbX).attr("y", 0).attr("width", cbW).attr("height", ih)
  .style("fill", "url(#cbg)").attr("stroke", t.inkSoft).attr("stroke-width", 0.5);
const cbScale = d3.scaleLinear().domain([-absMax, absMax]).range([ih, 0]);
const cbAx = g.append("g").attr("transform", `translate(${cbX + cbW},0)`)
  .call(d3.axisRight(cbScale).ticks(6).tickFormat(d3.format(".1f")));
cbAx.selectAll(".tick text").attr("fill", t.inkSoft).style("font-size", "14px");
cbAx.selectAll(".tick line").attr("stroke", t.inkSoft);
cbAx.select(".domain").attr("stroke", t.inkSoft);
g.append("text").attr("transform", `translate(${cbX + cbW + 62},${ih / 2}) rotate(-90)`)
  .attr("text-anchor", "middle").attr("fill", t.ink).style("font-size", "16px").text(Z);

// Title
svg.append("text").attr("x", width / 2).attr("y", 46)
  .attr("text-anchor", "middle").attr("fill", t.ink)
  .style("font-size", "22px").style("font-weight", "600")
  .text("contour-basic · javascript · d3 · anyplot.ai");
