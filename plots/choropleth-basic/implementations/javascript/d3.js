// anyplot.ai
// choropleth-basic: Choropleth Map with Regional Coloring
// Library: d3 7.9.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-02

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
// `muted` isn't part of ANYPLOT_TOKENS: derive it from the theme, matching
// the Imprint semantic anchor in prompts/default-style-guide.md.
const MUTED = window.ANYPLOT_THEME === "dark" ? "#A8A79F" : "#6B6A63";

// Columns: set these to your data's column names
const STATE = "State"; // role: category
const GRID_COL = "Grid column"; // role: position
const GRID_ROW = "Grid row"; // role: position
const SHARE = "Renewable electricity share (%)"; // role: value

// Data: illustrative renewable-electricity share per U.S. state, laid out as
// an equal-area tile grid (state grid map) because the renderer is offline
// and has no boundary shapes; every state keeps the same visual weight.
let seed = 42;
function nextRandom() {
  seed = (1103515245 * seed + 12345) % 2147483648;
  return seed / 2147483648;
}

const layout = [
  ["AK", -1, 0], ["HI", -1, 1],
  ["WA", 0, 0], ["OR", 0, 1], ["CA", 0, 2], ["NV", 0, 3], ["AZ", 0, 4],
  ["ID", 1, 0], ["UT", 1, 1], ["NM", 1, 2],
  ["MT", 2, 0], ["WY", 2, 1], ["CO", 2, 2],
  ["ND", 3, 0], ["SD", 3, 1], ["NE", 3, 2], ["KS", 3, 3], ["OK", 3, 4], ["TX", 3, 5],
  ["MN", 4, 0], ["IA", 4, 1], ["MO", 4, 2], ["AR", 4, 3], ["LA", 4, 4],
  ["WI", 5, 0], ["IL", 5, 1], ["KY", 5, 2], ["TN", 5, 3], ["MS", 5, 4], ["AL", 5, 5],
  ["MI", 6, 0], ["IN", 6, 1], ["OH", 6, 2], ["WV", 6, 3], ["VA", 6, 4], ["NC", 6, 5],
  ["SC", 6, 6], ["GA", 6, 7], ["FL", 6, 8],
  ["NY", 7, 0], ["PA", 7, 1], ["NJ", 7, 2], ["DE", 7, 3], ["MD", 7, 4],
  ["VT", 8, 0], ["MA", 8, 1], ["CT", 8, 2], ["RI", 8, 3],
  ["ME", 9, 0], ["NH", 9, 1],
];
// Two states have no reported value (shown gray, per the spec's Notes).
const noData = new Set(["WY", "SC"]);
const data = layout.map(([abbr, col, row]) => {
  const share = Math.round(5 + nextRandom() * 90);
  return { [STATE]: abbr, [GRID_COL]: col, [GRID_ROW]: row, [SHARE]: noData.has(abbr) ? null : share };
});

// Plot: reads only data and the constants above
const margin = { top: 150, right: 70, bottom: 40, left: 70 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

const x = d3
  .scaleBand()
  .domain(d3.range(d3.min(data, (d) => d[GRID_COL]), d3.max(data, (d) => d[GRID_COL]) + 1))
  .range([0, iw])
  .padding(0.1);
const y = d3
  .scaleBand()
  .domain(d3.range(d3.min(data, (d) => d[GRID_ROW]), d3.max(data, (d) => d[GRID_ROW]) + 1))
  .range([0, ih])
  .padding(0.1);

// Imprint sequential ramp for filled cells (fields stops), positions kept
const valueExtent = d3.extent(data, (d) => d[SHARE]);
const [lo, hi] = valueExtent;
const color = d3
  .scaleLinear()
  .domain(t.seqFields.map(([p]) => lo + p * (hi - lo)))
  .range(t.seqFields.map(([, c]) => c))
  .clamp(true);

// Pick dark or light label ink from the tile's own fill luminance, independent
// of page theme: a pale tile needs dark text even on the dark surface.
function labelInk(hex) {
  const c = d3.rgb(hex);
  const luminance = 0.299 * c.r + 0.587 * c.g + 0.114 * c.b;
  return luminance > 150 ? "#1A1A17" : "#F0EFE8";
}
const fillOf = (d) => (d[SHARE] == null ? MUTED : color(d[SHARE]));

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// Tiles
const tile = g
  .selectAll("g.tile")
  .data(data)
  .join("g")
  .attr("class", "tile")
  .attr("transform", (d) => `translate(${x(d[GRID_COL])},${y(d[GRID_ROW])})`);

tile
  .append("rect")
  .attr("width", x.bandwidth())
  .attr("height", y.bandwidth())
  .attr("rx", 4)
  .attr("fill", fillOf)
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 3);

tile
  .append("text")
  .attr("x", x.bandwidth() / 2)
  .attr("y", y.bandwidth() / 2)
  .attr("text-anchor", "middle")
  .attr("dominant-baseline", "central")
  .style("font-size", "16px")
  .style("font-weight", "600")
  .attr("fill", (d) => labelInk(fillOf(d)))
  .text((d) => d[STATE]);

// Title
const title = "Renewable Electricity Share · choropleth-basic · javascript · d3 · anyplot.ai";
const titleFontSize = Math.round(30 * Math.min(1, 67 / title.length));
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 50)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", `${titleFontSize}px`)
  .style("font-weight", "600")
  .text(title);

// Legend (sequential gradient + no-data swatch)
const legendWidth = 260;
const legendHeight = 18;
const noDataSwatchGap = 20;
const noDataLabelWidth = 60;
const legendTotalWidth = legendWidth + noDataSwatchGap + legendHeight + 8 + noDataLabelWidth;
const legendX = width - 20 - legendTotalWidth;
const legendY = 95;

const gradientId = "choropleth-legend-gradient";
const gradient = svg
  .append("defs")
  .append("linearGradient")
  .attr("id", gradientId)
  .attr("x1", "0%")
  .attr("x2", "100%")
  .attr("y1", "0%")
  .attr("y2", "0%");
t.seqFields.forEach(([p, c]) => {
  gradient.append("stop").attr("offset", `${p * 100}%`).attr("stop-color", c);
});

svg
  .append("text")
  .attr("x", legendX)
  .attr("y", legendY - 12)
  .attr("fill", t.inkSoft)
  .style("font-size", "14px")
  .text(SHARE);

svg
  .append("rect")
  .attr("x", legendX)
  .attr("y", legendY)
  .attr("width", legendWidth)
  .attr("height", legendHeight)
  .attr("fill", `url(#${gradientId})`);

svg
  .append("text")
  .attr("x", legendX)
  .attr("y", legendY + legendHeight + 20)
  .attr("fill", t.inkSoft)
  .style("font-size", "13px")
  .text(`${lo}%`);

svg
  .append("text")
  .attr("x", legendX + legendWidth)
  .attr("y", legendY + legendHeight + 20)
  .attr("text-anchor", "end")
  .attr("fill", t.inkSoft)
  .style("font-size", "13px")
  .text(`${hi}%`);

svg
  .append("rect")
  .attr("x", legendX + legendWidth + noDataSwatchGap)
  .attr("y", legendY)
  .attr("width", legendHeight)
  .attr("height", legendHeight)
  .attr("rx", 3)
  .attr("fill", MUTED);

svg
  .append("text")
  .attr("x", legendX + legendWidth + noDataSwatchGap + legendHeight + 8)
  .attr("y", legendY + legendHeight - 4)
  .attr("fill", t.inkSoft)
  .style("font-size", "13px")
  .text("No data");
