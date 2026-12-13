// anyplot.ai
// violin-grouped-swarm: Grouped Violin Plot with Swarm Overlay
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 110, right: 50, bottom: 90, left: 100 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Seeded generator: the browser has no seedable Math.random
function makeLcg(seed) {
  let state = seed % 2147483647;
  if (state <= 0) state += 2147483646;
  return () => {
    state = (state * 16807) % 2147483647;
    return (state - 1) / 2147483646;
  };
}

// Columns: set these to your data's column names
const CATEGORY = "Task Complexity"; // role: category
const GROUP = "Expertise"; // role: group
const VALUE = "Response Time (ms)"; // role: value

// Data: replace this block with your own records, one object per row
const rand = makeLcg(42);
const data = ["Simple", "Moderate", "Complex"].flatMap((category) =>
  ["Novice", "Expert"].flatMap((group) => {
    const mean = { Simple: 320, Moderate: 480, Complex: 650 }[category] + (group === "Novice" ? 95 : 0);
    const spread = (group === "Novice" ? 75 : 45) * { Simple: 1, Moderate: 1.1, Complex: 1.3 }[category];
    return Array.from({ length: 35 }, () => {
      const u1 = Math.max(rand(), 1e-9);
      const u2 = rand();
      const z = Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
      return { [CATEGORY]: category, [GROUP]: group, [VALUE]: Math.max(80, mean + z * spread) };
    });
  }),
);

// Plot: reads only data and the constants above
const categories = [...new Set(data.map((d) => d[CATEGORY]))];
const groups = [...new Set(data.map((d) => d[GROUP]))];

// --- Scales -------------------------------------------------------------
const x0 = d3.scaleBand().domain(categories).range([0, iw]).paddingInner(0.35).paddingOuter(0.15);
const x1 = d3.scaleBand().domain(groups).range([0, x0.bandwidth()]).padding(0.18);
const color = d3.scaleOrdinal().domain(groups).range(t.palette);

// --- Kernel density estimation (per category-group violin) ------------------
function kernelEpanechnikov(bandwidth) {
  return (v) => {
    v /= bandwidth;
    return Math.abs(v) <= 1 ? (0.75 * (1 - v * v)) / bandwidth : 0;
  };
}
function kernelDensityEstimator(kernel, gridPoints) {
  return (sample) => gridPoints.map((gp) => [gp, d3.mean(sample, (v) => kernel(gp - v))]);
}

// Fixed bandwidth shared across violins so widths stay comparable. The
// Epanechnikov kernel has support of exactly one bandwidth, so each violin's
// grid spans its sample range +/- one bandwidth: the outline ends where the
// density ends, and the y domain is extended to hold the longest violin.
const bandwidth = d3.max(data, (d) => d[VALUE]) * 0.07;
const y = d3
  .scaleLinear()
  .domain([Math.max(0, d3.min(data, (d) => d[VALUE]) - bandwidth), d3.max(data, (d) => d[VALUE]) + bandwidth])
  .nice()
  .range([ih, 0]);

const subBandwidth = x1.bandwidth();
const halfWidth = subBandwidth * 0.46;

const violins = categories.flatMap((category) =>
  groups.map((group) => {
    const sample = data.filter((d) => d[CATEGORY] === category && d[GROUP] === group).map((d) => d[VALUE])
      .filter((v) => v != null);
    const [sampleMin, sampleMax] = d3.extent(sample);
    const lo = sampleMin - bandwidth;
    const hi = sampleMax + bandwidth;
    const gridPoints = d3.range(60).map((i) => lo + (i / 59) * (hi - lo));
    const density = kernelDensityEstimator(kernelEpanechnikov(bandwidth), gridPoints)(sample);
    const maxDensity = d3.max(density, (d) => d[1]);
    return { category, group, density, maxDensity, sample };
  }),
);

// --- SVG mount ----------------------------------------------------------
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// --- Y grid + axis --------------------------------------------------------
const yAxisG = g.append("g").call(d3.axisLeft(y).ticks(6).tickSize(-iw).tickPadding(12));
yAxisG.selectAll("line").attr("stroke", t.grid);
yAxisG.select(".domain").remove();
yAxisG.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");

// --- X axis -----------------------------------------------------------------
const xAxisG = g.append("g").attr("transform", `translate(0,${ih})`).call(d3.axisBottom(x0).tickSize(0).tickPadding(14));
xAxisG.selectAll("text").attr("fill", t.inkSoft).style("font-size", "15px");
xAxisG.select(".domain").attr("stroke", t.inkSoft);

// --- Violins + swarm points, one <g> per category-group combination --------
const swarmRadius = 3.8;
for (const v of violins) {
  const violinG = g
    .append("g")
    .attr("transform", `translate(${x0(v.category) + x1(v.group)},0)`);

  const xNum = d3.scaleLinear().domain([0, v.maxDensity]).range([0, halfWidth]);
  const area = d3
    .area()
    .curve(d3.curveBasis)
    .y((d) => y(d[0]))
    .x0((d) => subBandwidth / 2 - xNum(d[1]))
    .x1((d) => subBandwidth / 2 + xNum(d[1]));

  violinG
    .append("path")
    .datum(v.density)
    .attr("d", area)
    .attr("fill", color(v.group))
    .attr("fill-opacity", 0.5)
    .attr("stroke", color(v.group))
    .attr("stroke-width", 1.5);

  // Beeswarm layout: sort by pixel-y, place each point at the smallest
  // horizontal offset that clears every already-placed point within 2*radius.
  const points = v.sample.map((value) => ({ value, py: y(value), px: 0 }));
  points.sort((a, b) => a.py - b.py);
  const placed = [];
  for (const p of points) {
    const neighbors = placed.filter((q) => Math.abs(q.py - p.py) < swarmRadius * 2);
    if (neighbors.length > 0) {
      const candidates = [0];
      for (const q of neighbors) {
        const dy = p.py - q.py;
        const dx = Math.sqrt(Math.max(0, (swarmRadius * 2) ** 2 - dy * dy));
        candidates.push(q.px + dx, q.px - dx);
      }
      candidates.sort((a, b) => Math.abs(a) - Math.abs(b));
      p.px = candidates.find((c) =>
        neighbors.every((q) => Math.hypot(c - q.px, p.py - q.py) >= swarmRadius * 2 - 0.01),
      ) ?? candidates[candidates.length - 1];
    }
    p.px = Math.max(-halfWidth, Math.min(halfWidth, p.px));
    placed.push(p);
  }

  violinG
    .selectAll("circle")
    .data(placed)
    .join("circle")
    .attr("cx", (d) => subBandwidth / 2 + d.px)
    .attr("cy", (d) => d.py)
    .attr("r", swarmRadius)
    .attr("fill", color(v.group))
    .attr("fill-opacity", 0.85)
    .attr("stroke", t.pageBg)
    .attr("stroke-width", 0.6);
}

// --- Axis labels --------------------------------------------------------
g.append("text")
  .attr("x", -ih / 2)
  .attr("y", -margin.left + 28)
  .attr("transform", "rotate(-90)")
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text(VALUE);

g.append("text")
  .attr("x", iw / 2)
  .attr("y", ih + margin.bottom - 24)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text(CATEGORY);

// --- Legend (group hue) --------------------------------------------------
const legendSwatchStart = 104;
const legendW = legendSwatchStart + groups.length * 78;
const legendH = 40;
const legend = svg.append("g").attr("transform", `translate(${width - margin.right - legendW},46)`);

legend
  .append("rect")
  .attr("width", legendW)
  .attr("height", legendH)
  .attr("rx", 8)
  .attr("fill", t.elevatedBg)
  .attr("stroke", t.grid)
  .attr("stroke-width", 1);

legend
  .append("text")
  .attr("x", 14)
  .attr("y", legendH / 2 + 5)
  .attr("fill", t.inkSoft)
  .style("font-size", "12px")
  .style("font-weight", "600")
  .style("letter-spacing", "0.04em")
  .text(GROUP.toUpperCase());

groups.forEach((group, i) => {
  const row = legend.append("g").attr("transform", `translate(${legendSwatchStart + i * 78},${legendH / 2 - 8})`);
  row
    .append("rect")
    .attr("width", 16)
    .attr("height", 16)
    .attr("rx", 4)
    .attr("fill", color(group))
    .attr("fill-opacity", 0.55)
    .attr("stroke", color(group))
    .attr("stroke-width", 1.5);
  row
    .append("text")
    .attr("x", 22)
    .attr("y", 13)
    .attr("fill", t.inkSoft)
    .style("font-size", "14px")
    .text(group);
});

// --- Title ----------------------------------------------------------------
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 44)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text("violin-grouped-swarm · javascript · d3 · anyplot.ai");
