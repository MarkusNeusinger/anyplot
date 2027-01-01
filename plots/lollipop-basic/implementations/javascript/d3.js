// anyplot.ai
// lollipop-basic: Basic Lollipop Chart
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 80, right: 130, bottom: 80, left: 215 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Columns: set these to your data's column names
const MUSEUM = "Museum";  // role: category
const VISITORS = "Annual visitors (millions, 2019)";  // role: value

// Data: world's most-visited museums, one record per museum
const data = [
  { [MUSEUM]: "National Gallery of Art", [VISITORS]: 4.1 },
  { [MUSEUM]: "Reina Sofía", [VISITORS]: 4.4 },
  { [MUSEUM]: "State Hermitage", [VISITORS]: 5.0 },
  { [MUSEUM]: "National Gallery", [VISITORS]: 6.0 },
  { [MUSEUM]: "Tate Modern", [VISITORS]: 6.1 },
  { [MUSEUM]: "British Museum", [VISITORS]: 6.2 },
  { [MUSEUM]: "Metropolitan Museum", [VISITORS]: 6.5 },
  { [MUSEUM]: "Vatican Museums", [VISITORS]: 6.9 },
  { [MUSEUM]: "Nat'l Museum of China", [VISITORS]: 7.4 },
  { [MUSEUM]: "Louvre", [VISITORS]: 9.6 },
];

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[VISITORS] != null);
const svg = d3.select("#container").append("svg")
  .attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// Scales: largest value on top
const x = d3.scaleLinear()
  .domain([0, d3.max(rows, (d) => d[VISITORS]) * 1.15])
  .range([0, iw]);
const y = d3.scaleBand()
  .domain(d3.sort(rows, (a, b) => d3.descending(a[VISITORS], b[VISITORS])).map((d) => d[MUSEUM]))
  .range([0, ih])
  .padding(0.45);
const cy = (d) => y(d[MUSEUM]) + y.bandwidth() / 2;

// Vertical gridlines
g.selectAll(".grid")
  .data(x.ticks(6))
  .join("line")
  .attr("class", "grid")
  .attr("x1", (d) => x(d)).attr("x2", (d) => x(d))
  .attr("y1", 0).attr("y2", ih)
  .attr("stroke", t.grid)
  .attr("stroke-width", 1);

// Axes
const xAxisG = g.append("g").attr("transform", `translate(0,${ih})`).call(
  d3.axisBottom(x).ticks(6).tickSize(0).tickPadding(12).tickFormat((d) => `${d}M`)
);
const yAxisG = g.append("g").call(d3.axisLeft(y).tickSize(0).tickPadding(10));

xAxisG.selectAll("text").attr("fill", t.inkSoft).style("font-size", "16px");
xAxisG.select(".domain").remove();
yAxisG.selectAll("text").attr("fill", t.inkSoft).style("font-size", "16px");
yAxisG.select(".domain").attr("stroke", t.inkSoft);

// Stems
g.selectAll(".stem")
  .data(rows)
  .join("line")
  .attr("class", "stem")
  .attr("x1", 0)
  .attr("x2", (d) => x(d[VISITORS]))
  .attr("y1", cy)
  .attr("y2", cy)
  .attr("stroke", t.palette[0])
  .attr("stroke-width", 2.5);

// Dots
g.selectAll(".dot")
  .data(rows)
  .join("circle")
  .attr("class", "dot")
  .attr("cx", (d) => x(d[VISITORS]))
  .attr("cy", cy)
  .attr("r", 10)
  .attr("fill", t.palette[0])
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 2.5)
  .append("title")
  .text((d) => `${d[MUSEUM]}: ${d[VISITORS].toFixed(1)} million visitors`);

// Value labels
g.selectAll(".val")
  .data(rows)
  .join("text")
  .attr("class", "val")
  .attr("x", (d) => x(d[VISITORS]) + 18)
  .attr("y", cy)
  .attr("dy", "0.35em")
  .attr("fill", t.inkSoft)
  .style("font-size", "16px")
  .text((d) => `${d[VISITORS].toFixed(1)}M`);

// X-axis label
g.append("text")
  .attr("x", iw / 2)
  .attr("y", ih + 60)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "18px")
  .text(VISITORS);

// Title
svg.append("text")
  .attr("x", width / 2)
  .attr("y", 48)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text("lollipop-basic · javascript · d3 · anyplot.ai");
