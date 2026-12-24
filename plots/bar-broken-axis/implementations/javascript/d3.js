// anyplot.ai
// bar-broken-axis: Broken-Axis Bar Chart for Values with an Extreme Outlier
// Library: d3 7.9.2 | JavaScript 22.24.0
// Quality: 85/100 | Created: 2026-12-24
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 120, right: 60, bottom: 110, left: 110 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;
const BRAND = t.palette[0]; // Imprint palette position 1 — a single-series plot uses it alone

// Constants
const GAP_PX = 40; // visible space between the two parts of the value axis; it stands for no units

// Columns: set these to your data's column names
const PATIENT = "Patient";  // role: category
const CRP = "C-reactive protein at admission (mg/L)";  // role: value

// Data: replace this block with your own records, one object per row
const data = [
  { [PATIENT]: "Patient A", [CRP]: 4 },
  { [PATIENT]: "Patient B", [CRP]: 11 },
  { [PATIENT]: "Patient C", [CRP]: 0 },
  { [PATIENT]: "Patient D", [CRP]: 18 },
  { [PATIENT]: "Patient E", [CRP]: 7 },
  { [PATIENT]: "Patient F", [CRP]: 286 },
  { [PATIENT]: "Patient G", [CRP]: 23 },
  { [PATIENT]: "Patient H", [CRP]: 9 },
  { [PATIENT]: "Patient I", [CRP]: 14 },
];

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[CRP] != null);
const sorted = rows.map((d) => d[CRP]).sort((a, b) => a - b);
const gaps = sorted.slice(1).map((v, i) => v - sorted[i]);
const widest = d3.maxIndex(gaps);
const lowMax = sorted[widest];
const highMin = sorted[widest + 1];
const maxVal = sorted[sorted.length - 1];

// Same tick step on both sides, taken from the lower part; limits rounded to whole ticks inside the gap
const step = d3.tickStep(0, lowMax * 1.15 || 1, 6);
const breakLow = Math.ceil((lowMax + step * 0.5) / step) * step;
const breakHigh = Math.floor((highMin - step * 0.5) / step) * step;
const broken = widest >= 0 && breakHigh - breakLow >= 2 * step;
const top = Math.ceil((maxVal + step * 0.6) / step) * step;
const lowTop = broken ? breakLow : top;
const units = lowTop + (broken ? top - breakHigh : 0);
const unitPx = (ih - (broken ? GAP_PX : 0)) / units;
const lowH = lowTop * unitPx;
const gapTop = ih - lowH - GAP_PX;
const yLow = d3.scaleLinear().domain([0, lowTop]).range([ih, ih - lowH]);
const yHigh = d3.scaleLinear().domain([breakHigh, top]).range([gapTop, 0]);
const yOf = (v) => (broken && v >= breakHigh ? yHigh(v) : yLow(v));

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);
const x = d3.scaleBand().domain(data.map((d) => d[PATIENT])).range([0, iw]).padding(0.28);
const fmt = d3.format(",.6~r");

// Axis parts with their gridlines; nothing is drawn inside the gap
const parts = [{ scale: yLow, ticks: d3.range(0, lowTop + step / 2, step), y0: ih, y1: ih - lowH }];
if (broken) parts.push({ scale: yHigh, ticks: d3.range(breakHigh, top + step / 2, step), y0: gapTop, y1: 0 });
for (const part of parts) {
  g.append("g").selectAll("line").data(part.ticks).join("line")
    .attr("x1", 0).attr("x2", iw).attr("y1", part.scale).attr("y2", part.scale)
    .attr("stroke", t.grid).attr("stroke-width", 1);
  const ax = g.append("g").call(d3.axisLeft(part.scale).tickValues(part.ticks).tickSize(0).tickPadding(18).tickFormat(fmt));
  ax.select(".domain").remove();
  ax.selectAll("text").attr("fill", t.inkSoft).style("font-size", "16px");
  g.append("line").attr("x1", 0).attr("x2", 0).attr("y1", part.y0).attr("y2", part.y1)
    .attr("stroke", t.inkSoft).attr("stroke-width", 2);
}

// Bars: a bar above the gap is drawn as two aligned pieces with the background showing between them
const pieces = rows.flatMap((d) =>
  broken && d[CRP] >= breakHigh
    ? [{ d, y0: ih, y1: yLow(breakLow) }, { d, y0: gapTop, y1: yHigh(d[CRP]) }]
    : [{ d, y0: ih, y1: yLow(d[CRP]) }]
);
g.append("g").selectAll("rect").data(pieces).join("rect")
  .attr("x", (p) => x(p.d[PATIENT])).attr("width", x.bandwidth())
  .attr("y", (p) => p.y1).attr("height", (p) => p.y0 - p.y1)
  .attr("fill", BRAND);

// Break marks: the same pair of parallel slashes on the axis and across every cut bar
const cutYs = broken ? [ih - lowH, gapTop] : [];
const slashes = [{ x0: -12, x1: 12 }];
for (const d of rows.filter((r) => broken && r[CRP] >= breakHigh)) {
  slashes.push({ x0: x(d[PATIENT]) - 6, x1: x(d[PATIENT]) + x.bandwidth() + 6 });
}
g.append("g").selectAll("line").data(slashes.flatMap((s) => cutYs.map((cy) => ({ ...s, cy })))).join("line")
  .attr("x1", (s) => s.x0).attr("x2", (s) => s.x1)
  .attr("y1", (s) => s.cy + 7).attr("y2", (s) => s.cy - 7)
  .attr("stroke", t.inkSoft).attr("stroke-width", 3).attr("stroke-linecap", "round");

// Value labels on top of every bar, a 0 on the baseline included
g.append("g").selectAll("text").data(rows).join("text")
  .attr("x", (d) => x(d[PATIENT]) + x.bandwidth() / 2).attr("y", (d) => yOf(d[CRP]) - 10)
  .attr("text-anchor", "middle").attr("fill", t.ink)
  .style("font-size", "17px").style("font-weight", "600")
  .text((d) => fmt(d[CRP]));

// Category axis with horizontal names; a long name wraps onto a second line
const xAxis = g.append("g").attr("transform", `translate(0,${ih})`).call(d3.axisBottom(x).tickSize(0).tickPadding(14));
xAxis.select(".domain").attr("stroke", t.inkSoft).attr("stroke-width", 2);
xAxis.selectAll("text").attr("fill", t.inkSoft).style("font-size", "16px").each(function (name) {
  const words = String(name).split(" ");
  if (this.getComputedTextLength() <= x.bandwidth() || words.length < 2) return;
  const half = Math.ceil(words.length / 2);
  const label = d3.select(this).text(null);
  label.append("tspan").attr("x", 0).text(words.slice(0, half).join(" "));
  label.append("tspan").attr("x", 0).attr("dy", "1.2em").text(words.slice(half).join(" "));
});

// Axis titles
g.append("text").attr("x", iw / 2).attr("y", ih + 80).attr("text-anchor", "middle")
  .attr("fill", t.ink).style("font-size", "18px").text(PATIENT);
g.append("text").attr("transform", "rotate(-90)").attr("x", -ih / 2).attr("y", -78)
  .attr("text-anchor", "middle").attr("fill", t.ink).style("font-size", "18px").text(CRP);

// Title and the note naming the skipped range
svg.append("text").attr("x", width / 2).attr("y", 50).attr("text-anchor", "middle")
  .attr("fill", t.ink).style("font-size", "22px").style("font-weight", "600")
  .text("CRP at Hospital Admission · bar-broken-axis · javascript · d3 · anyplot.ai");
if (broken) {
  svg.append("text").attr("x", width / 2).attr("y", 84).attr("text-anchor", "middle")
    .attr("fill", t.inkSoft).style("font-size", "16px").style("font-style", "italic")
    .text(`Axis skips ${fmt(breakLow)} to ${fmt(breakHigh)} — a cut bar is longer than drawn`);
}
