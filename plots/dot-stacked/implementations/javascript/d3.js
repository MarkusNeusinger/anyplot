// anyplot.ai
// dot-stacked: Stacked Dot Plot (Wilkinson Dot Plot) for Small Samples
// Library: d3 7.9.2 | JavaScript 22.24.0
// Quality: 87/100 | Created: 2026-12-24
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 130, right: 70, bottom: 90, left: 260 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Constants
const DOT_NOUN = "nightly build"; // what one observation is, for "One dot is one …"
const VALUE_UNIT = "failed tests"; // unit of the value, for the bin width note
const MAX_VALUE_STACKS = 60; // coarse values get one stack per value up to this many places

// Columns: set these to your data's column names
const FAILED = "Failed tests per build"; // role: value
const BRANCH = "Branch"; // role: group

// Data: replace this block with your own records, one object per row
const mainRuns = [
  3, 1, 2, 0, 4, 2, 5, 1, 3, 2, 6, 0, 1, 4, 2, 3, 7, 1, 5, 2, 0, 3, 4, 22, 2, 6, 1, 3, 8, 5, 4, 2, 0, 1, 6, 3,
  10, 4, 7, 13, 5, 9,
];
const releaseRuns = [
  0, 1, 0, 2, 1, 0, 3, 1, 0, 2, 0, 1, 4, 0, 2, 1, 3, 0, 15, 1, 2, 0, 1, 3, 0, 2, 5, 1, 0, 2, 7, 3, 1, 4, 2, 3,
];
const data = [
  ...mainRuns.map((v) => ({ [BRANCH]: "main", [FAILED]: v })),
  ...releaseRuns.map((v) => ({ [BRANCH]: "release/4.x", [FAILED]: v })),
];

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[FAILED] != null && Number.isFinite(+d[FAILED]));
const values = rows.map((d) => +d[FAILED]);
const [vMin, vMax] = d3.extent(values);
const groups = [...new Set(rows.map((d) => d[BRANCH]))];

// Bins: coarse values that repeat stand on their own value, fine values share equal bins
const unique = [...new Set(values)].sort((a, b) => a - b);
const recordStep = d3.min(d3.pairs(unique), ([a, b]) => +(b - a).toPrecision(10)) ?? 1;
const valueSlots = Math.round((vMax - vMin) / recordStep) + 1;
const byValue = valueSlots <= MAX_VALUE_STACKS && values.length >= 1.5 * unique.length;
const binWidth = byValue ? recordStep : d3.tickStep(vMin, vMax, 20) || 1;
const origin = byValue ? vMin - binWidth / 2 : Math.floor(vMin / binWidth) * binWidth;
const nBins = Math.max(1, Math.floor((vMax - origin) / binWidth + 1e-9) + 1);
const binner = d3
  .bin()
  .value((d) => +d[FAILED])
  .domain([origin, origin + nBins * binWidth])
  .thresholds(d3.range(1, nBins).map((i) => origin + i * binWidth));
const stacks = groups.map((grp) => binner(rows.filter((d) => d[BRANCH] === grp)).filter((b) => b.length));
const tallest = stacks.map((bins) => d3.max(bins, (b) => b.length));

// One dot size for every group: as wide as a bin, or smaller so the tallest stacks fit
const x = d3
  .scaleLinear()
  .domain([origin, origin + nBins * binWidth])
  .range([0, iw]);
const groupGap = 70;
const dotByWidth = x(origin + binWidth) - x(origin);
const dotByHeight = (ih - groupGap * (groups.length - 1)) / d3.sum(tallest);
const dot = Math.min(dotByWidth, dotByHeight, 60);
const bandHeights = tallest.map((m) => m * dot);
const usedHeight = d3.sum(bandHeights) + groupGap * (groups.length - 1);
const baselines = d3.cumsum(bandHeights.map((h, i) => h + (i ? groupGap : 0))).map((y) => y + (ih - usedHeight));

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

groups.forEach((grp, gi) => {
  const base = baselines[gi];
  const color = t.palette[gi];
  const dots = stacks[gi].flatMap((b) => b.map((d, k) => ({ cx: x((b.x0 + b.x1) / 2), cy: base - dot / 2 - k * dot })));

  g.append("line")
    .attr("x1", 0)
    .attr("x2", iw)
    .attr("y1", base)
    .attr("y2", base)
    .attr("stroke", t.inkSoft)
    .attr("stroke-width", 1.5);

  g.append("g")
    .selectAll("circle")
    .data(dots)
    .join("circle")
    .attr("cx", (d) => d.cx)
    .attr("cy", (d) => d.cy)
    .attr("r", dot / 2)
    .attr("fill", color)
    .attr("stroke", t.pageBg)
    .attr("stroke-width", Math.max(1.2, dot * 0.05));

  const n = d3.sum(stacks[gi], (b) => b.length);
  const label = g
    .append("text")
    .attr("x", -24)
    .attr("y", base)
    .attr("text-anchor", "end")
    .attr("fill", t.ink)
    .style("font-size", "18px");
  label
    .append("tspan")
    .style("font-weight", "600")
    .attr("fill", color)
    .text(grp ?? "All rows");
  label
    .append("tspan")
    .attr("x", -24)
    .attr("dy", 24)
    .attr("fill", t.inkSoft)
    .style("font-size", "16px")
    .text(`n = ${n}`);
});

// Shared number line
const xAxis = g
  .append("g")
  .attr("transform", `translate(0,${ih + 14})`)
  .call(d3.axisBottom(x).ticks(Math.min(24, nBins)).tickSizeOuter(0));
xAxis.selectAll("text").attr("fill", t.inkSoft).style("font-size", "15px");
xAxis.selectAll("line").attr("stroke", t.inkSoft);
xAxis.select(".domain").attr("stroke", t.inkSoft);
g.append("text")
  .attr("x", iw / 2)
  .attr("y", ih + 70)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "17px")
  .text(FAILED);

// Title and reading note
const title = `Failed Tests per Nightly Build · dot-stacked · javascript · d3 · anyplot.ai`;
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 50)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", `${Math.max(16, Math.round((22 * 67) / Math.max(67, title.length)))}px`)
  .style("font-weight", "600")
  .text(title);
const binNote = byValue
  ? "each stack stands on its exact value"
  : `Bin width: ${d3.format("~g")(binWidth)} ${VALUE_UNIT}`;
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 84)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "17px")
  .text(`One dot is one ${DOT_NOUN} · ${binNote}`);
