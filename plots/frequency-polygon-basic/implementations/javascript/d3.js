// anyplot.ai
// frequency-polygon-basic: Frequency Polygon for Distribution Comparison
// Library: d3 7.9.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-02

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 90, right: 70, bottom: 90, left: 100 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Columns: set these to your data's column names
const RESPONSE = "Response Time (ms)"; // role: values
const GROUP = "Load level"; // role: group
const COUNT_LABEL = "Frequency (count)";

// Data: replace this block with your own records, one object per row
// Fixed-seed LCG — the browser has no seeded RNG.
const lcg = (seed) => {
  let state = seed >>> 0;
  return () => {
    state = (state * 1664525 + 1013904223) >>> 0;
    return state / 4294967296;
  };
};
const rng = lcg(42);
const randNormal = (mean, sd) => {
  const u1 = Math.max(rng(), 1e-9);
  const u2 = rng();
  return mean + Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2) * sd;
};
// High Load carries a secondary bump: a fraction of requests hit retry/timeout
// queues, a shape difference a frequency polygon is good at revealing.
const specs = [
  { name: "Control", mean: 450, sd: 55, n: 500 },
  { name: "Low Load", mean: 520, sd: 65, n: 500 },
  { name: "High Load", mean: 590, sd: 70, n: 500, bump: { mean: 800, sd: 45, weight: 0.22 } },
];
const data = specs.flatMap((s) =>
  Array.from({ length: s.n }, () =>
    s.bump && rng() < s.bump.weight ? randNormal(s.bump.mean, s.bump.sd) : randNormal(s.mean, s.sd),
  )
    .filter((v) => v > 250 && v < 950)
    .map((v) => ({ [RESPONSE]: v, [GROUP]: s.name })),
);

// Plot: reads only data and the constants above
const DASHES = ["0", "9,5", "2,4"];
const groupNames = Array.from(new Set(data.map((d) => d[GROUP])));
const [lo, hi] = d3.extent(data, (d) => d[RESPONSE]);
const binWidth = 25;
const edgeMin = Math.floor(lo / binWidth) * binWidth;
const edgeMax = Math.ceil(hi / binWidth) * binWidth;
const bin = d3
  .bin()
  .value((d) => d[RESPONSE])
  .domain([edgeMin, edgeMax])
  .thresholds(d3.range(edgeMin + binWidth, edgeMax, binWidth));

const series = groupNames.map((name, i) => {
  const bins = bin(data.filter((d) => d[GROUP] === name));
  const midpoints = bins.map((b) => ({ x: (b.x0 + b.x1) / 2, y: b.length }));
  // Extend to zero at both ends to close the polygon shape.
  const points = [{ x: edgeMin - binWidth / 2, y: 0 }, ...midpoints, { x: edgeMax + binWidth / 2, y: 0 }];
  return { name, points, midpoints, color: t.palette[i], dash: DASHES[i % DASHES.length] };
});

// Scales
const allPoints = series.flatMap((s) => s.points);
const x = d3
  .scaleLinear()
  .domain(d3.extent(allPoints, (d) => d.x))
  .range([0, iw]);
const y = d3
  .scaleLinear()
  .domain([0, d3.max(allPoints, (d) => d.y)])
  .nice()
  .range([ih, 0]);

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// Y gridlines (subtle, behind data)
g.append("g")
  .call(d3.axisLeft(y).tickSize(-iw).tickFormat(""))
  .call((sel) => sel.select(".domain").remove())
  .selectAll("line")
  .attr("stroke", t.grid)
  .attr("stroke-opacity", 0.5);

// Area fills + polygon lines + markers
const area = d3
  .area()
  .x((d) => x(d.x))
  .y0(y(0))
  .y1((d) => y(d.y))
  .curve(d3.curveLinear);

const line = d3
  .line()
  .x((d) => x(d.x))
  .y((d) => y(d.y))
  .curve(d3.curveLinear);

for (const s of series) {
  g.append("path").datum(s.points).attr("d", area).attr("fill", s.color).attr("fill-opacity", 0.14);
}
series.forEach((s, i) => {
  g.append("path")
    .datum(s.points)
    .attr("d", line)
    .attr("fill", "none")
    .attr("stroke", s.color)
    .attr("stroke-width", 4)
    .attr("stroke-dasharray", s.dash)
    .attr("stroke-linejoin", "round");
  g.selectAll(`.marker-${i}`)
    .data(s.midpoints.filter((d) => d.y > 0))
    .join("circle")
    .attr("cx", (d) => x(d.x))
    .attr("cy", (d) => y(d.y))
    .attr("r", 6.5)
    .attr("fill", s.color)
    .attr("stroke", t.pageBg)
    .attr("stroke-width", 1.5);
});

// Axes
const xAxis = g.append("g").attr("transform", `translate(0,${ih})`).call(d3.axisBottom(x).ticks(9));
const yAxis = g.append("g").call(d3.axisLeft(y).ticks(6));
for (const ax of [xAxis, yAxis]) {
  ax.selectAll("text").attr("fill", t.inkSoft).style("font-size", "16px");
  ax.selectAll("line").attr("stroke", t.inkSoft);
  ax.select(".domain").attr("stroke", t.inkSoft);
}

// Axis labels
g.append("text")
  .attr("x", iw / 2)
  .attr("y", ih + 62)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "19px")
  .text(RESPONSE);

g.append("text")
  .attr("transform", "rotate(-90)")
  .attr("x", -ih / 2)
  .attr("y", -70)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "19px")
  .text(COUNT_LABEL);

// Legend (top-right, above the empty tail region)
const legend = g.append("g").attr("transform", `translate(${iw - 210},${18})`);
series.forEach((s, i) => {
  const row = legend.append("g").attr("transform", `translate(0,${i * 30})`);
  row
    .append("line")
    .attr("x1", 0)
    .attr("x2", 32)
    .attr("y1", 0)
    .attr("y2", 0)
    .attr("stroke", s.color)
    .attr("stroke-width", 3.5)
    .attr("stroke-dasharray", s.dash);
  row
    .append("text")
    .attr("x", 42)
    .attr("y", 5)
    .attr("fill", t.inkSoft)
    .style("font-size", "16px")
    .text(s.name);
});

// Title
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 48)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "26px")
  .style("font-weight", "700")
  .style("letter-spacing", "0.4px")
  .text("frequency-polygon-basic · javascript · d3 · anyplot.ai");
