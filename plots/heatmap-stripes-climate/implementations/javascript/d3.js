// anyplot.ai
// heatmap-stripes-climate: Climate Warming Stripes
// Library: d3 7.9.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-08-25

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const titleArea = 64;

// Columns: set these to your data's column names
const YEAR = "Year"; // role: year
const ANOMALY = "Temperature anomaly (°C vs 1961-1990)"; // role: anomaly

// Data: global mean temperature anomaly, 1850-2024, one record per year.
// Deterministic LCG (the browser has no seeded Math.random).
let seed = 42;
const lcgNoise = () => {
  seed = (seed * 1664525 + 1013904223) % 4294967296;
  return seed / 4294967296 - 0.5;
};
const startYear = 1850;
const endYear = 2024;
const data = d3.range(startYear, endYear + 1).map((year) => {
  const progress = (year - startYear) / (endYear - startYear);
  // Long-term warming trend: slow pre-industrial drift, sharp post-1980 rise.
  const trend = -0.35 + 1.55 * Math.pow(progress, 1.7);
  return { [YEAR]: year, [ANOMALY]: trend + lcgNoise() * 0.24 };
});

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[ANOMALY] != null).sort((a, b) => d3.ascending(a[YEAR], b[YEAR]));
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);

// Symmetric diverging scale centred on zero (Imprint divergent field stops).
// Semantic exception (temperature): cold -> blue, warm -> red, so the stops run reversed.
const extent = d3.max(rows, (d) => Math.abs(d[ANOMALY]));
const stripeColor = d3
  .scaleLinear()
  .domain([-extent, 0, extent])
  .range(t.divFields.map(([, c]) => c).reverse())
  .clamp(true);

// Equal-width bands, no gaps, edge to edge, drawn as one gradient of hard stops.
const x = d3
  .scaleBand()
  .domain(rows.map((d) => d[YEAR]))
  .range([0, width])
  .padding(0);
const stripeTop = titleArea;
const stripeHeight = height - titleArea;

const stops = rows.flatMap((d) => {
  const color = stripeColor(d[ANOMALY]);
  return [
    { offset: (x(d[YEAR]) / width) * 100, color },
    { offset: ((x(d[YEAR]) + x.bandwidth()) / width) * 100, color },
  ];
});

svg
  .append("defs")
  .append("linearGradient")
  .attr("id", "stripe-gradient")
  .attr("x1", "0%")
  .attr("x2", "100%")
  .attr("y1", "0%")
  .attr("y2", "0%")
  .selectAll("stop")
  .data(stops)
  .join("stop")
  .attr("offset", (d) => `${d.offset}%`)
  .attr("stop-color", (d) => d.color);

svg
  .append("rect")
  .attr("x", 0)
  .attr("y", stripeTop)
  .attr("width", width)
  .attr("height", stripeHeight)
  .attr("fill", "url(#stripe-gradient)");

// Record-warmest year: a theme-ink outline, no new data encoding.
const recordYear = rows[d3.maxIndex(rows, (d) => d[ANOMALY])][YEAR];
svg
  .append("rect")
  .attr("x", x(recordYear))
  .attr("y", stripeTop)
  .attr("width", x.bandwidth())
  .attr("height", stripeHeight)
  .attr("fill", "none")
  .attr("stroke", t.ink)
  .attr("stroke-opacity", 0.35)
  .attr("stroke-width", 2);

// Title
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 40)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text("heatmap-stripes-climate · javascript · d3 · anyplot.ai");
