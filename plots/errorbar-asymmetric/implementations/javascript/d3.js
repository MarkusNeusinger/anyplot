// anyplot.ai
// errorbar-asymmetric: Asymmetric Error Bars Plot
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 150, right: 60, bottom: 70, left: 110 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Columns: set these to your data's column names
const STATION = "Station";  // role: x
const MEDIAN = "Ozone Concentration (ppb)";  // role: y
const LOWER = "Lower error (ppb)";  // role: error_lower
const UPPER = "Upper error (ppb)";  // role: error_upper

// Data: replace this block with your own records, one object per row.
// Right-skewed spread (pollution spikes push the upper tail further than the
// lower tail): the 10th and 90th percentile bounds as error magnitudes.
const data = [
  { [STATION]: "Riverside", [MEDIAN]: 28, [LOWER]: 6, [UPPER]: 13 },
  { [STATION]: "Uptown", [MEDIAN]: 42, [LOWER]: 8, [UPPER]: 18 },
  { [STATION]: "Harbor", [MEDIAN]: 35, [LOWER]: 7, [UPPER]: 15 },
  { [STATION]: "Industrial", [MEDIAN]: 51, [LOWER]: 10, [UPPER]: 22 },
  { [STATION]: "Greenfield", [MEDIAN]: 22, [LOWER]: 4, [UPPER]: 9 },
  { [STATION]: "Lakeside", [MEDIAN]: 31, [LOWER]: 6, [UPPER]: 12 },
  { [STATION]: "Downtown", [MEDIAN]: 47, [LOWER]: 9, [UPPER]: 20 },
  { [STATION]: "Hilltop", [MEDIAN]: 26, [LOWER]: 5, [UPPER]: 10 },
];

// Plot: reads only data and the constants above
// Sorted by total spread (upper + lower) descending, so the eye moves from
// the least-certain reading to the most-certain one, left to right.
const stations = data
  .filter((d) => d[MEDIAN] != null && d[LOWER] != null && d[UPPER] != null)
  .sort((a, b) => b[UPPER] + b[LOWER] - (a[UPPER] + a[LOWER]));

// Station with the widest asymmetric spread — the focal point of the chart.
const focus = stations[0];

// --- SVG mount ---------------------------------------------------------------
const svg = d3
  .select("#container")
  .append("svg")
  .attr("width", width)
  .attr("height", height);
const g = svg
  .append("g")
  .attr("transform", `translate(${margin.left},${margin.top})`);

// --- Scales --------------------------------------------------------------------
const x = d3
  .scaleBand()
  .domain(stations.map((d) => d[STATION]))
  .range([0, iw])
  .padding(0.4);
const y = d3
  .scaleLinear()
  .domain([
    d3.min(stations, (d) => d[MEDIAN] - d[LOWER]) - 3,
    d3.max(stations, (d) => d[MEDIAN] + d[UPPER]) + 8,
  ])
  .nice()
  .range([ih, 0]);

// --- Gridlines (y-axis only) ---------------------------------------------------
g.append("g")
  .call(d3.axisLeft(y).tickSize(-iw).tickFormat(""))
  .call((sel) => sel.select(".domain").remove())
  .selectAll("line")
  .attr("stroke", t.grid);

// --- Axes ------------------------------------------------------------------
const xAxis = g
  .append("g")
  .attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(x).tickSize(0));
const yAxis = g.append("g").call(d3.axisLeft(y).ticks(6));
for (const ax of [xAxis, yAxis]) {
  ax.selectAll("line").attr("stroke", t.grid);
  ax.selectAll("text").attr("fill", t.inkSoft).style("font-size", "15px");
  ax.select(".domain").attr("stroke", t.inkSoft);
}
g.append("text")
  .attr("transform", "rotate(-90)")
  .attr("x", -ih / 2)
  .attr("y", -80)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text(MEDIAN);

// --- Asymmetric error bars ------------------------------------------------
const capWidth = x.bandwidth() * 0.5;
const bar = g
  .selectAll(".errorbar")
  .data(stations)
  .join("g")
  .attr("class", "errorbar")
  .attr("transform", (d) => `translate(${x(d[STATION]) + x.bandwidth() / 2},0)`);

bar
  .append("line")
  .attr("y1", (d) => y(d[MEDIAN] - d[LOWER]))
  .attr("y2", (d) => y(d[MEDIAN] + d[UPPER]))
  .attr("stroke", t.palette[0])
  .attr("stroke-width", (d) => (d === focus ? 4 : 3));

bar
  .append("line")
  .attr("x1", -capWidth / 2)
  .attr("x2", capWidth / 2)
  .attr("y1", (d) => y(d[MEDIAN] - d[LOWER]))
  .attr("y2", (d) => y(d[MEDIAN] - d[LOWER]))
  .attr("stroke", t.palette[0])
  .attr("stroke-width", (d) => (d === focus ? 4 : 3));

bar
  .append("line")
  .attr("x1", -capWidth / 2)
  .attr("x2", capWidth / 2)
  .attr("y1", (d) => y(d[MEDIAN] + d[UPPER]))
  .attr("y2", (d) => y(d[MEDIAN] + d[UPPER]))
  .attr("stroke", t.palette[0])
  .attr("stroke-width", (d) => (d === focus ? 4 : 3));

// Soft halo behind the focal station's marker — the visual entry point.
bar
  .filter((d) => d === focus)
  .append("circle")
  .attr("cy", (d) => y(d[MEDIAN]))
  .attr("r", 18)
  .attr("fill", t.palette[0])
  .attr("fill-opacity", 0.18);

bar
  .append("circle")
  .attr("cy", (d) => y(d[MEDIAN]))
  .attr("r", (d) => (d === focus ? 11 : 9))
  .attr("fill", t.palette[0])
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 1.5);

// --- Callout annotation for the widest-spread station -----------------------
// Built with d3-shape's linkVertical() — the same connector generator used
// for tree/hierarchy edges — repurposed here to draw a genuine D3-authored
// annotation arrow rather than a static line.
const focusX = x(focus[STATION]) + x.bandwidth() / 2;
const focusCapY = y(focus[MEDIAN] + focus[UPPER]);
const calloutSide = focusX < iw / 2 ? 1 : -1;
const labelX = focusX + calloutSide * 14;
const labelY = Math.max(focusCapY - 34, 14);

svg
  .append("defs")
  .append("marker")
  .attr("id", "calloutArrow")
  .attr("viewBox", "0 0 10 10")
  .attr("refX", 8)
  .attr("refY", 5)
  .attr("markerWidth", 6)
  .attr("markerHeight", 6)
  .attr("orient", "auto-start-reverse")
  .append("path")
  .attr("d", "M0,0L10,5L0,10z")
  .attr("fill", t.ink);

const calloutLink = d3
  .linkVertical()
  .x((p) => p.x)
  .y((p) => p.y);
g.append("path")
  .attr(
    "d",
    calloutLink({
      source: { x: labelX, y: labelY + 12 },
      target: { x: focusX, y: focusCapY - 6 },
    }),
  )
  .attr("fill", "none")
  .attr("stroke", t.ink)
  .attr("stroke-width", 1.5)
  .attr("marker-end", "url(#calloutArrow)");

g.append("text")
  .attr("x", labelX)
  .attr("y", labelY)
  .attr("text-anchor", calloutSide === 1 ? "start" : "end")
  .attr("fill", t.ink)
  .style("font-size", "14px")
  .style("font-weight", "600")
  .text(`Widest spread: −${focus[LOWER]}/+${focus[UPPER]} ppb (${focus[STATION]})`);

// --- Title + subtitle --------------------------------------------------------
const title =
  "Ozone Levels by Monitoring Station · errorbar-asymmetric · javascript · d3 · anyplot.ai";
const titleFontSize = Math.round(36 * Math.min(1, 67 / title.length));
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 55)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", `${titleFontSize}px`)
  .style("font-weight", "600")
  .text(title);

svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 92)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "16px")
  .text(
    "Points show the median reading; bars span the 10th–90th percentile range",
  );
