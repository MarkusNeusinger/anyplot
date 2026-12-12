// anyplot.ai
// area-basic: Basic Area Chart
// Library: d3 7.9.0 | JavaScript 22.22.3
// Quality: pending | Created: 2026-06-02
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 110, right: 80, bottom: 90, left: 110 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Columns: set these to your data's column names
const DATE = "Date (2026)"; // role: x
const VISITORS = "Daily visitors"; // role: y

// Seeded generator: the browser has no seeded RNG
function lcg(seed) {
  let s = seed >>> 0;
  return () => {
    s = (s * 1664525 + 1013904223) >>> 0;
    return s / 4294967296;
  };
}
const rnd = lcg(42);

// Data: daily visitors to a documentation site across a quarter
const data = Array.from({ length: 90 }, (_, i) => {
  const date = new Date(Date.UTC(2026, 2, 1) + i * 86400000);
  const dayOfWeek = date.getUTCDay();
  const weekendDip = dayOfWeek === 0 || dayOfWeek === 6 ? -1200 : 0;
  const noise = (rnd() - 0.5) * 900;
  const visitors = Math.max(0, Math.round(4600 + i * 38 + weekendDip + noise));
  return { [DATE]: date.toISOString().slice(0, 10), [VISITORS]: visitors };
});

// Plot
const rows = data
  .filter((d) => d[DATE] != null && d[VISITORS] != null)
  .map((d) => ({ x: new Date(d[DATE]), y: d[VISITORS] }));

// SVG mount
const svg = d3
  .select("#container")
  .append("svg")
  .attr("width", width)
  .attr("height", height);
const g = svg
  .append("g")
  .attr("transform", `translate(${margin.left},${margin.top})`);

// Scales
const x = d3
  .scaleUtc()
  .domain(d3.extent(rows, (d) => d.x))
  .range([0, iw]);
const y = d3
  .scaleLinear()
  .domain([0, d3.max(rows, (d) => d.y) * 1.08])
  .nice()
  .range([ih, 0]);

// Gridlines — y-axis only
g.append("g")
  .attr("class", "grid")
  .call(d3.axisLeft(y).tickSize(-iw).tickFormat("").ticks(6))
  .call((axis) => {
    axis.select(".domain").remove();
    axis.selectAll("line").attr("stroke", t.grid).attr("stroke-width", 1);
  });

// Gradient — brand green fading toward the page background
const defs = svg.append("defs");
const gradient = defs
  .append("linearGradient")
  .attr("id", "area-fill")
  .attr("x1", 0)
  .attr("y1", 0)
  .attr("x2", 0)
  .attr("y2", 1);
gradient
  .append("stop")
  .attr("offset", "0%")
  .attr("stop-color", t.palette[0])
  .attr("stop-opacity", 0.55);
gradient
  .append("stop")
  .attr("offset", "100%")
  .attr("stop-color", t.palette[0])
  .attr("stop-opacity", 0.05);

// Area
const area = d3
  .area()
  .x((d) => x(d.x))
  .y0(ih)
  .y1((d) => y(d.y))
  .curve(d3.curveMonotoneX);

g.append("path").datum(rows).attr("fill", "url(#area-fill)").attr("d", area);

// Line on top of area for definition
const line = d3
  .line()
  .x((d) => x(d.x))
  .y((d) => y(d.y))
  .curve(d3.curveMonotoneX);

g.append("path")
  .datum(rows)
  .attr("fill", "none")
  .attr("stroke", t.palette[0])
  .attr("stroke-width", 3)
  .attr("d", line);

// Axes
const xAxis = g
  .append("g")
  .attr("transform", `translate(0,${ih})`)
  .call(
    d3
      .axisBottom(x)
      .ticks(d3.utcWeek.every(2))
      .tickFormat(d3.utcFormat("%b %d")),
  );

const yAxis = g
  .append("g")
  .call(d3.axisLeft(y).ticks(6).tickFormat(d3.format("~s")));

for (const ax of [xAxis, yAxis]) {
  ax.selectAll("text").attr("fill", t.inkSoft).style("font-size", "16px");
  ax.select(".domain").attr("stroke", t.inkSoft).attr("stroke-width", 1);
  ax.selectAll(".tick line").remove();
}

// Axis labels
svg
  .append("text")
  .attr("x", margin.left + iw / 2)
  .attr("y", height - 28)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "18px")
  .text(DATE);

svg
  .append("text")
  .attr("transform", `translate(36, ${margin.top + ih / 2}) rotate(-90)`)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "18px")
  .text(VISITORS);

// Title
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 58)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "26px")
  .style("font-weight", "600")
  .text("area-basic · javascript · d3 · anyplot.ai");
