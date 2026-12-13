// anyplot.ai
// line-loss-training: Training Loss Curve
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 132, right: 70, bottom: 90, left: 110 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Columns: set these to your data's column names
const EPOCH = "Epoch"; // role: epoch
const TRAIN_LOSS = "Training loss"; // role: train_loss
const VAL_LOSS = "Validation loss"; // role: val_loss

// Data: replace this block with your own records, one object per row
let seed = 42;
const rand = () => {
  seed = (seed * 1664525 + 1013904223) % 4294967296;
  return seed / 4294967296;
};
const data = d3.range(1, 61).map((epoch) => {
  const smooth = 2.7 * Math.exp(-epoch / 17) + 0.06;
  const overfitTerm = epoch > 30 ? 0.0011 * (epoch - 30) ** 2 : 0;
  return {
    [EPOCH]: epoch,
    [TRAIN_LOSS]: Math.max(0.02, smooth + (rand() - 0.5) * 0.03),
    [VAL_LOSS]: Math.max(
      0.02,
      smooth + 0.1 + overfitTerm + (rand() - 0.5) * 0.05,
    ),
  };
});

// Plot: reads only data and the constants above
const valid = data.filter(
  (d) => d[EPOCH] != null && d[TRAIN_LOSS] != null && d[VAL_LOSS] != null,
);
const minValPoint = valid.reduce((best, d) =>
  d[VAL_LOSS] < best[VAL_LOSS] ? d : best,
);

// --- Scales -------------------------------------------------------------------
const x = d3
  .scaleLinear()
  .domain(d3.extent(valid, (d) => d[EPOCH]))
  .range([0, iw]);
const maxLoss = d3.max(valid, (d) => Math.max(d[TRAIN_LOSS], d[VAL_LOSS]));
const y = d3
  .scaleLinear()
  .domain([0, maxLoss * 1.08])
  .nice()
  .range([ih, 0]);

// --- SVG mount ------------------------------------------------------------------
const svg = d3
  .select("#container")
  .append("svg")
  .attr("width", width)
  .attr("height", height);
const g = svg
  .append("g")
  .attr("transform", `translate(${margin.left},${margin.top})`);

// --- Gridlines (y-axis only) -----------------------------------------------------
g.append("g")
  .attr("class", "grid")
  .call(d3.axisLeft(y).ticks(6).tickSize(-iw).tickFormat(""))
  .call((sel) => sel.select(".domain").remove())
  .selectAll("line")
  .attr("stroke", t.grid);

// --- Axes -------------------------------------------------------------------------
const xAxis = g
  .append("g")
  .attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(x).ticks(10).tickFormat(d3.format("d")));
const yAxis = g
  .append("g")
  .call(d3.axisLeft(y).ticks(6).tickFormat(d3.format(".1f")));
for (const axis of [xAxis, yAxis]) {
  axis.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
  axis.selectAll("line").attr("stroke", t.inkSoft);
  axis.select(".domain").attr("stroke", t.inkSoft);
}

// --- Axis labels --------------------------------------------------------------
g.append("text")
  .attr("x", iw / 2)
  .attr("y", ih + 60)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text(EPOCH);

g.append("text")
  .attr("transform", "rotate(-90)")
  .attr("x", -ih / 2)
  .attr("y", -80)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text("Cross-Entropy Loss");

// --- Reference marker: epoch of minimum validation loss ------------------------
g.append("line")
  .attr("x1", x(minValPoint[EPOCH]))
  .attr("x2", x(minValPoint[EPOCH]))
  .attr("y1", 0)
  .attr("y2", ih)
  .attr("stroke", t.ink)
  .attr("stroke-width", 1.5)
  .attr("stroke-dasharray", "6,5")
  .attr("opacity", 0.5);

g.append("text")
  .attr("x", x(minValPoint[EPOCH]))
  .attr("y", -32)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "16px")
  .text(`min val loss · epoch ${minValPoint[EPOCH]}`);

// --- Generalization-gap fill: d3.area() between train/val from the optimum on --
const gapData = valid.filter((d) => d[EPOCH] >= minValPoint[EPOCH]);
const gapArea = d3
  .area()
  .x((d) => x(d[EPOCH]))
  .y0((d) => y(d[TRAIN_LOSS]))
  .y1((d) => y(d[VAL_LOSS]))
  .curve(d3.curveMonotoneX);

g.append("path")
  .datum(gapData)
  .attr("fill", t.palette[1])
  .attr("fill-opacity", 0.12)
  .attr("stroke", "none")
  .attr("d", gapArea);

// --- Loss curves ----------------------------------------------------------------
const line = (column) =>
  d3
    .line()
    .x((d) => x(d[EPOCH]))
    .y((d) => y(d[column]))
    .curve(d3.curveMonotoneX);

g.append("path")
  .datum(valid)
  .attr("fill", "none")
  .attr("stroke", t.palette[0])
  .attr("stroke-width", 3.5)
  .attr("d", line(TRAIN_LOSS));

g.append("path")
  .datum(valid)
  .attr("fill", "none")
  .attr("stroke", t.palette[1])
  .attr("stroke-width", 3.5)
  .attr("d", line(VAL_LOSS));

g.append("circle")
  .attr("cx", x(minValPoint[EPOCH]))
  .attr("cy", y(minValPoint[VAL_LOSS]))
  .attr("r", 8)
  .attr("fill", t.pageBg)
  .attr("stroke", t.palette[1])
  .attr("stroke-width", 3);

// --- Legend -----------------------------------------------------------------------
const legend = g.append("g").attr("transform", `translate(${iw - 210}, 10)`);
const legendItems = [
  { label: TRAIN_LOSS, color: t.palette[0] },
  { label: VAL_LOSS, color: t.palette[1] },
  { label: "Generalization gap", color: t.palette[1], band: true },
];
legendItems.forEach((item, i) => {
  const row = legend.append("g").attr("transform", `translate(0, ${i * 30})`);
  if (item.band) {
    row
      .append("rect")
      .attr("x", 0)
      .attr("y", -9)
      .attr("width", 26)
      .attr("height", 18)
      .attr("fill", item.color)
      .attr("fill-opacity", 0.12);
  } else {
    row
      .append("line")
      .attr("x1", 0)
      .attr("x2", 26)
      .attr("y1", 0)
      .attr("y2", 0)
      .attr("stroke", item.color)
      .attr("stroke-width", 3.5);
  }
  row
    .append("text")
    .attr("x", 36)
    .attr("y", 5)
    .attr("fill", t.inkSoft)
    .style("font-size", "14px")
    .text(item.label);
});

// --- Title ------------------------------------------------------------------------
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 56)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text("line-loss-training · javascript · d3 · anyplot.ai");
