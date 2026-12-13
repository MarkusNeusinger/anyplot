// anyplot.ai
// bar-3d-categorical: 3D Bar Chart for Categorical Comparison
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Columns: set these to your data's column names
const PRODUCT = "Product category"; // role: x_category
const REGION = "Sales region"; // role: y_category
const SALES = "Sales ($k)"; // role: value

// Data: quarterly sales ($k) across product category and sales region
const productOrder = ["Electronics", "Apparel", "Home Goods", "Sporting", "Toys"];
const regionOrder = ["North", "South", "East", "West"];
const salesTable = [
  [82, 45, 38, 29, 51],
  [64, 58, 42, 33, 47],
  [91, 39, 55, 61, 28],
  [73, 66, 49, 44, 36],
];
const data = regionOrder.flatMap((region, iy) =>
  productOrder.map((product, ix) => ({
    [PRODUCT]: product,
    [REGION]: region,
    [SALES]: salesTable[iy][ix],
  })),
);

// Plot: reads only data and the constants above
const xCategories = Array.from(new Set(data.map((d) => d[PRODUCT])));
const yCategories = Array.from(new Set(data.map((d) => d[REGION])));
const bars = data
  .filter((d) => d[SALES] != null)
  .map((d) => ({
    ix: xCategories.indexOf(d[PRODUCT]),
    iy: yCategories.indexOf(d[REGION]),
    value: d[SALES],
  }));
const [minValue, maxValue] = d3.extent(bars, (d) => d.value);

// Isometric projection: the elevation is a named, adjustable parameter; this
// symmetric decomposition of both grid axes gives the ~30 degree oblique view
// the spec suggests while keeping the base plane legible.
const nCols = xCategories.length;
const nRows = yCategories.length;
const ELEVATION_DEG = 30;
const angle = (ELEVATION_DEG * Math.PI) / 180;
const cosA = Math.cos(angle);
const sinA = Math.sin(angle);
const HEIGHT_RATIO = 0.02; // bar height per $k, in cell sizes

// Value axis: starts at zero, nice ticks up to the data's maximum
const valueScale = d3.scaleLinear().domain([0, maxValue]).nice();
const axisMax = valueScale.domain()[1];
const axisTicks = valueScale.ticks(5);

function isoUnit(px, py) {
  return { x: (px - py) * cosA, y: (px + py) * sinA };
}

// Auto-fit: measure the projected footprint at unit scale (grid corners, label
// anchors, bar tops, axis top), then solve for the cell size and origin that
// center it in the available plot area.
const gridCorners = [isoUnit(0, 0), isoUnit(nCols, 0), isoUnit(0, nRows), isoUnit(nCols, nRows)];
const xLabelPoints = xCategories.map((_, ix) => isoUnit(ix + 0.5, nRows + 0.5));
const yLabelPoints = yCategories.map((_, iy) => isoUnit(nCols + 0.5, iy + 0.5));
const chromePoints = [...gridCorners, ...xLabelPoints, ...yLabelPoints];
const barTopYUnits = bars.map((d) => (d.ix + 0.5 + (d.iy + 0.5)) * sinA - d.value * HEIGHT_RATIO);
const axisTopYUnit = isoUnit(0, nRows).y - axisMax * HEIGHT_RATIO;

const rawMinX = d3.min(chromePoints, (p) => p.x);
const rawMaxX = d3.max(chromePoints, (p) => p.x);
const rawMinY = Math.min(d3.min(chromePoints, (p) => p.y), d3.min(barTopYUnits), axisTopYUnit);
const rawMaxY = d3.max(chromePoints, (p) => p.y);
const rawWidth = rawMaxX - rawMinX;
const rawHeight = rawMaxY - rawMinY;

const margin = { top: 120, bottom: 70, left: 110, right: 50 };
const legendGap = 60;
const legendFootprint = 90;
const plotAreaWidth = width - margin.left - margin.right - legendGap - legendFootprint;
const plotAreaHeight = height - margin.top - margin.bottom;

const cellSize = Math.min(plotAreaWidth / rawWidth, plotAreaHeight / rawHeight);
const heightScale = cellSize * HEIGHT_RATIO;
const originX = margin.left - rawMinX * cellSize + (plotAreaWidth - rawWidth * cellSize) / 2;
const originY = margin.top - rawMinY * cellSize + (plotAreaHeight - rawHeight * cellSize) / 2;

function iso(px, py) {
  return {
    x: originX + (px - py) * cellSize * cosA,
    y: originY + (px + py) * cellSize * sinA,
  };
}
function pts(corners) {
  return corners.map((p) => `${p.x},${p.y}`).join(" ");
}

// Color: the Imprint sequential marks ramp encodes value magnitude
const colorScale = d3
  .scaleLinear()
  .domain(t.seqMarks.map(([p]) => minValue + p * (maxValue - minValue)))
  .range(t.seqMarks.map(([, c]) => c))
  .clamp(true);

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);

const gradient = svg
  .append("defs")
  .append("linearGradient")
  .attr("id", "seqGradient")
  .attr("x1", "0%")
  .attr("y1", "100%")
  .attr("x2", "0%")
  .attr("y2", "0%");
gradient
  .selectAll("stop")
  .data(t.seqMarks)
  .join("stop")
  .attr("offset", ([p]) => `${p * 100}%`)
  .attr("stop-color", ([, c]) => c);

// Base-plane grid
const gridLines = [
  ...d3.range(nCols + 1).map((i) => [iso(i, 0), iso(i, nRows)]),
  ...d3.range(nRows + 1).map((j) => [iso(0, j), iso(nCols, j)]),
];
svg
  .append("g")
  .selectAll("line")
  .data(gridLines)
  .join("line")
  .attr("x1", ([a]) => a.x)
  .attr("y1", ([a]) => a.y)
  .attr("x2", ([, b]) => b.x)
  .attr("y2", ([, b]) => b.y)
  .attr("stroke", t.grid)
  .attr("stroke-width", 1.5);

// Vertical value axis at the left corner of the base plane
const axisCorner = iso(0, nRows);
const axisX = axisCorner.x - 26;
const axisY = (v) => axisCorner.y - v * heightScale;
const axisG = svg.append("g");
axisG
  .append("line")
  .attr("x1", axisX)
  .attr("x2", axisX)
  .attr("y1", axisY(0))
  .attr("y2", axisY(axisMax))
  .attr("stroke", t.inkSoft)
  .attr("stroke-width", 1.5);
axisG
  .selectAll("line.tick")
  .data(axisTicks)
  .join("line")
  .attr("class", "tick")
  .attr("x1", axisX - 7)
  .attr("x2", axisX)
  .attr("y1", (v) => axisY(v))
  .attr("y2", (v) => axisY(v))
  .attr("stroke", t.inkSoft)
  .attr("stroke-width", 1.5);
axisG
  .selectAll("text.tick")
  .data(axisTicks)
  .join("text")
  .attr("class", "tick")
  .attr("x", axisX - 12)
  .attr("y", (v) => axisY(v) + 5)
  .attr("text-anchor", "end")
  .attr("fill", t.inkSoft)
  .style("font-size", "14px")
  .text((v) => v);
axisG
  .append("text")
  .attr("x", axisX)
  .attr("y", axisY(axisMax) - 18)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text(SALES);

// Bars, drawn back to front (painter's algorithm) by grid depth
const HALF_WIDTH = 0.38; // half-width of the footprint, leaves spacing between bars
const sorted = [...bars].sort((a, b) => a.ix + a.iy - (b.ix + b.iy));
const barGeometry = sorted.map((d) => {
  const cx = d.ix + 0.5;
  const cy = d.iy + 0.5;
  const barH = d.value * heightScale;
  const raise = (p) => ({ x: p.x, y: p.y - barH });
  const baseTL = iso(cx - HALF_WIDTH, cy - HALF_WIDTH);
  const baseTR = iso(cx + HALF_WIDTH, cy - HALF_WIDTH);
  const baseBR = iso(cx + HALF_WIDTH, cy + HALF_WIDTH);
  const baseBL = iso(cx - HALF_WIDTH, cy + HALF_WIDTH);
  return {
    value: d.value,
    base: d3.color(colorScale(d.value)),
    left: pts([baseBL, baseBR, raise(baseBR), raise(baseBL)]),
    right: pts([baseTR, baseBR, raise(baseBR), raise(baseTR)]),
    top: [raise(baseTL), raise(baseTR), raise(baseBR), raise(baseBL)],
  };
});

const barGroups = svg.append("g").selectAll("g").data(barGeometry).join("g");
const faces = [
  { points: (d) => d.left, fill: (d) => d.base.darker(0.9) },
  { points: (d) => d.right, fill: (d) => d.base.darker(0.45) },
  { points: (d) => pts(d.top), fill: (d) => d.base },
];
for (const face of faces) {
  barGroups
    .append("polygon")
    .attr("points", face.points)
    .attr("fill", face.fill)
    .attr("stroke", t.pageBg)
    .attr("stroke-width", 1.5);
}
barGroups
  .append("text")
  .attr("x", (d) => (d.top[0].x + d.top[2].x) / 2)
  .attr("y", (d) => (d.top[0].y + d.top[2].y) / 2 - 6)
  .attr("text-anchor", "middle")
  .style("font-size", "14px")
  .style("font-weight", "600")
  .style("paint-order", "stroke")
  .style("stroke", t.pageBg)
  .style("stroke-width", "3px")
  .attr("fill", t.ink)
  .text((d) => d.value);

// Focal point: ring the highest-value bar so color is not the only cue
svg
  .append("g")
  .selectAll("polygon")
  .data(barGeometry.filter((d) => d.value === maxValue))
  .join("polygon")
  .attr("points", (d) => pts(d.top))
  .attr("fill", "none")
  .attr("stroke", t.amber)
  .attr("stroke-width", 3);

// Category labels along the two front grid edges
const categoryLabels = [
  ...xCategories.map((name, ix) => ({ name, p: iso(ix + 0.5, nRows + 0.5), rotate: 30 })),
  ...yCategories.map((name, iy) => ({ name, p: iso(nCols + 0.5, iy + 0.5), rotate: -30 })),
];
svg
  .append("g")
  .selectAll("text")
  .data(categoryLabels)
  .join("text")
  .attr("transform", (d) => `translate(${d.p.x},${d.p.y}) rotate(${d.rotate})`)
  .attr("text-anchor", "middle")
  .style("font-size", "15px")
  .attr("fill", t.inkSoft)
  .text((d) => d.name);

// Axis names for the two categorical dimensions
const xTitle = iso(nCols / 2, nRows + 1.5);
const yTitle = iso(nCols + 1.6, nRows / 2);
for (const [p, text, rotate] of [
  [xTitle, PRODUCT, 30],
  [yTitle, REGION, -30],
]) {
  svg
    .append("text")
    .attr("transform", `translate(${p.x},${p.y}) rotate(${rotate})`)
    .attr("text-anchor", "middle")
    .attr("fill", t.ink)
    .style("font-size", "16px")
    .text(text);
}

// Color legend: value magnitude on the Imprint sequential ramp
const gridRightX = originX + rawMaxX * cellSize;
const legendX = gridRightX + legendGap;
const legendW = 26;
const legendH = plotAreaHeight * 0.5;
const legendY = margin.top + (plotAreaHeight - legendH) / 2;
svg
  .append("rect")
  .attr("x", legendX)
  .attr("y", legendY)
  .attr("width", legendW)
  .attr("height", legendH)
  .attr("fill", "url(#seqGradient)")
  .attr("stroke", t.inkSoft)
  .attr("stroke-width", 1);
svg
  .append("text")
  .attr("x", legendX + legendW / 2)
  .attr("y", legendY - 16)
  .attr("text-anchor", "middle")
  .style("font-size", "14px")
  .attr("fill", t.inkSoft)
  .text(SALES);
const legendScale = d3
  .scaleLinear()
  .domain([minValue, maxValue])
  .range([legendY + legendH, legendY]);
const legendTicks = legendScale.ticks(6);
const legendG = svg.append("g");
legendG
  .selectAll("line")
  .data(legendTicks)
  .join("line")
  .attr("x1", legendX + legendW)
  .attr("x2", legendX + legendW + 6)
  .attr("y1", (v) => legendScale(v))
  .attr("y2", (v) => legendScale(v))
  .attr("stroke", t.inkSoft)
  .attr("stroke-width", 1.5);
legendG
  .selectAll("text")
  .data(legendTicks)
  .join("text")
  .attr("x", legendX + legendW + 12)
  .attr("y", (v) => legendScale(v) + 5)
  .style("font-size", "14px")
  .attr("fill", t.inkSoft)
  .text((v) => v);

// Title
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 44)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text("bar-3d-categorical · javascript · d3 · anyplot.ai");
