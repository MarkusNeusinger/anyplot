// anyplot.ai
// gantt-basic: Basic Gantt Chart
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 150, right: 70, bottom: 90, left: 270 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Columns: set these to your data's column names
const TASK = "Task"; // role: task
const START = "Start"; // role: start
const END = "End"; // role: end
const CATEGORY = "Category"; // role: category

// The current-date marker
const TODAY = "2026-03-19";

// Data: invented city run, grouped by phase, ordered by start date (earliest on top)
const data = [
  { [TASK]: "Set Budget and Goals", [START]: "2026-01-12", [END]: "2026-01-23", [CATEGORY]: "Planning" },
  { [TASK]: "Form Organizing Committee", [START]: "2026-01-19", [END]: "2026-02-02", [CATEGORY]: "Planning" },
  { [TASK]: "Choose Route and Date", [START]: "2026-01-26", [END]: "2026-02-13", [CATEGORY]: "Planning" },
  { [TASK]: "Apply for Street Permit", [START]: "2026-02-09", [END]: "2026-03-02", [CATEGORY]: "Permits" },
  { [TASK]: "Street Permit Review", [START]: "2026-03-02", [END]: "2026-04-06", [CATEGORY]: "Permits" },
  { [TASK]: "Medical and Safety Plan", [START]: "2026-03-09", [END]: "2026-04-13", [CATEGORY]: "Permits" },
  { [TASK]: "Build Registration Site", [START]: "2026-03-23", [END]: "2026-04-06", [CATEGORY]: "Registration" },
  { [TASK]: "Runner Registration", [START]: "2026-04-06", [END]: "2026-06-06", [CATEGORY]: "Registration" },
  { [TASK]: "Recruit Volunteers", [START]: "2026-04-20", [END]: "2026-05-25", [CATEGORY]: "Event" },
  { [TASK]: "Order Medals and Bibs", [START]: "2026-05-04", [END]: "2026-05-25", [CATEGORY]: "Event" },
  { [TASK]: "Packet Pickup", [START]: "2026-06-11", [END]: "2026-06-13", [CATEGORY]: "Event" },
  { [TASK]: "Course Setup", [START]: "2026-06-12", [END]: "2026-06-14", [CATEGORY]: "Event" },
  { [TASK]: "Race Day", [START]: "2026-06-14", [END]: "2026-06-15", [CATEGORY]: "Event" },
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
  .range([0, iw]);

// Ticks every two weeks from the first start (every four weeks on a plan longer than 230 days)
const spanDays = (x.domain()[1] - x.domain()[0]) / 864e5;
const tickDates = d3.utcDay.range(x.domain()[0], x.domain()[1], spanDays > 230 ? 28 : 14).concat(
  spanDays % (spanDays > 230 ? 28 : 14) === 0 ? [x.domain()[1]] : []
);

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
  .text("City Run · gantt-basic · javascript · d3 · anyplot.ai");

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
  .attr("y", (d) => y(d[TASK]) - (y.step() - y.bandwidth()) / 2)
  .attr("width", iw)
  .attr("height", y.step())
  .attr("fill", t.elevatedBg)
  .attr("opacity", (_d, i) => (i % 2 === 0 ? 0.5 : 0));

// --- Vertical gridlines (aligned to x-axis ticks) -----------------------
g.append("g")
  .attr("class", "grid")
  .selectAll("line")
  .data(tickDates)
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
  .call(d3.axisBottom(x).tickValues(tickDates).tickFormat(d3.utcFormat("%b %-d")).tickSizeOuter(0));
xAxis.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
xAxis.selectAll("line").attr("stroke", t.grid);
xAxis.select(".domain").attr("stroke", t.inkSoft);

const yAxis = g.append("g").call(d3.axisLeft(y).tickSize(0));
yAxis.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
yAxis.select(".domain").remove();

// --- Task bars -------------------------------------------------------------
g.selectAll(".task-bar")
  .data(tasks)
  .join("rect")
  .attr("class", "task-bar")
  .attr("x", (d) => x(d.start))
  .attr("y", (d) => y(d[TASK]))
  .attr("width", (d) => Math.max(2, x(d.end) - x(d.start)))
  .attr("height", y.bandwidth())
  .attr("rx", (d) => Math.max(0, Math.min(4, (x(d.end) - x(d.start)) / 2)))
  .attr("fill", (d) => color(d[CATEGORY]));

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
  .style("font-size", "15px")
  .text(`Today, ${d3.utcFormat("%b %-d")(referenceDate)}`);

// --- X axis title ----------------------------------------------------------
g.append("text")
  .attr("x", iw / 2)
  .attr("y", ih + 62)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text(`Date (${referenceDate.getUTCFullYear()})`);
