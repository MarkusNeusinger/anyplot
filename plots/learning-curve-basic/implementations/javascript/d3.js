// anyplot.ai
// learning-curve-basic: Model Learning Curve
// Library: d3 7.9.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-05

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 130, right: 80, bottom: 110, left: 130 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Columns: set these to your data's column names
const TRAIN_SIZE = "Training Set Size (samples)"; // role: train_sizes
const FOLD = "Fold"; // role: fold
const TRAIN_SCORE = "Training score"; // role: train_scores
const VALIDATION_SCORE = "Validation score"; // role: validation_scores
const METRIC = "Accuracy"; // role: extra

// Data: replace this block with your own records, one object per training size and fold
// (simulated sklearn-style learning_curve() output for a digit classifier).
const data = (() => {
  // Fixed-seed LCG: the browser has no seeded RNG, so fold noise is reproducible this way.
  let state = 42;
  const rand = () => {
    state = (1664525 * state + 1013904223) >>> 0;
    return state / 4294967296;
  };
  const gaussian = () => {
    const u1 = Math.max(rand(), 1e-9);
    const u2 = rand();
    return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
  };
  const sizes = [200, 500, 900, 1400, 2000, 2700, 3500, 4400];
  const folds = 6;
  const curve = (size, start, end) => start + (end - start) * (1 - Math.exp(-size / 1300));
  const draw = (mean, std) => Math.min(1, Math.max(0, mean + std * gaussian()));
  const train = sizes.map((s) =>
    Array.from({ length: folds }, () => draw(curve(s, 0.995, 0.935), 0.006 + 0.02 * Math.exp(-s / 1800)))
  );
  const validation = sizes.map((s) =>
    Array.from({ length: folds }, () => draw(curve(s, 0.7, 0.925), 0.012 + 0.05 * Math.exp(-s / 1800)))
  );
  return sizes.flatMap((s, i) =>
    Array.from({ length: folds }, (_, f) => ({
      [TRAIN_SIZE]: s,
      [FOLD]: f + 1,
      [TRAIN_SCORE]: train[i][f],
      [VALIDATION_SCORE]: validation[i][f],
    }))
  );
})();

// Plot: reads only data and the constants above
const series = [TRAIN_SCORE, VALIDATION_SCORE];
const sizes = [...new Set(data.map((d) => d[TRAIN_SIZE]).filter((v) => Number.isFinite(v)))].sort(d3.ascending);
// One row per size: the mean across folds and its ±1 std band, per series
const stats = sizes.map((size) => {
  const rows = data.filter((d) => d[TRAIN_SIZE] === size);
  const entry = { size };
  for (const s of series) {
    const values = rows.map((d) => d[s]).filter((v) => Number.isFinite(v));
    const mean = d3.mean(values);
    const std = values.length > 1 ? d3.deviation(values) : 0;
    entry[s] = { mean, lo: mean - std, hi: mean + std };
  }
  return entry;
});

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// Scales
const x = d3.scaleLinear().domain(d3.extent(sizes)).range([0, iw]);
const yMin = d3.min(stats, (r) => d3.min(series, (s) => r[s].lo)) - 0.03;
const yMax = d3.max(stats, (r) => d3.max(series, (s) => r[s].hi)) + 0.03;
const y = d3.scaleLinear().domain([yMin, yMax]).nice().range([ih, 0]);

// Gridlines (y-axis only, subtle)
g.append("g")
  .selectAll("line")
  .data(y.ticks(6))
  .join("line")
  .attr("x1", 0)
  .attr("x2", iw)
  .attr("y1", (d) => y(d))
  .attr("y2", (d) => y(d))
  .attr("stroke", t.grid);

// Bands (±1 std across folds), then lines through the per-size means, then markers
series.forEach((s, i) => {
  const band = d3
    .area()
    .defined((r) => Number.isFinite(r[s].mean))
    .x((r) => x(r.size))
    .y0((r) => y(r[s].lo))
    .y1((r) => y(r[s].hi));
  const line = d3
    .line()
    .defined((r) => Number.isFinite(r[s].mean))
    .x((r) => x(r.size))
    .y((r) => y(r[s].mean));
  g.append("path").datum(stats).attr("d", band).attr("fill", t.palette[i]).attr("opacity", 0.15);
  g.append("path")
    .datum(stats)
    .attr("d", line)
    .attr("fill", "none")
    .attr("stroke", t.palette[i])
    .attr("stroke-width", 3.5);
  g.selectAll(null)
    .data(stats.filter((r) => Number.isFinite(r[s].mean)))
    .join("circle")
    .attr("cx", (r) => x(r.size))
    .attr("cy", (r) => y(r[s].mean))
    .attr("r", 8.5)
    .attr("fill", t.palette[i])
    .attr("stroke", t.pageBg)
    .attr("stroke-width", 2);
});

// Axes
const xAxis = g
  .append("g")
  .attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(x).tickValues(sizes).tickFormat(d3.format(",")));
const yAxis = g.append("g").call(d3.axisLeft(y).ticks(6).tickFormat(d3.format(".0%")));

for (const ax of [xAxis, yAxis]) {
  ax.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
  ax.selectAll("line").attr("stroke", t.inkSoft);
  ax.select(".domain").attr("stroke", t.inkSoft);
}

// Axis labels
g.append("text")
  .attr("x", iw / 2)
  .attr("y", ih + 70)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "18px")
  .text(TRAIN_SIZE);

g.append("text")
  .attr("transform", "rotate(-90)")
  .attr("x", -ih / 2)
  .attr("y", -95)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "18px")
  .text(METRIC);

// Legend (top-right, above the converging curves)
const legend = g.append("g").attr("transform", `translate(${iw - 300},10)`);
legend
  .append("rect")
  .attr("x", -16)
  .attr("y", -14)
  .attr("width", 250)
  .attr("height", 82)
  .attr("rx", 10)
  .attr("fill", t.elevatedBg)
  .attr("stroke", t.grid);
series.forEach((s, i) => {
  const row = legend.append("g").attr("transform", `translate(0,${i * 34})`);
  row
    .append("line")
    .attr("x1", 0)
    .attr("x2", 28)
    .attr("y1", 0)
    .attr("y2", 0)
    .attr("stroke", t.palette[i])
    .attr("stroke-width", 3.5);
  row.append("text").attr("x", 38).attr("y", 5).attr("fill", t.inkSoft).style("font-size", "15px").text(s);
});

// Title
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 62)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "27px")
  .style("font-weight", "600")
  .text("learning-curve-basic · javascript · d3 · anyplot.ai");
