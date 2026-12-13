// anyplot.ai
// voronoi-basic: Voronoi Diagram for Spatial Partitioning
// Library: d3 7.9.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-02

//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Seeded generator: the browser has no seedable Math.random().
function lcg(seed) {
  let s = seed;
  return () => {
    s = (s * 1664525 + 1013904223) % 4294967296;
    return s / 4294967296;
  };
}

// Columns: set these to your data's column names
const STORE = "Store"; // role: label
const EAST = "Distance East of City Center (km)"; // role: x
const NORTH = "Distance North of City Center (km)"; // role: y

// Data: replace this block with your own records, one object per row
// Retail-store locations across a metro grid, in km from the city center.
const rand = lcg(42);
const data = Array.from({ length: 20 }, (_, i) => ({
  [STORE]: `Store ${i + 1}`,
  [EAST]: 2 + rand() * 36,
  [NORTH]: 2 + rand() * 36,
}));

// Plot: reads only data and the constants above
// Layout: a shared scale for both axes keeps the plot area a true square, so the
// cells, computed in pixel space, are the true nearest-seed regions.
const margin = { top: 130, right: 110, bottom: 90, left: 110 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// A seed without both coordinates cannot be placed, so it is left out.
const seeds = data.filter((d) => d[EAST] != null && d[NORTH] != null);

const [lo, hi] = d3
  .scaleLinear()
  .domain(d3.extent(seeds.flatMap((d) => [d[EAST], d[NORTH]])))
  .nice()
  .domain();
const xScale = d3.scaleLinear().domain([lo, hi]).range([0, iw]);
const yScale = d3.scaleLinear().domain([lo, hi]).range([ih, 0]);

// Voronoi tessellation, clipped to the visible plot bounding box
const pixelPoints = seeds.map((d) => [xScale(d[EAST]), yScale(d[NORTH])]);
const delaunay = d3.Delaunay.from(pixelPoints);
const voronoi = delaunay.voronoi([0, 0, iw, ih]);

// Greedy graph coloring over the Delaunay adjacency: cells that share an edge
// never share a color.
const colorIndex = new Array(seeds.length).fill(0);
for (let i = 0; i < seeds.length; i++) {
  const used = new Set();
  for (const j of delaunay.neighbors(i)) {
    if (j < i) used.add(colorIndex[j]);
  }
  let c = 0;
  while (used.has(c)) c++;
  colorIndex[i] = c % t.palette.length;
}

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// Voronoi cells
g.append("g")
  .selectAll("path")
  .data(seeds.map((_, i) => ({ path: voronoi.renderCell(i), color: t.palette[colorIndex[i]] })))
  .join("path")
  .attr("d", (d) => d.path)
  .attr("fill", (d) => d.color)
  .attr("fill-opacity", 0.55)
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 3);

// Bounding box outline
g.append("rect")
  .attr("width", iw)
  .attr("height", ih)
  .attr("fill", "none")
  .attr("stroke", t.inkSoft)
  .attr("stroke-width", 1.5);

// Axes
const xAxis = g
  .append("g")
  .attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(xScale).ticks(8).tickSize(4).tickPadding(8));
const yAxis = g.append("g").call(d3.axisLeft(yScale).ticks(8).tickSize(4).tickPadding(8));
for (const ax of [xAxis, yAxis]) {
  ax.selectAll("text").attr("fill", t.inkSoft).style("font-size", "16px");
  ax.selectAll("line").attr("stroke", t.grid).attr("stroke-width", 1);
  ax.select(".domain").attr("stroke", t.grid).attr("stroke-width", 1);
}

g.append("text")
  .attr("x", iw / 2)
  .attr("y", ih + 66)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "18px")
  .text(EAST);

g.append("text")
  .attr("transform", "rotate(-90)")
  .attr("x", -ih / 2)
  .attr("y", -78)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "18px")
  .text(NORTH);

// Seed points at their exact coordinates, in brand green
g.append("g")
  .selectAll("circle")
  .data(pixelPoints)
  .join("circle")
  .attr("cx", (d) => d[0])
  .attr("cy", (d) => d[1])
  .attr("r", 9)
  .attr("fill", t.palette[0])
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 2.5);

// Title
const titleText = "Store Service Areas · voronoi-basic · javascript · d3 · anyplot.ai";
const titleFontSize = titleText.length > 67 ? Math.round(22 * (67 / titleText.length)) : 22;
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 60)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", `${titleFontSize}px`)
  .style("font-weight", "600")
  .text(titleText);
