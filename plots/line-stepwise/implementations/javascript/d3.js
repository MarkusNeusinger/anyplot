// anyplot.ai
// line-stepwise: Step Line Plot
// Library: d3 7.9.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-05

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 90, right: 60, bottom: 90, left: 110 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Columns: set these to your data's column names
const HOUR = "Hour of Day"; // role: x
const AGENTS = "Active Support Agents"; // role: y

// Data: call-center staffing level, one row per shift change (held until the next row)
const data = [
  { [HOUR]: 0, [AGENTS]: 3 },
  { [HOUR]: 6, [AGENTS]: 6 },
  { [HOUR]: 9, [AGENTS]: 10 },
  { [HOUR]: 12, [AGENTS]: 8 },
  { [HOUR]: 14, [AGENTS]: 12 },
  { [HOUR]: 18, [AGENTS]: 7 },
  { [HOUR]: 22, [AGENTS]: 3 },
  { [HOUR]: 24, [AGENTS]: 3 },
];

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[HOUR] != null && d[AGENTS] != null);
// Rows where the level changes carry a marker; the closing row only ends the last plateau.
const changePoints = rows.slice(0, -1);

// --- SVG mount ----------------------------------------------------------------
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// --- Scales ---------------------------------------------------------------
const x = d3.scaleLinear().domain(d3.extent(rows, (d) => d[HOUR])).range([0, iw]);
const y = d3
  .scaleLinear()
  .domain([0, d3.max(rows, (d) => d[AGENTS])])
  .nice()
  .range([ih, 0]);

// --- Y gridlines (subtle, data ink stays uncontested) ----------------------
g.append("g")
  .selectAll("line")
  .data(y.ticks(6))
  .join("line")
  .attr("x1", 0)
  .attr("x2", iw)
  .attr("y1", (d) => y(d))
  .attr("y2", (d) => y(d))
  .attr("stroke", t.grid)
  .attr("stroke-width", 1);

// --- Area fill under the step curve (brand color, low alpha) --------------
const area = d3
  .area()
  .curve(d3.curveStepAfter)
  .x((d) => x(d[HOUR]))
  .y0(ih)
  .y1((d) => y(d[AGENTS]));

g.append("path").datum(rows).attr("d", area).attr("fill", t.palette[0]).attr("fill-opacity", 0.12);

// --- Step line ---------------------------------------------------------------
const line = d3
  .line()
  .curve(d3.curveStepAfter)
  .x((d) => x(d[HOUR]))
  .y((d) => y(d[AGENTS]));

g.append("path")
  .datum(rows)
  .attr("d", line)
  .attr("fill", "none")
  .attr("stroke", t.palette[0])
  .attr("stroke-width", 3.5)
  .attr("stroke-linejoin", "round");

// --- Markers at each shift-change vertex -----------------------------------
g.selectAll("circle")
  .data(changePoints)
  .join("circle")
  .attr("cx", (d) => x(d[HOUR]))
  .attr("cy", (d) => y(d[AGENTS]))
  .attr("r", 8)
  .attr("fill", t.palette[0])
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 2);

// --- Peak callout (highlights the single highest staffing vertex) ---------
const peak = changePoints.reduce((a, b) => (b[AGENTS] > a[AGENTS] ? b : a));
g.append("text")
  .attr("x", x(peak[HOUR]) + 14)
  .attr("y", y(peak[AGENTS]) - 10)
  .attr("text-anchor", "start")
  .attr("fill", t.ink)
  .style("font-size", "14px")
  .style("font-weight", "600")
  .text(`Peak: ${peak[AGENTS]} agents`);

// --- Axes -------------------------------------------------------------------
const xAxis = g
  .append("g")
  .attr("transform", `translate(0,${ih})`)
  .call(
    d3
      .axisBottom(x)
      .tickValues(d3.range(x.domain()[0], x.domain()[1] + 1, 3))
      .tickFormat((d) => `${d}:00`),
  );
const yAxis = g.append("g").call(d3.axisLeft(y).ticks(6));
for (const ax of [xAxis, yAxis]) {
  ax.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
  ax.selectAll("line").attr("stroke", t.inkSoft);
  ax.select(".domain").attr("stroke", t.inkSoft);
}
// Hide the y-axis vertical domain line for a clean L-shape without a right/top frame.
yAxis.select(".domain").remove();
yAxis.selectAll("line").remove();

// --- Axis labels --------------------------------------------------------------
g.append("text")
  .attr("x", iw / 2)
  .attr("y", ih + 60)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "17px")
  .text(HOUR);

g.append("text")
  .attr("transform", "rotate(-90)")
  .attr("x", -ih / 2)
  .attr("y", -80)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "17px")
  .text(AGENTS);

// --- Title --------------------------------------------------------------------
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 48)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "26px")
  .style("font-weight", "700")
  .text("line-stepwise · javascript · d3 · anyplot.ai");
