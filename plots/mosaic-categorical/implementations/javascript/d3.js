// anyplot.ai
// mosaic-categorical: Mosaic Plot for Categorical Association Analysis
// Library: d3 7.9.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-02

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 130, right: 60, bottom: 66, left: 95 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Constants
const LABEL_ON_FILL = "#FFFDF6"; // fixed light label ink for text on saturated data fills, both themes
const MIN_LABEL_H = 32; // a segment shorter than this (px) stays unlabeled
const SEMANTIC = { Bounced: t.palette[4] }; // a lost visit reads as the Imprint red; other levels take palette positions

// Columns: set these to your data's column names
const SOURCE = "Traffic Source"; // role: category_1
const OUTCOME = "Outcome"; // role: category_2
const VISITS = "Visits"; // role: frequency

// Data: replace this block with your own records, one object per cell of the contingency table
const data = [
  { [SOURCE]: "Organic Search", [OUTCOME]: "Converted", [VISITS]: 180 },
  { [SOURCE]: "Organic Search", [OUTCOME]: "Bounced", [VISITS]: 620 },
  { [SOURCE]: "Paid Ads", [OUTCOME]: "Converted", [VISITS]: 150 },
  { [SOURCE]: "Paid Ads", [OUTCOME]: "Bounced", [VISITS]: 350 },
  { [SOURCE]: "Social Media", [OUTCOME]: "Converted", [VISITS]: 40 },
  { [SOURCE]: "Social Media", [OUTCOME]: "Bounced", [VISITS]: 460 },
  { [SOURCE]: "Referral", [OUTCOME]: "Converted", [VISITS]: 90 },
  { [SOURCE]: "Referral", [OUTCOME]: "Bounced", [VISITS]: 110 },
];

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[VISITS] != null);
const sources = Array.from(new Set(rows.map((d) => d[SOURCE])));
const outcomes = Array.from(new Set(rows.map((d) => d[OUTCOME])));
const cellCount = d3.rollup(rows, (v) => d3.sum(v, (d) => d[VISITS]), (d) => d[SOURCE], (d) => d[OUTCOME]);
const sourceTotals = sources.map((s) => d3.sum(outcomes, (o) => cellCount.get(s)?.get(o) ?? 0));
const grandTotal = d3.sum(sourceTotals);
const color = d3
  .scaleOrdinal()
  .domain(outcomes)
  .range(outcomes.map((o, i) => SEMANTIC[o] ?? t.palette[i]));

// SVG mount
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// Column layout (widths = marginal share of category_1)
const gapX = 10;
const usableW = iw - gapX * (sources.length - 1);
let xCursor = 0;
const columns = sources.map((source, i) => {
  const colWidth = usableW * (sourceTotals[i] / grandTotal);
  const col = { source, x: xCursor, width: colWidth, total: sourceTotals[i] };
  xCursor += colWidth + gapX;
  return col;
});

// Reference y-axis (conditional proportion, shared across columns)
const y = d3.scaleLinear().domain([0, 1]).range([ih, 0]);
const yAxis = g.append("g").call(
  d3.axisLeft(y)
    .tickValues([0, 0.25, 0.5, 0.75, 1])
    .tickFormat(d3.format(".0%"))
    .tickSize(-iw)
);
yAxis.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
yAxis.selectAll("line").attr("stroke", t.grid);
yAxis.select(".domain").remove();

// Y-axis title (identifies the conditional-proportion encoding)
g.append("text")
  .attr("transform", `translate(${-64},${ih / 2}) rotate(-90)`)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "14px")
  .style("font-weight", "600")
  .text(`Share of ${SOURCE.toLowerCase()} visits`);

// X-axis title (identifies the column-width categorical variable)
g.append("text")
  .attr("x", iw / 2)
  .attr("y", ih + 42)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "14px")
  .style("font-weight", "600")
  .text(SOURCE);

// Rectangles (heights = conditional proportion within column, first outcome at the bottom)
const gapY = 6;
const usableH = ih - gapY * (outcomes.length - 1);

for (const col of columns) {
  const cell = g.append("g").attr("transform", `translate(${col.x},0)`);
  let yBottom = ih;

  for (const outcome of outcomes) {
    const frac = (cellCount.get(col.source)?.get(outcome) ?? 0) / col.total;
    const h = usableH * frac;
    const yTop = yBottom - h;

    cell
      .append("rect")
      .attr("x", 0)
      .attr("y", yTop)
      .attr("width", col.width)
      .attr("height", h)
      .attr("fill", color(outcome));

    // Percentage label, only where the segment is tall enough to hold text
    if (h > MIN_LABEL_H) {
      cell
        .append("text")
        .attr("x", col.width / 2)
        .attr("y", yTop + h / 2)
        .attr("text-anchor", "middle")
        .attr("dominant-baseline", "middle")
        .attr("fill", LABEL_ON_FILL)
        .style("font-size", "15px")
        .style("font-weight", "600")
        .text(d3.format(".0%")(frac));
    }
    yBottom = yTop - gapY;
  }

  // Column header: source name + sample size, wrapped over two lines
  const header = g
    .append("text")
    .attr("x", col.x + col.width / 2)
    .attr("y", -38)
    .attr("text-anchor", "middle")
    .attr("fill", t.ink)
    .style("font-size", "16px")
    .style("font-weight", "600");
  header.append("tspan").attr("x", col.x + col.width / 2).attr("dy", 0).text(col.source);
  header
    .append("tspan")
    .attr("x", col.x + col.width / 2)
    .attr("dy", "1.3em")
    .attr("fill", t.inkSoft)
    .style("font-size", "13px")
    .style("font-weight", "400")
    .text(`n = ${col.total.toLocaleString()}`);
}

// Legend
const legend = svg.append("g").attr("transform", `translate(${width - margin.right - 220},44)`);
legend
  .append("text")
  .attr("x", 0)
  .attr("y", -8)
  .attr("fill", t.inkSoft)
  .style("font-size", "12px")
  .style("font-weight", "600")
  .text(OUTCOME);
outcomes.forEach((outcome, i) => {
  const row = legend.append("g").attr("transform", `translate(${i * 115},0)`);
  row.append("rect").attr("width", 16).attr("height", 16).attr("rx", 3).attr("fill", color(outcome));
  row
    .append("text")
    .attr("x", 22)
    .attr("y", 13)
    .attr("fill", t.inkSoft)
    .style("font-size", "14px")
    .text(outcome);
});

// Title
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 44)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text("mosaic-categorical · javascript · d3 · anyplot.ai");

svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 72)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "15px")
  .text(`${SOURCE} vs. ${OUTCOME.toLowerCase()} — column width = share of visits, height = share within the source`);
