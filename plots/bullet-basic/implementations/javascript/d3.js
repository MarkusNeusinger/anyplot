// anyplot.ai
// bullet-basic: Basic Bullet Chart
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Constants
const BAND_NAMES = ["Poor", "Satisfactory", "Good"]; // qualitative band names, lowest to highest
const BAND_OPACITY = [0.34, 0.24, 0.15]; // poor -> good: steady light-to-dark ramp, legible on both pages

// Columns: set these to your data's column names
const LABEL = "Region"; // role: label
const ACTUAL = "Quota attainment (%)"; // role: actual
const TARGET = "Target (%)"; // role: target
const RANGES = ["Poor limit (%)", "Satisfactory limit (%)", "Good limit (%)"]; // role: range_

// Data: replace this block with your own records, one object per row
const data = [
  { [LABEL]: "North America", [ACTUAL]: 82, [TARGET]: 90, [RANGES[0]]: 50, [RANGES[1]]: 75, [RANGES[2]]: 100 },
  { [LABEL]: "EMEA", [ACTUAL]: 68, [TARGET]: 75, [RANGES[0]]: 50, [RANGES[1]]: 75, [RANGES[2]]: 100 },
  { [LABEL]: "APAC", [ACTUAL]: 91, [TARGET]: 85, [RANGES[0]]: 50, [RANGES[1]]: 75, [RANGES[2]]: 100 },
  { [LABEL]: "LATAM", [ACTUAL]: 55, [TARGET]: 70, [RANGES[0]]: 50, [RANGES[1]]: 75, [RANGES[2]]: 100 },
  { [LABEL]: "ANZ", [ACTUAL]: 74, [TARGET]: 80, [RANGES[0]]: 50, [RANGES[1]]: 75, [RANGES[2]]: 100 },
];

// Plot: reads only data and the constants above
const margin = { top: 112, right: 60, bottom: 60, left: 190 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// One common scale for every bullet, from zero to the largest band edge
const scaleMax = d3.max(data, (d) => d3.max(RANGES, (r) => d[r]));
const x = d3.scaleLinear().domain([0, scaleMax]).range([0, iw]);
const tickStep = d3.tickStep(0, scaleMax, 4);

const rowHeight = ih / data.length;
const bandHeight = rowHeight * 0.56;
const barHeight = rowHeight * 0.26;
const markerHalf = bandHeight / 2 + 10;

const row = g
  .selectAll(".row")
  .data(data)
  .join("g")
  .attr("class", "row")
  .attr("transform", (d, i) => `translate(0,${i * rowHeight + rowHeight / 2})`);

// Qualitative range bands: nested data-join, one segment per range edge
row.each(function (d) {
  const edges = RANGES.map((r) => d[r]).filter((v) => v != null);
  const segments = edges.map((edge, i) => ({ x0: i === 0 ? 0 : edges[i - 1], x1: edge, opacity: BAND_OPACITY[i] ?? BAND_OPACITY[BAND_OPACITY.length - 1] }));
  d3.select(this)
    .selectAll("rect.band")
    .data(segments)
    .join("rect")
    .attr("class", "band")
    .attr("x", (s) => x(s.x0))
    .attr("y", -bandHeight / 2)
    .attr("width", (s) => x(s.x1) - x(s.x0))
    .attr("height", bandHeight)
    .attr("fill", t.ink)
    .attr("fill-opacity", (s) => s.opacity);
});

// Actual measure bar
row
  .filter((d) => d[ACTUAL] != null)
  .append("rect")
  .attr("x", 0)
  .attr("y", -barHeight / 2)
  .attr("width", (d) => x(d[ACTUAL]))
  .attr("height", barHeight)
  .attr("fill", t.palette[0])
  .append("title")
  .text((d) => `${d[LABEL]}: ${d[ACTUAL]}% actual`);

// Target marker: thin contrasting line across the bullet
row
  .filter((d) => d[TARGET] != null)
  .append("line")
  .attr("x1", (d) => x(d[TARGET]))
  .attr("x2", (d) => x(d[TARGET]))
  .attr("y1", -markerHalf)
  .attr("y2", markerHalf)
  .attr("stroke", t.ink)
  .attr("stroke-width", 4)
  .append("title")
  .text((d) => `${d[LABEL]}: ${d[TARGET]}% target`);

// Row label
row
  .append("text")
  .attr("x", -16)
  .attr("y", 0)
  .attr("dy", "0.35em")
  .attr("text-anchor", "end")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .style("font-weight", "500")
  .text((d) => d[LABEL]);

// Actual-value readout
row
  .filter((d) => d[ACTUAL] != null)
  .append("text")
  .attr("x", iw + 14)
  .attr("y", 0)
  .attr("dy", "0.35em")
  .attr("text-anchor", "start")
  .attr("fill", t.inkSoft)
  .style("font-size", "14px")
  .style("font-variant-numeric", "tabular-nums")
  .text((d) => `${d[ACTUAL]}%`);

// Axis
const xAxis = g
  .append("g")
  .attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(x).ticks(Math.round(scaleMax / tickStep)).tickFormat((v) => `${v}%`));
xAxis.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
xAxis.selectAll("line").attr("stroke", t.grid);
xAxis.select(".domain").attr("stroke", t.inkSoft);

g.append("text")
  .attr("x", iw / 2)
  .attr("y", ih + 46)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "14px")
  .text("Quota Attainment");

// Legend
const legendItems = [
  ...BAND_NAMES.slice(0, RANGES.length).map((text, i) => ({ type: "band", color: t.ink, opacity: BAND_OPACITY[i], text })),
  { type: "bar", color: t.palette[0], text: "Actual" },
  { type: "line", color: t.ink, text: "Target" },
];

const legend = svg.append("g");
let lx = 0;
for (const item of legendItems) {
  const li = legend.append("g").attr("transform", `translate(${lx},0)`);
  if (item.type === "line") {
    li.append("line").attr("x1", 8).attr("x2", 8).attr("y1", -9).attr("y2", 9).attr("stroke", item.color).attr("stroke-width", 4);
  } else {
    li.append("rect")
      .attr("x", 0)
      .attr("y", -7)
      .attr("width", 16)
      .attr("height", 14)
      .attr("fill", item.color)
      .attr("fill-opacity", item.opacity ?? 1);
  }
  const label = li
    .append("text")
    .attr("x", 24)
    .attr("y", 0)
    .attr("dy", "0.35em")
    .attr("fill", t.inkSoft)
    .style("font-size", "14px")
    .text(item.text);
  lx += 24 + label.node().getComputedTextLength() + 26;
}
legend.attr("transform", `translate(${(width - (lx - 26)) / 2},64)`);

// Title
const title = "Regional Sales Quota Attainment · bullet-basic · javascript · d3 · anyplot.ai";
const titleFontSize = Math.max(15, Math.round(22 * Math.min(1, 67 / title.length)));
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 32)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", `${titleFontSize}px`)
  .style("font-weight", "600")
  .text(title);
