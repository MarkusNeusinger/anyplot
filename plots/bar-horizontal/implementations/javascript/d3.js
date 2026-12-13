// anyplot.ai
// bar-horizontal: Horizontal Bar Chart
// Library: d3 7.9.0 | JavaScript 22.23.1
// Quality: pending | Created: 2026-08-05

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 110, right: 140, bottom: 90, left: 260 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Columns: set these to your data's column names
const PROJECT = "Project";  // role: category
const STARS = "GitHub Stars";  // role: value

// Data: replace this block with your own records, one object per row
// Fictional open-source projects, so no real-world star count is implied.
const data = [
  { [PROJECT]: "Quillfish", [STARS]: 46900 },
  { [PROJECT]: "Brightpath", [STARS]: 59100 },
  { [PROJECT]: "Tensorleaf", [STARS]: 68300 },
  { [PROJECT]: "Reactor Lite", [STARS]: 79400 },
  { [PROJECT]: "Flutterby", [STARS]: 89900 },
  { [PROJECT]: "Codeforge", [STARS]: 98700 },
  { [PROJECT]: "Nodegarden", [STARS]: 108200 },
  { [PROJECT]: "Campfire Learn", [STARS]: 118500 },
].sort((a, b) => a[STARS] - b[STARS]);

// Plot: reads only data and the constants above
const siFormat = d3.format("~s");
const valueFormat = d3.format(".3~s");
const maxStars = d3.max(data, (d) => d[STARS]);

// Value-driven opacity ramp: the top-ranked bar reads at full strength while
// lower-ranked bars recede slightly, adding hierarchy beyond sort order alone.
const opacity = d3.scaleLinear().domain([d3.min(data, (d) => d[STARS]), maxStars]).range([0.62, 1]);

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// Scales
const x = d3.scaleLinear().domain([0, maxStars]).nice().range([0, iw]);
const y = d3.scaleBand().domain(data.map((d) => d[PROJECT])).range([ih, 0]).padding(0.28);

// Gridlines (x-axis only, per horizontal-bar convention)
g.append("g")
  .attr("class", "grid")
  .call(d3.axisBottom(x).tickSize(ih).tickFormat(""))
  .call((sel) => sel.select(".domain").remove())
  .selectAll("line")
  .attr("stroke", t.grid);

// Axes
const xAxis = g
  .append("g")
  .attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(x).ticks(6).tickFormat(siFormat).tickSizeOuter(0));
const yAxis = g.append("g").call(d3.axisLeft(y).tickSizeOuter(0));

for (const ax of [xAxis, yAxis]) {
  ax.selectAll("text").attr("fill", t.inkSoft).style("font-size", "16px");
  ax.selectAll("line").attr("stroke", t.inkSoft);
  ax.select(".domain").attr("stroke", t.inkSoft);
}
yAxis.selectAll("line").remove();

// Bars
g.selectAll("rect.bar")
  .data(data.filter((d) => d[STARS] != null))
  .join("rect")
  .attr("class", "bar")
  .attr("x", 0)
  .attr("y", (d) => y(d[PROJECT]))
  .attr("width", (d) => x(d[STARS]))
  .attr("height", y.bandwidth())
  .attr("rx", 3)
  .attr("ry", 3)
  .attr("fill", t.palette[0])
  .attr("fill-opacity", (d) => opacity(d[STARS]));

// Value labels at bar ends
g.selectAll("text.value")
  .data(data.filter((d) => d[STARS] != null))
  .join("text")
  .attr("class", "value")
  .attr("x", (d) => x(d[STARS]) + 14)
  .attr("y", (d) => y(d[PROJECT]) + y.bandwidth() / 2)
  .attr("dy", "0.35em")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .style("font-weight", (d) => (d[STARS] === maxStars ? "700" : "500"))
  .text((d) => valueFormat(d[STARS]));

// Axis label
svg
  .append("text")
  .attr("x", margin.left + iw / 2)
  .attr("y", height - 26)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "18px")
  .text(STARS);

// Title
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 56)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "30px")
  .style("font-weight", "600")
  .text("bar-horizontal · javascript · d3 · anyplot.ai");
