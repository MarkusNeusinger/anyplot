// anyplot.ai
// ridgeline-basic: Basic Ridgeline Plot
// Library: d3 7.9.0 | JavaScript 22.23.1
// Quality: pending | Created: 2026-07-25

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Imprint palette: all eight positions in canonical order
const IMPRINT = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"];

// Columns: set these to your data's column names
const MONTH = "Month"; // role: group
const TEMPERATURE = "Average Daily Temperature (°C)"; // role: value

// Data: replace this block with your own records, one object per row
// Monthly average daily temperature readings for a temperate city.
const data = (() => {
  const months = [
    { name: "Jan", mean: -1, std: 4.2 },
    { name: "Feb", mean: 1, std: 4.0 },
    { name: "Mar", mean: 6, std: 4.3 },
    { name: "Apr", mean: 12, std: 4.0 },
    { name: "May", mean: 17, std: 3.6 },
    { name: "Jun", mean: 21, std: 3.2 },
    { name: "Jul", mean: 24, std: 3.0 },
    { name: "Aug", mean: 23, std: 3.1 },
    { name: "Sep", mean: 18, std: 3.5 },
    { name: "Oct", mean: 12, std: 3.9 },
    { name: "Nov", mean: 5, std: 4.1 },
    { name: "Dec", mean: 0, std: 4.3 },
  ];
  // Fixed-seed LCG: the browser has no seeded RNG.
  let seed = 42;
  const rand = () => {
    seed = (seed * 1664525 + 1013904223) % 4294967296;
    return seed / 4294967296;
  };
  const randNormal = () => {
    const u1 = Math.max(rand(), 1e-12);
    const u2 = rand();
    return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
  };
  return months.flatMap((m) =>
    Array.from({ length: 130 }, () => ({ [MONTH]: m.name, [TEMPERATURE]: m.mean + m.std * randNormal() })),
  );
})();

// Plot: reads only data and the constants above
// Gaussian kernel density estimate with Silverman's rule bandwidth
const silvermanBandwidth = (samples) => {
  const n = samples.length;
  return 1.06 * (d3.deviation(samples) ?? 1) * n ** (-1 / 5);
};

const kde = (samples, xGrid, bandwidth) => {
  const norm = 1 / (samples.length * bandwidth * Math.sqrt(2 * Math.PI));
  return xGrid.map((xi) => {
    let sum = 0;
    for (const s of samples) {
      const u = (xi - s) / bandwidth;
      sum += Math.exp(-0.5 * u * u);
    }
    return sum * norm;
  });
};

const valid = data.filter((d) => d[TEMPERATURE] != null);
const xMin = d3.min(valid, (d) => d[TEMPERATURE]) - 4;
const xMax = d3.max(valid, (d) => d[TEMPERATURE]) + 4;
const GRID_POINTS = 160;
const xGrid = d3.range(GRID_POINTS).map((i) => xMin + (i / (GRID_POINTS - 1)) * (xMax - xMin));

const groups = Array.from(d3.group(valid, (d) => d[MONTH]), ([name, rows]) => {
  const samples = rows.map((d) => d[TEMPERATURE]);
  const density = kde(samples, xGrid, silvermanBandwidth(samples));
  // Clip near-zero tails below 0.8% of this group's own peak so the Gaussian
  // KDE's asymptotic tails taper to a clean point instead of a flat sliver.
  const peak = d3.max(density);
  return { name, mean: d3.mean(samples), density: density.map((v) => (v < peak * 0.008 ? 0 : v)) };
});
const globalMaxDensity = d3.max(groups, (g) => d3.max(g.density));

// Layout
const margin = { top: 100, right: 80, bottom: 90, left: 90 };
const iw = width - margin.left - margin.right;
const RIDGE_HEIGHT = 120; // px height of the tallest peak (60% row overlap)
const ROW_STEP = 48;
const baselineY = (i) => RIDGE_HEIGHT + i * ROW_STEP;
const axisY = baselineY(groups.length - 1) + 40;

// Scales
const x = d3.scaleLinear().domain([xMin, xMax]).range([0, iw]);
// Ridge color follows each group's mean temperature (a continuous quantity)
// along the Imprint marks ramp, repeating the seasonal arc of the x positions.
const [meanLo, meanHi] = d3.extent(groups, (g) => g.mean);
const color = d3
  .scaleLinear()
  .domain(t.seqMarks.map(([p]) => meanLo + p * (meanHi - meanLo)))
  .range(t.seqMarks.map(([, c]) => c))
  .clamp(true);

// SVG mount
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// Ridges, drawn back-to-front so lower ridges occlude the ones above
const area = d3
  .area()
  .curve(d3.curveBasis)
  .x((d) => x(d.x))
  .y0((d) => d.baseline)
  .y1((d) => d.baseline - (d.density / globalMaxDensity) * RIDGE_HEIGHT);

groups.forEach((grp, i) => {
  const baseline = baselineY(i);
  const points = xGrid.map((xi, j) => ({ x: xi, density: grp.density[j], baseline }));
  g.append("path")
    .datum(points)
    .attr("d", area)
    .attr("fill", color(grp.mean))
    .attr("fill-opacity", 0.92)
    .attr("stroke", t.pageBg)
    .attr("stroke-width", 2);
});

// Group labels (the y axis shows group names, not density values)
g.selectAll(".ridge-label")
  .data(groups)
  .join("text")
  .attr("class", "ridge-label")
  .attr("x", -14)
  .attr("y", (_, i) => baselineY(i))
  .attr("text-anchor", "end")
  .attr("dominant-baseline", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "15px")
  .text((d) => d.name);

// X axis
const xAxis = g.append("g").attr("transform", `translate(0,${axisY})`).call(d3.axisBottom(x).ticks(7));
xAxis.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
xAxis.selectAll("line").attr("stroke", t.grid);
xAxis.select(".domain").attr("stroke", t.inkSoft);

g.append("text")
  .attr("x", iw / 2)
  .attr("y", axisY + 46)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "16px")
  .text(TEMPERATURE);

// Title
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 50)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text("ridgeline-basic · javascript · d3 · anyplot.ai");
