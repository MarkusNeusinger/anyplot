// anyplot.ai
// bar-spine: Spine Plot for Two-Variable Proportions
// Library: d3 7.9.0 | JavaScript 22.23.2
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Theme-adaptive muted anchor (not shipped in ANYPLOT_TOKENS — see default-style-guide.md)
const MUTED = t.theme === "dark" ? "#A8A79F" : "#6B6A63";
const LIGHT_TXT = "#FFFDF6";
const DARK_TXT = "#1A1A17";

// --- WCAG contrast helpers (pick readable in-segment label color) -----------
const luminance = (hex) => {
  const c = hex.replace("#", "");
  const [r, g, b] = [0, 2, 4].map((i) => parseInt(c.substr(i, 2), 16) / 255);
  const lin = (v) => (v <= 0.04045 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4));
  return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b);
};
const contrast = (hexA, hexB) => {
  const [la, lb] = [luminance(hexA), luminance(hexB)];
  const [hi, lo] = la > lb ? [la, lb] : [lb, la];
  return (hi + 0.05) / (lo + 0.05);
};
const textColorFor = (bgHex) =>
  contrast(bgHex, DARK_TXT) >= contrast(bgHex, LIGHT_TXT) ? DARK_TXT : LIGHT_TXT;

// Columns: set these to your data's column names
const GROUP = "Dosage group"; // role: x_category
const OUTCOME = "Outcome"; // role: fill_category
const COUNT = "Patients"; // role: count

// Data: clinical trial outcome by dosage group (one row per group x outcome)
const data = [
  { [GROUP]: "Placebo", [OUTCOME]: "Improved", [COUNT]: 24 },
  { [GROUP]: "Placebo", [OUTCOME]: "No Change", [COUNT]: 60 },
  { [GROUP]: "Placebo", [OUTCOME]: "Worsened", [COUNT]: 36 },
  { [GROUP]: "Low Dose", [OUTCOME]: "Improved", [COUNT]: 43 },
  { [GROUP]: "Low Dose", [OUTCOME]: "No Change", [COUNT]: 38 },
  { [GROUP]: "Low Dose", [OUTCOME]: "Worsened", [COUNT]: 14 },
  { [GROUP]: "Medium Dose", [OUTCOME]: "Improved", [COUNT]: 98 },
  { [GROUP]: "Medium Dose", [OUTCOME]: "No Change", [COUNT]: 37 },
  { [GROUP]: "Medium Dose", [OUTCOME]: "Worsened", [COUNT]: 15 },
  { [GROUP]: "High Dose", [OUTCOME]: "Improved", [COUNT]: 52 },
  { [GROUP]: "High Dose", [OUTCOME]: "No Change", [COUNT]: 18 },
  { [GROUP]: "High Dose", [OUTCOME]: "Worsened", [COUNT]: 10 },
];

// Plot: reads only data and the constants above
const categories = [...new Set(data.map((d) => d[GROUP]))];
const fillKeys = [...new Set(data.map((d) => d[OUTCOME]))];

// Improved/No Change/Worsened read as good/neutral/bad — semantic exception
// (default-style-guide.md): green, muted, red; further outcomes follow the Imprint order.
const fillPalette = [
  t.palette[0], MUTED, t.palette[4], t.palette[1], t.palette[2], t.palette[3], t.palette[5], t.palette[6], t.palette[7],
];
const fillColor = Object.fromEntries(fillKeys.map((k, i) => [k, fillPalette[i % fillPalette.length]]));

// Counts per group x outcome; a missing count is zero for the proportions.
const rows = categories.map((c) => {
  const counts = Object.fromEntries(
    fillKeys.map((k) => [k, d3.sum(data.filter((d) => d[GROUP] === c && d[OUTCOME] === k), (d) => d[COUNT] ?? 0)])
  );
  return { category: c, counts, n: d3.sum(Object.values(counts)) };
});

// --- Layout --------------------------------------------------------------
const margin = { top: 155, right: 60, bottom: 115, left: 90 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Bar width proportional to marginal count n; segments stacked to 100 % via
// d3.stack's expand offset (exact fractions — no manual cumulative-sum bookkeeping).
const grandTotal = d3.sum(rows, (d) => d.n);
const series = d3
  .stack()
  .keys(fillKeys)
  .offset(d3.stackOffsetExpand)(rows.map((d) => ({ ...d.counts })));

// Largest-remainder rounding: floor every share, then hand the leftover whole
// points to the segments with the biggest fractional part, so labels always
// sum to exactly 100 instead of drifting to 99/101 under independent rounding.
const roundToHundred = (pcts) => {
  const floors = pcts.map((p) => Math.floor(p));
  const leftover = 100 - d3.sum(floors);
  const order = pcts
    .map((p, i) => ({ i, frac: p - floors[i] }))
    .sort((a, b) => b.frac - a.frac);
  const rounded = floors.slice();
  for (let k = 0; k < leftover; k++) rounded[order[k].i] += 1;
  return rounded;
};

let cursor = 0;
const bars = rows.map((d, i) => {
  const barWidth = (d.n / grandTotal) * iw;
  const x0 = cursor;
  cursor += barWidth;
  const pcts = fillKeys.map((key) => (d.counts[key] / d.n) * 100);
  const labels = roundToHundred(pcts);
  const segments = fillKeys.map((key, k) => ({
    key,
    pct: pcts[k],
    label: labels[k],
    y0: series[k][i][0] * 100,
    y1: series[k][i][1] * 100,
  }));
  return { ...d, x0, barWidth, segments };
});

const y = d3.scaleLinear().domain([0, 100]).range([ih, 0]);

// --- SVG mount -------------------------------------------------------------
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// --- Y-axis (cumulative share) ----------------------------------
const yAxis = g
  .append("g")
  .call(
    d3
      .axisLeft(y)
      .tickValues([0, 25, 50, 75, 100])
      .tickFormat((v) => `${v}%`)
  );
yAxis.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px").attr("x", -10);
yAxis.selectAll("line").attr("stroke", t.inkSoft).attr("stroke-width", 1);
yAxis.select(".domain").remove();

g.append("text")
  .attr("x", -ih / 2)
  .attr("y", -62)
  .attr("transform", "rotate(-90)")
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "15px")
  .text("Share of group");

// --- Spine bars --------------------------------------------------------------
const barGroups = g
  .selectAll(".bar")
  .data(bars)
  .join("g")
  .attr("transform", (d) => `translate(${d.x0},0)`);

// Segments + in-segment percentage labels (barWidth is per-group, so both are
// drawn together in one pass over the bound bar datum).
barGroups.each(function (bar) {
  const group = d3.select(this);
  group
    .selectAll("rect")
    .data(bar.segments)
    .join("rect")
    .attr("x", 0)
    .attr("y", (seg) => y(seg.y1))
    .attr("width", bar.barWidth)
    .attr("height", (seg) => y(seg.y0) - y(seg.y1))
    .attr("fill", (seg) => fillColor[seg.key])
    .attr("stroke", t.pageBg)
    .attr("stroke-width", 1.5);

  bar.segments.forEach((seg) => {
    const segHeight = y(seg.y0) - y(seg.y1);
    if (bar.barWidth < 50) return;
    // Graceful degradation for thin bands: shrink the label one step before
    // suppressing it outright, rather than jumping straight from 15px to gone.
    const fontSize = segHeight >= 34 ? 15 : segHeight >= 22 ? 12 : null;
    if (fontSize === null) return;
    group
      .append("text")
      .attr("x", bar.barWidth / 2)
      .attr("y", (y(seg.y1) + y(seg.y0)) / 2)
      .attr("text-anchor", "middle")
      .attr("dominant-baseline", "central")
      .attr("fill", textColorFor(fillColor[seg.key]))
      .style("font-size", `${fontSize}px`)
      .style("font-weight", "600")
      .text(`${seg.label}%`);
  });
});

// Baseline under the bars.
g.append("line")
  .attr("x1", 0)
  .attr("x2", iw)
  .attr("y1", ih)
  .attr("y2", ih)
  .attr("stroke", t.inkSoft)
  .attr("stroke-width", 1);

// --- X-axis: category name + group size, centered under each variable-width bar
barGroups.each(function (bar) {
  const group = d3.select(this);
  const cx = bar.barWidth / 2;
  group
    .append("text")
    .attr("x", cx)
    .attr("y", ih + 32)
    .attr("text-anchor", "middle")
    .attr("fill", t.ink)
    .style("font-size", "16px")
    .style("font-weight", "600")
    .text(bar.category);
  group
    .append("text")
    .attr("x", cx)
    .attr("y", ih + 54)
    .attr("text-anchor", "middle")
    .attr("fill", t.inkSoft)
    .style("font-size", "13px")
    .text(`n = ${bar.n}`);
});

g.append("text")
  .attr("x", iw / 2)
  .attr("y", ih + 88)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "13px")
  .style("font-style", "italic")
  .text(`Bar width is proportional to group size (${COUNT.toLowerCase()} per ${GROUP.toLowerCase()})`);

// --- Legend (measured with getBBox for exact centering) ---------------------
const legend = svg.append("g");
const legendItems = fillKeys.map((key) => {
  const item = legend.append("g");
  item
    .append("rect")
    .attr("width", 22)
    .attr("height", 22)
    .attr("rx", 3)
    .attr("fill", fillColor[key]);
  item
    .append("text")
    .attr("x", 32)
    .attr("y", 16)
    .attr("fill", t.ink)
    .style("font-size", "15px")
    .text(key);
  return { node: item, width: item.node().getBBox().width };
});
const gap = 40;
const legendWidth = d3.sum(legendItems, (d) => d.width) + gap * (legendItems.length - 1);
let lx = (width - legendWidth) / 2;
legendItems.forEach((d) => {
  d.node.attr("transform", `translate(${lx},96)`);
  lx += d.width + gap;
});

// --- Title -------------------------------------------------------------------
const titleText = "Clinical Trial Outcome by Dosage · bar-spine · javascript · d3 · anyplot.ai";
const titleFontSize = Math.max(14, Math.round(22 * Math.min(1, 67 / titleText.length)));
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 46)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", `${titleFontSize}px`)
  .style("font-weight", "600")
  .text(titleText);
