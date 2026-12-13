// anyplot.ai
// andrews-curves: Andrews Curves for Multivariate Data
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 110, right: 210, bottom: 90, left: 100 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Columns: set these to your data's column names
const SPECIES = "Species"; // role: category
const VARIABLES = [
  "Sepal length (cm)",
  "Sepal width (cm)",
  "Petal length (cm)",
  "Petal width (cm)",
  "Sepal area (cm²)",
  "Petal area (cm²)",
]; // role: variable_

// Data: replace this block with your own records, one object per row
// (synthetic iris-like measurements, 6 variables, 3 species)
// Deterministic LCG (the browser has no seeded Math.random) drives a
// Box-Muller transform so each species clusters around realistic means.
let seed = 42;
function lcg() {
  seed = (seed * 1103515245 + 12345) % 2147483648;
  return seed / 2147483648;
}
function gaussian(mean, std) {
  const u1 = lcg() || 1e-9;
  const u2 = lcg();
  const z = Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
  return mean + z * std;
}
const profiles = [
  { name: "Setosa", n: 30, means: [5.0, 3.4, 1.5, 0.2, 17.0, 0.3], stds: [0.35, 0.38, 0.17, 0.11, 1.8, 0.15] },
  { name: "Versicolor", n: 30, means: [5.9, 2.8, 4.3, 1.3, 16.5, 5.6], stds: [0.52, 0.31, 0.47, 0.2, 2.2, 1.0] },
  { name: "Virginica", n: 30, means: [6.6, 3.0, 5.6, 2.0, 19.8, 11.2], stds: [0.64, 0.32, 0.55, 0.27, 2.6, 1.8] },
];
const data = profiles.flatMap((p) =>
  d3.range(p.n).map(() => {
    const row = { [SPECIES]: p.name };
    VARIABLES.forEach((v, j) => (row[v] = gaussian(p.means[j], p.stds[j])));
    return row;
  })
);

// Plot: reads only data and the constants above
const groups = Array.from(new Set(data.map((d) => d[SPECIES])));
const dims = VARIABLES.length;

// Standardize each variable (z-score) so no single measurement dominates
const stats = VARIABLES.map((v) => {
  const col = data.map((d) => d[v]).filter((x) => x != null);
  return { mean: d3.mean(col), std: d3.deviation(col) };
});
const observations = data.map((d) => ({
  group: d[SPECIES],
  values: VARIABLES.map((v, j) => (d[v] == null ? 0 : (d[v] - stats[j].mean) / stats[j].std)),
}));

// --- Andrews curve: x1/sqrt(2) + x2 sin(t) + x3 cos(t) + x4 sin(2t) + ... --
// General Fourier expansion so any number of standardized variables
// contributes alternating sin/cos terms at increasing frequency.
function andrews(tt, v) {
  let f = v[0] / Math.SQRT2;
  for (let k = 1; k < v.length; k++) {
    const freq = Math.ceil(k / 2);
    f += k % 2 === 1 ? v[k] * Math.sin(freq * tt) : v[k] * Math.cos(freq * tt);
  }
  return f;
}

const N_SAMPLES = 120;
const tSamples = d3.range(N_SAMPLES + 1).map((i) => -Math.PI + (2 * Math.PI * i) / N_SAMPLES);

const curves = observations.map((o) => ({
  species: o.group,
  points: tSamples.map((tt) => ({ t: tt, value: andrews(tt, o.values) })),
}));

// Per-group mean curve (Andrews is linear in v, so this is the curve of the
// mean vector) drawn bolder on top, giving the dense central overlap a clear
// visual-hierarchy anchor beyond color alone.
const meanCurves = groups.map((name) => {
  const groupValues = observations.filter((o) => o.group === name).map((o) => o.values);
  const meanValues = d3.range(dims).map((j) => d3.mean(groupValues, (v) => v[j]));
  return {
    species: name,
    points: tSamples.map((tt) => ({ t: tt, value: andrews(tt, meanValues) })),
  };
});

const yExtent = d3.extent(curves.flatMap((c) => c.points.map((p) => p.value)));
const yPad = (yExtent[1] - yExtent[0]) * 0.02;

// --- SVG mount ---------------------------------------------------------------
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// --- Scales -------------------------------------------------------------------
const x = d3.scaleLinear().domain([-Math.PI, Math.PI]).range([0, iw]);
const y = d3
  .scaleLinear()
  .domain([yExtent[0] - yPad, yExtent[1] + yPad])
  .nice()
  .range([ih, 0]);
const color = d3
  .scaleOrdinal()
  .domain(groups)
  .range(t.palette);

// --- Gridlines (y-axis only) -------------------------------------------------
g.append("g")
  .selectAll("line")
  .data(y.ticks(8))
  .join("line")
  .attr("x1", 0)
  .attr("x2", iw)
  .attr("y1", (d) => y(d))
  .attr("y2", (d) => y(d))
  .attr("stroke", t.grid)
  .attr("stroke-width", 1);

// --- Axes -----------------------------------------------------------------
const piTicks = [-Math.PI, -Math.PI / 2, 0, Math.PI / 2, Math.PI];
const piLabels = ["-π", "-π/2", "0", "π/2", "π"];
const xAxis = g
  .append("g")
  .attr("transform", `translate(0,${ih})`)
  .call(
    d3
      .axisBottom(x)
      .tickValues(piTicks)
      .tickFormat((d, i) => piLabels[i])
      .tickSizeOuter(0)
  );
const yAxis = g.append("g").call(d3.axisLeft(y).ticks(8).tickSizeOuter(0));

for (const ax of [xAxis, yAxis]) {
  ax.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
  ax.select(".domain").attr("stroke", t.inkSoft);
}
xAxis.selectAll(".tick line").remove();
yAxis.selectAll(".tick line").remove();

// --- Axis labels -------------------------------------------------------------
g.append("text")
  .attr("x", iw / 2)
  .attr("y", ih + 58)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "18px")
  .text("t (Fourier parameter)");

g.append("text")
  .attr("transform", "rotate(-90)")
  .attr("x", -ih / 2)
  .attr("y", -72)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "18px")
  .text("f(t)");

// --- Curves --------------------------------------------------------------
const line = d3
  .line()
  .x((d) => x(d.t))
  .y((d) => y(d.value));

g.selectAll("path.curve")
  .data(curves)
  .join("path")
  .attr("class", "curve")
  .attr("d", (d) => line(d.points))
  .attr("fill", "none")
  .attr("stroke", (d) => color(d.species))
  .attr("stroke-width", 1.1)
  .attr("stroke-opacity", 0.35);

// Bolder mean curves on top, one per species, for visual hierarchy.
g.selectAll("path.mean-curve")
  .data(meanCurves)
  .join("path")
  .attr("class", "mean-curve")
  .attr("d", (d) => line(d.points))
  .attr("fill", "none")
  .attr("stroke", (d) => color(d.species))
  .attr("stroke-width", 3)
  .attr("stroke-opacity", 0.9);

// --- Legend ------------------------------------------------------------------
const legend = svg
  .append("g")
  .attr("transform", `translate(${margin.left + iw + 40},${margin.top + 20})`);
groups.forEach((name, i) => {
  const row = legend.append("g").attr("transform", `translate(0,${i * 34})`);
  row
    .append("rect")
    .attr("width", 18)
    .attr("height", 18)
    .attr("rx", 3)
    .attr("fill", color(name));
  row
    .append("text")
    .attr("x", 26)
    .attr("y", 14)
    .attr("fill", t.inkSoft)
    .style("font-size", "14px")
    .text(name);
});

// Line-weight key: thin = one observation, thick = species mean
const weightKey = [
  { label: "Observation", width: 1.1, opacity: 0.6 },
  { label: "Species mean", width: 3, opacity: 0.9 },
];
weightKey.forEach((k, i) => {
  const row = legend.append("g").attr("transform", `translate(0,${groups.length * 34 + 16 + i * 34})`);
  row
    .append("line")
    .attr("x1", 0)
    .attr("x2", 18)
    .attr("y1", 9)
    .attr("y2", 9)
    .attr("stroke", t.inkSoft)
    .attr("stroke-width", k.width)
    .attr("stroke-opacity", k.opacity);
  row
    .append("text")
    .attr("x", 26)
    .attr("y", 14)
    .attr("fill", t.inkSoft)
    .style("font-size", "14px")
    .text(k.label);
});

// --- Title ---------------------------------------------------------------------
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 52)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text("andrews-curves · javascript · d3 · anyplot.ai");
