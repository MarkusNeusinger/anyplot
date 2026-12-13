// anyplot.ai
// bar-diverging-likert: Likert Scale Diverging Bar Chart
// Library: d3 7.9.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-08-24

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 110, right: 70, bottom: 90, left: 460 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Columns: set these to your data's column names
const QUESTION = "Survey question";  // role: question
const STRONGLY_DISAGREE = "Strongly Disagree";  // role: strongly_disagree
const DISAGREE = "Disagree";  // role: disagree
const NEUTRAL = "Neutral";  // role: neutral
const AGREE = "Agree";  // role: agree
const STRONGLY_AGREE = "Strongly Agree";  // role: strongly_agree
const LEVELS = [STRONGLY_DISAGREE, DISAGREE, NEUTRAL, AGREE, STRONGLY_AGREE];

// Data: employee engagement survey, 5-point Likert scale, each row sums to 100%
const data = [
  { [QUESTION]: "My manager provides clear expectations", [STRONGLY_DISAGREE]: 4, [DISAGREE]: 9, [NEUTRAL]: 12, [AGREE]: 46, [STRONGLY_AGREE]: 29 },
  { [QUESTION]: "I have the tools I need to do my job well", [STRONGLY_DISAGREE]: 6, [DISAGREE]: 11, [NEUTRAL]: 14, [AGREE]: 41, [STRONGLY_AGREE]: 28 },
  { [QUESTION]: "I'd recommend this company to a friend", [STRONGLY_DISAGREE]: 5, [DISAGREE]: 13, [NEUTRAL]: 17, [AGREE]: 38, [STRONGLY_AGREE]: 27 },
  { [QUESTION]: "Leadership communicates our direction clearly", [STRONGLY_DISAGREE]: 8, [DISAGREE]: 15, [NEUTRAL]: 18, [AGREE]: 37, [STRONGLY_AGREE]: 22 },
  { [QUESTION]: "I receive recognition for good work", [STRONGLY_DISAGREE]: 9, [DISAGREE]: 16, [NEUTRAL]: 20, [AGREE]: 34, [STRONGLY_AGREE]: 21 },
  { [QUESTION]: "My workload is manageable", [STRONGLY_DISAGREE]: 11, [DISAGREE]: 19, [NEUTRAL]: 16, [AGREE]: 33, [STRONGLY_AGREE]: 21 },
  { [QUESTION]: "I see a clear path for career growth here", [STRONGLY_DISAGREE]: 17, [DISAGREE]: 24, [NEUTRAL]: 19, [AGREE]: 25, [STRONGLY_AGREE]: 15 },
  { [QUESTION]: "Cross-team collaboration works well", [STRONGLY_DISAGREE]: 22, [DISAGREE]: 26, [NEUTRAL]: 20, [AGREE]: 22, [STRONGLY_AGREE]: 10 },
];

// Plot: reads only data and the constants above
// Sort by net agreement (agree + strongly agree - disagree - strongly disagree), descending
const netAgreement = (d) => d[AGREE] + d[STRONGLY_AGREE] - d[DISAGREE] - d[STRONGLY_DISAGREE];
const questions = data.filter((d) => LEVELS.every((l) => d[l] != null)).sort((a, b) => netAgreement(b) - netAgreement(a));

// Diverging colors: the Imprint marks ramp (red <-> grey midpoint <-> blue), sampled at the five level positions
const ramp = d3.scaleLinear().domain(t.divMarks.map(([p]) => p)).range(t.divMarks.map(([, c]) => c));
const colorOf = new Map(LEVELS.map((l, i) => [l, ramp(i / (LEVELS.length - 1))]));

// Diverging segments: the middle level splits evenly across the center baseline
const segmentsFor = (d) => {
  const half = d[NEUTRAL] / 2;
  const [sd, dis, , ag, sa] = LEVELS;
  return [
    { key: sd, x0: -(half + d[dis] + d[sd]), x1: -(half + d[dis]), value: d[sd] },
    { key: dis, x0: -(half + d[dis]), x1: -half, value: d[dis] },
    { key: NEUTRAL, x0: -half, x1: half, value: d[NEUTRAL] },
    { key: ag, x0: half, x1: half + d[ag], value: d[ag] },
    { key: sa, x0: half + d[ag], x1: half + d[ag] + d[sa], value: d[sa] },
  ];
};
const rows = questions.map((d) => ({ question: d[QUESTION], segments: segmentsFor(d) }));
const maxExtent = d3.max(rows, (r) => d3.max(r.segments, (s) => Math.max(Math.abs(s.x0), Math.abs(s.x1))));
const roundedMax = Math.ceil(maxExtent / 10) * 10;
const categories = LEVELS.map((l) => ({ key: l, label: l, color: colorOf.get(l) }));

// --- Scales -------------------------------------------------------------
const x = d3.scaleLinear().domain([-roundedMax, roundedMax]).range([0, iw]);
const y = d3.scaleBand().domain(rows.map((d) => d.question)).range([0, ih]).padding(0.35);

// --- SVG mount ----------------------------------------------------------
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// --- Value-axis gridlines (vertical, subtle) --------------------------------
g.append("g")
  .attr("class", "grid")
  .attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(x).tickSize(-ih).tickFormat(""))
  .call((sel) => sel.select(".domain").remove())
  .selectAll("line")
  .attr("stroke", t.grid);

// --- Center baseline (x = 0) ------------------------------------------------
g.append("line")
  .attr("x1", x(0)).attr("x2", x(0))
  .attr("y1", 0).attr("y2", ih)
  .attr("stroke", t.inkSoft).attr("stroke-width", 1.5).attr("opacity", 0.6);

// --- Bars ---------------------------------------------------------------
const rowG = g.selectAll(".row").data(rows).join("g")
  .attr("class", "row")
  .attr("transform", (d) => `translate(0,${y(d.question)})`);

rowG.selectAll("rect").data((d) => d.segments).join("rect")
  .attr("x", (s) => x(s.x0))
  .attr("width", (s) => x(s.x1) - x(s.x0))
  .attr("y", 0)
  .attr("height", y.bandwidth())
  .attr("rx", 2)
  .attr("fill", (s) => colorOf.get(s.key));

// --- Percentage labels inside segments (where space permits) ---------------
const textColorFor = (fill) => {
  const c = d3.rgb(fill);
  const lum = 0.2126 * (c.r / 255) + 0.7152 * (c.g / 255) + 0.0722 * (c.b / 255);
  return lum > 0.55 ? "#1A1A17" : "#FFFDF6";
};
rowG.selectAll("text.segment-label")
  .data((d) => d.segments.filter((s) => x(s.x1) - x(s.x0) > 34))
  .join("text")
  .attr("class", "segment-label")
  .attr("x", (s) => (x(s.x0) + x(s.x1)) / 2)
  .attr("y", y.bandwidth() / 2)
  .attr("dy", "0.35em")
  .attr("text-anchor", "middle")
  .style("font-size", "14px")
  .style("font-weight", "600")
  .attr("fill", (s) => textColorFor(colorOf.get(s.key)))
  .text((s) => `${Math.round(s.value)}%`);

// --- Y-axis: question labels --------------------------------------------
const yAxis = g.append("g").call(d3.axisLeft(y).tickSize(0).tickPadding(14));
yAxis.select(".domain").remove();
yAxis.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");

// --- X-axis: percentage ticks, mirrored around the center -------------------
const xAxis = g.append("g")
  .attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(x).tickFormat((d) => `${Math.abs(d)}%`).ticks(6));
xAxis.select(".domain").attr("stroke", t.inkSoft);
xAxis.selectAll("line").attr("stroke", t.inkSoft);
xAxis.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");

g.append("text")
  .attr("x", iw / 2).attr("y", ih + 62)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "16px")
  .text("Share of respondents (%)");

// --- Legend (measured, then centered) ---------------------------------------
const legend = svg.append("g").attr("transform", "translate(0,74)");
const swatchSize = 16;
const legendItems = legend.selectAll("g.legend-item").data(categories).join("g")
  .attr("class", "legend-item");
legendItems.append("rect")
  .attr("width", swatchSize).attr("height", swatchSize).attr("rx", 3)
  .attr("fill", (d) => d.color);
legendItems.append("text")
  .attr("x", swatchSize + 8).attr("y", swatchSize - 3)
  .style("font-size", "15px")
  .attr("fill", t.inkSoft)
  .text((d) => d.label);

const itemGap = 34;
const widths = [];
legendItems.each(function () { widths.push(this.getBBox().width); });
const totalWidth = widths.reduce((a, b) => a + b, 0) + itemGap * (widths.length - 1);
let cursor = margin.left + iw / 2 - totalWidth / 2;
legendItems.each(function (d, i) {
  d3.select(this).attr("transform", `translate(${cursor},0)`);
  cursor += widths[i] + itemGap;
});

// --- Title ----------------------------------------------------------------
svg.append("text")
  .attr("x", width / 2).attr("y", 40)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "18px")
  .style("font-weight", "600")
  .text("Employee Engagement Survey · bar-diverging-likert · javascript · d3 · anyplot.ai");
