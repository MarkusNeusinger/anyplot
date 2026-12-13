// anyplot.ai
// scatter-connected-temporal: Connected Scatter Plot with Temporal Path
// Library: d3 7.9.0 | JavaScript 22.23.3
// Quality: pending | Updated: 2026-10-08

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 90, right: 180, bottom: 90, left: 110 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Columns: set these to your data's column names
const GDP = "GDP per Capita (USD thousands, 2015 prices)";  // role: x
const LIFE_EXP = "Life Expectancy (years)";  // role: y
const YEAR = "Year";  // role: time

// Data: GDP per capita vs. life expectancy of an advanced economy, 1992–2021
const data = [
  { [YEAR]: 1992, [GDP]: 23.0, [LIFE_EXP]: 75.3 }, { [YEAR]: 1993, [GDP]: 23.8, [LIFE_EXP]: 75.5 },
  { [YEAR]: 1994, [GDP]: 25.2, [LIFE_EXP]: 75.7 }, { [YEAR]: 1995, [GDP]: 26.1, [LIFE_EXP]: 75.9 },
  { [YEAR]: 1996, [GDP]: 27.3, [LIFE_EXP]: 76.1 }, { [YEAR]: 1997, [GDP]: 28.8, [LIFE_EXP]: 76.4 },
  { [YEAR]: 1998, [GDP]: 29.7, [LIFE_EXP]: 76.7 }, { [YEAR]: 1999, [GDP]: 31.0, [LIFE_EXP]: 77.0 },
  { [YEAR]: 2000, [GDP]: 32.8, [LIFE_EXP]: 77.2 }, { [YEAR]: 2001, [GDP]: 32.1, [LIFE_EXP]: 77.3 },
  { [YEAR]: 2002, [GDP]: 31.6, [LIFE_EXP]: 77.5 }, { [YEAR]: 2003, [GDP]: 32.7, [LIFE_EXP]: 77.5 },
  { [YEAR]: 2004, [GDP]: 34.5, [LIFE_EXP]: 77.7 }, { [YEAR]: 2005, [GDP]: 36.1, [LIFE_EXP]: 77.9 },
  { [YEAR]: 2006, [GDP]: 38.0, [LIFE_EXP]: 78.1 }, { [YEAR]: 2007, [GDP]: 39.8, [LIFE_EXP]: 78.2 },
  { [YEAR]: 2008, [GDP]: 40.2, [LIFE_EXP]: 78.4 }, { [YEAR]: 2009, [GDP]: 37.1, [LIFE_EXP]: 78.6 },
  { [YEAR]: 2010, [GDP]: 38.6, [LIFE_EXP]: 78.8 }, { [YEAR]: 2011, [GDP]: 40.0, [LIFE_EXP]: 79.0 },
  { [YEAR]: 2012, [GDP]: 40.8, [LIFE_EXP]: 79.1 }, { [YEAR]: 2013, [GDP]: 42.0, [LIFE_EXP]: 79.3 },
  { [YEAR]: 2014, [GDP]: 43.7, [LIFE_EXP]: 79.4 }, { [YEAR]: 2015, [GDP]: 44.7, [LIFE_EXP]: 79.6 },
  { [YEAR]: 2016, [GDP]: 45.3, [LIFE_EXP]: 79.6 }, { [YEAR]: 2017, [GDP]: 47.1, [LIFE_EXP]: 79.7 },
  { [YEAR]: 2018, [GDP]: 49.4, [LIFE_EXP]: 79.8 }, { [YEAR]: 2019, [GDP]: 51.1, [LIFE_EXP]: 80.0 },
  { [YEAR]: 2020, [GDP]: 48.2, [LIFE_EXP]: 79.2 }, { [YEAR]: 2021, [GDP]: 52.4, [LIFE_EXP]: 79.5 },
];

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[GDP] != null && d[LIFE_EXP] != null && d[YEAR] != null)
  .sort((a, b) => a[YEAR] - b[YEAR]);
const first = rows[0];
const last = rows[rows.length - 1];

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const defs = svg.append("defs");
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// Scales
const xScale = d3.scaleLinear().domain(d3.extent(rows, (d) => d[GDP])).nice().range([0, iw]);
const yScale = d3.scaleLinear().domain(d3.extent(rows, (d) => d[LIFE_EXP])).nice().range([ih, 0]);

// Imprint sequential ramp for marks (points and lines on the page), position 0 = first year
const seq = d3.scaleLinear()
  .domain(t.seqMarks.map(([p]) => p))
  .range(t.seqMarks.map(([, c]) => c))
  .clamp(true);
const timeFrac = (d) => (d[YEAR] - first[YEAR]) / (last[YEAR] - first[YEAR]);

// Legend gradient bar
const legendGrad = defs.append("linearGradient")
  .attr("id", "temporal-legend-grad")
  .attr("x1", "0%").attr("x2", "100%");
t.seqMarks.forEach(([p, c]) => legendGrad.append("stop").attr("offset", `${p * 100}%`).attr("stop-color", c));

// Path-stroke gradient: userSpaceOnUse from the first to the last observation
const pathGrad = defs.append("linearGradient")
  .attr("id", "path-temporal-grad")
  .attr("gradientUnits", "userSpaceOnUse")
  .attr("x1", xScale(first[GDP])).attr("y1", yScale(first[LIFE_EXP]))
  .attr("x2", xScale(last[GDP])).attr("y2", yScale(last[LIFE_EXP]));
t.seqMarks.forEach(([p, c]) => pathGrad.append("stop").attr("offset", `${p * 100}%`).attr("stop-color", c));

// Gridlines
xScale.ticks(6).forEach((v) => {
  g.append("line")
    .attr("x1", xScale(v)).attr("x2", xScale(v))
    .attr("y1", 0).attr("y2", ih)
    .attr("stroke", t.grid).attr("stroke-width", 1);
});
yScale.ticks(6).forEach((v) => {
  g.append("line")
    .attr("x1", 0).attr("x2", iw)
    .attr("y1", yScale(v)).attr("y2", yScale(v))
    .attr("stroke", t.grid).attr("stroke-width", 1);
});

// Connecting path in chronological order (single <path>, gradient stroke)
const lineGen = d3.line()
  .x((d) => xScale(d[GDP]))
  .y((d) => yScale(d[LIFE_EXP]));

g.append("path")
  .datum(rows)
  .attr("d", lineGen)
  .attr("fill", "none")
  .attr("stroke", "url(#path-temporal-grad)")
  .attr("stroke-width", 2.5)
  .attr("stroke-opacity", 0.85);

// Markers (larger for the first and last observation)
g.selectAll("circle").data(rows).join("circle")
  .attr("cx", (d) => xScale(d[GDP]))
  .attr("cy", (d) => yScale(d[LIFE_EXP]))
  .attr("r", (d) => (d === first || d === last) ? 9 : 5)
  .attr("fill", (d) => seq(timeFrac(d)))
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 2);

// Year labels on selected points; dx/dy offsets keep them clear of the path
const labelConfig = [
  { year: 1992, dx: -46, dy: 6 },
  { year: 2000, dx: 10, dy: -13 },
  { year: 2007, dx: 10, dy: 24 },
  { year: 2009, dx: -12, dy: -10, anchor: "end" },
  { year: 2015, dx: 10, dy: -13 },
  { year: 2020, dx: 6, dy: 24 },
  { year: 2021, dx: 12, dy: -13 },
];
rows.forEach((d) => {
  const cfg = labelConfig.find((c) => c.year === d[YEAR]);
  if (!cfg) return;
  const isEndpoint = d === first || d === last;
  g.append("text")
    .attr("x", xScale(d[GDP]) + cfg.dx)
    .attr("y", yScale(d[LIFE_EXP]) + cfg.dy)
    .attr("text-anchor", cfg.anchor || "start")
    .attr("fill", isEndpoint ? t.ink : t.inkSoft)
    .style("font-size", isEndpoint ? "15px" : "14px")
    .style("font-weight", isEndpoint ? "700" : "400")
    .text(d[YEAR]);
});

// Event captions with dashed leader lines
const events = [
  { year: 2009, text: "Financial Crisis", dx: -68, dy: 60, x0: -4, y0: 10 },
  { year: 2020, text: "COVID-19", dx: -42, dy: 60, x0: -8, y0: 12 },
];
events.forEach((ev) => {
  const d = rows.find((r) => r[YEAR] === ev.year);
  if (!d) return;
  const px = xScale(d[GDP]);
  const py = yScale(d[LIFE_EXP]);
  g.append("line")
    .attr("x1", px + ev.x0).attr("y1", py + ev.y0)
    .attr("x2", px + ev.dx).attr("y2", py + ev.dy - 14)
    .attr("stroke", t.inkSoft).attr("stroke-width", 1).attr("stroke-dasharray", "4,3");
  g.append("text")
    .attr("x", px + ev.dx).attr("y", py + ev.dy)
    .attr("text-anchor", "middle")
    .attr("fill", t.inkSoft).style("font-size", "14px").style("font-style", "italic")
    .text(ev.text);
});

// Axes
const xAxis = g.append("g")
  .attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(xScale).ticks(6).tickFormat((d) => `$${d3.format(".0f")(d)}k`));
const yAxis = g.append("g")
  .call(d3.axisLeft(yScale).ticks(6).tickFormat((d) => `${d3.format(".0f")(d)} yrs`));

[xAxis, yAxis].forEach((ax) => {
  ax.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
  ax.selectAll("line").attr("stroke", t.grid);
  ax.select(".domain").attr("stroke", t.inkSoft);
});

// Axis titles
g.append("text")
  .attr("x", iw / 2).attr("y", ih + 60)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink).style("font-size", "16px")
  .text(GDP);
g.append("text")
  .attr("transform", "rotate(-90)")
  .attr("x", -(ih / 2)).attr("y", -78)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink).style("font-size", "16px")
  .text(LIFE_EXP);

// Temporal legend in the right margin
const lgW = 150, lgH = 10;
const lgX = iw + 16, lgY = ih / 2 - lgH / 2;
g.append("text")
  .attr("x", lgX + lgW / 2).attr("y", lgY - 14)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft).style("font-size", "14px")
  .text("Temporal direction  →");
g.append("rect")
  .attr("x", lgX).attr("y", lgY)
  .attr("width", lgW).attr("height", lgH)
  .attr("rx", 4)
  .attr("fill", "url(#temporal-legend-grad)");
g.append("text")
  .attr("x", lgX).attr("y", lgY + lgH + 16)
  .attr("fill", t.inkSoft).style("font-size", "14px")
  .text(first[YEAR]);
g.append("text")
  .attr("x", lgX + lgW).attr("y", lgY + lgH + 16)
  .attr("text-anchor", "end")
  .attr("fill", t.inkSoft).style("font-size", "14px")
  .text(last[YEAR]);

// Title
const title = "GDP & Life Expectancy · scatter-connected-temporal · javascript · d3 · anyplot.ai";
const titleFontSize = Math.max(13, Math.round(22 * 67 / title.length));
svg.append("text")
  .attr("x", width / 2).attr("y", 52)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", `${titleFontSize}px`)
  .style("font-weight", "600")
  .text(title);
