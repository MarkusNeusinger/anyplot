// anyplot.ai
// dumbbell-basic: Basic Dumbbell Chart
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

const margin = { top: 95, right: 130, bottom: 90, left: 175 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Columns: set these to your data's column names
const DEPT = "Department";  // role: category
const BEFORE = "Before Policy";  // role: start_value
const AFTER = "After Policy";  // role: end_value

// Data: employee satisfaction scores (0–100) before and after a flexible work policy
const data = [
  { [DEPT]: "Research", [BEFORE]: 57, [AFTER]: 79 },
  { [DEPT]: "Engineering", [BEFORE]: 72, [AFTER]: 91 },
  { [DEPT]: "Product", [BEFORE]: 63, [AFTER]: 81 },
  { [DEPT]: "IT Support", [BEFORE]: 65, [AFTER]: 82 },
  { [DEPT]: "Design", [BEFORE]: 68, [AFTER]: 84 },
  { [DEPT]: "Operations", [BEFORE]: 71, [AFTER]: 83 },
  { [DEPT]: "Marketing", [BEFORE]: 60, [AFTER]: 71 },
  { [DEPT]: "Customer Success", [BEFORE]: 66, [AFTER]: 76 },
  { [DEPT]: "HR", [BEFORE]: 75, [AFTER]: 83 },
  { [DEPT]: "Finance", [BEFORE]: 62, [AFTER]: 69 },
];

// Plot: reads only data and the constants above
const rows = data
  .filter((d) => d[BEFORE] != null && d[AFTER] != null)
  .sort((a, b) => (b[AFTER] - b[BEFORE]) - (a[AFTER] - a[BEFORE]));

const svg = d3.select("#container").append("svg")
  .attr("width", width)
  .attr("height", height);

const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// Scales
const x = d3.scaleLinear()
  .domain(d3.extent(rows.flatMap((d) => [d[BEFORE], d[AFTER]])))
  .nice()
  .range([0, iw]);
const y = d3.scaleBand()
  .domain(rows.map((d) => d[DEPT]))
  .range([0, ih])
  .padding(0.4);

// Gradient for the connecting lines (start colour → end colour), in user space so it tracks the value axis
const grad = svg.append("defs").append("linearGradient")
  .attr("id", "line-grad")
  .attr("gradientUnits", "userSpaceOnUse")
  .attr("x1", margin.left)
  .attr("x2", margin.left + iw)
  .attr("y1", 0)
  .attr("y2", 0);
grad.append("stop").attr("offset", "0%")
  .attr("stop-color", t.palette[0]).attr("stop-opacity", 0.8);
grad.append("stop").attr("offset", "100%")
  .attr("stop-color", t.palette[1]).attr("stop-opacity", 0.8);

// Vertical gridlines
g.selectAll(".vgrid")
  .data(x.ticks(6))
  .join("line")
  .attr("x1", (d) => x(d))
  .attr("x2", (d) => x(d))
  .attr("y1", 0)
  .attr("y2", ih)
  .attr("stroke", t.grid)
  .attr("stroke-width", 1);

// X-axis
const xAxisG = g.append("g")
  .attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(x).ticks(6).tickSize(0).tickFormat(d3.format("d")));
xAxisG.select(".domain").attr("stroke", t.inkSoft);
xAxisG.selectAll(".tick text")
  .attr("fill", t.inkSoft)
  .style("font-size", "14px")
  .attr("dy", "1.3em");

// Y-axis (no domain line, categories self-label)
const yAxisG = g.append("g").call(d3.axisLeft(y).tickSize(0));
yAxisG.select(".domain").remove();
yAxisG.selectAll(".tick text")
  .attr("fill", t.inkSoft)
  .style("font-size", "14px")
  .attr("dx", "-0.6em");

// Connecting lines
g.selectAll(".dumbbell-line")
  .data(rows)
  .join("line")
  .attr("x1", (d) => x(d[BEFORE]))
  .attr("x2", (d) => x(d[AFTER]))
  .attr("y1", (d) => y(d[DEPT]) + y.bandwidth() / 2)
  .attr("y2", (d) => y(d[DEPT]) + y.bandwidth() / 2)
  .attr("stroke", "url(#line-grad)")
  .attr("stroke-width", 3);

// Start and end dots
const dotSeries = [{ key: BEFORE, color: t.palette[0] }, { key: AFTER, color: t.palette[1] }];
for (const s of dotSeries) {
  g.selectAll(null)
    .data(rows)
    .join("circle")
    .attr("cx", (d) => x(d[s.key]))
    .attr("cy", (d) => y(d[DEPT]) + y.bandwidth() / 2)
    .attr("r", 10)
    .attr("fill", s.color)
    .attr("stroke", t.pageBg)
    .attr("stroke-width", 2);
}

// Difference labels
const deltaFmt = d3.format("+d");
g.selectAll(".delta-label")
  .data(rows)
  .join("text")
  .attr("x", iw + 14)
  .attr("y", (d) => y(d[DEPT]) + y.bandwidth() / 2 + 5)
  .attr("fill", t.inkSoft)
  .style("font-size", "14px")
  .text((d) => deltaFmt(d[AFTER] - d[BEFORE]) + " pts");

// X-axis label
g.append("text")
  .attr("x", iw / 2)
  .attr("y", ih + 62)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "16px")
  .text("Satisfaction Score (0–100)");

// Legend (horizontal, centered below the title)
const legendSpacing = 170;
const legendStartX = (width - dotSeries.length * legendSpacing) / 2;
const legendY = 72;
dotSeries.forEach((s, i) => {
  const lx = legendStartX + i * legendSpacing;
  svg.append("circle")
    .attr("cx", lx + 10).attr("cy", legendY)
    .attr("r", 10)
    .attr("fill", s.color)
    .attr("stroke", t.pageBg)
    .attr("stroke-width", 1.5);
  svg.append("text")
    .attr("x", lx + 26).attr("y", legendY + 5)
    .attr("fill", t.inkSoft)
    .style("font-size", "14px")
    .text(s.key);
});

// Title, font-size scaled for the long descriptive title
const title = "Employee Satisfaction · dumbbell-basic · javascript · d3 · anyplot.ai";
const titleFontSize = title.length > 67 ? Math.round(22 * 67 / title.length) : 22;
svg.append("text")
  .attr("x", width / 2)
  .attr("y", 42)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", `${titleFontSize}px`)
  .style("font-weight", "600")
  .text(title);
