// anyplot.ai
// gantt-basic: Basic Gantt Chart
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 150, right: 70, bottom: 70, left: 270 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Columns: set these to your data's column names
const TASK = "Task"; // role: task
const START = "Start"; // role: start
const END = "End"; // role: end
const CATEGORY = "Category"; // role: category

// The current-date marker
const TODAY = "2026-03-16";

// Data: website redesign project schedule, grouped by category, then by start date (earliest on top)
const data = [
  { [TASK]: "Requirements Gathering", [START]: "2026-01-05", [END]: "2026-01-16", [CATEGORY]: "Planning" },
  { [TASK]: "Stakeholder Interviews", [START]: "2026-01-12", [END]: "2026-01-23", [CATEGORY]: "Planning" },
  { [TASK]: "Budget Approval", [START]: "2026-01-19", [END]: "2026-01-26", [CATEGORY]: "Planning" },
  { [TASK]: "Wireframe Design", [START]: "2026-01-26", [END]: "2026-02-13", [CATEGORY]: "Design" },
  { [TASK]: "Visual Design", [START]: "2026-02-09", [END]: "2026-02-27", [CATEGORY]: "Design" },
  { [TASK]: "Design Review", [START]: "2026-02-23", [END]: "2026-02-27", [CATEGORY]: "Design" },
  { [TASK]: "Frontend Development", [START]: "2026-02-02", [END]: "2026-04-10", [CATEGORY]: "Development" },
  { [TASK]: "Backend Development", [START]: "2026-02-02", [END]: "2026-04-24", [CATEGORY]: "Development" },
  { [TASK]: "API Integration", [START]: "2026-04-06", [END]: "2026-05-01", [CATEGORY]: "Development" },
  { [TASK]: "Unit Testing", [START]: "2026-04-20", [END]: "2026-05-07", [CATEGORY]: "Testing" },
  { [TASK]: "Integration Testing", [START]: "2026-05-04", [END]: "2026-05-22", [CATEGORY]: "Testing" },
  { [TASK]: "User Acceptance Testing", [START]: "2026-05-18", [END]: "2026-05-29", [CATEGORY]: "Testing" },
  { [TASK]: "Production Launch", [START]: "2026-06-01", [END]: "2026-06-05", [CATEGORY]: "Testing" },
];

// Plot: reads only data and the constants above
const tasks = data
  .filter((d) => d[START] != null && d[END] != null)
  .map((d) => ({ ...d, start: new Date(d[START]), end: new Date(d[END]) }));
const categories = [...new Set(data.map((d) => d[CATEGORY]))];
const color = d3.scaleOrdinal().domain(categories).range(t.palette);
const referenceDate = new Date(TODAY);
const legendStep = 160;

// --- Scales ------------------------------------------------------------------
const x = d3
  .scaleUtc()
  .domain([d3.min(tasks, (d) => d.start), d3.max(tasks, (d) => d.end)])
  .nice(d3.utcMonth)
  .range([0, iw]);

const y = d3
  .scaleBand()
  .domain(tasks.map((d) => d[TASK]))
  .range([0, ih])
  .padding(0.35);

// --- SVG mount ---------------------------------------------------------------
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);

// --- Title ---------------------------------------------------------------------
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 54)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "24px")
  .style("font-weight", "600")
  .text("gantt-basic · javascript · d3 · anyplot.ai");

// --- Legend (category color key) ---------------------------------------------
const legend = svg
  .append("g")
  .attr("transform", `translate(${width - margin.right - categories.length * legendStep},96)`);
const legendItem = legend
  .selectAll("g")
  .data(categories)
  .join("g")
  .attr("transform", (_d, i) => `translate(${i * legendStep},0)`);
legendItem
  .append("rect")
  .attr("width", 16)
  .attr("height", 16)
  .attr("rx", 3)
  .attr("fill", (d) => color(d));
legendItem
  .append("text")
  .attr("x", 24)
  .attr("y", 13)
  .attr("fill", t.inkSoft)
  .style("font-size", "15px")
  .text((d) => d);

const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// --- Row banding (alternating rows aid scanning across many tasks) -----------
g.selectAll(".row-band")
  .data(tasks)
  .join("rect")
  .attr("class", "row-band")
  .attr("x", 0)
  .attr("y", (d) => y(d[TASK]))
  .attr("width", iw)
  .attr("height", y.bandwidth() / (1 - 0.35))
  .attr("fill", t.elevatedBg)
  .attr("opacity", (_d, i) => (i % 2 === 0 ? 0.5 : 0));

// --- Vertical gridlines (aligned to x-axis month ticks) -----------------------
g.append("g")
  .attr("class", "grid")
  .selectAll("line")
  .data(x.ticks(d3.utcMonth.every(1)))
  .join("line")
  .attr("x1", (d) => x(d))
  .attr("x2", (d) => x(d))
  .attr("y1", 0)
  .attr("y2", ih)
  .attr("stroke", t.grid);

// --- Axes ----------------------------------------------------------------------
const xAxis = g
  .append("g")
  .attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(x).ticks(d3.utcMonth.every(1)).tickFormat(d3.utcFormat("%b")).tickSizeOuter(0));
xAxis.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
xAxis.selectAll("line").attr("stroke", t.grid);
xAxis.select(".domain").attr("stroke", t.inkSoft);

const yAxis = g.append("g").call(d3.axisLeft(y).tickSize(0));
yAxis.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
yAxis.select(".domain").remove();

// --- Reference line (current-date marker) -------------------------------------
g.append("line")
  .attr("x1", x(referenceDate))
  .attr("x2", x(referenceDate))
  .attr("y1", -12)
  .attr("y2", ih)
  .attr("stroke", t.ink)
  .attr("stroke-width", 2)
  .attr("stroke-dasharray", "6,4");
g.append("text")
  .attr("x", x(referenceDate))
  .attr("y", -18)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "13px")
  .text("Today");

// --- Task bars -------------------------------------------------------------
g.selectAll(".task-bar")
  .data(tasks)
  .join("rect")
  .attr("class", "task-bar")
  .attr("x", (d) => x(d.start))
  .attr("y", (d) => y(d[TASK]))
  .attr("width", (d) => Math.max(2, x(d.end) - x(d.start)))
  .attr("height", y.bandwidth())
  .attr("rx", 4)
  .attr("fill", (d) => color(d[CATEGORY]));
