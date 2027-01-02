// anyplot.ai
// area-stacked: Stacked Area Chart
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 110, right: 280, bottom: 80, left: 110 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Columns: set these to your data's column names
const YEAR = "Year";  // role: x
const SECTORS = ["Industrial", "Transportation", "Commercial", "Residential", "Agriculture"];  // role: y
const SECTOR = "Sector";  // role: category
const UNIT = "Energy Consumption (TWh)";  // role: extra

// Data: Energy consumption of an invented region (TWh), by sector, 2010-2024; replace with your own records, one object per row
const sectorValues = [
  [420, 425, 430, 438, 445, 450, 455, 460, 468, 475, 480, 486, 492, 498, 505],
  [310, 315, 322, 328, 335, 340, 346, 352, 358, 363, 368, 372, 376, 380, 384],
  [210, 214, 219, 224, 229, 234, 239, 244, 249, 253, 257, 261, 265, 269, 273],
  [180, 182, 185, 188, 191, 194, 197, 200, 203, 206, 209, 212, 215, 218, 221],
  [60, 61, 62, 63, 64, 66, 67, 68, 70, 71, 73, 74, 76, 77, 79],
];
const data = sectorValues[0].map((_, i) => ({
  [YEAR]: 2010 + i,
  ...Object.fromEntries(SECTORS.map((name, j) => [name, sectorValues[j][i]])),
}));

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[YEAR] != null).sort((a, b) => a[YEAR] - b[YEAR]);
const years = rows.map((d) => d[YEAR]);
// Largest sector first, so it lands at the base of the stack
const keys = [...SECTORS].sort((a, b) => d3.sum(rows, (d) => d[b]) - d3.sum(rows, (d) => d[a]));
const table = rows.map((d) => ({ year: d[YEAR], ...Object.fromEntries(keys.map((k) => [k, d[k] ?? 0])) }));
const series = d3.stack().keys(keys)(table);

// --- Scales -------------------------------------------------------------
const x = d3.scaleLinear().domain(d3.extent(years)).range([0, iw]);
const yMax = d3.max(series, (layer) => d3.max(layer, (d) => d[1]));
const y = d3.scaleLinear().domain([0, yMax]).nice().range([ih, 0]);
const color = d3.scaleOrdinal().domain(keys).range(t.palette);

// --- SVG mount ------------------------------------------------------------
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// --- Gridlines (y-axis only) ------------------------------------------------
g.append("g")
  .call(d3.axisLeft(y).ticks(6).tickSize(-iw).tickFormat(""))
  .selectAll("line")
  .attr("stroke", t.grid);
g.select(".domain").remove();

// --- Areas ------------------------------------------------------------------
const area = d3
  .area()
  .x((d) => x(d.data.year))
  .y0((d) => y(d[0]))
  .y1((d) => y(d[1]))
  .curve(d3.curveMonotoneX);

g.selectAll("path.layer")
  .data(series)
  .join("path")
  .attr("class", "layer")
  .attr("fill", (d) => color(d.key))
  .attr("fill-opacity", 0.88)
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 1.5)
  .attr("d", area);

// --- Hover targets: invisible circles at each layer's data points -----------
g.selectAll("g.hover")
  .data(series)
  .join("g")
  .attr("class", "hover")
  .selectAll("circle")
  .data((layer) => layer.map((d) => ({ key: layer.key, year: d.data.year, value: d[1] - d[0], top: d[1] })))
  .join("circle")
  .attr("cx", (d) => x(d.year))
  .attr("cy", (d) => y(d.top))
  .attr("r", 14)
  .attr("fill", "transparent")
  .append("title")
  .text((d) => `${d.key}, ${d.year}: ${d3.format(",")(d.value)} TWh`);

// --- Direct end-of-series value labels (plain ink, outside the bands) -------
// Distinctive-D3 touch: read each layer's final band height straight off the
// stack datum instead of leaning on the legend alone for value lookup.
const lastIdx = table.length - 1;
g.selectAll("text.end-label")
  .data(series)
  .join("text")
  .attr("class", "end-label")
  .attr("x", iw + 8)
  .attr("y", (d) => y((d[lastIdx][0] + d[lastIdx][1]) / 2) + 4)
  .attr("fill", t.ink)
  .style("font-size", "14px")
  .style("font-weight", "600")
  .text((d) => d3.format(",")(d[lastIdx][1] - d[lastIdx][0]));

// --- Axes -------------------------------------------------------------------
const xAxis = g
  .append("g")
  .attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(x).ticks(8).tickFormat(d3.format("d")));
const yAxis = g.append("g").call(d3.axisLeft(y).ticks(6));
for (const ax of [xAxis, yAxis]) {
  ax.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
  ax.selectAll("line").attr("stroke", t.inkSoft);
  ax.select(".domain").attr("stroke", t.inkSoft);
}

// --- Axis labels --------------------------------------------------------
g.append("text")
  .attr("x", iw / 2)
  .attr("y", ih + 56)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text(YEAR);

g.append("text")
  .attr("transform", "rotate(-90)")
  .attr("x", -ih / 2)
  .attr("y", -80)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text(UNIT);

// --- Legend -------------------------------------------------------------
const legend = svg
  .append("g")
  .attr("transform", `translate(${width - margin.right + 55},${margin.top + 10})`);
const legendItem = legend
  .selectAll("g")
  .data(keys)
  .join("g")
  .attr("transform", (d, i) => `translate(0,${i * 34})`);
legendItem
  .append("rect")
  .attr("width", 18)
  .attr("height", 18)
  .attr("rx", 3)
  .attr("fill", (d) => color(d));
legendItem
  .append("text")
  .attr("x", 26)
  .attr("y", 14)
  .attr("fill", t.inkSoft)
  .style("font-size", "14px")
  .text((d) => d);

// --- Growth annotation (data storytelling callout) ---------------------
// Reads the total straight off the topmost stack layer so it stays correct
// if the underlying data changes.
const totalStart = series[series.length - 1][0][1];
const totalEnd = series[series.length - 1][lastIdx][1];
const growthPct = Math.round(((totalEnd - totalStart) / totalStart) * 100);

// Which sector drove the most absolute growth — a second layer of insight
// beyond the aggregate total, read straight off each sector's own values.
const topGrower = series.reduce((best, layer) => {
  const first = layer[0][1] - layer[0][0];
  const gain = layer[lastIdx][1] - layer[lastIdx][0] - first;
  return gain > best.gain ? { label: layer.key, gain, pct: Math.round((gain / first) * 100) } : best;
}, { label: "", gain: -Infinity, pct: 0 });

const callout = g.append("g").attr("transform", "translate(8,8)");
callout
  .append("rect")
  .attr("width", 320)
  .attr("height", 80)
  .attr("rx", 8)
  .attr("fill", t.elevatedBg)
  .attr("stroke", t.grid);
callout
  .append("text")
  .attr("x", 16)
  .attr("y", 24)
  .attr("fill", t.inkSoft)
  .style("font-size", "13px")
  .text("Total energy consumption");
callout
  .append("text")
  .attr("x", 16)
  .attr("y", 46)
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .style("font-weight", "600")
  .text(`${d3.format(",")(totalStart)} → ${d3.format(",")(totalEnd)} TWh (+${growthPct}%)`);
callout
  .append("text")
  .attr("x", 16)
  .attr("y", 68)
  .attr("fill", t.inkSoft)
  .style("font-size", "13px")
  .text(`${topGrower.label} led the gain: +${d3.format(",")(topGrower.gain)} TWh (+${topGrower.pct}%)`);

// --- Title --------------------------------------------------------------
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 52)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "32px")
  .style("font-weight", "600")
  .text("area-stacked · javascript · d3 · anyplot.ai");
