// anyplot.ai
// histogram-overlapping: Overlapping Histograms
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 130, right: 260, bottom: 110, left: 130 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Constants
const BIN_WIDTH = 5; // score points per bin, shared by every group

// Columns: set these to your data's column names
const SCORE = "Test Score"; // role: values
const GROUP = "Group"; // role: group
const COUNT = "Number of Students"; // role: extra

// Data: replace this block with your own records, one object per row
const makeLcg = (seed) => {
  let state = seed;
  return () => {
    state = (state * 1664525 + 1013904223) % 4294967296;
    return state / 4294967296;
  };
};
const rng = makeLcg(42);
const randomNormal = (mean, sd) => {
  const u1 = Math.max(rng(), 1e-9);
  const u2 = rng();
  return mean + Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2) * sd;
};
const data = [
  ["Control group", 68, 11],
  ["Treatment group", 78, 10],
].flatMap(([label, mean, sd]) =>
  Array.from({ length: 260 }, () => ({
    [GROUP]: label,
    [SCORE]: Math.min(100, Math.max(0, randomNormal(mean, sd))),
  }))
);

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[SCORE] != null);
const groups = Array.from(new Set(rows.map((d) => d[GROUP])));

// Shared bin edges across all groups, tightened to the data range
const [dataMin, dataMax] = d3.extent(rows, (d) => d[SCORE]);
const domainMin = Math.floor(dataMin / BIN_WIDTH) * BIN_WIDTH - BIN_WIDTH;
const domainMax = Math.ceil(dataMax / BIN_WIDTH) * BIN_WIDTH;
const binner = d3
  .bin()
  .domain([domainMin, domainMax])
  .thresholds(d3.range(domainMin + BIN_WIDTH, domainMax, BIN_WIDTH)); // inner edges only: the last bin is closed and holds domainMax

const binsByGroup = groups.map((grp) => ({
  label: grp,
  bins: binner(rows.filter((d) => d[GROUP] === grp).map((d) => d[SCORE])),
  mean: d3.mean(rows.filter((d) => d[GROUP] === grp), (d) => d[SCORE]),
}));
const maxCount = d3.max(binsByGroup.flatMap((g) => g.bins.map((b) => b.length)));

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// Scales
const x = d3.scaleLinear().domain([domainMin, domainMax]).range([0, iw]);
const y = d3.scaleLinear().domain([0, maxCount]).nice().range([ih, 0]);
const color = d3.scaleOrdinal().domain(groups).range(t.palette);

// Gridlines (y-axis only)
g.append("g")
  .attr("class", "grid")
  .call(d3.axisLeft(y).tickSize(-iw).tickFormat(""))
  .call((sel) => sel.select(".domain").remove())
  .selectAll("line")
  .attr("stroke", t.grid);

// Axes
const xAxis = g
  .append("g")
  .attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(x).ticks(10));
const yAxis = g.append("g").call(d3.axisLeft(y).ticks(6));
for (const ax of [xAxis, yAxis]) {
  ax.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
  ax.selectAll("line").attr("stroke", t.grid);
  ax.select(".domain").attr("stroke", t.inkSoft);
}
xAxis.selectAll(".tick line").remove();
yAxis.selectAll(".tick line").remove();

// Overlapping histogram bars, all rising from the same baseline
for (const grp of binsByGroup) {
  g.append("g")
    .selectAll("rect")
    .data(grp.bins)
    .join("rect")
    .attr("x", (d) => x(d.x0) + 1)
    .attr("y", (d) => y(d.length))
    .attr("width", (d) => Math.max(0, x(d.x1) - x(d.x0) - 2))
    .attr("height", (d) => ih - y(d.length))
    .attr("fill", color(grp.label))
    .attr("fill-opacity", 0.55)
    .attr("stroke", color(grp.label))
    .attr("stroke-width", 1.5)
    .append("title")
    .text((d) => `${grp.label}, ${d.x0}–${d.x1}: ${d.length} ${d.length === 1 ? "student" : "students"}`);
}

// Mean markers: dashed group-colored line, label in ink for contrast on both pages
const meanLine = d3.line();
binsByGroup.forEach((grp, i) => {
  const mx = x(grp.mean);
  const topY = -(16 + (i % 2) * 24);
  g.append("path")
    .attr("d", meanLine([[mx, ih], [mx, topY]]))
    .attr("fill", "none")
    .attr("stroke", color(grp.label))
    .attr("stroke-width", 2)
    .attr("stroke-dasharray", "6,4");
  g.append("text")
    .attr("x", mx)
    .attr("y", topY - 8)
    .attr("text-anchor", "middle")
    .attr("fill", t.ink)
    .style("font-size", "14px")
    .style("font-weight", "600")
    .text(`${grp.label} mean: ${grp.mean.toFixed(1)}`);
});

// Axis labels
g.append("text")
  .attr("x", iw / 2)
  .attr("y", ih + 68)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text(SCORE);

g.append("text")
  .attr("transform", "rotate(-90)")
  .attr("x", -ih / 2)
  .attr("y", -92)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text(COUNT);

// Legend
const legend = svg
  .append("g")
  .attr("transform", `translate(${margin.left + iw + 48},${margin.top + 24})`);

groups.forEach((grp, i) => {
  const row = legend.append("g").attr("transform", `translate(0,${i * 46})`);
  row
    .append("rect")
    .attr("width", 26)
    .attr("height", 26)
    .attr("fill", color(grp))
    .attr("fill-opacity", 0.55)
    .attr("stroke", color(grp))
    .attr("stroke-width", 1.5);
  row
    .append("text")
    .attr("x", 38)
    .attr("y", 20)
    .attr("fill", t.inkSoft)
    .style("font-size", "16px")
    .text(grp);
});

// Title
const title = "A/B Test Scores · histogram-overlapping · javascript · d3 · anyplot.ai";
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 60)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", `${Math.round(22 * Math.min(1, 67 / title.length))}px`)
  .style("font-weight", "600")
  .text(title);
