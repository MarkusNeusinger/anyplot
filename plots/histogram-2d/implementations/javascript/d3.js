// anyplot.ai
// histogram-2d: 2D Histogram Heatmap
// Library: d3 7.9.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-05

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Columns: set these to your data's column names
const TECH = "Tech Stock Daily Return (%)"; // role: x
const ENERGY = "Energy Stock Daily Return (%)"; // role: y
const COUNT_LABEL = "Point count";

// Constants
const N_BINS = 26;

// Seeded generator so the sample is identical on every render
function mulberry32(seed) {
  return function () {
    seed |= 0;
    seed = (seed + 0x6d2b79f5) | 0;
    let z = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    z = (z + Math.imul(z ^ (z >>> 7), 61 | z)) ^ z;
    return ((z ^ (z >>> 14)) >>> 0) / 4294967296;
  };
}

// Data: replace this block with your own records, one object per row
const rand = mulberry32(42);
const CORRELATION = 0.65;
const data = Array.from({ length: 9000 }, () => {
  const u1 = Math.max(rand(), 1e-12);
  const u2 = rand();
  const mag = Math.sqrt(-2 * Math.log(u1));
  const z0 = mag * Math.cos(2 * Math.PI * u2);
  const z1 = mag * Math.sin(2 * Math.PI * u2);
  return {
    [TECH]: 0.05 + 1.8 * z0,
    [ENERGY]: 0.03 + 2.2 * (CORRELATION * z0 + Math.sqrt(1 - CORRELATION * CORRELATION) * z1),
  };
});

// Plot: reads only data and the constants above
// Manual 2D binning (d3-array's bin() only handles 1D)
const points = data.filter((d) => d[TECH] != null && d[ENERGY] != null);
const [xMin, xMax] = d3.scaleLinear().domain(d3.extent(points, (d) => d[TECH])).nice().domain();
const [yMin, yMax] = d3.scaleLinear().domain(d3.extent(points, (d) => d[ENERGY])).nice().domain();
const xStep = (xMax - xMin) / N_BINS;
const yStep = (yMax - yMin) / N_BINS;

const counts = Array.from({ length: N_BINS }, () => new Array(N_BINS).fill(0));
for (const d of points) {
  const bx = Math.min(N_BINS - 1, Math.floor((d[TECH] - xMin) / xStep));
  const by = Math.min(N_BINS - 1, Math.floor((d[ENERGY] - yMin) / yStep));
  counts[bx][by] += 1;
}

const cells = [];
for (let bx = 0; bx < N_BINS; bx++) {
  for (let by = 0; by < N_BINS; by++) {
    if (counts[bx][by] > 0) cells.push({ bx, by, count: counts[bx][by] });
  }
}
const maxCount = d3.max(cells, (d) => d.count);

const xMarginal = counts.map((col) => d3.sum(col));
const yMarginal = d3.range(N_BINS).map((by) => d3.sum(counts.map((col) => col[by])));

// Layout (heatmap + top/right marginal histograms + colorbar)
const gap = 16;
const mainX0 = 90;
const mainX1 = 1376;
const mainY0 = 168;
const mainY1 = 830;
const topMarginY0 = 90;
const topMarginY1 = mainY0 - gap;
const rightMarginX0 = mainX1 + gap;
const rightMarginX1 = rightMarginX0 + 70;
const colorbarX0 = rightMarginX1 + 30;
const colorbarX1 = colorbarX0 + 26;
const binWidthPx = (mainX1 - mainX0) / N_BINS;
const binHeightPx = (mainY1 - mainY0) / N_BINS;

const xScale = d3.scaleLinear().domain([xMin, xMax]).range([mainX0, mainX1]);
const yScale = d3.scaleLinear().domain([yMin, yMax]).range([mainY1, mainY0]);
const xMarginalScale = d3.scaleLinear().domain([0, d3.max(xMarginal)]).nice().range([topMarginY1, topMarginY0]);
const yMarginalScale = d3.scaleLinear().domain([0, d3.max(yMarginal)]).nice().range([rightMarginX0, rightMarginX1]);

// Imprint sequential ramp (fields stops); the count is sqrt-compressed so the
// dense core does not wash out the sparse flanks.
const sqrtMax = Math.sqrt(maxCount);
const colorScale = d3
  .scaleLinear()
  .domain(t.seqFields.map(([p]) => p * sqrtMax))
  .range(t.seqFields.map(([, c]) => c))
  .clamp(true);
const colorbarScale = d3.scaleLinear().domain([0, maxCount]).range([mainY1, mainY0]);

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);

// Heatmap cells
svg
  .selectAll("rect.cell")
  .data(cells)
  .join("rect")
  .attr("class", "cell")
  .attr("x", (d) => mainX0 + d.bx * binWidthPx)
  .attr("y", (d) => mainY1 - (d.by + 1) * binHeightPx)
  .attr("width", binWidthPx + 0.5)
  .attr("height", binHeightPx + 0.5)
  .attr("fill", (d) => colorScale(Math.sqrt(d.count)));

// Marginal histograms (univariate context, per the spec's optional note)
svg
  .selectAll("rect.marginal-x")
  .data(xMarginal)
  .join("rect")
  .attr("class", "marginal-x")
  .attr("x", (d, i) => mainX0 + i * binWidthPx)
  .attr("width", binWidthPx - 1)
  .attr("y", (d) => xMarginalScale(d))
  .attr("height", (d) => topMarginY1 - xMarginalScale(d))
  .attr("fill", t.palette[0]);

svg
  .selectAll("rect.marginal-y")
  .data(yMarginal)
  .join("rect")
  .attr("class", "marginal-y")
  .attr("y", (d, i) => mainY1 - (i + 1) * binHeightPx)
  .attr("height", binHeightPx - 1)
  .attr("x", rightMarginX0)
  .attr("width", (d) => yMarginalScale(d) - rightMarginX0)
  .attr("fill", t.palette[0]);

// Axes
const xAxisG = svg.append("g").attr("transform", `translate(0,${mainY1})`).call(d3.axisBottom(xScale).ticks(8));
const yAxisG = svg.append("g").attr("transform", `translate(${mainX0},0)`).call(d3.axisLeft(yScale).ticks(8));
for (const axisG of [xAxisG, yAxisG]) {
  axisG.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
  axisG.selectAll("line").attr("stroke", t.grid);
  axisG.select(".domain").attr("stroke", t.inkSoft);
}

svg
  .append("text")
  .attr("x", (mainX0 + mainX1) / 2)
  .attr("y", mainY1 + 55)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text(TECH);

svg
  .append("text")
  .attr("transform", `translate(${mainX0 - 60}, ${(mainY0 + mainY1) / 2}) rotate(-90)`)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text(ENERGY);

// Colorbar: gradient with the same sqrt mapping as the cells
const gradient = svg
  .append("defs")
  .append("linearGradient")
  .attr("id", "histogram2dDensityGradient")
  .attr("x1", "0%")
  .attr("y1", "100%")
  .attr("x2", "0%")
  .attr("y2", "0%");

const STOP_COUNT = 20;
for (let i = 0; i <= STOP_COUNT; i++) {
  const barFraction = i / STOP_COUNT; // 0 = count 0, 1 = maxCount
  gradient
    .append("stop")
    .attr("offset", `${barFraction * 100}%`)
    .attr("stop-color", colorScale(Math.sqrt(barFraction * maxCount)));
}

svg
  .append("rect")
  .attr("x", colorbarX0)
  .attr("y", mainY0)
  .attr("width", colorbarX1 - colorbarX0)
  .attr("height", mainY1 - mainY0)
  .attr("fill", "url(#histogram2dDensityGradient)");

const colorbarAxisG = svg
  .append("g")
  .attr("transform", `translate(${colorbarX1},0)`)
  .call(d3.axisRight(colorbarScale).ticks(5));
colorbarAxisG.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
colorbarAxisG.selectAll("line").attr("stroke", t.grid);
colorbarAxisG.select(".domain").attr("stroke", t.inkSoft);

svg
  .append("text")
  .attr("x", colorbarX0)
  .attr("y", mainY0 - 16)
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text(COUNT_LABEL);

// Title
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 50)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text("histogram-2d · javascript · d3 · anyplot.ai");
