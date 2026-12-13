// anyplot.ai
// radar-basic: Basic Radar Chart
// Library: d3 7.9.0 | JavaScript 22.23.1
// Quality: pending | Created: 2026-07-24

//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Columns: set these to your data's column names
const COMPETENCY = "Competency"; // role: category
const PROFILES = ["Software Engineer", "Team Average"]; // role: value

// Data: replace this block with your own records, one object per row
const data = [
  { [COMPETENCY]: "Communication", "Software Engineer": 85, "Team Average": 70 },
  { [COMPETENCY]: "Technical Skills", "Software Engineer": 92, "Team Average": 75 },
  { [COMPETENCY]: "Teamwork", "Software Engineer": 78, "Team Average": 72 },
  { [COMPETENCY]: "Leadership", "Software Engineer": 65, "Team Average": 68 },
  { [COMPETENCY]: "Problem Solving", "Software Engineer": 88, "Team Average": 70 },
  { [COMPETENCY]: "Adaptability", "Software Engineer": 74, "Team Average": 71 },
];

// Plot: reads only data and the constants above
const categories = data.map((d) => d[COMPETENCY]);
const color = d3.scaleOrdinal().domain(PROFILES).range(t.palette);
const series = PROFILES.map((name) => ({ name, values: data.map((d) => d[name] ?? null) }));

// Layout
const titleSpace = 90;
const legendSpace = 70;
const cx = width / 2;
const cy = titleSpace + (height - titleSpace - legendSpace) / 2;
const radius = Math.min(width, height - titleSpace - legendSpace) / 2 - 90;
const angleSlice = (2 * Math.PI) / categories.length;
const rScale = d3.scaleLinear().domain([0, d3.max(PROFILES, (name) => d3.max(data, (d) => d[name]))]).nice().range([0, radius]);
const maxValue = rScale.domain()[1];
const gridLevels = rScale.ticks(5).filter((v) => v > 0);

const angleFor = (i) => i * angleSlice - Math.PI / 2;
const point = (i, value) => {
  const a = angleFor(i);
  return [cx + rScale(value) * Math.cos(a), cy + rScale(value) * Math.sin(a)];
};
const anchorFor = (i) => {
  const cos = Math.cos(angleFor(i));
  return cos > 0.15 ? "start" : cos < -0.15 ? "end" : "middle";
};

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);

// Grid: concentric polygons, outer ring emphasized
const ringOpacity = d3.scaleLinear().domain(d3.extent(gridLevels)).range([0.35, 0.85]);

svg.selectAll(".grid-ring")
  .data(gridLevels)
  .join("polygon")
  .attr("class", "grid-ring")
  .attr("points", (level) => categories.map((_, i) => point(i, level).join(",")).join(" "))
  .attr("fill", "none")
  .attr("stroke", t.grid)
  .attr("stroke-width", (level) => (level === maxValue ? 1.75 : 1))
  .attr("stroke-opacity", ringOpacity);

// Spokes
svg.selectAll(".spoke")
  .data(categories)
  .join("line")
  .attr("class", "spoke")
  .attr("x1", cx).attr("y1", cy)
  .attr("x2", (_, i) => point(i, maxValue)[0])
  .attr("y2", (_, i) => point(i, maxValue)[1])
  .attr("stroke", t.grid)
  .attr("stroke-width", 1);

// Radial scale values along the first spoke
svg.selectAll(".tick-label")
  .data(gridLevels)
  .join("text")
  .attr("class", "tick-label")
  .attr("x", (level) => point(0, level)[0] + 6)
  .attr("y", (level) => point(0, level)[1])
  .attr("fill", t.inkSoft)
  .attr("dominant-baseline", "middle")
  .style("font-size", "14px")
  .text((level) => level);

// Category axis labels
svg.selectAll(".cat-label")
  .data(categories)
  .join("text")
  .attr("class", "cat-label")
  .attr("x", (_, i) => point(i, maxValue * 1.14)[0])
  .attr("y", (_, i) => point(i, maxValue * 1.14)[1])
  .attr("text-anchor", (_, i) => anchorFor(i))
  .attr("dominant-baseline", "middle")
  .attr("fill", t.ink)
  .style("font-size", "18px")
  .text((d) => d);

// Data polygons + point markers
const radarLine = d3.line().defined((d) => d[0] != null).x((d) => d[0]).y((d) => d[1]).curve(d3.curveLinearClosed);
const vertex = (i, v) => (v == null ? [null, null] : point(i, v));

const seriesGroups = svg.selectAll(".series-group")
  .data(series)
  .join("g")
  .attr("class", "series-group");

seriesGroups.append("path")
  .attr("d", (d) => radarLine(d.values.map((v, i) => vertex(i, v))))
  .attr("fill", (d) => color(d.name))
  .attr("fill-opacity", 0.25)
  .attr("stroke", (d) => color(d.name))
  .attr("stroke-width", 3);

seriesGroups.selectAll("circle")
  .data((d) => d.values.flatMap((v, i) => (v == null ? [] : [{ x: point(i, v)[0], y: point(i, v)[1], name: d.name }])))
  .join("circle")
  .attr("cx", (d) => d.x)
  .attr("cy", (d) => d.y)
  .attr("r", 5)
  .attr("fill", (d) => color(d.name))
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 1.5);

// Title
svg.append("text")
  .attr("x", width / 2).attr("y", 50)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "24px")
  .style("font-weight", "600")
  .text("radar-basic · javascript · d3 · anyplot.ai");

// Legend
const legendY = height - 36;
const legendItemWidth = 260;
const legendStartX = width / 2 - (series.length * legendItemWidth) / 2;

const legendGroups = svg.selectAll(".legend-item")
  .data(series)
  .join("g")
  .attr("class", "legend-item")
  .attr("transform", (_, i) => `translate(${legendStartX + i * legendItemWidth},0)`);

legendGroups.append("rect")
  .attr("x", 0).attr("y", legendY - 12)
  .attr("width", 16).attr("height", 16)
  .attr("fill", (d) => color(d.name));

legendGroups.append("text")
  .attr("x", 24).attr("y", legendY)
  .attr("fill", t.inkSoft)
  .attr("dominant-baseline", "middle")
  .style("font-size", "18px")
  .text((d) => d.name);
