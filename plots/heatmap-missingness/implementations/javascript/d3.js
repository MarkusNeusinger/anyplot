// anyplot.ai
// heatmap-missingness: Missing Data Matrix (Nullity Matrix)
// Library: d3 7.9.2 | JavaScript 22.24.0
// Quality: 89/100 | Created: 2026-12-23
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 150, right: 250, bottom: 70, left: 96 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Columns: set these to your data's column names
const RECORD = "Record";  // role: record
const VARIABLES = [
  "Title", "Artist", "Year created", "Medium", "Height (cm)", "Width (cm)",
  "Acquired on", "Insurance value (k EUR)", "Exhibitions", "Condition", "Photo on file",
];  // role: variable_

// Data: replace this block with your own records, one object per row
const makeLcg = (seed) => () => (seed = (seed * 1664525 + 1013904223) % 4294967296) / 4294967296;
const rand = makeLcg(20261223);
const MEDIA = ["Oil on canvas", "Watercolour", "Bronze", "Etching", "Photograph", "Ink on paper"];
const CONDITIONS = ["Good", "Fair", "Excellent", "Needs treatment"];
const ARTISTS = ["L. Varga", "M. Okafor", "S. Lindqvist", "R. Moreau", "K. Tanaka", "A. Rossi", "E. Novak"];
const pick = (list) => list[Math.floor(rand() * list.length)];
const gap = (share) => rand() < share;
const legacyBatch = (i) => i >= 121 && i <= 146;  // invented legacy import without dimensions or acquisitions
const data = Array.from({ length: 200 }, (_, k) => {
  const i = k + 1;
  const acquired = new Date(Date.UTC(1962 + Math.floor(rand() * 60), Math.floor(rand() * 12), 1 + Math.floor(rand() * 27)));
  return {
    [RECORD]: i,
    "Title": `Untitled study no. ${i}`,
    "Artist": gap(0.04) ? null : pick(ARTISTS),
    "Year created": gap(0.09) ? null : 1880 + Math.floor(rand() * 140),
    "Medium": gap(0.02) ? null : pick(MEDIA),
    "Height (cm)": legacyBatch(i) || gap(0.03) ? null : Math.round(20 + rand() * 160),
    "Width (cm)": legacyBatch(i) || gap(0.03) ? null : Math.round(15 + rand() * 200),
    "Acquired on": legacyBatch(i) || gap(0.06) ? null : acquired.toISOString().slice(0, 10),
    "Insurance value (k EUR)": legacyBatch(i) || gap(0.11) ? null : Math.round(rand() * 900),
    "Exhibitions": gap(0.05) ? null : Math.floor(rand() * 4),
    "Condition": gap(0.14) ? null : pick(CONDITIONS),
    "Photo on file": gap(0.07) ? null : rand() < 0.7,
  };
});

// Plot: reads only data and the constants above
const isPresent = (v) => v !== null && v !== undefined && v !== "";
const presentCount = data.map((d) => VARIABLES.filter((v) => isPresent(d[v])).length);
const shares = VARIABLES.map((v) => data.filter((d) => isPresent(d[v])).length / data.length);
const fmtShare = (s) => (s === 1 ? "100%" : d3.format(".1%")(s));

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height)
  .style("font-family", "Inter, 'Helvetica Neue', Arial, sans-serif");
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

const x = d3.scaleBand().domain(VARIABLES).range([0, iw]).paddingInner(0.14).paddingOuter(0.04);
const y = d3.scaleBand().domain(d3.range(data.length)).range([0, ih]).padding(0);

// Column frames: an empty frame is what a missing cell leaves visible
g.selectAll("rect.frame").data(VARIABLES).join("rect").attr("class", "frame")
  .attr("x", (v) => x(v)).attr("y", 0).attr("width", x.bandwidth()).attr("height", ih)
  .attr("fill", "none").attr("stroke", t.inkSoft).attr("stroke-opacity", 0.55).attr("stroke-width", 1);

// Present cells: one rect per run of consecutive present records per column
for (const v of VARIABLES) {
  const runs = [];
  data.forEach((d, i) => {
    if (!isPresent(d[v])) return;
    const last = runs[runs.length - 1];
    if (last && last.end === i - 1) last.end = i;
    else runs.push({ start: i, end: i });
  });
  g.append("g").selectAll("rect").data(runs).join("rect")
    .attr("x", x(v)).attr("width", x.bandwidth())
    .attr("y", (r) => y(r.start)).attr("height", (r) => y(r.end) + y.bandwidth() - y(r.start))
    .attr("fill", t.palette[0]);
}

// Variable names above their columns, wrapped to the column width
const names = g.append("g").selectAll("text").data(VARIABLES).join("text")
  .attr("x", (v) => x(v) + x.bandwidth() / 2).attr("text-anchor", "middle")
  .attr("fill", t.ink).style("font-size", "15px").style("font-weight", "600");
names.each(function (v) {
  const node = d3.select(this);
  const lines = [];
  let line = [];
  for (const word of String(v).split(/\s+/)) {
    const probe = node.append("tspan").text([...line, word].join(" "));
    if (line.length && probe.node().getComputedTextLength() > x.bandwidth() + 8) {
      lines.push(line.join(" "));
      line = [word];
    } else line.push(word);
    probe.remove();
  }
  lines.push(line.join(" "));
  lines.forEach((l, j) => node.append("tspan").attr("x", x(v) + x.bandwidth() / 2)
    .attr("y", -46 - (lines.length - 1 - j) * 18).text(l));
});

// Share of present values per variable
g.append("g").selectAll("text").data(VARIABLES).join("text")
  .attr("x", (v) => x(v) + x.bandwidth() / 2).attr("y", -16).attr("text-anchor", "middle")
  .attr("fill", (v, i) => (shares[i] === 1 ? t.palette[0] : t.inkSoft))
  .style("font-size", "15px").style("font-weight", "700")
  .text((v, i) => fmtShare(shares[i]));

// Record axis in table order
const step = Math.max(1, Math.round(d3.tickStep(0, data.length, 8)));
const yAxis = g.append("g").attr("transform", "translate(-8,0)")
  .call(d3.axisLeft(y).tickSize(0).tickPadding(6)
    .tickValues(d3.range(data.length).filter((i) => i === 0 || (i + 1) % step === 0))
    .tickFormat((i) => data[i][RECORD] ?? i + 1));
yAxis.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
yAxis.select(".domain").remove();
g.append("text").attr("transform", "rotate(-90)").attr("x", -ih / 2).attr("y", -70)
  .attr("text-anchor", "middle").attr("fill", t.ink).style("font-size", "16px")
  .text(`${RECORD} (table order)`);

// Sparkline: number of present variables per record
const sx0 = iw + 28;
const sw = 120;
const sx = d3.scaleLinear().domain([0, VARIABLES.length]).range([sx0, sx0 + sw]);
const spark = g.append("g");
spark.append("line").attr("x1", sx(VARIABLES.length)).attr("x2", sx(VARIABLES.length))
  .attr("y1", 0).attr("y2", ih).attr("stroke", t.grid).attr("stroke-width", 1);
spark.append("path").datum(presentCount)
  .attr("d", d3.line().x((c) => sx(c)).y((c, i) => y(i) + y.bandwidth() / 2).curve(d3.curveStepAfter))
  .attr("fill", "none").attr("stroke", t.ink).attr("stroke-width", 1.4);
const minIdx = d3.minIndex(presentCount);
const maxIdx = d3.maxIndex(presentCount);
for (const [i, anchor, dx] of [[minIdx, "end", -6], [maxIdx, "start", 6]]) {
  spark.append("circle").attr("cx", sx(presentCount[i])).attr("cy", y(i) + y.bandwidth() / 2)
    .attr("r", 4).attr("fill", t.ink);
  spark.append("text").attr("x", sx(presentCount[i]) + dx).attr("y", y(i) + y.bandwidth() / 2 + 5)
    .attr("text-anchor", anchor).attr("fill", t.ink).style("font-size", "14px").text(presentCount[i]);
}
spark.append("text").attr("x", sx0 + sw / 2).attr("y", -36).attr("text-anchor", "middle")
  .attr("fill", t.ink).style("font-size", "15px").style("font-weight", "600").text("Variables");
spark.append("text").attr("x", sx0 + sw / 2).attr("y", -16).attr("text-anchor", "middle")
  .attr("fill", t.inkSoft).style("font-size", "14px").text(`present of ${VARIABLES.length}`);

// Legend: the two states
const legend = svg.append("g").attr("transform", `translate(${margin.left + iw + 28},${margin.top + ih + 26})`);
[["Present", t.palette[0], "none"], ["Missing", "none", t.inkSoft]].forEach(([label, fill, stroke], i) => {
  const item = legend.append("g").attr("transform", `translate(${i * 106},0)`);
  item.append("rect").attr("width", 20).attr("height", 20).attr("y", -15)
    .attr("fill", fill).attr("stroke", stroke).attr("stroke-width", 1.2);
  item.append("text").attr("x", 28).attr("fill", t.ink).style("font-size", "15px").text(label);
});

// Title
const title = "Museum Collection Records · heatmap-missingness · javascript · d3 · anyplot.ai";
svg.append("text").attr("x", width / 2).attr("y", 42).attr("text-anchor", "middle")
  .attr("fill", t.ink).style("font-size", `${Math.round(22 * Math.min(1, 67 / title.length))}px`)
  .style("font-weight", "600").text(title);
