// anyplot.ai
// bar-pareto: Pareto Chart with Cumulative Line
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Constants
const THRESHOLD = 80; // the 80/20 reference line, in percent

// Columns: set these to your data's column names
const CATEGORY = "Complaint Category"; // role: category
const COUNT = "Complaint Count"; // role: count

// Data: e-commerce complaint categories, sorted descending by count
const data = [
  { [CATEGORY]: "Late Delivery", [COUNT]: 312 },
  { [CATEGORY]: "Wrong Item", [COUNT]: 198 },
  { [CATEGORY]: "Damaged Package", [COUNT]: 143 },
  { [CATEGORY]: "Poor Quality", [COUNT]: 97 },
  { [CATEGORY]: "Missing Parts", [COUNT]: 74 },
  { [CATEGORY]: "Billing Error", [COUNT]: 52 },
  { [CATEGORY]: "Rude Service", [COUNT]: 31 },
  { [CATEGORY]: "Other", [COUNT]: 18 },
];

// Plot: reads only data and the constants above
const CUM_LABEL = "Cumulative %";
const THRESHOLD_LABEL = `${THRESHOLD}% threshold`;

// Cumulative percentage of the total, in descending count order
const rows = data.filter((d) => d[COUNT] != null).sort((a, b) => b[COUNT] - a[COUNT]);
const total = d3.sum(rows, (d) => d[COUNT]);
const cumulative = d3.cumsum(rows, (d) => d[COUNT]).map((c) => (c / total) * 100);

// --- Layout ---
const margin = { top: 90, right: 120, bottom: 100, left: 90 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// --- SVG ---
const svg = d3.select("#container").append("svg")
  .attr("width", width).attr("height", height);

const g = svg.append("g")
  .attr("transform", `translate(${margin.left},${margin.top})`);

// --- Scales ---
const x = d3.scaleBand()
  .domain(rows.map((d) => d[CATEGORY]))
  .range([0, iw])
  .padding(0.28);

const y = d3.scaleLinear()
  .domain([0, d3.max(rows, (d) => d[COUNT]) * 1.08]).nice()
  .range([ih, 0]);

const y2 = d3.scaleLinear()
  .domain([0, 100])
  .range([ih, 0]);

// --- Subtle horizontal gridlines ---
y.ticks(6).forEach((tick) => {
  g.append("line")
    .attr("x1", 0).attr("x2", iw)
    .attr("y1", y(tick)).attr("y2", y(tick))
    .attr("stroke", t.grid)
    .attr("stroke-opacity", 0.15);
});

// --- Bars (descending, Imprint palette position 1) ---
g.selectAll(".bar").data(rows).join("rect")
  .attr("class", "bar")
  .attr("x", (d) => x(d[CATEGORY]))
  .attr("y", (d) => y(d[COUNT]))
  .attr("width", x.bandwidth())
  .attr("height", (d) => ih - y(d[COUNT]))
  .attr("fill", t.palette[0]);

// --- Threshold reference line (amber, dashed) ---
g.append("line")
  .attr("x1", 0).attr("x2", iw)
  .attr("y1", y2(THRESHOLD)).attr("y2", y2(THRESHOLD))
  .attr("stroke", t.amber)
  .attr("stroke-width", 2)
  .attr("stroke-dasharray", "10,5");

g.append("text")
  .attr("x", iw - 6)
  .attr("y", y2(THRESHOLD) - 7)
  .attr("text-anchor", "end")
  .attr("fill", t.inkSoft)
  .style("font-size", "14px")
  .style("font-weight", "600")
  .text(THRESHOLD_LABEL);

// --- Cumulative percentage line (Imprint palette position 2) ---
const cx = (d) => x(d[CATEGORY]) + x.bandwidth() / 2;
const lineGen = d3.line()
  .x((d, i) => cx(d))
  .y((d, i) => y2(cumulative[i]));

g.append("path").datum(rows)
  .attr("fill", "none")
  .attr("stroke", t.palette[1])
  .attr("stroke-width", 3)
  .attr("d", lineGen);

// Markers at center-top of each bar on the cumulative line
g.selectAll(".dot").data(rows).join("circle")
  .attr("class", "dot")
  .attr("cx", cx)
  .attr("cy", (d, i) => y2(cumulative[i]))
  .attr("r", 6)
  .attr("fill", t.palette[1])
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 2);

// --- Left y-axis (raw count) ---
const leftAx = g.append("g").call(
  d3.axisLeft(y).ticks(6).tickFormat(d3.format(",")).tickSize(4)
);
leftAx.select(".domain").attr("stroke", t.inkSoft);
leftAx.selectAll(".tick line").attr("stroke", t.inkSoft);
leftAx.selectAll(".tick text")
  .attr("fill", t.inkSoft).style("font-size", "14px");

// --- Right y-axis (cumulative %) ---
const rightAx = g.append("g")
  .attr("transform", `translate(${iw},0)`)
  .call(d3.axisRight(y2).ticks(5).tickFormat((d) => `${d}%`).tickSize(4));
rightAx.select(".domain").attr("stroke", t.inkSoft);
rightAx.selectAll(".tick line").attr("stroke", t.inkSoft);
rightAx.selectAll(".tick text")
  .attr("fill", t.inkSoft).style("font-size", "14px");

// --- Bottom x-axis (categories) ---
const bottomAx = g.append("g")
  .attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(x).tickSize(0));
bottomAx.select(".domain").attr("stroke", t.inkSoft);
bottomAx.selectAll(".tick text")
  .attr("fill", t.inkSoft)
  .style("font-size", "14px")
  .attr("dy", "1.4em");

// --- Axis labels ---
g.append("text")
  .attr("transform", "rotate(-90)")
  .attr("x", -ih / 2)
  .attr("y", -66)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "15px")
  .text(COUNT);

g.append("text")
  .attr("transform", "rotate(-90)")
  .attr("x", -ih / 2)
  .attr("y", iw + 85)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "15px")
  .text(CUM_LABEL);

g.append("text")
  .attr("x", iw / 2)
  .attr("y", ih + 70)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "15px")
  .text(CATEGORY);

// --- Legend (top-right of inner area) ---
const lx = iw - 192;
const ly = 14;

g.append("rect")
  .attr("x", lx).attr("y", ly)
  .attr("width", 16).attr("height", 14)
  .attr("fill", t.palette[0]);
g.append("text")
  .attr("x", lx + 24).attr("y", ly + 12)
  .attr("fill", t.inkSoft).style("font-size", "14px")
  .text(COUNT);

g.append("line")
  .attr("x1", lx).attr("x2", lx + 16)
  .attr("y1", ly + 32).attr("y2", ly + 32)
  .attr("stroke", t.palette[1]).attr("stroke-width", 3);
g.append("circle")
  .attr("cx", lx + 8).attr("cy", ly + 32)
  .attr("r", 4)
  .attr("fill", t.palette[1])
  .attr("stroke", t.pageBg).attr("stroke-width", 2);
g.append("text")
  .attr("x", lx + 24).attr("y", ly + 37)
  .attr("fill", t.inkSoft).style("font-size", "14px")
  .text(CUM_LABEL);

g.append("line")
  .attr("x1", lx).attr("x2", lx + 16)
  .attr("y1", ly + 54).attr("y2", ly + 54)
  .attr("stroke", t.amber).attr("stroke-width", 2)
  .attr("stroke-dasharray", "6,3");
g.append("text")
  .attr("x", lx + 24).attr("y", ly + 59)
  .attr("fill", t.inkSoft).style("font-size", "14px")
  .text(THRESHOLD_LABEL);

// --- Title ---
svg.append("text")
  .attr("x", width / 2)
  .attr("y", 50)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text("bar-pareto · javascript · d3 · anyplot.ai");
