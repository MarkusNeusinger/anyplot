// anyplot.ai
// scatter-color-mapped: Color-Mapped Scatter Plot
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 100, right: 190, bottom: 90, left: 100 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Columns: set these to your data's column names
const EAST = "Distance East of City Center (km)"; // role: x
const NORTH = "Distance North of City Center (km)"; // role: y
const TEMP = "Surface Temperature (°C)"; // role: color

// Data: urban heat island study, surface temperature at monitoring stations
// scattered around a city center (deterministic LCG, no network)
let seed = 42;
const nextRandom = () => {
  seed = (seed * 1103515245 + 12345) & 0x7fffffff;
  return seed / 0x7fffffff;
};
const data = Array.from({ length: 180 }, () => {
  const east = (nextRandom() - 0.5) * 24;
  const north = (nextRandom() - 0.5) * 24;
  const temp = 34 - Math.sqrt(east ** 2 + north ** 2) * 0.55 + (nextRandom() - 0.5) * 3;
  return { [EAST]: east, [NORTH]: north, [TEMP]: temp };
});

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[EAST] != null && d[NORTH] != null && d[TEMP] != null);
const x = d3.scaleLinear().domain(d3.extent(rows, (d) => d[EAST])).nice().range([0, iw]);
const y = d3.scaleLinear().domain(d3.extent(rows, (d) => d[NORTH])).nice().range([ih, 0]);
const [tempMin, tempMax] = d3.extent(rows, (d) => d[TEMP]);
// Imprint sequential ramp (marks stops), one domain value per stop keeps the positions
const color = d3
  .scaleLinear()
  .domain(t.seqMarks.map(([p]) => tempMin + p * (tempMax - tempMin)))
  .range(t.seqMarks.map(([, c]) => c))
  .clamp(true);

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// Gridlines (L-shaped: skip the domain-extreme ticks so they don't form a box)
const [xDomainMin, xDomainMax] = x.domain();
const [yDomainMin, yDomainMax] = y.domain();

g.append("g")
  .selectAll("line")
  .data(x.ticks(8).filter((d) => d > xDomainMin && d < xDomainMax))
  .join("line")
  .attr("x1", (d) => x(d))
  .attr("x2", (d) => x(d))
  .attr("y1", 0)
  .attr("y2", ih)
  .attr("stroke", t.grid);

g.append("g")
  .selectAll("line")
  .data(y.ticks(8).filter((d) => d > yDomainMin && d < yDomainMax))
  .join("line")
  .attr("y1", (d) => y(d))
  .attr("y2", (d) => y(d))
  .attr("x1", 0)
  .attr("x2", iw)
  .attr("stroke", t.grid);

// Axes
const xAxis = g.append("g").attr("transform", `translate(0,${ih})`).call(d3.axisBottom(x).ticks(8));
const yAxis = g.append("g").call(d3.axisLeft(y).ticks(8));
for (const ax of [xAxis, yAxis]) {
  ax.selectAll("text").attr("fill", t.inkSoft).style("font-size", "16px");
  ax.selectAll("line").attr("stroke", t.inkSoft);
  ax.select(".domain").attr("stroke", t.inkSoft);
}

g.append("text")
  .attr("x", iw / 2)
  .attr("y", ih + 60)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "18px")
  .text(EAST);

g.append("text")
  .attr("transform", "rotate(-90)")
  .attr("x", -ih / 2)
  .attr("y", -70)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "18px")
  .text(NORTH);

// Urban-core reference ring around the city center, drawn before the points
const coreRadiusKm = 6;
const coreRx = Math.abs(x(coreRadiusKm) - x(0));
const coreRy = Math.abs(y(0) - y(coreRadiusKm));
g.append("ellipse")
  .attr("cx", x(0))
  .attr("cy", y(0))
  .attr("rx", coreRx)
  .attr("ry", coreRy)
  .attr("fill", "none")
  .attr("stroke", t.inkSoft)
  .attr("stroke-width", 1.5)
  .attr("stroke-dasharray", "5,4")
  .attr("opacity", 0.45);

g.append("text")
  .attr("x", x(0))
  .attr("y", y(0) - coreRy - 10)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "15px")
  .style("font-style", "italic")
  .text("Urban core");

// Points: warmest stations (top quartile) render larger; all fully opaque so each shows the bar's color
const hotThreshold = tempMin + (tempMax - tempMin) * 0.75;
g.selectAll("circle.station")
  .data(rows)
  .join("circle")
  .attr("class", "station")
  .attr("cx", (d) => x(d[EAST]))
  .attr("cy", (d) => y(d[NORTH]))
  .attr("r", (d) => (d[TEMP] >= hotThreshold ? 12 : 8))
  .attr("fill", (d) => color(d[TEMP]))
  .attr("stroke", t.inkSoft)
  .attr("stroke-width", 1)
  .append("title")
  .text(
    (d) =>
      `${d[TEMP].toFixed(1)} °C at ${d3.format("+.1f")(d[EAST])} km east, ${d3.format("+.1f")(d[NORTH])} km north`,
  );

// Colorbar
const barWidth = 22;
const barX = iw + 55;

const gradient = svg
  .append("defs")
  .append("linearGradient")
  .attr("id", "temperature-gradient")
  .attr("x1", "0%")
  .attr("x2", "0%")
  .attr("y1", "100%")
  .attr("y2", "0%");
t.seqMarks.forEach(([p, c]) => {
  gradient.append("stop").attr("offset", `${p * 100}%`).attr("stop-color", c);
});

g.append("rect")
  .attr("x", barX)
  .attr("y", 0)
  .attr("width", barWidth)
  .attr("height", ih)
  .attr("fill", "url(#temperature-gradient)");

const barScale = d3.scaleLinear().domain([tempMin, tempMax]).range([ih, 0]);
const barAxis = g
  .append("g")
  .attr("transform", `translate(${barX + barWidth},0)`)
  .call(
    d3
      .axisRight(barScale)
      .ticks(6)
      .tickFormat((d) => `${d.toFixed(0)}°`),
  );
barAxis.selectAll("text").attr("fill", t.inkSoft).style("font-size", "16px");
barAxis.selectAll("line").attr("stroke", t.inkSoft);
barAxis.select(".domain").attr("stroke", t.inkSoft);

g.append("text")
  .attr("transform", "rotate(-90)")
  .attr("x", -ih / 2)
  .attr("y", barX + barWidth + 60)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "18px")
  .text(TEMP);

// Size key, centered between title and plot
svg
  .append("text")
  .attr("x", margin.left + iw / 2)
  .attr("y", 82)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "18px")
  .text(`Larger circles: ${hotThreshold.toFixed(1)} °C and above`);

// Title
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 50)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "26px")
  .style("font-weight", "600")
  .text("scatter-color-mapped · javascript · d3 · anyplot.ai");
