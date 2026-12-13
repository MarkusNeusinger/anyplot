// anyplot.ai
// range-interval: Range Interval Chart
// Library: d3 7.9.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-02

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 110, right: 70, bottom: 90, left: 110 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Columns: set these to your data's column names
const MONTH = "Month"; // role: category
const TMIN = "Min temperature (°C)"; // role: min_value
const TMAX = "Max temperature (°C)"; // role: max_value

// Data: monthly temperature range for a temperate city (deg C)
const data = [
  { [MONTH]: "Jan", [TMIN]: -2, [TMAX]: 2 },
  { [MONTH]: "Feb", [TMIN]: -1, [TMAX]: 5 },
  { [MONTH]: "Mar", [TMIN]: 2, [TMAX]: 12 },
  { [MONTH]: "Apr", [TMIN]: 6, [TMAX]: 17 },
  { [MONTH]: "May", [TMIN]: 11, [TMAX]: 20 },
  { [MONTH]: "Jun", [TMIN]: 15, [TMAX]: 23 },
  { [MONTH]: "Jul", [TMIN]: 18, [TMAX]: 26 },
  { [MONTH]: "Aug", [TMIN]: 18, [TMAX]: 25 },
  { [MONTH]: "Sep", [TMIN]: 13, [TMAX]: 20 },
  { [MONTH]: "Oct", [TMIN]: 7, [TMAX]: 14 },
  { [MONTH]: "Nov", [TMIN]: 2, [TMAX]: 8 },
  { [MONTH]: "Dec", [TMIN]: -1, [TMAX]: 3 },
];

// Plot: reads only data and the constants above
const valid = data.filter((d) => d[TMIN] != null && d[TMAX] != null);
const mid = (d) => (d[TMIN] + d[TMAX]) / 2;
const coldest = valid.reduce((a, b) => (b[TMIN] < a[TMIN] ? b : a));
const warmest = valid.reduce((a, b) => (b[TMAX] > a[TMAX] ? b : a));

// --- SVG mount ---------------------------------------------------------------
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// --- Scales -------------------------------------------------------------------
const x = d3.scaleBand().domain(data.map((d) => d[MONTH])).range([0, iw]).padding(0.35);
const y = d3
  .scaleLinear()
  .domain([d3.min(data, (d) => d[TMIN]) - 2, d3.max(data, (d) => d[TMAX]) + 2])
  .nice()
  .range([ih, 0]);

// --- Gridlines (y only) --------------------------------------------------------
g.append("g")
  .attr("class", "grid")
  .call(d3.axisLeft(y).tickSize(-iw).tickFormat(""))
  .call((sel) => sel.select(".domain").remove())
  .selectAll("line")
  .attr("stroke", t.grid);

// --- Mean trend curve (smoothed d3-shape overlay linking monthly means) --------
const meanLine = d3
  .line()
  .x((d) => x(d[MONTH]) + x.bandwidth() / 2)
  .y((d) => y(mid(d)))
  .curve(d3.curveCatmullRom.alpha(0.5));

g.append("path")
  .datum(valid)
  .attr("fill", "none")
  .attr("stroke", t.ink)
  .attr("stroke-width", 2)
  .attr("stroke-dasharray", "2,5")
  .attr("stroke-opacity", 0.3)
  .attr("d", meanLine);

// --- Range bars -----------------------------------------------------------------
g.selectAll("rect.range")
  .data(valid)
  .join("rect")
  .attr("class", "range")
  .attr("x", (d) => x(d[MONTH]))
  .attr("width", x.bandwidth())
  .attr("y", (d) => y(d[TMAX]))
  .attr("height", (d) => y(d[TMIN]) -y(d[TMAX]))
  .attr("rx", 4)
  .attr("fill", t.palette[0])
  .attr("fill-opacity", 0.55)
  .attr("stroke", t.palette[0])
  .attr("stroke-width", 1.5);

// --- Endpoint markers (min / max emphasis) --------------------------------------
for (const key of [TMIN, TMAX]) {
  g.selectAll(`circle.${key === TMIN ? "min" : "max"}`)
    .data(valid)
    .join("circle")
    .attr("class", key === TMIN ? "min" : "max")
    .attr("cx", (d) => x(d[MONTH]) + x.bandwidth() / 2)
    .attr("cy", (d) => y(d[key]))
    .attr("r", 7)
    .attr("fill", t.palette[0])
    .attr("stroke", t.pageBg)
    .attr("stroke-width", 2.5);
}

// --- Extreme-month emphasis (coldest & warmest, sharpens the seasonal story) ----
for (const [d, key, label] of [
  [coldest, TMIN, "Coldest"],
  [warmest, TMAX, "Warmest"],
]) {
  const cx = x(d[MONTH]) + x.bandwidth() / 2;
  const cy = y(d[key]);
  g.append("circle")
    .attr("cx", cx)
    .attr("cy", cy)
    .attr("r", 11)
    .attr("fill", "none")
    .attr("stroke", t.palette[0])
    .attr("stroke-width", 2)
    .attr("stroke-opacity", 0.6);
  g.append("text")
    .attr("x", cx)
    .attr("y", key === TMIN ? cy + 30 : cy - 20)
    .attr("text-anchor", "middle")
    .attr("fill", t.inkSoft)
    .style("font-size", "13px")
    .style("font-weight", "600")
    .text(label);
}

// --- Midpoint reference tick -----------------------------------------------------
g.selectAll("line.mean")
  .data(valid)
  .join("line")
  .attr("class", "mean")
  .attr("x1", (d) => x(d[MONTH]) + x.bandwidth() * 0.18)
  .attr("x2", (d) => x(d[MONTH]) + x.bandwidth() * 0.82)
  .attr("y1", (d) => y(mid(d)))
  .attr("y2", (d) => y(mid(d)))
  .attr("stroke", t.ink)
  .attr("stroke-opacity", 0.55)
  .attr("stroke-width", 2);

// --- Axes ------------------------------------------------------------------------
const xAxis = g.append("g").attr("transform", `translate(0,${ih})`).call(d3.axisBottom(x));
const yAxis = g.append("g").call(d3.axisLeft(y).tickFormat((d) => `${d}°`));
for (const ax of [xAxis, yAxis]) {
  ax.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
  ax.selectAll("line").attr("stroke", t.inkSoft);
  ax.select(".domain").attr("stroke", t.inkSoft);
}

// --- Axis labels -------------------------------------------------------------------
g.append("text")
  .attr("x", iw / 2)
  .attr("y", ih + 60)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text(MONTH);

g.append("text")
  .attr("transform", "rotate(-90)")
  .attr("x", -ih / 2)
  .attr("y", -80)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text("Temperature (°C)");

// --- Title -------------------------------------------------------------------------
const title = "Monthly Temperature Range · range-interval · javascript · d3 · anyplot.ai";
const titleFontSize = Math.round(22 * Math.min(1, 67 / title.length));
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 50)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", `${titleFontSize}px`)
  .style("font-weight", "600")
  .text(title);
