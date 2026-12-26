// anyplot.ai
// raincloud-basic: Basic Raincloud Plot
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

// --- Reproducible RNG (LCG + Box-Muller) ------------------------------------
let seed = 20260826;
const rng = () => {
  seed = (seed * 1664525 + 1013904223) % 4294967296;
  return seed / 4294967296;
};
const randomNormal = (mean, std) => {
  const u1 = Math.max(rng(), 1e-9);
  const u2 = rng();
  const z = Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
  return mean + z * std;
};

// Columns: set these to your data's column names
const CATEGORY = "Transport";  // role: category
const VALUE = "Way to school (min)";  // role: value

// Data: replace this block with your own records, one object per row
// Invented trip times of 410 pupils. Walking, cycling and driving each have one
// hump with a long right tail; the bus mixes a direct and a transfer route,
// which the box alone would hide.
const within = (lo, hi, sample) => {
  let v = sample();
  while (v < lo || v > hi) v = sample();
  return Math.round(v * 10) / 10;
};
const skewed = (median, spread) => () => median * Math.exp(randomNormal(0, spread));
const draw = (category, n, lo, hi, sample) =>
  Array.from({ length: n }, () => ({ [CATEGORY]: category, [VALUE]: within(lo, hi, sample) }));
const data = [
  ...draw("On foot", 120, 4, 35, skewed(13, 0.38)),
  ...draw("Bicycle", 80, 4, 35, skewed(11, 0.36)),
  ...draw("Car", 60, 4, 35, skewed(12, 0.4)),
  ...draw("Bus", 150, 9, 53, () => (rng() < 0.62 ? randomNormal(20, 3.6) : randomNormal(44, 3.6))),
];

// Plot: reads only data and the constants above
const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 110, right: 70, bottom: 100, left: 190 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

const rows = data.filter((d) => d[VALUE] != null);
const groups = Array.from(d3.group(rows, (d) => d[CATEGORY]), ([category, rs]) => ({
  category,
  values: rs.map((d) => d[VALUE]),
}));
const vMax = d3.max(rows, (d) => d[VALUE]);
const tickStep = 10;
const xMax = Math.ceil((vMax * 1.06) / tickStep) * tickStep;
const tickValues = d3.range(0, xMax + 1, tickStep);
const x = d3.scaleLinear()
  .domain([0, xMax])
  .range([0, iw]);

const y = d3.scaleBand()
  .domain(groups.map((grp) => grp.category))
  .range([0, ih])
  .paddingInner(0.1)
  .paddingOuter(0.1);

const color = d3.scaleOrdinal()
  .domain(groups.map((grp) => grp.category))
  .range(t.palette);

// --- Kernel density estimation for the "cloud" half-violin ------------------
const kernelGaussian = (bandwidth) => (v) =>
  Math.exp(-0.5 * (v / bandwidth) ** 2) / (bandwidth * Math.sqrt(2 * Math.PI));

const kernelDensityEstimator = (kernel, thresholds) => (sample) =>
  thresholds.map((v) => [v, d3.mean(sample, (s) => kernel(v - s))]);

// --- SVG mount ----------------------------------------------------------------
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// --- Vertical gridlines (value axis) -------------------------------------------
g.append("g")
  .selectAll("line")
  .data(tickValues)
  .join("line")
  .attr("x1", (d) => x(d))
  .attr("x2", (d) => x(d))
  .attr("y1", 0)
  .attr("y2", ih)
  .attr("stroke", t.grid)
  .attr("stroke-width", 1);

// --- Draw each category: cloud (above), box (on), rain (below) ----------------
const bandwidth = y.bandwidth();
const boxHalf = 14;
const cloudRise = bandwidth * 0.52;
const baselineOf = (cat) => y(cat) + cloudRise + boxHalf;

for (const grp of groups) {
  const cat = grp.category;
  const values = grp.values.slice().sort(d3.ascending);
  const fill = color(cat);
  const bandTop = y(cat);
  const baseline = baselineOf(cat);

  // Cloud: Gaussian KDE from the lowest to the highest point, drawn from the
  // top of the box upward so the box hides no dip
  const kdeBandwidth = 1.06 * d3.deviation(values) * Math.pow(values.length, -0.2);
  const kde = kernelDensityEstimator(kernelGaussian(kdeBandwidth), d3.range(121).map(
    (i) => values[0] + ((values[values.length - 1] - values[0]) * i) / 120,
  ));
  const density = kde(values);
  const maxDensity = d3.max(density, (d) => d[1]) || 1;
  const cloudBase = baseline - boxHalf;
  const densityScale = d3.scaleLinear().domain([0, maxDensity]).range([0, cloudRise]);

  const area = d3.area()
    .x((d) => x(d[0]))
    .y0(cloudBase)
    .y1((d) => cloudBase - densityScale(d[1]))
    .curve(d3.curveMonotoneX);

  g.append("path")
    .datum(density)
    .attr("d", area)
    .attr("fill", fill)
    .attr("fill-opacity", 0.55)
    .attr("stroke", "none");

  // Rain: jittered strip points, falling below the baseline
  const rainTop = baseline + boxHalf + 10;
  const rainBottom = bandTop + bandwidth;
  const rainSpan = Math.max(12, rainBottom - rainTop);

  g.append("g")
    .selectAll("circle")
    .data(grp.values)
    .join("circle")
    .attr("cx", (d) => x(d))
    .attr("cy", () => rainTop + rng() * rainSpan)
    .attr("r", 3)
    .attr("fill", fill)
    .attr("fill-opacity", 0.55);

  // Box plot: quartiles, whiskers, and median, centered on the baseline
  const q1 = d3.quantileSorted(values, 0.25);
  const median = d3.quantileSorted(values, 0.5);
  const q3 = d3.quantileSorted(values, 0.75);
  const iqr = q3 - q1;
  // Each whisker ends at the last observation within 1.5 box lengths
  const loWhisker = d3.min(values.filter((v) => v >= q1 - 1.5 * iqr));
  const hiWhisker = d3.max(values.filter((v) => v <= q3 + 1.5 * iqr));

  const whiskers = [[loWhisker, q1], [q3, hiWhisker]];
  g.append("g")
    .selectAll("line")
    .data(whiskers)
    .join("line")
    .attr("x1", (d) => x(d[0]))
    .attr("x2", (d) => x(d[1]))
    .attr("y1", baseline)
    .attr("y2", baseline)
    .attr("stroke", t.inkSoft)
    .attr("stroke-width", 1.5);
  g.append("g")
    .selectAll("line")
    .data([loWhisker, hiWhisker])
    .join("line")
    .attr("x1", (d) => x(d))
    .attr("x2", (d) => x(d))
    .attr("y1", baseline - boxHalf * 0.6)
    .attr("y2", baseline + boxHalf * 0.6)
    .attr("stroke", t.inkSoft)
    .attr("stroke-width", 2);

  g.append("rect")
    .attr("x", x(q1))
    .attr("y", baseline - boxHalf)
    .attr("width", x(q3) - x(q1))
    .attr("height", boxHalf * 2)
    .attr("fill", t.pageBg)
    .attr("stroke", fill)
    .attr("stroke-width", 2.5);

  g.append("line")
    .attr("x1", x(median))
    .attr("x2", x(median))
    .attr("y1", baseline - boxHalf)
    .attr("y2", baseline + boxHalf)
    .attr("stroke", t.ink)
    .attr("stroke-width", 2.5);
}

// --- Axes -----------------------------------------------------------------------
const xAxis = g.append("g").attr("transform", `translate(0,${ih})`).call(d3.axisBottom(x).tickValues(tickValues));
const yAxis = g.append("g").call(d3.axisLeft(y).tickSize(0));
yAxis.selectAll(".tick").attr("transform", (d) => `translate(0,${baselineOf(d)})`);

for (const ax of [xAxis, yAxis]) {
  ax.selectAll("text").attr("fill", t.inkSoft).style("font-size", "16px");
  ax.selectAll("line").attr("stroke", t.grid);
  ax.select(".domain").attr("stroke", t.inkSoft);
}
yAxis.select(".domain").remove();
yAxis.selectAll("text").style("font-size", "17px");

g.append("text")
  .attr("x", iw / 2)
  .attr("y", ih + 64)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "18px")
  .text(VALUE);

// --- Title ------------------------------------------------------------------
svg.append("text")
  .attr("x", width / 2)
  .attr("y", 52)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text("Way to School · raincloud-basic · javascript · d3 · anyplot.ai");
