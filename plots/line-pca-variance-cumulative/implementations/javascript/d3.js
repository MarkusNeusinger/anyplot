// anyplot.ai
// line-pca-variance-cumulative: Cumulative Explained Variance for PCA Component Selection
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 110, right: 90, bottom: 90, left: 120 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Columns: set these to your data's column names
const N_COMPONENTS = "Number of Principal Components"; // role: n_components
const VARIANCE_RATIO = "Explained variance ratio"; // role: explained_variance_ratio

// Data: replace this block with your own records, one row per component
// Synthetic PCA spectrum for a 22-channel industrial sensor array: variance
// concentrates in the first few components (correlated sensor groups), then
// decays with diminishing returns per added component, the classic elbow shape.
let seed = 20260826;
const lcg = () => {
  seed = (seed * 1664525 + 1013904223) % 4294967296;
  return seed / 4294967296;
};
const rawEigenvalues = Array.from({ length: 22 }, (_, i) => {
  const noise = 1 + (lcg() - 0.5) * 0.12;
  return Math.max(Math.exp(-i / 5.2) * noise, 0.002);
});
const eigenvalueSum = d3.sum(rawEigenvalues);
const data = rawEigenvalues.map((v, i) => ({
  [N_COMPONENTS]: i + 1,
  [VARIANCE_RATIO]: v / eigenvalueSum,
}));

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[VARIANCE_RATIO] != null && d[N_COMPONENTS] != null);
const nComponents = rows.length;
const componentCounts = rows.map((d) => d[N_COMPONENTS]);
const individualRatio = rows.map((d) => d[VARIANCE_RATIO] * 100);
const cumulativeRatio = d3.cumsum(individualRatio);

// Threshold crossings (first component count reaching each target)
const thresholds = [90, 95];
const crossings = thresholds.map((pct) => ({
  pct,
  n: componentCounts[cumulativeRatio.findIndex((v) => v >= pct)],
}));

// Elbow: Kneedle heuristic, the scree point with the largest perpendicular
// distance from the chord joining the first and last individual-variance values.
const p1 = { x: componentCounts[0], y: individualRatio[0] };
const p2 = { x: componentCounts[nComponents - 1], y: individualRatio[nComponents - 1] };
const chordLen = Math.hypot(p2.x - p1.x, p2.y - p1.y);
const elbowDist = individualRatio.map(
  (v, i) => Math.abs((p2.y - p1.y) * componentCounts[i] - (p2.x - p1.x) * v + p2.x * p1.y - p2.y * p1.x) / chordLen,
);
const elbowIdx = elbowDist.indexOf(d3.max(elbowDist));
const elbowN = componentCounts[elbowIdx];

// SVG mount
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// Scales: half-unit padding on the x domain keeps the scree bars off the axis edges
const x = d3
  .scaleLinear()
  .domain([d3.min(componentCounts) - 0.5, d3.max(componentCounts) + 0.5])
  .range([0, iw]);
const y = d3.scaleLinear().domain([0, 100]).range([ih, 0]);

// Gridlines (y only)
g.append("g")
  .call(d3.axisLeft(y).ticks(6).tickSize(-iw).tickFormat(""))
  .call((sel) => sel.select(".domain").remove())
  .selectAll("line")
  .attr("stroke", t.grid);

// Individual variance (scree) bars: muted secondary encoding
const barWidth = Math.min(28, (iw / nComponents) * 0.55);
const barOpacity = window.ANYPLOT_THEME === "dark" ? 0.4 : 0.25;
g.selectAll("rect.scree")
  .data(rows)
  .join("rect")
  .attr("class", "scree")
  .attr("x", (d) => x(d[N_COMPONENTS]) - barWidth / 2)
  .attr("y", (d) => y(d[VARIANCE_RATIO] * 100))
  .attr("width", barWidth)
  .attr("height", (d) => ih - y(d[VARIANCE_RATIO] * 100))
  .attr("fill", t.inkSoft)
  .attr("opacity", barOpacity);

// Threshold reference lines; the label folds in the crossing count
thresholds.forEach((pct) => {
  const crossN = crossings.find((c) => c.pct === pct).n;
  g.append("line")
    .attr("x1", 0)
    .attr("x2", iw)
    .attr("y1", y(pct))
    .attr("y2", y(pct))
    .attr("stroke", t.amber)
    .attr("stroke-width", 2)
    .attr("stroke-dasharray", "8,6");
  g.append("text")
    .attr("x", iw - 6)
    .attr("y", y(pct) - 8)
    .attr("text-anchor", "end")
    .attr("fill", t.inkSoft)
    .style("font-size", "14px")
    .style("font-weight", "600")
    .text(`${pct}% threshold (n=${crossN})`);
});

// Cumulative variance line
const line = d3
  .line()
  .x((d, i) => x(componentCounts[i]))
  .y((d) => y(d));

g.append("path")
  .datum(cumulativeRatio)
  .attr("fill", "none")
  .attr("stroke", t.palette[0])
  .attr("stroke-width", 3.5)
  .attr("d", line);

// Markers at each component count
g.selectAll("circle.point")
  .data(cumulativeRatio)
  .join("circle")
  .attr("class", "point")
  .attr("cx", (d, i) => x(componentCounts[i]))
  .attr("cy", (d) => y(d))
  .attr("r", 6)
  .attr("fill", t.palette[0])
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 1.5);

// Threshold-crossing ring callouts
crossings.forEach(({ n }) => {
  g.append("circle")
    .attr("cx", x(n))
    .attr("cy", y(cumulativeRatio[componentCounts.indexOf(n)]))
    .attr("r", 10)
    .attr("fill", "none")
    .attr("stroke", t.ink)
    .attr("stroke-width", 2);
});

// Elbow annotation: a dashed ring on the curve's own marker, plus the label
g.append("circle")
  .attr("cx", x(elbowN))
  .attr("cy", y(cumulativeRatio[elbowIdx]))
  .attr("r", 15)
  .attr("fill", "none")
  .attr("stroke", t.ink)
  .attr("stroke-width", 2)
  .attr("stroke-dasharray", "4,3");
g.append("text")
  .attr("x", x(elbowN) + 16)
  .attr("y", y(cumulativeRatio[elbowIdx]) + 32)
  .attr("fill", t.inkSoft)
  .style("font-size", "14px")
  .style("font-style", "italic")
  .text(`elbow ≈ ${elbowN} components`);

// Legend (lower right, clear of the curve): names both encodings
const legend = g.append("g").attr("transform", `translate(${iw - 330},${ih * 0.55})`);
legend
  .append("rect")
  .attr("x", 0)
  .attr("y", -9)
  .attr("width", 28)
  .attr("height", 18)
  .attr("fill", t.inkSoft)
  .attr("opacity", barOpacity + 0.1);
legend
  .append("text")
  .attr("x", 40)
  .attr("y", 5)
  .attr("fill", t.inkSoft)
  .style("font-size", "16px")
  .text("Individual variance per component");
legend
  .append("line")
  .attr("x1", 0)
  .attr("x2", 28)
  .attr("y1", 36)
  .attr("y2", 36)
  .attr("stroke", t.palette[0])
  .attr("stroke-width", 3.5);
legend.append("circle").attr("cx", 14).attr("cy", 36).attr("r", 6).attr("fill", t.palette[0]);
legend
  .append("text")
  .attr("x", 40)
  .attr("y", 41)
  .attr("fill", t.inkSoft)
  .style("font-size", "16px")
  .text("Cumulative variance");

// Axes
const xTickStep = nComponents > 16 ? 2 : 1;
const xAxis = g
  .append("g")
  .attr("transform", `translate(0,${ih})`)
  .call(
    d3
      .axisBottom(x)
      .tickValues(componentCounts.filter((n) => n === 1 || n % xTickStep === 0))
      .tickFormat(d3.format("d")),
  );
const yAxis = g.append("g").call(d3.axisLeft(y).ticks(6).tickFormat((d) => `${d}%`));

for (const ax of [xAxis, yAxis]) {
  ax.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
  ax.selectAll("line").attr("stroke", t.grid);
  ax.select(".domain").attr("stroke", t.inkSoft);
}

// Axis labels
g.append("text")
  .attr("x", iw / 2)
  .attr("y", ih + 60)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "16px")
  .text(N_COMPONENTS);

g.append("text")
  .attr("transform", "rotate(-90)")
  .attr("x", -ih / 2)
  .attr("y", -86)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "16px")
  .text("Cumulative Explained Variance (%)");

// Title
const title = "Sensor Array PCA · line-pca-variance-cumulative · javascript · d3 · anyplot.ai";
const titleFontSize = Math.max(16, Math.round(22 * Math.min(1, 67 / title.length)));
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 50)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", `${titleFontSize}px`)
  .style("font-weight", "600")
  .text(title);
