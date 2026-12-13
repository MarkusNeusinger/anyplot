// anyplot.ai
// line-markers: Line Plot with Markers
// Library: d3 7.9.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-05

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 110, right: 284, bottom: 110, left: 120 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Columns: set these to your data's column names
const PH = "pH Level"; // role: x
const Y_COLUMNS = ["Enzyme Activity (%)"]; // role: y
const ACTIVITY = Y_COLUMNS[0];
const ENZYME = "Enzyme"; // role: series

// Data: replace this block with your own records, one object per row.
// Sparse discrete measurements (13 pH readings per enzyme) where each point
// is a meaningful lab observation, not a dense sampled curve.
function lcg(seed) {
  let state = seed;
  return () => {
    state = (state * 1664525 + 1013904223) % 4294967296;
    return state / 4294967296;
  };
}
const rand = lcg(42);
const phLevels = [4.0, 4.5, 5.0, 5.5, 6.0, 6.5, 7.0, 7.5, 8.0, 8.5, 9.0, 9.5, 10.0];
const enzymes = [
  { name: "Acid phosphatase", optimum: 5.0, sigma: 1.3, peak: 92 },
  { name: "Trypsin", optimum: 7.5, sigma: 1.1, peak: 88 },
  { name: "Alkaline phosphatase", optimum: 9.5, sigma: 1.4, peak: 96 },
];
const data = enzymes.flatMap((e) =>
  phLevels.map((ph) => {
    const gaussian = e.peak * Math.exp(-((ph - e.optimum) ** 2) / (2 * e.sigma ** 2));
    return { [PH]: ph, [ACTIVITY]: Math.max(0, gaussian + (rand() - 0.5) * 4), [ENZYME]: e.name };
  }),
);

// Plot: reads only data and the constants above
const symbols = [d3.symbolCircle, d3.symbolSquare, d3.symbolTriangle, d3.symbolDiamond, d3.symbolCross, d3.symbolStar, d3.symbolWye, d3.symbolSquare2];
const series = d3
  .groups(
    data.filter((d) => d[PH] != null && d[ACTIVITY] != null && Number.isFinite(+d[PH]) && Number.isFinite(+d[ACTIVITY])),
    (d) => d[ENZYME],
  )
  .map(([name, values], i) => ({
    name,
    values: values.slice().sort((a, b) => a[PH] - b[PH]),
    color: t.palette[i],
    symbol: symbols[i % symbols.length],
  }));

// --- SVG mount ---------------------------------------------------------------
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// --- Scales -------------------------------------------------------------------
const x = d3.scaleLinear().domain(d3.extent(data, (d) => d[PH])).range([0, iw]);
const y = d3
  .scaleLinear()
  .domain([0, d3.max(data, (d) => d[ACTIVITY]) * 1.1])
  .nice()
  .range([ih, 0]);

// --- Gridlines (y-axis only, subtle) -------------------------------------------
g.append("g")
  .attr("class", "grid")
  .call(d3.axisLeft(y).tickSize(-iw).tickFormat(""))
  .call((sel) => sel.select(".domain").remove())
  .selectAll("line")
  .attr("stroke", t.grid)
  .attr("stroke-opacity", 0.15);

// --- Axes -----------------------------------------------------------------
const xAxis = g
  .append("g")
  .attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(x).ticks(7).tickFormat(d3.format("d")));
const yAxis = g.append("g").call(d3.axisLeft(y));
for (const ax of [xAxis, yAxis]) {
  ax.selectAll("text").attr("fill", t.inkSoft).style("font-size", "16px");
  ax.selectAll("line").attr("stroke", t.inkSoft);
  ax.select(".domain").attr("stroke", t.inkSoft);
}

// --- Lines + markers per series -----------------------------------------------
const line = d3
  .line()
  .x((d) => x(d[PH]))
  .y((d) => y(d[ACTIVITY]));

for (const s of series) {
  const peak = s.values.reduce((a, b) => (b[ACTIVITY] > a[ACTIVITY] ? b : a));

  // Soft halo behind the optimum point gives each curve a clear focal point.
  g.append("circle")
    .attr("cx", x(peak[PH]))
    .attr("cy", y(peak[ACTIVITY]))
    .attr("r", 26)
    .attr("fill", s.color)
    .attr("opacity", 0.16);

  g.append("path")
    .datum(s.values)
    .attr("fill", "none")
    .attr("stroke", s.color)
    .attr("stroke-width", 3)
    .attr("d", line);

  g.append("g")
    .selectAll("path")
    .data(s.values)
    .join("path")
    .attr("d", (d) => d3.symbol().type(s.symbol).size(d === peak ? 460 : 260)())
    .attr("transform", (d) => `translate(${x(d[PH])},${y(d[ACTIVITY])})`)
    .attr("fill", s.color)
    .attr("stroke", t.pageBg)
    .attr("stroke-width", 2);
}

// --- Axis labels ------------------------------------------------------------
g.append("text")
  .attr("x", iw / 2)
  .attr("y", ih + 64)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "18px")
  .text(PH);

g.append("text")
  .attr("transform", "rotate(-90)")
  .attr("x", -ih / 2)
  .attr("y", -84)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "18px")
  .text(ACTIVITY);

// --- Legend (symbol + color + line swatch per series) -------------------------
const legend = svg
  .append("g")
  .attr("transform", `translate(${margin.left + iw + 40},${margin.top + 20})`);

series.forEach((s, i) => {
  const row = legend.append("g").attr("transform", `translate(0,${i * 56})`);
  row
    .append("line")
    .attr("x1", 0)
    .attr("x2", 60)
    .attr("y1", 0)
    .attr("y2", 0)
    .attr("stroke", s.color)
    .attr("stroke-width", 3);
  row
    .append("path")
    .attr("d", d3.symbol().type(s.symbol).size(260)())
    .attr("transform", "translate(30,0)")
    .attr("fill", s.color)
    .attr("stroke", t.pageBg)
    .attr("stroke-width", 2);
  row
    .append("text")
    .attr("x", 76)
    .attr("y", 0)
    .attr("dominant-baseline", "middle")
    .attr("fill", t.inkSoft)
    .style("font-size", "16px")
    .text(s.name);
});

// --- Title --------------------------------------------------------------------
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 56)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text("line-markers · javascript · d3 · anyplot.ai");
