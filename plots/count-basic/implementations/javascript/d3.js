// anyplot.ai
// count-basic: Basic Count Plot
// Library: d3 7.9.0 | JavaScript 22.23.2
// Quality: pending | Updated: 2026-09-30

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 170, right: 60, bottom: 120, left: 130 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Columns: set these to your data's column names
const LANGUAGE = "Primary Programming Language"; // role: category

// Data: replace this block with your own records, one object per respondent
// (a small LCG keeps the sample deterministic without a browser RNG)
const lcg = (seed) => {
  let state = seed;
  return () => {
    state = (state * 1664525 + 1013904223) % 4294967296;
    return state / 4294967296;
  };
};
const random = lcg(42);
const languageWeights = [
  ["Python", 28],
  ["JavaScript", 24],
  ["TypeScript", 16],
  ["Java", 12],
  ["Go", 9],
  ["Rust", 7],
  ["C++", 4],
];
const totalWeight = d3.sum(languageWeights, (w) => w[1]);
const data = Array.from({ length: 640 }, () => {
  let r = random() * totalWeight;
  const pick = languageWeights.find((w) => (r -= w[1]) <= 0) ?? languageWeights[languageWeights.length - 1];
  return { [LANGUAGE]: pick[0] };
});

// Plot: reads only data and the constants above
// Count the raw observations per category (missing values are not counted)
const counts = Array.from(
  d3.rollup(
    data.filter((d) => d[LANGUAGE] != null),
    (v) => v.length,
    (d) => d[LANGUAGE],
  ),
  ([language, count]) => ({ language, count }),
).sort((a, b) => d3.descending(a.count, b.count));

// --- SVG mount ---------------------------------------------------------------
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// --- Scales --------------------------------------------------------------------
const x = d3
  .scaleBand()
  .domain(counts.map((d) => d.language))
  .range([0, iw])
  .padding(0.35);
const y = d3
  .scaleLinear()
  .domain([0, d3.max(counts, (d) => d.count)])
  .nice()
  .range([ih, 0]);

// --- Gridlines (y-axis only, subtle) --------------------------------------------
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

// --- Axes ------------------------------------------------------------------------
const xAxis = g
  .append("g")
  .attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(x).tickSize(0).tickPadding(14));
const yAxis = g
  .append("g")
  .call(d3.axisLeft(y).ticks(6).tickFormat(d3.format(",d")).tickSize(0).tickPadding(12));
for (const axis of [xAxis, yAxis]) {
  axis.selectAll("text").attr("fill", t.inkSoft).style("font-size", "16px");
  axis.select(".domain").remove();
}
yAxis.selectAll(".tick line").attr("stroke", t.grid);

// --- Bars ---------------------------------------------------------------------
// Single Imprint color at full opacity for every bar, so the data color stays
// identical between themes (no opacity-over-background blending) — the basic
// variant's single categorical variable, per the spec.
g.selectAll("rect")
  .data(counts)
  .join("rect")
  .attr("x", (d) => x(d.language))
  .attr("y", (d) => y(d.count))
  .attr("width", x.bandwidth())
  .attr("height", (d) => ih - y(d.count))
  .attr("fill", t.palette[0])
  .attr("stroke", t.ink)
  .attr("stroke-opacity", 0.15)
  .attr("stroke-width", 1);

// --- Count labels above bars ---------------------------------------------------
g.selectAll(".count-label")
  .data(counts)
  .join("text")
  .attr("class", "count-label")
  .attr("x", (d) => x(d.language) + x.bandwidth() / 2)
  .attr("y", (d) => y(d.count) - 16)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .style("font-weight", "600")
  .text((d) => d.count);

// --- Axis titles -----------------------------------------------------------------
g.append("text")
  .attr("x", iw / 2)
  .attr("y", ih + 76)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "18px")
  .text(LANGUAGE);

g.append("text")
  .attr("transform", "rotate(-90)")
  .attr("x", -ih / 2)
  .attr("y", -92)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "18px")
  .text("Number of Respondents");

// --- Title -------------------------------------------------------------------
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 54)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "26px")
  .style("font-weight", "600")
  .text("count-basic · javascript · d3 · anyplot.ai");

svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 88)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "17px")
  .text(`Developer survey · n = ${d3.sum(counts, (d) => d.count)} respondents · sorted by frequency`);
