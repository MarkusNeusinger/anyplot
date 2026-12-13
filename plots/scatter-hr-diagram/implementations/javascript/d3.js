// anyplot.ai
// scatter-hr-diagram: Hertzsprung-Russell Diagram
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 150, right: 170, bottom: 90, left: 110 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Deterministic PRNG (fixed-seed LCG + Box-Muller)
let seed = 42;
const rand = () => {
  seed = (seed * 1664525 + 1013904223) % 4294967296;
  return seed / 4294967296;
};
const gauss = () => Math.sqrt(-2 * Math.log(rand())) * Math.cos(2 * Math.PI * rand());
const uniform = (lo, hi) => lo + rand() * (hi - lo);
const logUniform = (lo, hi) => Math.exp(uniform(Math.log(lo), Math.log(hi)));

// Harvard spectral classes: lower temperature bound (K) per class, hot to cool.
const SPECTRAL_CLASSES = ["O", "B", "A", "F", "G", "K", "M"];
const SPECTRAL_MIN_K = [30000, 10000, 7500, 6000, 5200, 3700, 0];
const spectralTypeFromTemp = (temp) => SPECTRAL_CLASSES[SPECTRAL_MIN_K.findIndex((m) => temp >= m)];

// Columns: set these to your data's column names
const TEMPERATURE = "Surface Temperature (K)"; // role: temperature
const LUMINOSITY = "Luminosity (L / L☉)"; // role: luminosity
const SPECTRAL = "Spectral type"; // role: spectral_type
const REGION = "Region"; // role: region
const NAME = "Star"; // role: star_name

// Data: synthetic stellar population, one PRNG draw per star
const logTSun = Math.log10(5772);
const mainSequenceCounts = [
  { lo: 30000, hi: 40000, count: 10 },
  { lo: 10000, hi: 30000, count: 26 },
  { lo: 7500, hi: 10000, count: 30 },
  { lo: 6000, hi: 7500, count: 36 },
  { lo: 5200, hi: 6000, count: 40 },
  { lo: 3700, hi: 5200, count: 46 },
  { lo: 2400, hi: 3700, count: 52 },
];
const data = [];
const addStar = (temperature, luminosity, region) =>
  data.push({
    [TEMPERATURE]: temperature,
    [LUMINOSITY]: luminosity,
    [SPECTRAL]: spectralTypeFromTemp(temperature),
    [REGION]: region,
    [NAME]: null,
  });
for (const range of mainSequenceCounts) {
  for (let i = 0; i < range.count; i++) {
    const temperature = uniform(range.lo, range.hi);
    addStar(temperature, 10 ** (7 * (Math.log10(temperature) - logTSun) + gauss() * 0.35), "main sequence");
  }
}
for (let i = 0; i < 40; i++) {
  const temperature = uniform(3400, 5000);
  addStar(temperature, 10 ** uniform(1, 3.3), "red giants");
}
for (let i = 0; i < 25; i++) {
  const temperature = logUniform(3000, 25000);
  addStar(temperature, 10 ** uniform(4.3, 6), "supergiants");
}
for (let i = 0; i < 35; i++) {
  const temperature = uniform(8000, 40000);
  addStar(temperature, 10 ** uniform(-4, -1.5), "white dwarfs");
}
data.push({
  [TEMPERATURE]: 5772,
  [LUMINOSITY]: 1,
  [SPECTRAL]: "G",
  [REGION]: "main sequence",
  [NAME]: "Sun",
});

// Plot: reads only data and the constants above
const stars = data.filter((d) => d[NAME] == null && d[TEMPERATURE] != null && d[LUMINOSITY] != null);
const sun = data.find((d) => d[NAME] != null);

// Imprint palette: O/B blue (position 3), A cyan (position 6), F/G amber anchor,
// K ochre (position 4), M red (position 5) - the closest members to the
// conventional star colors; colors are identical in both themes.
const classColors = { O: t.palette[2], B: t.palette[2], A: t.palette[5], F: t.amber, G: t.amber, K: t.palette[3], M: t.palette[4] };
const classLegend = { O: "O / B", A: "A", F: "F / G", K: "K", M: "M" };
const types = [...new Set(data.map((d) => d[SPECTRAL]))];
const colorOf = (type) => classColors[type] ?? t.palette[types.indexOf(type) % t.palette.length];

// X reversed: hot/blue stars on the left, following astrophysical convention.
const [tMin, tMax] = d3.extent(stars, (d) => d[TEMPERATURE]);
const [lMin, lMax] = d3.extent(stars, (d) => d[LUMINOSITY]);
const x = d3.scaleLog().domain([tMax * 1.05, tMin * 0.8]).range([0, iw]).clamp(true);
const y = d3.scaleLog().domain([lMin / 2, lMax * 1.5]).range([ih, 0]).clamp(true);
const xTicks = [3000, 5000, 10000, 20000, 40000].filter((v) => v >= tMin * 0.8 && v <= tMax * 1.05);

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// Gridlines (both axes)
g.append("g")
  .attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(x).tickValues(xTicks).tickSize(-ih).tickFormat(""))
  .selectAll("line")
  .attr("stroke", t.grid);
g.append("g")
  .call(d3.axisLeft(y).ticks(6).tickSize(-iw).tickFormat(""))
  .selectAll("line")
  .attr("stroke", t.grid);
g.selectAll(".domain").remove();

// Axes
const xAxis = g
  .append("g")
  .attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(x).tickValues(xTicks).tickFormat(d3.format(",")));
xAxis.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
xAxis.selectAll("line").remove();
xAxis.select(".domain").attr("stroke", t.inkSoft);

const yAxis = g.append("g").call(d3.axisLeft(y).ticks(6, ",").tickFormat(d3.format(",")));
yAxis.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
yAxis.selectAll("line").remove();
yAxis.select(".domain").attr("stroke", t.inkSoft);

// Secondary top axis: each class at the middle of its temperature band (log scale).
const spectralTicks = SPECTRAL_CLASSES.map((type, i) => {
  const hi = i === 0 ? tMax : SPECTRAL_MIN_K[i - 1];
  const lo = SPECTRAL_MIN_K[i] === 0 ? tMin : SPECTRAL_MIN_K[i];
  return { type, temp: Math.sqrt(hi * lo) };
});
const topAxis = g
  .append("g")
  .call(
    d3
      .axisTop(x)
      .tickValues(spectralTicks.map((d) => d.temp))
      .tickFormat((d, i) => spectralTicks[i].type)
      .tickSize(6)
  );
topAxis.selectAll("text").attr("fill", t.inkSoft).style("font-size", "15px").style("font-weight", "600");
topAxis.selectAll("line").attr("stroke", t.inkSoft);
topAxis.select(".domain").attr("stroke", t.inkSoft);

// Axis labels
g.append("text")
  .attr("x", iw / 2)
  .attr("y", ih + 56)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "18px")
  .text(TEMPERATURE);
g.append("text")
  .attr("transform", "rotate(-90)")
  .attr("x", -ih / 2)
  .attr("y", -78)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "18px")
  .text(LUMINOSITY);

// Region labels: each sits at its population's median temperature, just outside the cloud.
const regionOf = (name) => stars.filter((d) => d[REGION] === name);
const regionLabel = (name, label, side, lumFactor, hotShare) => {
  let rows = regionOf(name).sort((a, b) => b[TEMPERATURE] - a[TEMPERATURE]);
  if (hotShare) rows = rows.slice(0, Math.ceil(rows.length * hotShare));
  const lums = rows.map((d) => d[LUMINOSITY]);
  return {
    label,
    temp: d3.median(rows, (d) => d[TEMPERATURE]),
    lum: side === "above" ? d3.max(lums) * lumFactor : side === "below" ? d3.min(lums) / lumFactor : d3.median(lums) * lumFactor,
  };
};
const regionLayout = {
  "main sequence": ["Main sequence", "mid", 0.02, 0.25],
  "red giants": ["Red giants", "above", 1.6],
  supergiants: ["Supergiants", "below", 2.5],
  "white dwarfs": ["White dwarfs", "above", 4],
};
const regionLabels = Object.keys(regionLayout)
  .filter((name) => regionOf(name).length > 0)
  .map((name) => regionLabel(name, ...regionLayout[name]));
g.selectAll(".region-label")
  .data(regionLabels)
  .join("text")
  .attr("class", "region-label")
  .attr("x", (d) => x(d.temp))
  .attr("y", (d) => y(d.lum))
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "15px")
  .style("font-style", "italic")
  .text((d) => d.label);

// Stars
g.selectAll(".star")
  .data(stars)
  .join("circle")
  .attr("class", "star")
  .attr("cx", (d) => x(d[TEMPERATURE]))
  .attr("cy", (d) => y(d[LUMINOSITY]))
  .attr("r", 4.5)
  .attr("fill", (d) => colorOf(d[SPECTRAL]))
  .attr("fill-opacity", 0.72)
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 0.6);

// Sun marker (distinct reference point), drawn when the data names a star
if (sun) {
  g.append("circle")
    .attr("cx", x(sun[TEMPERATURE]))
    .attr("cy", y(sun[LUMINOSITY]))
    .attr("r", 11)
    .attr("fill", colorOf(sun[SPECTRAL]))
    .attr("stroke", t.ink)
    .attr("stroke-width", 2.5);
  g.append("text")
    .attr("x", x(sun[TEMPERATURE]) + 18)
    .attr("y", y(sun[LUMINOSITY]) + 5)
    .attr("fill", t.ink)
    .style("font-size", "15px")
    .style("font-weight", "600")
    .attr("stroke", t.pageBg)
    .attr("stroke-width", 4)
    .attr("paint-order", "stroke")
    .text(sun[NAME]);
}

// Spectral-type legend
const legendItems = types.filter((type) => classLegend[type] || !(type in classColors));
const legendX = iw + 36;
const legendY = 40;
g.append("text")
  .attr("x", legendX)
  .attr("y", legendY - 22)
  .attr("fill", t.inkSoft)
  .style("font-size", "13px")
  .style("font-weight", "600")
  .text(SPECTRAL);
const legendRows = g
  .selectAll(".legend-item")
  .data(legendItems)
  .join("g")
  .attr("class", "legend-item")
  .attr("transform", (d, i) => `translate(${legendX},${legendY + i * 20})`);
legendRows
  .append("circle")
  .attr("r", 6)
  .attr("cx", 6)
  .attr("cy", -4)
  .attr("fill", (d) => colorOf(d))
  .attr("fill-opacity", 0.72);
legendRows
  .append("text")
  .attr("x", 18)
  .attr("y", 0)
  .attr("fill", t.inkSoft)
  .style("font-size", "13px")
  .text((d) => classLegend[d] ?? d);

// Title
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 44)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text("scatter-hr-diagram · javascript · d3 · anyplot.ai");
