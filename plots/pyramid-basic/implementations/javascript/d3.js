// anyplot.ai
// pyramid-basic: Basic Pyramid Chart
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Columns: set these to your data's column names
const AGE = "Age group"; // role: category
const AURORA = "AuroraStream"; // role: value_left
const NOVA = "NovaPlay"; // role: value_right

// Data: streaming-service subscribers by age bracket, one object per row
const data = [
  { [AGE]: "18–24", [AURORA]: 18, [NOVA]: 42 },
  { [AGE]: "25–34", [AURORA]: 28, [NOVA]: 38 },
  { [AGE]: "35–44", [AURORA]: 35, [NOVA]: 30 },
  { [AGE]: "45–54", [AURORA]: 44, [NOVA]: 24 },
  { [AGE]: "55–64", [AURORA]: 52, [NOVA]: 26 },
  { [AGE]: "65+", [AURORA]: 46, [NOVA]: 10 },
];

// Plot: reads only data and the constants above
const margin = { top: 130, right: 70, bottom: 90, left: 70 };
const innerWidth = width - margin.left - margin.right;
const innerHeight = height - margin.top - margin.bottom;
const centerGap = 140;
const sideWidth = (innerWidth - centerGap) / 2;
const leftX0 = margin.left;
const rightX0 = margin.left + sideWidth + centerGap;
const centerX = margin.left + sideWidth + centerGap / 2;

// One symmetric scale for both sides
const maxValue = d3.max(data, (d) => Math.max(d[AURORA] ?? 0, d[NOVA] ?? 0));
const xLeft = d3.scaleLinear().domain([0, maxValue * 1.12]).nice().range([sideWidth, 0]);
const xRight = xLeft.copy().range([0, sideWidth]);
// Youngest group at the bottom, ascending upward
const y = d3
  .scaleBand()
  .domain(data.map((d) => d[AGE]).reverse())
  .range([0, innerHeight])
  .padding(0.28);

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const rows = data.filter((d) => d[AGE] != null);
const bandCenter = (d) => margin.top + y(d[AGE]) + y.bandwidth() / 2;

// Center divider
svg
  .append("line")
  .attr("x1", centerX)
  .attr("x2", centerX)
  .attr("y1", margin.top)
  .attr("y2", margin.top + innerHeight)
  .attr("stroke", t.grid)
  .attr("stroke-width", 1);

// Left bars
svg
  .selectAll(".bar-left")
  .data(rows.filter((d) => d[AURORA] != null))
  .join("rect")
  .attr("x", (d) => leftX0 + xLeft(d[AURORA]))
  .attr("y", (d) => margin.top + y(d[AGE]))
  .attr("width", (d) => sideWidth - xLeft(d[AURORA]))
  .attr("height", y.bandwidth())
  .attr("fill", t.palette[0]);

// Right bars
svg
  .selectAll(".bar-right")
  .data(rows.filter((d) => d[NOVA] != null))
  .join("rect")
  .attr("x", rightX0)
  .attr("y", (d) => margin.top + y(d[AGE]))
  .attr("width", (d) => xRight(d[NOVA]))
  .attr("height", y.bandwidth())
  .attr("fill", t.palette[1]);

// Value labels at each bar's tip
svg
  .selectAll(".value-label-left")
  .data(rows.filter((d) => d[AURORA] != null))
  .join("text")
  .attr("x", (d) => leftX0 + xLeft(d[AURORA]) - 8)
  .attr("y", bandCenter)
  .attr("dy", "0.35em")
  .attr("text-anchor", "end")
  .attr("fill", t.inkSoft)
  .style("font-size", "14px")
  .text((d) => d[AURORA]);
svg
  .selectAll(".value-label-right")
  .data(rows.filter((d) => d[NOVA] != null))
  .join("text")
  .attr("x", (d) => rightX0 + xRight(d[NOVA]) + 8)
  .attr("y", bandCenter)
  .attr("dy", "0.35em")
  .attr("text-anchor", "start")
  .attr("fill", t.inkSoft)
  .style("font-size", "14px")
  .text((d) => d[NOVA]);

// Center category labels
svg
  .selectAll(".category-label")
  .data(rows)
  .join("text")
  .attr("x", centerX)
  .attr("y", bandCenter)
  .attr("dy", "0.35em")
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text((d) => d[AGE]);

// Category axis title above the central label column
svg
  .append("text")
  .attr("x", centerX)
  .attr("y", margin.top - 14)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "16px")
  .style("font-weight", "600")
  .text(AGE);

// Value axes (bottom, mirrored: magnitudes on both sides)
const leftAxis = svg
  .append("g")
  .attr("transform", `translate(${leftX0},${margin.top + innerHeight})`)
  .call(d3.axisBottom(xLeft).ticks(5));
const rightAxis = svg
  .append("g")
  .attr("transform", `translate(${rightX0},${margin.top + innerHeight})`)
  .call(d3.axisBottom(xRight).ticks(5));
for (const axis of [leftAxis, rightAxis]) {
  axis.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
  axis.selectAll("line").attr("stroke", t.grid);
  axis.select(".domain").attr("stroke", t.inkSoft);
}

// Axis title
svg
  .append("text")
  .attr("x", margin.left + innerWidth / 2)
  .attr("y", height - 20)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "16px")
  .text("Subscribers (thousands)");

// Legend
const legend = svg.append("g").attr("transform", `translate(${margin.left + innerWidth / 2}, 78)`);
const legendItems = [
  { label: AURORA, color: t.palette[0], dx: -170 },
  { label: NOVA, color: t.palette[1], dx: 20 },
];
for (const item of legendItems) {
  legend
    .append("rect")
    .attr("x", item.dx)
    .attr("y", -12)
    .attr("width", 16)
    .attr("height", 16)
    .attr("fill", item.color);
  legend
    .append("text")
    .attr("x", item.dx + 22)
    .attr("y", 0)
    .attr("fill", t.inkSoft)
    .style("font-size", "16px")
    .text(item.label);
}

// Title
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 44)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text("pyramid-basic · javascript · d3 · anyplot.ai");
