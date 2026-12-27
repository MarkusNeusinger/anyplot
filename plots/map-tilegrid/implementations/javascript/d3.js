// anyplot.ai
// map-tilegrid: Tile Grid Map for Equal-Area Geographic Comparison
// Library: d3 7.9.2 | JavaScript 22.24.0
// Quality: pending | Updated: 2026-12-27

//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 110, right: 60, bottom: 170, left: 60 };

// Columns: set these to your data's column names
const REGION = "Country";  // role: category
const VALUE = "Renewable energy share of consumption (%)";  // role: value
const ROW = "Grid row";  // role: row
const COL = "Grid column";  // role: column

// Data
// Renewable energy share of gross final energy consumption (%), EU-27, 2022.
// Countries are laid out on a tile grid that approximates their geographic
// position, so every country gets identical visual weight regardless of area.
const data = [
  { [REGION]: "SE", [VALUE]: 66, [ROW]: 0, [COL]: 4 },
  { [REGION]: "FI", [VALUE]: 47, [ROW]: 0, [COL]: 5 },
  { [REGION]: "IE", [VALUE]: 13, [ROW]: 1, [COL]: 0 },
  { [REGION]: "DK", [VALUE]: 41, [ROW]: 1, [COL]: 3 },
  { [REGION]: "EE", [VALUE]: 38, [ROW]: 1, [COL]: 6 },
  { [REGION]: "NL", [VALUE]: 15, [ROW]: 2, [COL]: 2 },
  { [REGION]: "DE", [VALUE]: 20, [ROW]: 2, [COL]: 3 },
  { [REGION]: "PL", [VALUE]: 16, [ROW]: 2, [COL]: 4 },
  { [REGION]: "LV", [VALUE]: 43, [ROW]: 2, [COL]: 6 },
  { [REGION]: "BE", [VALUE]: 13, [ROW]: 3, [COL]: 1 },
  { [REGION]: "LU", [VALUE]: 11, [ROW]: 3, [COL]: 2 },
  { [REGION]: "CZ", [VALUE]: 18, [ROW]: 3, [COL]: 4 },
  { [REGION]: "SK", [VALUE]: 19, [ROW]: 3, [COL]: 5 },
  { [REGION]: "LT", [VALUE]: 29, [ROW]: 3, [COL]: 6 },
  { [REGION]: "FR", [VALUE]: 20, [ROW]: 4, [COL]: 1 },
  { [REGION]: "AT", [VALUE]: 36, [ROW]: 4, [COL]: 4 },
  { [REGION]: "HU", [VALUE]: 15, [ROW]: 4, [COL]: 5 },
  { [REGION]: "RO", [VALUE]: 24, [ROW]: 4, [COL]: 6 },
  { [REGION]: "PT", [VALUE]: 34, [ROW]: 5, [COL]: 0 },
  { [REGION]: "ES", [VALUE]: 22, [ROW]: 5, [COL]: 1 },
  { [REGION]: "IT", [VALUE]: 19, [ROW]: 5, [COL]: 3 },
  { [REGION]: "SI", [VALUE]: 26, [ROW]: 5, [COL]: 4 },
  { [REGION]: "HR", [VALUE]: 32, [ROW]: 5, [COL]: 5 },
  { [REGION]: "BG", [VALUE]: 19, [ROW]: 5, [COL]: 6 },
  { [REGION]: "MT", [VALUE]: 11, [ROW]: 6, [COL]: 3 },
  { [REGION]: "GR", [VALUE]: 22, [ROW]: 6, [COL]: 5 },
  { [REGION]: "CY", [VALUE]: 18, [ROW]: 6, [COL]: 7 },
];

const gridCols = d3.max(data, (d) => d[COL]) + 1;
const gridRows = d3.max(data, (d) => d[ROW]) + 1;
const gap = 8;

// --- SVG mount ---------------------------------------------------------------
const svg = d3
  .select("#container")
  .append("svg")
  .attr("width", width)
  .attr("height", height);

// --- Tile layout (equal-area squares, centered in the plot area) ------------
const innerW = width - margin.left - margin.right;
const innerH = height - margin.top - margin.bottom;
const tileSize = Math.min(
  (innerW - gap * (gridCols - 1)) / gridCols,
  (innerH - gap * (gridRows - 1)) / gridRows,
);
const gridWidth = gridCols * tileSize + gap * (gridCols - 1);
const gridHeight = gridRows * tileSize + gap * (gridRows - 1);
const offsetX = margin.left + (innerW - gridWidth) / 2;
const offsetY = margin.top + (innerH - gridHeight) / 2;

const g = svg.append("g").attr("transform", `translate(${offsetX},${offsetY})`);

// --- Color scale (sequential — single-polarity share-of-total data) --------
const [minValue, maxValue] = d3.extent(data, (d) => d[VALUE]);
const color = d3
  .scaleLinear()
  .domain(t.seqFields.map(([p]) => minValue + p * (maxValue - minValue)))
  .range(t.seqFields.map(([, c]) => c))
  .clamp(true);

// Perceived luminance decides whether tile text needs light or dark ink so it
// stays legible against every fill the sequential scale can produce.
function textInkFor(hex) {
  const rgb = d3.rgb(hex);
  const luminance = (0.299 * rgb.r + 0.587 * rgb.g + 0.114 * rgb.b) / 255;
  return luminance > 0.55 ? "#1A1A17" : "#FAF8F1";
}

// --- Tiles --------------------------------------------------------------------
const tiles = g
  .selectAll("g.tile")
  .data(data)
  .join("g")
  .attr("class", "tile")
  .attr(
    "transform",
    (d) => `translate(${d[COL] * (tileSize + gap)},${d[ROW] * (tileSize + gap)})`,
  );

tiles
  .append("rect")
  .attr("width", tileSize)
  .attr("height", tileSize)
  .attr("rx", 6)
  .attr("fill", (d) => color(d[VALUE]))
  .attr("stroke", t.grid)
  .attr("stroke-width", 1);

tiles
  .append("text")
  .attr("x", tileSize / 2)
  .attr("y", tileSize / 2 - tileSize * 0.06)
  .attr("text-anchor", "middle")
  .attr("dominant-baseline", "middle")
  .attr("fill", (d) => textInkFor(color(d[VALUE])))
  .style("font-size", `${Math.max(16, tileSize * 0.22)}px`)
  .style("font-weight", "700")
  .text((d) => d[REGION]);

tiles
  .append("text")
  .attr("x", tileSize / 2)
  .attr("y", tileSize / 2 + tileSize * 0.24)
  .attr("text-anchor", "middle")
  .attr("dominant-baseline", "middle")
  .attr("fill", (d) => textInkFor(color(d[VALUE])))
  .style("font-size", `${Math.max(12, tileSize * 0.15)}px`)
  .style("font-weight", "400")
  .text((d) => `${d[VALUE]}%`);

// --- Legend (colorbar: value-to-color mapping) -------------------------------
const legendWidth = gridWidth;
const legendHeight = 22;
const legendX = offsetX;
const legendY = offsetY + gridHeight + 56;

const gradientId = "imprint-seq-gradient";
const gradientStops = d3.range(0, 1.0001, 0.1);
svg
  .append("defs")
  .append("linearGradient")
  .attr("id", gradientId)
  .attr("x1", "0%")
  .attr("x2", "100%")
  .selectAll("stop")
  .data(gradientStops)
  .join("stop")
  .attr("offset", (d) => `${d * 100}%`)
  .attr("stop-color", (d) => color(minValue + d * (maxValue - minValue)));

const legend = svg
  .append("g")
  .attr("transform", `translate(${legendX},${legendY})`);

legend
  .append("rect")
  .attr("width", legendWidth)
  .attr("height", legendHeight)
  .attr("rx", 4)
  .attr("fill", `url(#${gradientId})`)
  .attr("stroke", t.inkSoft)
  .attr("stroke-width", 1);

const legendScale = d3.scaleLinear().domain([minValue, maxValue]).range([0, legendWidth]);
const roundTicks = legendScale.ticks(5).filter((v) => v - minValue > 5 && maxValue - v > 5);
const legendAxis = legend
  .append("g")
  .attr("transform", `translate(0,${legendHeight})`)
  .call(
    d3
      .axisBottom(legendScale)
      .tickValues([minValue, ...roundTicks, maxValue])
      .tickFormat((v) => `${v}%`)
      .tickSize(8),
  );
legendAxis.select(".domain").remove();
legendAxis.selectAll("line").attr("stroke", t.inkSoft);
legendAxis.selectAll("text").attr("fill", t.inkSoft).style("font-size", "18px");

legend
  .append("text")
  .attr("x", legendWidth / 2)
  .attr("y", -14)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "18px")
  .text(VALUE);

// --- Title --------------------------------------------------------------------
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 52)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text("map-tilegrid · javascript · d3 · anyplot.ai");
