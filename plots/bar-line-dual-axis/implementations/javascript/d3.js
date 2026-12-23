// anyplot.ai
// bar-line-dual-axis: Combo Chart with Bars and a Line on Two Y Axes
// Library: d3 7.9.2 | JavaScript 22.24.0
// Quality: 88/100 | Created: 2026-12-23
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 120, right: 110, bottom: 90, left: 110 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;
const BAR_COLOR = t.palette[0];
const LINE_COLOR = t.palette[1];

// Columns: set these to your data's column names
const MONTH = "Month";  // role: period
const REQUESTS = "API requests (millions)";  // role: bar_value
const LATENCY = "p95 latency (ms)";  // role: line_value

// Data: replace this block with your own records, one object per row
const data = [
  { [MONTH]: "2025-01", [REQUESTS]: 182, [LATENCY]: 138 },
  { [MONTH]: "2025-02", [REQUESTS]: 195, [LATENCY]: 142 },
  { [MONTH]: "2025-03", [REQUESTS]: 214, [LATENCY]: 149 },
  { [MONTH]: "2025-04", [REQUESTS]: 228, [LATENCY]: 156 },
  { [MONTH]: "2025-05", [REQUESTS]: 251, [LATENCY]: 168 },
  { [MONTH]: "2025-06", [REQUESTS]: 266, [LATENCY]: 174 },
  { [MONTH]: "2025-07", [REQUESTS]: 289, [LATENCY]: 181 },
  { [MONTH]: "2025-08", [REQUESTS]: 305, [LATENCY]: 163 },
  { [MONTH]: "2025-09", [REQUESTS]: 334, [LATENCY]: 151 },
  { [MONTH]: "2025-10", [REQUESTS]: 361, [LATENCY]: 147 },
  { [MONTH]: "2025-11", [REQUESTS]: 389, [LATENCY]: 152 },
  { [MONTH]: "2025-12", [REQUESTS]: 420, [LATENCY]: 158 },
];

// Plot: reads only data and the constants above
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// Scales: bars from zero on the left, the line on its own data range on the right
const x = d3.scaleBand().domain(data.map((d) => d[MONTH])).range([0, iw]).padding(0.28);
const yBar = d3.scaleLinear().domain([0, d3.max(data, (d) => d[REQUESTS]) * 1.05]).nice().range([ih, 0]);
const [latMin, latMax] = d3.extent(data, (d) => d[LATENCY]);
const latPad = (latMax - latMin || Math.abs(latMax) || 1) * 0.15;
const yLine = d3.scaleLinear().domain([latMin - latPad, latMax + latPad]).nice().range([ih, 0]);

// Gridlines belong to the left (bar) axis only
g.append("g").call(d3.axisLeft(yBar).ticks(8).tickSize(-iw).tickFormat(""))
  .call((ax) => ax.select(".domain").remove())
  .selectAll("line").attr("stroke", t.grid);

// Bars
g.selectAll("rect.bar").data(data.filter((d) => d[REQUESTS] != null)).join("rect")
  .attr("class", "bar")
  .attr("x", (d) => x(d[MONTH])).attr("y", (d) => yBar(d[REQUESTS]))
  .attr("width", x.bandwidth()).attr("height", (d) => ih - yBar(d[REQUESTS]))
  .attr("rx", 3).attr("fill", BAR_COLOR);

// Line with one marker centered over each column
const cx = (d) => x(d[MONTH]) + x.bandwidth() / 2;
const line = d3.line().defined((d) => d[LATENCY] != null).x(cx).y((d) => yLine(d[LATENCY]));
g.append("path").datum(data).attr("d", line)
  .attr("fill", "none").attr("stroke", LINE_COLOR).attr("stroke-width", 4)
  .attr("stroke-linejoin", "round").attr("stroke-linecap", "round");
g.selectAll("circle.point").data(data.filter((d) => d[LATENCY] != null)).join("circle")
  .attr("class", "point").attr("cx", cx).attr("cy", (d) => yLine(d[LATENCY]))
  .attr("r", 8).attr("fill", LINE_COLOR).attr("stroke", t.pageBg).attr("stroke-width", 2.5);

// Axes
const xAxis = g.append("g").attr("transform", `translate(0,${ih})`).call(d3.axisBottom(x).tickSize(0).tickPadding(14));
const leftAxis = g.append("g").call(d3.axisLeft(yBar).ticks(8).tickSize(0).tickPadding(12));
const rightAxis = g.append("g").attr("transform", `translate(${iw},0)`)
  .call(d3.axisRight(yLine).ticks(8).tickSize(0).tickPadding(12));
for (const ax of [xAxis, leftAxis, rightAxis]) {
  ax.selectAll("text").attr("fill", t.inkSoft).style("font-size", "15px");
  ax.select(".domain").attr("stroke", t.inkSoft);
}
leftAxis.select(".domain").attr("stroke", BAR_COLOR).attr("stroke-width", 3);
rightAxis.select(".domain").attr("stroke", LINE_COLOR).attr("stroke-width", 3);

// Axis titles, each in the color of its mark
g.append("text").attr("x", iw / 2).attr("y", ih + 66).attr("text-anchor", "middle")
  .attr("fill", t.ink).style("font-size", "17px").text(MONTH);
g.append("text").attr("transform", "rotate(-90)").attr("x", -ih / 2).attr("y", -72)
  .attr("text-anchor", "middle").attr("fill", BAR_COLOR).style("font-size", "17px")
  .style("font-weight", "600").text(REQUESTS);
g.append("text").attr("transform", "rotate(90)").attr("x", ih / 2).attr("y", -iw - 78)
  .attr("text-anchor", "middle").attr("fill", LINE_COLOR).style("font-size", "17px")
  .style("font-weight", "600").text(LATENCY);

// Legend above the plot area, left-aligned
const legend = svg.append("g").attr("transform", `translate(${margin.left},${margin.top - 34})`);
legend.append("rect").attr("x", 0).attr("y", -9).attr("width", 18).attr("height", 18).attr("rx", 3).attr("fill", BAR_COLOR);
const barLabel = legend.append("text").attr("x", 28).attr("y", 0).attr("dy", "0.35em").attr("fill", t.ink)
  .style("font-size", "15px").text(`${REQUESTS} · left axis`);
const lx = 28 + barLabel.node().getComputedTextLength() + 44;
legend.append("line").attr("x1", lx).attr("x2", lx + 36).attr("y1", 0).attr("y2", 0)
  .attr("stroke", LINE_COLOR).attr("stroke-width", 4).attr("stroke-linecap", "round");
legend.append("circle").attr("cx", lx + 18).attr("cy", 0).attr("r", 8)
  .attr("fill", LINE_COLOR).attr("stroke", t.pageBg).attr("stroke-width", 2.5);
legend.append("text").attr("x", lx + 48).attr("y", 0).attr("dy", "0.35em").attr("fill", t.ink)
  .style("font-size", "15px").text(`${LATENCY} · right axis`);

// Title
svg.append("text").attr("x", width / 2).attr("y", 50).attr("text-anchor", "middle")
  .attr("fill", t.ink).style("font-size", "22px").style("font-weight", "600")
  .text("bar-line-dual-axis · javascript · d3 · anyplot.ai");
