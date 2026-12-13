// anyplot.ai
// parallel-categories-basic: Basic Parallel Categories Plot
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Columns: set these to your data's column names
const DIMENSIONS = ["Acquisition Channel", "Product Category", "Device Type", "Purchase Outcome"]; // role: dimension_
const COUNT = "Visitors"; // role: count

// Data: replace this block with your own records, one object per row (one
// key per dimension plus the count). Customer journey from acquisition channel
// through product category and device type to purchase outcome. Device counts
// are a fixed per-channel desktop/mobile split of each channel-category-outcome
// total (Organic Search 65/35, Paid Ads 40/60, Referral 55/45), no RNG.
const journeys = [
  ["Organic Search", "Electronics", "Desktop", "Purchased", 273],
  ["Organic Search", "Electronics", "Desktop", "Abandoned", 117],
  ["Organic Search", "Electronics", "Mobile", "Purchased", 147],
  ["Organic Search", "Electronics", "Mobile", "Abandoned", 63],
  ["Organic Search", "Apparel", "Desktop", "Purchased", 169],
  ["Organic Search", "Apparel", "Desktop", "Abandoned", 91],
  ["Organic Search", "Apparel", "Mobile", "Purchased", 91],
  ["Organic Search", "Apparel", "Mobile", "Abandoned", 49],
  ["Organic Search", "Home Goods", "Desktop", "Purchased", 124],
  ["Organic Search", "Home Goods", "Desktop", "Abandoned", 72],
  ["Organic Search", "Home Goods", "Mobile", "Purchased", 66],
  ["Organic Search", "Home Goods", "Mobile", "Abandoned", 38],
  ["Paid Ads", "Electronics", "Desktop", "Purchased", 60],
  ["Paid Ads", "Electronics", "Desktop", "Abandoned", 84],
  ["Paid Ads", "Electronics", "Mobile", "Purchased", 90],
  ["Paid Ads", "Electronics", "Mobile", "Abandoned", 126],
  ["Paid Ads", "Apparel", "Desktop", "Purchased", 48],
  ["Paid Ads", "Apparel", "Desktop", "Abandoned", 76],
  ["Paid Ads", "Apparel", "Mobile", "Purchased", 72],
  ["Paid Ads", "Apparel", "Mobile", "Abandoned", 114],
  ["Paid Ads", "Home Goods", "Desktop", "Purchased", 36],
  ["Paid Ads", "Home Goods", "Desktop", "Abandoned", 64],
  ["Paid Ads", "Home Goods", "Mobile", "Purchased", 54],
  ["Paid Ads", "Home Goods", "Mobile", "Abandoned", 96],
  ["Referral", "Electronics", "Desktop", "Purchased", 110],
  ["Referral", "Electronics", "Desktop", "Abandoned", 50],
  ["Referral", "Electronics", "Mobile", "Purchased", 90],
  ["Referral", "Electronics", "Mobile", "Abandoned", 40],
  ["Referral", "Apparel", "Desktop", "Purchased", 72],
  ["Referral", "Apparel", "Desktop", "Abandoned", 39],
  ["Referral", "Apparel", "Mobile", "Purchased", 58],
  ["Referral", "Apparel", "Mobile", "Abandoned", 31],
  ["Referral", "Home Goods", "Desktop", "Purchased", 55],
  ["Referral", "Home Goods", "Desktop", "Abandoned", 33],
  ["Referral", "Home Goods", "Mobile", "Purchased", 45],
  ["Referral", "Home Goods", "Mobile", "Abandoned", 27],
];
const data = journeys.map((row) => ({
  [DIMENSIONS[0]]: row[0],
  [DIMENSIONS[1]]: row[1],
  [DIMENSIONS[2]]: row[2],
  [DIMENSIONS[3]]: row[3],
  [COUNT]: row[4],
}));

// Plot: reads only data and the constants above
const margin = { top: 150, right: 190, bottom: 40, left: 190 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;
const barWidth = 20;

// Categories per dimension, in order of appearance
const flows = data.filter((d) => d[COUNT] != null).map((d) => ({ ...d, bandY0: [], bandY1: [] }));
const dimValues = DIMENSIONS.map((key) => [...new Set(flows.map((f) => f[key]))]);
// Gap between segments holds the segment's label; it shrinks when an axis has many categories
const maxCategories = Math.max(...dimValues.map((values) => values.length));
const nodePadding = Math.min(40, (ih * 0.3) / Math.max(1, maxCategories - 1));
const totalCount =flows.reduce((s, f) => s + f[COUNT], 0);

// A single global dimension-order sort (first dimension -> last) drives every
// node's internal stacking below, so a flow keeps the same relative vertical
// slot on both faces of every interior node instead of twisting inside the
// node bar, the source of most avoidable crossings.
const flowOrder = [...flows].sort((a, b) => {
  for (let i = 0; i < DIMENSIONS.length; i++) {
    const diff = dimValues[i].indexOf(a[DIMENSIONS[i]]) - dimValues[i].indexOf(b[DIMENSIONS[i]]);
    if (diff !== 0) return diff;
  }
  return 0;
});

// Column layout: a shared pixels-per-unit scale keeps a flow's ribbon the
// same height on both ends it touches, regardless of how many values share
// that column
const ky = Math.min(...dimValues.map((values) => (ih - nodePadding * (values.length - 1)) / totalCount));

const dimNodes = DIMENSIONS.map((key, i) => {
  const items = dimValues[i].map((v) => ({
    value: v,
    total: flows.filter((f) => f[key] === v).reduce((s, f) => s + f[COUNT], 0),
  }));
  const contentHeight = items.reduce((s, d) => s + d.total * ky, 0) + nodePadding * (items.length - 1);
  let y = margin.top + (ih - contentHeight) / 2;
  const nodes = new Map();
  for (const d of items) {
    const h = d.total * ky;
    nodes.set(d.value, { y0: y, y1: y + h });
    y += h + nodePadding;
  }
  return nodes;
});
const xs = DIMENSIONS.map((_, i) => margin.left + (iw * i) / (DIMENSIONS.length - 1));

// Stack every flow within each dimension's nodes, in the shared global order,
// recording the y-band it occupies at that dimension: reused as the link
// target on its left and the link source on its right.
DIMENSIONS.forEach((key, i) => {
  const cursor = new Map(dimValues[i].map((v) => [v, dimNodes[i].get(v).y0]));
  for (const f of flowOrder) {
    const y0 = cursor.get(f[key]);
    const y1 = y0 + f[COUNT] * ky;
    f.bandY0[i] = y0;
    f.bandY1[i] = y1;
    cursor.set(f[key], y1);
  }
});

// Ribbon shape: two cubic-bezier edges between a source band and a target
// band, filled as a single closed path
function ribbonPath(xa, xb, sy0, sy1, ty0, ty1) {
  const xm = (xa + xb) / 2;
  return `M${xa},${sy0}C${xm},${sy0} ${xm},${ty0} ${xb},${ty0}L${xb},${ty1}C${xm},${ty1} ${xm},${sy1} ${xa},${sy1}Z`;
}

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);

// Ribbons take the color of their first-dimension category
const color = d3.scaleOrdinal().domain(dimValues[0]).range(t.palette);

// Ribbons (drawn first, nodes sit on top of their edges). Largest flows first
// so the smaller, easier-to-lose ribbons draw on top at crossing points.
const drawOrder = [...flows].sort((a, b) => b[COUNT] - a[COUNT]);
for (let i = 0; i < DIMENSIONS.length - 1; i++) {
  const xa = xs[i] + barWidth;
  const xb = xs[i + 1];
  svg
    .selectAll(`.ribbon-${i}`)
    .data(drawOrder)
    .join("path")
    .attr("d", (f) => ribbonPath(xa, xb, f.bandY0[i], f.bandY1[i], f.bandY0[i + 1], f.bandY1[i + 1]))
    .attr("fill", (f) => color(f[DIMENSIONS[0]]))
    .attr("stroke", t.pageBg)
    .attr("stroke-width", 1)
    .attr("opacity", 0.82);
}

// Node bars: theme-adaptive neutral anchor, structural totals rather than a
// categorical series, so they stay ink-colored.
DIMENSIONS.forEach((dimName, i) => {
  const nodes = dimNodes[i];
  const isFirst = i === 0;
  const isLast = i === DIMENSIONS.length - 1;
  const x = xs[i];

  svg
    .append("g")
    .selectAll("rect")
    .data(dimValues[i])
    .join("rect")
    .attr("x", x)
    .attr("y", (v) => nodes.get(v).y0)
    .attr("width", barWidth)
    .attr("height", (v) => nodes.get(v).y1 - nodes.get(v).y0)
    .attr("fill", t.ink);

  svg
    .append("g")
    .selectAll("text")
    .data(dimValues[i])
    .join("text")
    .attr("x", isFirst ? x - 14 : isLast ? x + barWidth + 14 : x)
    .attr("y", (v) => (isFirst || isLast ? (nodes.get(v).y0 + nodes.get(v).y1) / 2 : nodes.get(v).y0 - 12))
    .attr("dy", isFirst || isLast ? "0.35em" : "0")
    .attr("text-anchor", isFirst ? "end" : "start")
    .style("font-size", "17px")
    .style("font-weight", isFirst ? "600" : "400")
    .style("paint-order", "stroke")
    .attr("stroke", t.pageBg)
    .attr("stroke-width", 6)
    .attr("stroke-linejoin", "round")
    .attr("fill", isFirst ? (v) => color(v) : t.inkSoft)
    .text((v) => v);

  svg
    .append("text")
    .attr("x", x + barWidth / 2)
    .attr("y", margin.top - 62)
    .attr("text-anchor", "middle")
    .style("font-size", "15px")
    .style("font-weight", "600")
    .style("letter-spacing", "0.02em")
    .attr("fill", t.inkSoft)
    .text(dimName.toUpperCase());
});

// Title
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 54)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "24px")
  .style("font-weight", "600")
  .text("parallel-categories-basic · javascript · d3 · anyplot.ai");
