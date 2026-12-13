// anyplot.ai
// quiver-basic: Basic Quiver Plot
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Columns: set these to your data's column names
const EAST = "East (km)"; // role: x
const NORTH = "North (km)"; // role: y
const U = "Eastward current (cm/s)"; // role: u
const V = "Northward current (cm/s)"; // role: v

// Data: ocean-current eddy sampled on a uniform buoy grid, replace with your own records
const data = Array.from({ length: 15 * 15 }, (_, k) => {
  const x = -3 + (6 * Math.floor(k / 15)) / 14;
  const y = -3 + (6 * (k % 15)) / 14;
  const decay = Math.exp(-(x * x + y * y) / 6);
  return { [EAST]: x, [NORTH]: y, [U]: -y * decay * 30, [V]: x * decay * 30 }; // peak about 31 cm/s
});

// Plot: reads only data and the constants above
const mag = (d) => Math.hypot(d[U], d[V]);
const maxMag = d3.max(data, mag);
const [xMin, xMax] = d3.extent(data, (d) => d[EAST]);
const [yMin, yMax] = d3.extent(data, (d) => d[NORTH]);
const xSteps = new Set(data.map((d) => d[EAST])).size;

// Square plot area so vector angles render undistorted (equal pixels per km)
const margin = { top: 140, right: 90, bottom: 110, left: 110 };
const availW = width - margin.left - margin.right;
const availH = height - margin.top - margin.bottom;
const side = Math.min(availW, availH);
const offsetX = margin.left + (availW - side) / 2;
const offsetY = margin.top + (availH - side) / 2;

// Pad the axes by one arrow length so edge arrows stay inside the frame
const pad = ((xMax - xMin) / (xSteps - 1)) * 0.9;
const xScale = d3.scaleLinear().domain([xMin - pad, xMax + pad]).range([0, side]);
const yScale = d3.scaleLinear().domain([yMin - pad, yMax + pad]).range([side, 0]);
const cellSize = xScale(xMin + (xMax - xMin) / (xSteps - 1)) - xScale(xMin);
const pxPerUnit = (cellSize * 0.85) / maxMag; // one length scale for the whole field
const color = d3
  .scaleLinear()
  .domain(t.seqMarks.map(([p]) => p * maxMag))
  .range(t.seqMarks.map(([, c]) => c))
  .clamp(true);

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${offsetX},${offsetY})`);

// Axes
const xAxis = g
  .append("g")
  .attr("transform", `translate(0,${side})`)
  .call(d3.axisBottom(xScale).ticks(7));
const yAxis = g.append("g").call(d3.axisLeft(yScale).ticks(7));
for (const ax of [xAxis, yAxis]) {
  ax.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
  ax.selectAll("line").attr("stroke", t.grid);
  ax.select(".domain").attr("stroke", t.inkSoft).attr("stroke-width", 0.75).attr("stroke-opacity", 0.5);
}

// Faint reference grid
g.selectAll("line.gridx")
  .data(xScale.ticks(7))
  .join("line")
  .attr("x1", (d) => xScale(d))
  .attr("x2", (d) => xScale(d))
  .attr("y1", 0)
  .attr("y2", side)
  .attr("stroke", t.grid)
  .attr("stroke-width", 1);
g.selectAll("line.gridy")
  .data(yScale.ticks(7))
  .join("line")
  .attr("x1", 0)
  .attr("x2", side)
  .attr("y1", (d) => yScale(d))
  .attr("y2", (d) => yScale(d))
  .attr("stroke", t.grid)
  .attr("stroke-width", 1);

// Arrows: tail on the grid point, length proportional to magnitude, colored by speed
const headAngle = Math.PI / 7;
const maxHead = Math.max(7, cellSize * 0.2);

g.selectAll("g.arrow")
  .data(data.filter((d) => [EAST, NORTH, U, V].every((c) => d[c] != null)))
  .join("g")
  .attr("class", "arrow")
  .each(function (d) {
    const m = mag(d);
    const lenPx = m * pxPerUnit;
    if (lenPx < 1) return; // field is zero here: nothing to point
    const x0 = xScale(d[EAST]);
    const y0 = yScale(d[NORTH]);
    const dxPx = (d[U] / m) * lenPx;
    const dyPx = (-d[V] / m) * lenPx; // screen y grows downward
    const x1 = x0 + dxPx;
    const y1 = y0 + dyPx;
    const angle = Math.atan2(dyPx, dxPx);
    const headLen = Math.min(maxHead, lenPx * 0.5);
    const fill = color(m);

    d3.select(this)
      .append("line")
      .attr("x1", x0)
      .attr("y1", y0)
      .attr("x2", x1)
      .attr("y2", y1)
      .attr("stroke", fill)
      .attr("stroke-width", 2.5)
      .attr("stroke-linecap", "round");
    d3.select(this)
      .append("path")
      .attr(
        "d",
        `M${x1},${y1} L${x1 - headLen * Math.cos(angle - headAngle)},${y1 - headLen * Math.sin(angle - headAngle)} L${x1 - headLen * Math.cos(angle + headAngle)},${y1 - headLen * Math.sin(angle + headAngle)} Z`
      )
      .attr("fill", fill);
  });

// Axis labels
g.append("text")
  .attr("x", side / 2)
  .attr("y", side + 70)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "18px")
  .text("Distance east of eddy core (km)");
g.append("text")
  .attr("transform", `translate(${-78},${side / 2}) rotate(-90)`)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "18px")
  .text("Distance north of eddy core (km)");

// Color bar for current speed
const legendW = 180;
const legendH = 14;
const legendX = offsetX + side - legendW;
const legendY = offsetY - 60;
const gradient = svg
  .append("defs")
  .append("linearGradient")
  .attr("id", "quiver-speed-gradient")
  .attr("x1", "0%")
  .attr("x2", "100%");
gradient
  .selectAll("stop")
  .data(t.seqMarks)
  .join("stop")
  .attr("offset", ([p]) => `${p * 100}%`)
  .attr("stop-color", ([, c]) => c);
svg
  .append("rect")
  .attr("x", legendX)
  .attr("y", legendY)
  .attr("width", legendW)
  .attr("height", legendH)
  .attr("fill", "url(#quiver-speed-gradient)");
svg
  .append("text")
  .attr("x", legendX)
  .attr("y", legendY - 10)
  .attr("fill", t.inkSoft)
  .style("font-size", "14px")
  .text("Current speed (cm/s)");
const barScale = d3.scaleLinear().domain([0, maxMag]).range([0, legendW]);
const barAxis = svg
  .append("g")
  .attr("transform", `translate(${legendX},${legendY + legendH})`)
  .call(d3.axisBottom(barScale).ticks(4).tickSize(5));
barAxis.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
barAxis.selectAll("line").attr("stroke", t.inkSoft);
barAxis.select(".domain").remove();

// Title
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 60)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "28px")
  .style("font-weight", "600")
  .text("quiver-basic · javascript · d3 · anyplot.ai");
