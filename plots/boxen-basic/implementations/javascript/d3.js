// anyplot.ai
// boxen-basic: Basic Boxen Plot (Letter-Value Plot)
// Library: d3 7.9.0 | JavaScript 22.23.2
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 120, right: 260, bottom: 90, left: 110 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Columns: set these to your data's column names
const SERVICE = "Service Endpoint"; // role: category
const LATENCY = "Response Time (ms)"; // role: value

// Data: replace this block with your own records, one object per row
const data = (() => {
  let state = 42;
  const rand = () => {
    state = (state * 1664525 + 1013904223) >>> 0;
    return state / 4294967296;
  };
  const randNormal = () => {
    const u1 = Math.max(rand(), 1e-9);
    const u2 = rand();
    return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
  };
  const services = [
    { name: "Auth API", meanLog: Math.log(120), sdLog: 0.32 },
    { name: "Search API", meanLog: Math.log(185), sdLog: 0.48 },
    { name: "Payment API", meanLog: Math.log(230), sdLog: 0.42 },
    { name: "Notify API", meanLog: Math.log(95), sdLog: 0.58 },
  ];
  const rows = [];
  for (const s of services) {
    for (let i = 0; i < 1500; i++) {
      rows.push({ [SERVICE]: s.name, [LATENCY]: Math.exp(s.meanLog + s.sdLog * randNormal()) });
    }
  }
  return rows;
})();

// Plot: reads only data and the constants above
const valid = data.filter((d) => d[LATENCY] != null);
const categories = Array.from(new Set(valid.map((d) => d[SERVICE])));

// Letter values: halve the tail mass per level until about 8 observations are left in it
const levelCount = (n) => Math.min(6, Math.max(3, Math.floor(Math.log2(n)) - 3));
const stats = categories.map((name) => {
  const values = valid
    .filter((d) => d[SERVICE] === name)
    .map((d) => d[LATENCY])
    .sort((a, b) => a - b);
  const levels = d3.range(1, levelCount(values.length) + 1).map((depth) => {
    const pLow = Math.pow(0.5, depth + 1);
    return {
      depth,
      low: d3.quantileSorted(values, pLow),
      high: d3.quantileSorted(values, 1 - pLow),
      coverage: 1 - 2 * pLow,
    };
  });
  const deepest = levels[levels.length - 1];
  return {
    name,
    median: d3.quantileSorted(values, 0.5),
    levels,
    outliers: values.filter((v) => v < deepest.low || v > deepest.high),
  };
});
const k = d3.max(stats, (s) => s.levels.length);

// Scales
const x = d3.scaleBand().domain(categories).range([0, iw]).padding(0.38);
const y = d3
  .scaleLinear()
  .domain([0, d3.max(valid, (d) => d[LATENCY]) * 1.05])
  .nice()
  .range([ih, 0]);
const widthScale = d3.scaleLinear().domain([1, k]).range([x.bandwidth(), x.bandwidth() * 0.3]);
const opacityScale = d3.scaleLinear().domain([1, k]).range([0.92, 0.45]);

// SVG mount
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// Axes
const xAxisG = g.append("g").attr("transform", `translate(0,${ih})`).call(d3.axisBottom(x));
const yAxisG = g.append("g").call(d3.axisLeft(y).ticks(6));
for (const axG of [xAxisG, yAxisG]) {
  axG.selectAll("text").attr("fill", t.inkSoft).style("font-size", "15px");
  axG.selectAll("line").attr("stroke", t.grid);
  axG.select(".domain").attr("stroke", t.inkSoft);
}
g.append("g")
  .attr("class", "grid")
  .call(d3.axisLeft(y).ticks(6).tickSize(-iw).tickFormat(""))
  .selectAll("line")
  .attr("stroke", t.grid)
  .attr("stroke-opacity", 0.5);
g.select(".grid .domain").remove();

g.append("text")
  .attr("x", -ih / 2)
  .attr("y", -80)
  .attr("transform", "rotate(-90)")
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "17px")
  .text(LATENCY);

g.append("text")
  .attr("x", iw / 2)
  .attr("y", ih + 60)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "17px")
  .text(SERVICE);

// Boxen boxes: one group per category, the deepest (widest span, narrowest box) drawn first
stats.forEach((s, idx) => {
  const color = t.palette[idx % t.palette.length];
  const cx = x(s.name) + x.bandwidth() / 2;
  const cell = g.append("g");

  cell
    .selectAll("rect")
    .data([...s.levels].reverse())
    .join("rect")
    .attr("x", (lvl) => cx - widthScale(lvl.depth) / 2)
    .attr("y", (lvl) => y(lvl.high))
    .attr("width", (lvl) => widthScale(lvl.depth))
    .attr("height", (lvl) => Math.max(1, y(lvl.low) - y(lvl.high)))
    .attr("fill", color)
    .attr("fill-opacity", (lvl) => opacityScale(lvl.depth))
    .attr("stroke", t.pageBg)
    .attr("stroke-width", 1.5);

  // Median mark across the widest (innermost) box
  cell
    .append("line")
    .attr("x1", cx - widthScale(1) / 2)
    .attr("x2", cx + widthScale(1) / 2)
    .attr("y1", y(s.median))
    .attr("y2", y(s.median))
    .attr("stroke", t.ink)
    .attr("stroke-width", 3);

  // Observations beyond the deepest letter value, at their values on the category's axis
  cell
    .selectAll("circle")
    .data(s.outliers)
    .join("circle")
    .attr("cx", cx)
    .attr("cy", (v) => y(v))
    .attr("r", 4.6)
    .attr("fill", color)
    .attr("fill-opacity", 0.85)
    .attr("stroke", t.pageBg)
    .attr("stroke-width", 0.8);
});

// Legend: service colors + letter-value depth encoding
const legend = svg.append("g").attr("transform", `translate(${margin.left + iw + 50},${margin.top + 10})`);
legend
  .append("text")
  .attr("x", 0)
  .attr("y", 0)
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .style("font-weight", "600")
  .text("Service");

const catRowHeight = 26;
categories.forEach((name, i) => {
  const rowY = 24 + i * catRowHeight;
  legend
    .append("rect")
    .attr("x", 0)
    .attr("y", rowY)
    .attr("width", 16)
    .attr("height", 16)
    .attr("fill", t.palette[i % t.palette.length]);
  legend
    .append("text")
    .attr("x", 26)
    .attr("y", rowY + 13)
    .attr("fill", t.inkSoft)
    .style("font-size", "14px")
    .text(name);
});

const depthLegendY = 24 + categories.length * catRowHeight + 24;
legend
  .append("text")
  .attr("x", 0)
  .attr("y", depthLegendY)
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .style("font-weight", "600")
  .text("Letter-value depth");

const legendRowHeight = 34;
const deepestStats = stats.find((s) => s.levels.length === k);
for (const lvl of deepestStats.levels) {
  const rowY = depthLegendY + 26 + (lvl.depth - 1) * legendRowHeight;
  legend
    .append("rect")
    .attr("x", 0)
    .attr("y", rowY)
    .attr("width", 16 + (k - lvl.depth) * 6)
    .attr("height", 16)
    .attr("fill", t.ink)
    .attr("fill-opacity", opacityScale(lvl.depth));
  legend
    .append("text")
    .attr("x", 60)
    .attr("y", rowY + 13)
    .attr("fill", t.inkSoft)
    .style("font-size", "14px")
    .text(`${(lvl.coverage * 100).toFixed(1).replace(/\.0$/, "")}% of data`);
}
const outlierRowY = depthLegendY + 26 + k * legendRowHeight;
legend
  .append("circle")
  .attr("cx", 8)
  .attr("cy", outlierRowY + 8)
  .attr("r", 4.6)
  .attr("fill", t.inkSoft)
  .attr("fill-opacity", 0.7);
legend
  .append("text")
  .attr("x", 60)
  .attr("y", outlierRowY + 13)
  .attr("fill", t.inkSoft)
  .style("font-size", "14px")
  .text("Outliers");

// Title: sized against the rendered text width so the long mandated string neither clips nor cramps
const title = "API Latency by Service · boxen-basic · javascript · d3 · anyplot.ai";
const baseTitleSize = 26;
const titleText = svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 56)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", `${baseTitleSize}px`)
  .style("font-weight", "600")
  .text(title);
const measuredWidth = titleText.node().getComputedTextLength();
const fittedTitleSize = Math.min(32, Math.max(18, Math.round((baseTitleSize * (width * 0.6)) / measuredWidth)));
titleText.style("font-size", `${fittedTitleSize}px`);
