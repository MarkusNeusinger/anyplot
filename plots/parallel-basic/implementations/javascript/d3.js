// anyplot.ai
// parallel-basic: Basic Parallel Coordinates Plot
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 150, right: 230, bottom: 60, left: 70 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;
const TITLE_FONT = "Georgia, 'Times New Roman', serif";

// Columns: set these to your data's column names, the dimensions in axis order
const FAMILY = "Instance Family"; // role: category
const DIMENSIONS = ["vCPUs", "Memory (GB)", "Storage (GB)", "Price ($/hr)", "Network (Gbps)"]; // role: dimension_

// Data: replace this block with your own records, one object per observation
// Cloud compute instance specs by family: vCPU, memory and storage grow together
// within a family, while price and network throughput separate the families.
const [VCPUS, MEMORY, STORAGE, PRICE, NETWORK] = DIMENSIONS;
const specs = [
  ["General Purpose", 2, 8, 80, 0.08, 5],
  ["General Purpose", 4, 16, 160, 0.16, 10],
  ["General Purpose", 8, 32, 320, 0.32, 10],
  ["General Purpose", 16, 64, 640, 0.64, 15],
  ["General Purpose", 32, 128, 1280, 1.28, 20],
  ["General Purpose", 48, 192, 1920, 1.92, 25],
  ["Compute Optimized", 4, 8, 50, 0.14, 10],
  ["Compute Optimized", 8, 16, 100, 0.28, 15],
  ["Compute Optimized", 16, 32, 200, 0.56, 20],
  ["Compute Optimized", 32, 64, 400, 1.12, 25],
  ["Compute Optimized", 48, 96, 600, 1.68, 30],
  ["Compute Optimized", 64, 128, 800, 2.24, 40],
  ["Memory Optimized", 2, 16, 100, 0.13, 10],
  ["Memory Optimized", 4, 32, 200, 0.26, 10],
  ["Memory Optimized", 8, 64, 400, 0.52, 15],
  ["Memory Optimized", 16, 128, 800, 1.04, 20],
  ["Memory Optimized", 32, 256, 1600, 2.08, 25],
  ["Memory Optimized", 48, 384, 2400, 3.12, 30],
  ["GPU Accelerated", 8, 32, 200, 0.9, 25],
  ["GPU Accelerated", 16, 64, 400, 1.8, 50],
  ["GPU Accelerated", 32, 128, 800, 3.6, 100],
  ["GPU Accelerated", 64, 256, 1600, 7.2, 100],
  ["GPU Accelerated", 96, 384, 2400, 10.8, 200],
  ["GPU Accelerated", 128, 512, 3200, 14.4, 200],
];
const data = specs.map(([family, vcpus, memory, storage, price, network]) => ({
  [FAMILY]: family,
  [VCPUS]: vcpus,
  [MEMORY]: memory,
  [STORAGE]: storage,
  [PRICE]: price,
  [NETWORK]: network,
}));

// Plot: reads only data and the constants above
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// Scales: one shared x position per dimension, one independent y scale per dimension
// (each axis spans its own min to max, which brings every variable to the same visual scale)
const xScale = d3.scalePoint().domain(DIMENSIONS).range([0, iw]);
const yScales = Object.fromEntries(
  DIMENSIONS.map((dim) => [
    dim,
    d3.scaleLinear().domain(d3.extent(data, (row) => row[dim])).nice().range([ih, 0]),
  ]),
);
const families = [...new Set(data.map((row) => row[FAMILY]))];
const colorScale = d3.scaleOrdinal().domain(families).range(t.palette);

// Lines: one polyline per observation, translucent so that bundles read darker
const lineGen = d3.line().defined((p) => p[1] != null);
g.selectAll(".instance-line")
  .data(data)
  .join("path")
  .attr("class", "instance-line")
  .attr("d", (row) => lineGen(DIMENSIONS.map((dim) => [xScale(dim), row[dim] == null ? null : yScales[dim](row[dim])])))
  .attr("fill", "none")
  .attr("stroke", (row) => colorScale(row[FAMILY]))
  .attr("stroke-width", 2.5)
  .attr("stroke-opacity", 0.55);

// Axes: one vertical d3.axisLeft per dimension, plus the dimension label above it
DIMENSIONS.forEach((dim) => {
  const axisG = g.append("g")
    .attr("transform", `translate(${xScale(dim)},0)`)
    .call(d3.axisLeft(yScales[dim]).ticks(5).tickFormat(d3.format(",~g")));
  axisG.selectAll("text").attr("fill", t.inkSoft).style("font-size", "13px")
    .attr("stroke", t.pageBg).attr("stroke-width", 5).attr("stroke-linejoin", "round")
    .style("paint-order", "stroke");
  axisG.selectAll("line").attr("stroke", t.grid);
  axisG.select(".domain").attr("stroke", t.inkSoft).attr("stroke-width", 1.5);

  g.append("text")
    .attr("x", xScale(dim)).attr("y", -22)
    .attr("text-anchor", "middle")
    .attr("fill", t.ink).style("font-size", "16px").style("font-weight", "600")
    .text(dim);
});

// Legend: one swatch per instance family in the right margin
const legend = svg.append("g").attr("transform", `translate(${margin.left + iw + 44},${margin.top + 12})`);
legend.append("text")
  .attr("fill", t.inkSoft).style("font-size", "13px").style("font-weight", "600")
  .text(FAMILY);
families.forEach((family, i) => {
  const row = legend.append("g").attr("transform", `translate(0,${30 + i * 32})`);
  row.append("rect")
    .attr("width", 16).attr("height", 16).attr("rx", 3)
    .attr("fill", colorScale(family));
  row.append("text")
    .attr("x", 24).attr("y", 13)
    .attr("fill", t.ink).style("font-size", "14px")
    .text(family);
});

// Title
const title = "Cloud Instance Specs · parallel-basic · javascript · d3 · anyplot.ai";
const titleFontSize = Math.max(15, Math.round(24 * 67 / title.length));
svg.append("text")
  .attr("x", width / 2).attr("y", 56)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-family", TITLE_FONT)
  .style("font-size", `${titleFontSize}px`)
  .style("font-weight", "600")
  .text(title);
