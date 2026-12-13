// anyplot.ai
// pp-basic: Probability-Probability (P-P) Plot
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Seeded generator: the browser has no seedable Math.random()
function makeLcg(seed) {
  let s = seed;
  return () => {
    s = (Math.imul(s, 1664525) + 1013904223) >>> 0;
    return s / 4294967296;
  };
}

// Normal CDF via the error function (Abramowitz & Stegun 7.1.26)
function erf(z) {
  const ta = 1 / (1 + 0.3275911 * Math.abs(z));
  const poly = ((((1.061405429 * ta - 1.453152027) * ta + 1.421413741) * ta - 0.284496736) * ta + 0.254829592) * ta;
  return Math.sign(z) * (1 - poly * Math.exp(-z * z));
}
const normCDF = (x, mu, sigma) => 0.5 * (1 + erf((x - mu) / (sigma * Math.SQRT2)));

// Columns: set these to your data's column names
const OBSERVED = "Process measurement"; // role: observed
const DISTRIBUTION = "Reference distribution"; // role: theoretical_distribution

// Data: 200 manufacturing measurements from a slightly right-skewed process,
// compared against a normal reference
const rand = makeLcg(42);
const data = Array.from({ length: 200 }, () => {
  const u = rand() || 1e-10;
  const z = Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * rand());
  return { [OBSERVED]: z + 0.45 * z * z - 0.45, [DISTRIBUTION]: "normal" };
});

// Plot: reads only data and the constants above
const values = data.map((d) => d[OBSERVED]).filter((v) => v != null).sort((a, b) => a - b);
const n = values.length;
const mean = d3.mean(values);
const sd = d3.deviation(values);

// Empirical CDF at the Hazen plotting position (i + 0.5) / n against the fitted normal CDF
const points = values.map((v, i) => ({ th: normCDF(v, mean, sd), em: (i + 0.5) / n }));
const distName = data[0][DISTRIBUTION];
const distLabel = distName.charAt(0).toUpperCase() + distName.slice(1);

const margin = { top: 95, right: 70, bottom: 110, left: 110 };
// Square plot area: equal steps of probability are equally long on both axes
const side = Math.min(width - margin.left - margin.right, height - margin.top - margin.bottom);
const iw = side;
const ih = side;
margin.left += (width - margin.left - margin.right - side) / 2;
margin.top += (height - margin.top - margin.bottom - side) / 2;

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// Scales: both axes are cumulative probabilities, 0 to 1
const x = d3.scaleLinear().domain([0, 1]).range([0, iw]);
const y = d3.scaleLinear().domain([0, 1]).range([ih, 0]);

// Gridlines
g.append("g")
  .selectAll("line")
  .data(x.ticks(5))
  .join("line")
  .attr("x1", (d) => x(d))
  .attr("x2", (d) => x(d))
  .attr("y1", 0)
  .attr("y2", ih)
  .attr("stroke", t.grid)
  .attr("stroke-width", 1);

g.append("g")
  .selectAll("line")
  .data(y.ticks(5))
  .join("line")
  .attr("x1", 0)
  .attr("x2", iw)
  .attr("y1", (d) => y(d))
  .attr("y2", (d) => y(d))
  .attr("stroke", t.grid)
  .attr("stroke-width", 1);

// 45-degree reference line of perfect fit, corner to corner
g.append("line")
  .attr("x1", x(0))
  .attr("y1", y(0))
  .attr("x2", x(1))
  .attr("y2", y(1))
  .attr("stroke", t.inkSoft)
  .attr("stroke-width", 2.5)
  .attr("stroke-dasharray", "10,7")
  .attr("opacity", 0.75);

// One point per observation
g.selectAll("circle")
  .data(points)
  .join("circle")
  .attr("cx", (d) => x(d.th))
  .attr("cy", (d) => y(d.em))
  .attr("r", 4.5)
  .attr("fill", t.palette[0])
  .attr("opacity", 0.65)
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 1);

// Axes
const xAxis = g
  .append("g")
  .attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(x).ticks(5).tickFormat(d3.format(".1f")));
const yAxis = g.append("g").call(d3.axisLeft(y).ticks(5).tickFormat(d3.format(".1f")));

for (const ax of [xAxis, yAxis]) {
  ax.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
  ax.select(".domain").attr("stroke", t.inkSoft);
  ax.selectAll(".tick line").remove();
}

// Axis labels
svg
  .append("text")
  .attr("x", margin.left + iw / 2)
  .attr("y", height - 30)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text(`Theoretical Cumulative Probability (${distLabel})`);

svg
  .append("text")
  .attr("transform", "rotate(-90)")
  .attr("x", -(margin.top + ih / 2))
  .attr("y", 34)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text("Empirical Cumulative Probability");

// Title
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 52)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text("pp-basic · javascript · d3 · anyplot.ai");
