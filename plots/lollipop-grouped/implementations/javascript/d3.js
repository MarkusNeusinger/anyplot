// anyplot.ai
// lollipop-grouped: Grouped Lollipop Chart
// Library: d3 7.9.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-02

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 150, right: 90, bottom: 80, left: 210 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Columns: set these to your data's column names
const MODEL = "Model";  // role: category
const METRIC = "Metric";  // role: series
const SCORE = "Score (%)";  // role: value

// Data: replace this block with your own records, one object per row
const scores = {
  "SVM (RBF)": [85.1, 84.0, 82.3],
  "Logistic Regression": [87.9, 86.4, 85.1],
  "Random Forest": [92.3, 91.5, 90.2],
  // Gradient Boosting trades precision for recall, breaking the strict
  // Accuracy > Precision > Recall ordering of the other models.
  "Gradient Boosting": [94.7, 92.6, 93.8],
  "Neural Network": [96.2, 95.4, 94.8],
};
const data = Object.entries(scores).flatMap(([model, values]) =>
  ["Accuracy", "Precision", "Recall"].map((metric, i) => ({
    [MODEL]: model,
    [METRIC]: metric,
    [SCORE]: values[i],
  })),
);

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[SCORE] != null);
const metrics = Array.from(new Set(data.map((d) => d[METRIC])));
// Models sorted ascending by mean score so range([ih, 0]) puts the strongest at the top row.
const models = d3
  .sort(d3.rollups(rows, (v) => d3.mean(v, (d) => d[SCORE]), (d) => d[MODEL]), (a, b) => d3.ascending(a[1], b[1]))
  .map(([model]) => model);

// --- SVG mount ----------------------------------------------------------------
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// --- Scales -------------------------------------------------------------------
const y0 = d3
  .scaleBand()
  .domain(models)
  .range([ih, 0])
  .paddingInner(0.4)
  .paddingOuter(0.25);
const y1 = d3.scaleBand().domain(metrics).range([0, y0.bandwidth()]).padding(0.25);
const x = d3.scaleLinear().domain([0, 100]).range([0, iw]);
const color = d3.scaleOrdinal().domain(metrics).range(t.palette);

// --- Top-performer highlight (data-storytelling focal point) ------------------
// The model with the highest value of the first metric (accuracy) gets the highlight.
const topCell = d3.greatest(rows.filter((d) => d[METRIC] === metrics[0]), (d) => d[SCORE]);
const topModel = topCell[MODEL];
const topBandTop = y0(topModel);
const topBandHeight = y0.bandwidth();
const bandPad = 14;
g.append("rect")
  .attr("class", "top-highlight")
  .attr("x", -margin.left + 24)
  .attr("y", topBandTop - bandPad)
  .attr("width", iw + margin.left + margin.right - 48)
  .attr("height", topBandHeight + bandPad * 2)
  .attr("fill", t.palette[0])
  .attr("fill-opacity", 0.08);
g.append("rect")
  .attr("class", "top-highlight-accent")
  .attr("x", -margin.left + 24)
  .attr("y", topBandTop - bandPad)
  .attr("width", 4)
  .attr("height", topBandHeight + bandPad * 2)
  .attr("fill", t.palette[0]);

// --- Gridlines ------------------------------------------------------------------
g.selectAll(".grid")
  .data(x.ticks(5))
  .join("line")
  .attr("class", "grid")
  .attr("x1", (d) => x(d))
  .attr("x2", (d) => x(d))
  .attr("y1", 0)
  .attr("y2", ih)
  .attr("stroke", t.grid)
  .attr("stroke-width", 1);

// --- Axes -----------------------------------------------------------------------
const xAxis = g
  .append("g")
  .attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(x).ticks(5).tickFormat((d) => `${d}%`));
const yAxis = g.append("g").call(d3.axisLeft(y0).tickSize(0).tickPadding(14));
for (const ax of [xAxis, yAxis]) {
  ax.selectAll("text").attr("fill", t.inkSoft).style("font-size", "15px");
  ax.selectAll("line").attr("stroke", t.inkSoft);
  ax.select(".domain").attr("stroke", t.inkSoft);
}
yAxis
  .selectAll(".tick")
  .filter((d) => d === topModel)
  .select("text")
  .attr("fill", t.ink)
  .style("font-weight", "700");

// --- X-axis label -----------------------------------------------------------
g.append("text")
  .attr("x", iw / 2)
  .attr("y", ih + 56)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text(SCORE);

// --- Grouped lollipops --------------------------------------------------------
const cellY = (d) => y0(d[MODEL]) + y1(d[METRIC]) + y1.bandwidth() / 2;

g.selectAll(".stem")
  .data(rows)
  .join("line")
  .attr("class", "stem")
  .attr("x1", 0)
  .attr("x2", (d) => x(d[SCORE]))
  .attr("y1", cellY)
  .attr("y2", cellY)
  .attr("stroke", (d) => color(d[METRIC]))
  .attr("stroke-width", 2.5)
  .attr("stroke-opacity", 0.7);

g.selectAll(".dot")
  .data(rows)
  .join("circle")
  .attr("class", "dot")
  .attr("cx", (d) => x(d[SCORE]))
  .attr("cy", cellY)
  .attr("r", 8)
  .attr("fill", (d) => color(d[METRIC]))
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 2);

g.selectAll(".val")
  .data(rows)
  .join("text")
  .attr("class", "val")
  .attr("x", (d) => x(d[SCORE]) + 14)
  .attr("y", cellY)
  .attr("dy", "0.35em")
  .attr("fill", t.ink)
  .style("font-size", "17px")
  .style("font-weight", "500")
  .text((d) => d[SCORE].toFixed(1));

// --- Top-performer callout ---------------------------------------------------
g.append("text")
  .attr("class", "top-callout")
  .attr("x", 0)
  .attr("y", Math.max(topBandTop - bandPad - 8, 14))
  .attr("fill", t.palette[0])
  .style("font-size", "14px")
  .style("font-weight", "700")
  .text(`★ Top performer — highest ${metrics[0].toLowerCase()} (${topCell[SCORE].toFixed(1)}%)`);

// --- Legend ---------------------------------------------------------------------
const legend = svg.append("g").attr("transform", "translate(0, 96)");
let xOffset = 0;
for (const metric of metrics) {
  const item = legend.append("g").attr("transform", `translate(${xOffset},0)`);
  item.append("circle").attr("r", 9).attr("cy", -5).attr("fill", color(metric));
  const label = item
    .append("text")
    .attr("x", 20)
    .attr("y", 0)
    .attr("dominant-baseline", "middle")
    .attr("fill", t.ink)
    .style("font-size", "15px")
    .text(metric);
  xOffset += 20 + label.node().getBBox().width + 40;
}
const legendWidth = xOffset - 40;
legend.attr("transform", `translate(${(width - legendWidth) / 2}, 96)`);

// --- Title ------------------------------------------------------------------
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 48)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text("lollipop-grouped · javascript · d3 · anyplot.ai");
