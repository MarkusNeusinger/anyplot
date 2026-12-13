// anyplot.ai
// step-basic: Basic Step Plot
// Library: d3 7.9.0 | JavaScript 22.23.1
// Quality: pending | Created: 2026-07-25

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 110, right: 70, bottom: 110, left: 130 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Columns: set these to your data's column names
const HOUR = "Hour of Day"; // role: x
const UNITS = "Warehouse Inventory (units)"; // role: y

// Data: hourly warehouse inventory, restocked at hour 8 and 16
const data = [
  { [HOUR]: 0, [UNITS]: 480 },
  { [HOUR]: 1, [UNITS]: 460 },
  { [HOUR]: 2, [UNITS]: 460 },
  { [HOUR]: 3, [UNITS]: 435 },
  { [HOUR]: 4, [UNITS]: 435 },
  { [HOUR]: 5, [UNITS]: 410 },
  { [HOUR]: 6, [UNITS]: 390 },
  { [HOUR]: 7, [UNITS]: 365 },
  { [HOUR]: 8, [UNITS]: 600 },
  { [HOUR]: 9, [UNITS]: 575 },
  { [HOUR]: 10, [UNITS]: 550 },
  { [HOUR]: 11, [UNITS]: 550 },
  { [HOUR]: 12, [UNITS]: 515 },
  { [HOUR]: 13, [UNITS]: 490 },
  { [HOUR]: 14, [UNITS]: 460 },
  { [HOUR]: 15, [UNITS]: 425 },
  { [HOUR]: 16, [UNITS]: 620 },
  { [HOUR]: 17, [UNITS]: 600 },
  { [HOUR]: 18, [UNITS]: 580 },
  { [HOUR]: 19, [UNITS]: 555 },
  { [HOUR]: 20, [UNITS]: 530 },
  { [HOUR]: 21, [UNITS]: 510 },
  { [HOUR]: 22, [UNITS]: 490 },
  { [HOUR]: 23, [UNITS]: 470 },
];

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[HOUR] != null && d[UNITS] != null);
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// Scales
const x = d3
  .scaleLinear()
  .domain(d3.extent(rows, (d) => d[HOUR]))
  .range([0, iw]);
const yMin = d3.min(rows, (d) => d[UNITS]);
const y = d3
  .scaleLinear()
  .domain([yMin * 0.83, d3.max(rows, (d) => d[UNITS])])
  .nice()
  .range([ih, 0]);

// Gridlines (y-axis only)
g.append("g")
  .attr("class", "grid")
  .call(d3.axisLeft(y).tickSize(-iw).tickFormat(""))
  .call((sel) => sel.select(".domain").remove())
  .selectAll("line")
  .attr("stroke", t.grid);

// Step line (post style: value holds until the next reading)
const stepLine = d3
  .line()
  .x((d) => x(d[HOUR]))
  .y((d) => y(d[UNITS]))
  .curve(d3.curveStepAfter);

g.append("path")
  .datum(rows)
  .attr("fill", "none")
  .attr("stroke", t.palette[0])
  .attr("stroke-width", 4)
  .attr("stroke-linejoin", "round")
  .attr("d", stepLine);

// Markers at each recorded reading
g.selectAll("circle")
  .data(rows)
  .join("circle")
  .attr("cx", (d) => x(d[HOUR]))
  .attr("cy", (d) => y(d[UNITS]))
  .attr("r", 7)
  .attr("fill", t.pageBg)
  .attr("stroke", t.palette[0])
  .attr("stroke-width", 3);

// Axes
const xAxis = g
  .append("g")
  .attr("transform", `translate(0,${ih})`)
  .call(
    d3
      .axisBottom(x)
      .tickValues(d3.range(0, 24, 4))
      .tickFormat((d) => `${d}:00`),
  );
const yAxis = g.append("g").call(d3.axisLeft(y));
for (const ax of [xAxis, yAxis]) {
  ax.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
  ax.selectAll("line").attr("stroke", t.inkSoft);
  ax.select(".domain").attr("stroke", t.inkSoft).attr("stroke-opacity", 0.4).attr("stroke-width", 1);
}

// Axis labels
g.append("text")
  .attr("x", iw / 2)
  .attr("y", ih + 70)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "17px")
  .text(HOUR);

g.append("text")
  .attr("transform", "rotate(-90)")
  .attr("x", -ih / 2)
  .attr("y", -95)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "17px")
  .text(UNITS);

// Title
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 56)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text("step-basic · javascript · d3 · anyplot.ai");
