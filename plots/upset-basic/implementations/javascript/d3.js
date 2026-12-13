// anyplot.ai
// upset-basic: UpSet Plot for Multi-Set Intersection Analysis
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

// Columns: set these to your data's column names
const ELEMENT = "Bug report";  // role: element
const SETS = ["Crash", "UI/UX", "Performance", "Security", "Data Loss", "Compatibility"];  // role: set_

// Data: bug reports (elements) tagged by the module categories they touch (sets)
function makeLcg(seed) {
  let state = seed >>> 0;
  return function () {
    state = (Math.imul(state, 1664525) + 1013904223) >>> 0;
    return state / 4294967296;
  };
}
const rand = makeLcg(42);
const SET_PROBS = [0.42, 0.5, 0.33, 0.18, 0.12, 0.28];
const data = Array.from({ length: 450 }, (_, i) => {
  let row;
  do {
    row = Object.fromEntries(SETS.map((name, k) => [name, rand() < SET_PROBS[k % SET_PROBS.length]]));
  } while (!Object.values(row).some(Boolean));
  return { [ELEMENT]: `BUG-${1000 + i}`, ...row };
});

// Plot: reads only data and the constants above
const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Rows ordered by set size, largest first (UpSet convention).
const setSizes = SETS
  .map((name) => ({ name, size: data.filter((d) => d[name]).length }))
  .sort((a, b) => b.size - a.size);
const rowNames = setSizes.map((s) => s.name);

// Aggregate elements into unique intersections, keep the largest MAX_COLUMNS.
const MAX_COLUMNS = 18;
const comboCounts = d3.rollup(
  data,
  (v) => v.length,
  (d) => rowNames.filter((name) => d[name]).join("|"),
);
const intersections = Array.from(comboCounts, ([key, count]) => ({
  members: key.split("|"),
  count,
}))
  .sort((a, b) => b.count - a.count)
  .slice(0, MAX_COLUMNS);

// --- Layout -------------------------------------------------------------
const margin = { top: 80, right: 50, bottom: 55, left: 40 };
const labelWidth = 130;
const setBarWidth = 150;
const rowHeight = 50;
const gapTopMatrix = 10;

const matrixLeft = margin.left + labelWidth + setBarWidth;
const matrixWidth = width - margin.right - matrixLeft;
const matrixHeight = rowNames.length * rowHeight;
const topChartTop = margin.top;
const topChartHeight = height - margin.top - margin.bottom - matrixHeight - gapTopMatrix;
const topChartBottom = topChartTop + topChartHeight;
const matrixTop = topChartBottom + gapTopMatrix;
const matrixBottom = matrixTop + matrixHeight;

const rowIndex = new Map(rowNames.map((name, i) => [name, i]));
const rowCenter = (name) => matrixTop + rowIndex.get(name) * rowHeight + rowHeight / 2;

const xCol = d3
  .scaleBand()
  .domain(d3.range(intersections.length))
  .range([matrixLeft, matrixLeft + matrixWidth])
  .padding(0.35);

const maxCount = d3.max(intersections, (d) => d.count);
const yCount = d3.scaleLinear().domain([0, maxCount]).nice().range([topChartBottom, topChartTop]);

const maxSetSize = d3.max(setSizes, (d) => d.size);
const xSetBar = d3.scaleLinear().domain([0, maxSetSize]).nice().range([0, setBarWidth]);

const maxDegree = d3.max(intersections, (d) => d.members.length);
const degrees = Array.from(new Set(intersections.map((d) => d.members.length))).sort((a, b) => a - b);
const degreeRamp = d3
  .scaleLinear()
  .domain(t.seqMarks.map(([p]) => 1 + p * (maxDegree - 1)))
  .range(t.seqMarks.map(([, c]) => c))
  .clamp(true);
const degreeColor = (deg) => degreeRamp(deg);

// --- SVG mount ----------------------------------------------------------
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);

// Title
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 40)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "24px")
  .style("font-weight", "600")
  .text("upset-basic · javascript · d3 · anyplot.ai");

// Degree legend (top right): one swatch per intersection degree
const legendSwatch = 16;
const legendEntryWidth = 104;
const legendX = width - margin.right - legendEntryWidth * degrees.length;
const legendY = 38;
svg
  .append("text")
  .attr("x", legendX)
  .attr("y", legendY - 12)
  .attr("fill", t.inkSoft)
  .style("font-size", "14px")
  .text("Intersection degree");
const legendEntry = svg
  .append("g")
  .selectAll("g")
  .data(degrees)
  .join("g")
  .attr("transform", (deg, i) => `translate(${legendX + i * legendEntryWidth},${legendY})`);
legendEntry
  .append("rect")
  .attr("width", legendSwatch)
  .attr("height", legendSwatch)
  .attr("fill", (deg) => degreeColor(deg));
legendEntry
  .append("text")
  .attr("x", legendSwatch + 8)
  .attr("y", legendSwatch / 2)
  .attr("dominant-baseline", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "14px")
  .text((deg) => `${deg} ${deg === 1 ? "set" : "sets"}`);

// Alternating row stripes for matrix readability
rowNames.forEach((name, i) => {
  if (i % 2 === 1) {
    svg
      .append("rect")
      .attr("x", matrixLeft)
      .attr("y", matrixTop + i * rowHeight)
      .attr("width", matrixWidth)
      .attr("height", rowHeight)
      .attr("fill", t.elevatedBg);
  }
});

// Row labels (set names)
rowNames.forEach((name) => {
  svg
    .append("text")
    .attr("x", margin.left + labelWidth - 12)
    .attr("y", rowCenter(name))
    .attr("text-anchor", "end")
    .attr("dominant-baseline", "middle")
    .attr("fill", t.inkSoft)
    .style("font-size", "15px")
    .text(name);
});

// Horizontal bars — total members per set, flush against the matrix
svg
  .append("g")
  .selectAll("rect")
  .data(setSizes)
  .join("rect")
  .attr("x", (s) => matrixLeft - xSetBar(s.size))
  .attr("y", (s) => rowCenter(s.name) - rowHeight * 0.32)
  .attr("width", (s) => xSetBar(s.size))
  .attr("height", rowHeight * 0.64)
  .attr("fill", t.palette[0]);

const setBarScale = d3.scaleLinear().domain([0, maxSetSize]).nice().range([matrixLeft, matrixLeft - setBarWidth]);
const setBarAxis = svg.append("g").attr("transform", `translate(0,${matrixBottom})`).call(d3.axisBottom(setBarScale).ticks(3));
setBarAxis.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
setBarAxis.selectAll("line").attr("stroke", t.grid);
setBarAxis.select(".domain").attr("stroke", t.inkSoft);
svg
  .append("text")
  .attr("x", matrixLeft - setBarWidth / 2)
  .attr("y", matrixBottom + 40)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "14px")
  .text("Set Size");

// Vertical bars — intersection cardinality, colored by degree
svg
  .append("g")
  .selectAll("rect")
  .data(intersections)
  .join("rect")
  .attr("x", (d, i) => xCol(i))
  .attr("y", (d) => yCount(d.count))
  .attr("width", xCol.bandwidth())
  .attr("height", (d) => topChartBottom - yCount(d.count))
  .attr("fill", (d) => degreeColor(d.members.length));

const countAxis = svg.append("g").attr("transform", `translate(${matrixLeft},0)`).call(d3.axisLeft(yCount).ticks(5));
countAxis.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
countAxis.selectAll("line").attr("stroke", t.grid);
countAxis.select(".domain").attr("stroke", t.inkSoft);
svg
  .append("text")
  .attr("transform", "rotate(-90)")
  .attr("x", -((topChartTop + topChartBottom) / 2))
  .attr("y", matrixLeft - 46)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "14px")
  .text("Intersection Size");

// Dot matrix — filled dot + connecting line marks which sets form each intersection
const dotG = svg.append("g");
const colX = (i) => xCol(i) + xCol.bandwidth() / 2;
dotG
  .selectAll("line")
  .data(intersections.map((d, i) => ({ i, ys: rowNames.filter((n) => d.members.includes(n)).map(rowCenter) })).filter((c) => c.ys.length > 1))
  .join("line")
  .attr("x1", (c) => colX(c.i))
  .attr("x2", (c) => colX(c.i))
  .attr("y1", (c) => d3.min(c.ys))
  .attr("y2", (c) => d3.max(c.ys))
  .attr("stroke", t.ink)
  .attr("stroke-width", 3);

const cells = intersections.flatMap((d, i) => rowNames.map((name) => ({ i, name, included: d.members.includes(name) })));
dotG
  .selectAll("circle")
  .data(cells)
  .join("circle")
  .attr("cx", (c) => colX(c.i))
  .attr("cy", (c) => rowCenter(c.name))
  .attr("r", (c) => (c.included ? 9 : 5))
  .attr("fill", (c) => (c.included ? t.ink : "none"))
  .attr("stroke", (c) => (c.included ? "none" : t.grid))
  .attr("stroke-width", (c) => (c.included ? 0 : 1.5));
