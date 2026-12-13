// anyplot.ai
// funnel-meta-analysis: Meta-Analysis Funnel Plot for Publication Bias
// Library: d3 7.9.0 | JavaScript 22.22.3
// Quality: pending | Created: 2026-06-10
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 80, right: 210, bottom: 90, left: 90 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Columns: set these to your data's column names
const LOG_OR = "Log Odds Ratio";  // role: effect_size
const SE = "Standard Error (SE)";  // role: std_error

// Data: drug vs placebo RCT meta-analysis, 20 studies, deterministic
const data = [
  { [SE]: 0.06, [LOG_OR]: -0.35 },
  { [SE]: 0.08, [LOG_OR]: -0.28 },
  { [SE]: 0.09, [LOG_OR]: -0.32 },
  { [SE]: 0.11, [LOG_OR]: -0.24 },
  { [SE]: 0.13, [LOG_OR]: -0.38 },
  { [SE]: 0.15, [LOG_OR]: -0.20 },
  { [SE]: 0.16, [LOG_OR]: -0.31 },
  { [SE]: 0.18, [LOG_OR]: -0.44 },
  { [SE]: 0.19, [LOG_OR]: -0.15 },
  { [SE]: 0.21, [LOG_OR]: -0.52 },
  { [SE]: 0.23, [LOG_OR]: -0.18 },
  { [SE]: 0.24, [LOG_OR]: -0.08 },
  { [SE]: 0.26, [LOG_OR]: -0.35 },
  { [SE]: 0.28, [LOG_OR]: -0.62 },
  { [SE]: 0.29, [LOG_OR]:  0.05 },
  { [SE]: 0.31, [LOG_OR]: -0.55 },
  { [SE]: 0.34, [LOG_OR]: -0.10 },
  { [SE]: 0.37, [LOG_OR]: -0.78 },
  { [SE]: 0.40, [LOG_OR]:  0.10 },
  { [SE]: 0.44, [LOG_OR]: -0.68 },
];

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[LOG_OR] != null && d[SE] != null && d[SE] > 0);
const nullEffect = 0;
// Fixed-effect pooled estimate: inverse-variance weighted mean
const summaryEffect = d3.sum(rows, (d) => d[LOG_OR] / d[SE] ** 2) / d3.sum(rows, (d) => 1 / d[SE] ** 2);
const maxSE = Math.ceil(d3.max(rows, (d) => d[SE]) * 10) / 10;

// --- SVG mount ---
const svg = d3.select("#container")
  .append("svg")
  .attr("width", width)
  .attr("height", height);

const g = svg.append("g")
  .attr("transform", `translate(${margin.left},${margin.top})`);

// --- Scales ---
const funnelHalfWidth = 1.96 * maxSE;
const x = d3.scaleLinear()
  .domain([summaryEffect - funnelHalfWidth - 0.12, summaryEffect + funnelHalfWidth + 0.12])
  .range([0, iw])
  .nice();
const y = d3.scaleLinear()
  .domain([0, maxSE])
  .range([0, ih]);

// --- Gridlines ---
g.selectAll(".hgrid")
  .data(y.ticks(5))
  .join("line").attr("class", "hgrid")
  .attr("x1", 0).attr("x2", iw)
  .attr("y1", d => y(d)).attr("y2", d => y(d))
  .attr("stroke", t.grid).attr("stroke-width", 1);

g.selectAll(".vgrid")
  .data(x.ticks(6))
  .join("line").attr("class", "vgrid")
  .attr("x1", d => x(d)).attr("x2", d => x(d))
  .attr("y1", 0).attr("y2", ih)
  .attr("stroke", t.grid).attr("stroke-width", 1);

// --- Funnel pseudo-95%-CI region ---
const apexX = x(summaryEffect);
const apexY = y(0);
const baseY = y(maxSE);
const baseLeftX = x(summaryEffect - funnelHalfWidth);
const baseRightX = x(summaryEffect + funnelHalfWidth);

g.append("polygon")
  .attr("points", `${apexX},${apexY} ${baseLeftX},${baseY} ${baseRightX},${baseY}`)
  .attr("fill", t.inkSoft)
  .attr("fill-opacity", 0.08);

g.append("line")
  .attr("x1", apexX).attr("y1", apexY)
  .attr("x2", baseLeftX).attr("y2", baseY)
  .attr("stroke", t.inkSoft).attr("stroke-width", 2)
  .attr("stroke-dasharray", "10,6");

g.append("line")
  .attr("x1", apexX).attr("y1", apexY)
  .attr("x2", baseRightX).attr("y2", baseY)
  .attr("stroke", t.inkSoft).attr("stroke-width", 2)
  .attr("stroke-dasharray", "10,6");

// --- Null effect vertical reference line ---
g.append("line")
  .attr("x1", x(nullEffect)).attr("x2", x(nullEffect))
  .attr("y1", 0).attr("y2", ih)
  .attr("stroke", t.inkSoft).attr("stroke-width", 1.5)
  .attr("stroke-dasharray", "5,5");

// --- Pooled effect vertical line ---
g.append("line")
  .attr("x1", x(summaryEffect)).attr("x2", x(summaryEffect))
  .attr("y1", 0).attr("y2", ih)
  .attr("stroke", t.palette[2]).attr("stroke-width", 2.5);

// --- Study points ---
g.selectAll(".study")
  .data(rows)
  .join("circle").attr("class", "study")
  .attr("cx", d => x(d[LOG_OR]))
  .attr("cy", d => y(d[SE]))
  .attr("r", 8)
  .attr("fill", t.palette[0]).attr("fill-opacity", 0.85)
  .attr("stroke", t.pageBg).attr("stroke-width", 1.5);

// --- X axis ---
const xAxis = g.append("g")
  .attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(x).ticks(6).tickSize(6).tickPadding(8));

xAxis.select(".domain").attr("stroke", t.inkSoft);
xAxis.selectAll(".tick line").attr("stroke", t.inkSoft);
xAxis.selectAll(".tick text").attr("fill", t.inkSoft).style("font-size", "14px");

// --- Y axis ---
const yAxis = g.append("g")
  .call(d3.axisLeft(y).ticks(5).tickSize(6).tickPadding(8));

yAxis.select(".domain").attr("stroke", t.inkSoft);
yAxis.selectAll(".tick line").attr("stroke", t.inkSoft);
yAxis.selectAll(".tick text").attr("fill", t.inkSoft).style("font-size", "14px");

// --- Axis labels ---
svg.append("text")
  .attr("x", margin.left + iw / 2)
  .attr("y", height - 18)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink).style("font-size", "16px")
  .text(LOG_OR);

svg.append("text")
  .attr("transform", `translate(22,${margin.top + ih / 2}) rotate(-90)`)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink).style("font-size", "16px")
  .text(SE);

// --- Legend ---
const legendItems = [
  { y: 0,  symbol: "circle", color: t.palette[0], dash: null,   sw: 2.5, label: "Study" },
  { y: 34, symbol: "line",   color: t.palette[2], dash: null,   sw: 2.5, label: "Pooled effect" },
  { y: 68, symbol: "line",   color: t.inkSoft,    dash: "10,6", sw: 2,   label: "95% pseudo-CI" },
  { y: 102, symbol: "line",  color: t.inkSoft,    dash: "5,5",  sw: 1.5, label: "No effect" },
];

const legend = svg.append("g")
  .attr("transform", `translate(${margin.left + iw + 30},${margin.top + 20})`);

legendItems.forEach(item => {
  if (item.symbol === "circle") {
    legend.append("circle")
      .attr("cx", 8).attr("cy", item.y + 2)
      .attr("r", 8)
      .attr("fill", item.color).attr("fill-opacity", 0.85)
      .attr("stroke", t.pageBg).attr("stroke-width", 1.5);
  } else {
    const ln = legend.append("line")
      .attr("x1", 0).attr("x2", 18)
      .attr("y1", item.y + 2).attr("y2", item.y + 2)
      .attr("stroke", item.color)
      .attr("stroke-width", item.sw);
    if (item.dash) ln.attr("stroke-dasharray", item.dash);
  }
  legend.append("text")
    .attr("x", 26).attr("y", item.y + 7)
    .attr("fill", t.ink).style("font-size", "14px")
    .text(item.label);
});

// --- Title ---
svg.append("text")
  .attr("x", width / 2).attr("y", 46)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px").style("font-weight", "600")
  .text("funnel-meta-analysis · javascript · d3 · anyplot.ai");
