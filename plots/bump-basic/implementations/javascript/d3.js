// anyplot.ai
// bump-basic: Basic Bump Chart
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 90, right: 190, bottom: 70, left: 70 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Columns: set these to your data's column names
const ENTITY = "App"; // role: entity
const PERIOD = "Quarter"; // role: period
const RANK = "Hiking App Download Rank"; // role: rank

// Data: hiking app rank by downloads, quarterly
const quarters = ["Q1 '24", "Q2 '24", "Q3 '24", "Q4 '24", "Q1 '25", "Q2 '25"];
const rankings = [
  { entity: "Fellmoss", ranks: [1, 1, 1, 1, 2, 1] },
  { entity: "Bootlark", ranks: [2, 3, 2, 3, 1, 2] },
  { entity: "Hikemoor", ranks: [4, 2, 3, 2, 3, 3] },
  { entity: "Stilepath", ranks: [3, 4, 4, 4, 4, 4] },
  { entity: "Mapwillow", ranks: [5, 5, 6, 6, 6, 5] },
  { entity: "Trailfern", ranks: [6, 6, 5, 5, 5, 6] },
];
const data = rankings.flatMap((d) =>
  d.ranks.map((rank, i) => ({ [ENTITY]: d.entity, [PERIOD]: quarters[i], [RANK]: rank }))
);

// Plot: reads only data and the constants above
const ranked = data.filter((d) => d[RANK] != null);
const periods = Array.from(new Set(data.map((d) => d[PERIOD])));
const entities = Array.from(new Set(data.map((d) => d[ENTITY])));
const [minRank, maxRank] = d3.extent(ranked, (d) => d[RANK]);
const rankTicks = d3.range(minRank, maxRank + 1);

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// Scales
const x = d3.scalePoint().domain(periods).range([0, iw]).padding(0.5);
const y = d3.scaleLinear().domain([minRank, maxRank]).range([0, ih]);
const color = d3.scaleOrdinal().domain(entities).range(t.palette);

// Horizontal rank gridlines
g.selectAll(".rank-grid")
  .data(rankTicks)
  .join("line")
  .attr("x1", 0)
  .attr("x2", iw)
  .attr("y1", (r) => y(r))
  .attr("y2", (r) => y(r))
  .attr("stroke", t.grid)
  .attr("stroke-width", 1);

// Axes
const xAxis = g.append("g").attr("transform", `translate(0,${ih})`).call(d3.axisBottom(x));
const yAxis = g.append("g").call(d3.axisLeft(y).tickValues(rankTicks).tickFormat((r) => `#${r}`));
for (const ax of [xAxis, yAxis]) {
  ax.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
  ax.selectAll("line").attr("stroke", t.grid);
  ax.select(".domain").attr("stroke", t.inkSoft);
}

// Bump lines: one smooth line per entity through its rank at every period
const line = d3
  .line()
  .x((d) => x(d[PERIOD]))
  .y((d) => y(d[RANK]))
  .curve(d3.curveBumpX);

g.selectAll(".bump-line")
  .data(d3.group(ranked, (d) => d[ENTITY]))
  .join("path")
  .attr("fill", "none")
  .attr("stroke", ([entity]) => color(entity))
  .attr("stroke-width", 3)
  .attr("stroke-linecap", "round")
  .attr("d", ([, rows]) => line(rows));

// Dot markers centered on the rank at each period
g.selectAll(".dot")
  .data(ranked)
  .join("circle")
  .attr("cx", (d) => x(d[PERIOD]))
  .attr("cy", (d) => y(d[RANK]))
  .attr("r", 9)
  .attr("fill", (d) => color(d[ENTITY]))
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 2)
  .append("title")
  .text((d) => `${d[ENTITY]}, ${d[PERIOD]}: rank #${d[RANK]}`);

// End-of-line entity labels (direct labels alongside color)
const lastPeriod = periods[periods.length - 1];
g.selectAll(".end-label")
  .data(ranked.filter((d) => d[PERIOD] === lastPeriod))
  .join("text")
  .attr("x", iw + 16)
  .attr("y", (d) => y(d[RANK]))
  .attr("dy", "0.35em")
  .attr("fill", (d) => color(d[ENTITY]))
  .style("font-size", "16px")
  .style("font-weight", "600")
  .text((d) => d[ENTITY]);

// Title
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 44)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text("bump-basic · javascript · d3 · anyplot.ai");

// Axis titles
svg
  .append("text")
  .attr("x", margin.left + iw / 2)
  .attr("y", height - 16)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text(PERIOD);

svg
  .append("text")
  .attr("transform", `translate(24, ${margin.top + ih / 2}) rotate(-90)`)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text(RANK);
