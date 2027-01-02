// anyplot.ai
// contour-decision-boundary: Decision Boundary Classifier Visualization
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-16

//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Columns: set these to your data's column names
const X1 = "Vibration Amplitude (mm/s)"; // role: X1
const X2 = "Temperature Deviation (°C)"; // role: X2
const CLASS = "Inspection result"; // role: y

// Data: replace this block with your own records, one object per row
// Two interleaving crescent-shaped clusters (classic nonlinear separation),
// rescaled onto realistic inspection measurements from two batches of parts.
// A tiny fixed-seed LCG stands in for a seeded RNG (the browser has none).
function makeLcg(seed) {
  let state = seed >>> 0;
  return () => {
    state = (state * 1664525 + 1013904223) >>> 0;
    return state / 4294967296;
  };
}
const rand = makeLcg(42);
const gaussian = () => {
  const u1 = Math.max(rand(), 1e-9);
  const u2 = rand();
  return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
};
const PER_CLASS = 125;
const NOISE = 0.22;
const data = [["Pass", 0], ["Fail", 1]].flatMap(([name, flip]) =>
  Array.from({ length: PER_CLASS }, (_, i) => {
    const angle = (Math.PI * i) / (PER_CLASS - 1);
    return {
      [X1]: (flip + (flip ? -1 : 1) * Math.cos(angle) + gaussian() * NOISE) * 3.4 + 6.2,
      // Failing parts run warmer (and vibrate harder); passing parts stay near zero deviation.
      [X2]: 3.0 - (0.5 * flip + (flip ? -1 : 1) * Math.sin(angle) + gaussian() * NOISE) * 4.6,
      [CLASS]: name,
    };
  }),
);

// Plot: reads only data and the constants above
const margin = { top: 150, right: 90, bottom: 110, left: 130 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

const classes = Array.from(new Set(data.map((d) => d[CLASS])));
// First class takes the brand green; the second takes the semantic red.
const classColors = classes.map((_, i) => t.palette[i === 0 ? 0 : 4]);

// --- Distance-weighted k-NN classifier (standardized feature space, k=15) ----
const K = 15;
// Rows missing a feature cannot be placed or classified; they are left out.
const rows = data.filter((d) => d[X1] != null && d[X2] != null);
const mean1 = d3.mean(rows, (d) => d[X1]);
const mean2 = d3.mean(rows, (d) => d[X2]);
const std1 = d3.deviation(rows, (d) => d[X1]);
const std2 = d3.deviation(rows, (d) => d[X2]);
const trainZ = rows.map((d) => ({
  zx: (d[X1] - mean1) / std1,
  zy: (d[X2] - mean2) / std2,
  cls: classes.indexOf(d[CLASS]),
}));

// Weighted vote share of the second class among the k nearest neighbors. Each
// neighbor counts 1 - d / d(k+1), so nearer ones count more and the weight falls
// to zero at the edge of the neighborhood: the field is continuous, which lets
// marching squares trace a smooth boundary (0 = all first class, 1 = all second).
function knnSecondFraction(zx, zy) {
  const dists = trainZ.map((p) => [Math.hypot(zx - p.zx, zy - p.zy), p.cls]);
  dists.sort((a, b) => a[0] - b[0]);
  const reach = dists[K][0];
  let second = 0;
  let total = 0;
  for (let i = 0; i < K; i++) {
    const w = 1 - dists[i][0] / reach;
    total += w;
    if (dists[i][1] === 1) second += w;
  }
  return total > 0 ? second / total : 0.5;
}

// A point is misclassified when the region it lies on belongs to the other class.
const trainWithPred = rows.map((d, i) => {
  const pred = knnSecondFraction(trainZ[i].zx, trainZ[i].zy) > 0.5 ? 1 : 0;
  return { ...d, cls: trainZ[i].cls, correct: pred === trainZ[i].cls };
});

// --- Scales -------------------------------------------------------------
const x1Pad = (d3.max(rows, (d) => d[X1]) - d3.min(rows, (d) => d[X1])) * 0.12;
const x2Pad = (d3.max(rows, (d) => d[X2]) - d3.min(rows, (d) => d[X2])) * 0.12;
const x = d3
  .scaleLinear()
  .domain([d3.min(rows, (d) => d[X1]) - x1Pad, d3.max(rows, (d) => d[X1]) + x1Pad])
  .range([0, iw]);
const y = d3
  .scaleLinear()
  .domain([d3.min(rows, (d) => d[X2]) - x2Pad, d3.max(rows, (d) => d[X2]) + x2Pad])
  .range([ih, 0]);

// --- Decision regions: marching-squares contour of the classifier field ----
// Sample a dense grid (edge-to-edge) of the continuous vote-share field, then
// let d3.contours() trace a smooth boundary per class instead of a raster mesh.
const GRID = 200;
const cellW = iw / (GRID - 1);
const cellH = ih / (GRID - 1);

const secondField = new Float64Array(GRID * GRID);
for (let row = 0; row < GRID; row++) {
  const zy = (y.invert(row * cellH) - mean2) / std2;
  for (let col = 0; col < GRID; col++) {
    const zx = (x.invert(col * cellW) - mean1) / std1;
    secondField[row * GRID + col] = knnSecondFraction(zx, zy);
  }
}
const firstField = secondField.map((v) => 1 - v);

const contourGen = d3.contours().size([GRID, GRID]);
const regionGeos = [contourGen.contour(firstField, 0.5), contourGen.contour(secondField, 0.5)];

// d3.contours puts sample (col, row) at grid coordinate (col + 0.5, row + 0.5),
// so shift back by half a cell and clamp: the fill ends exactly on the axis frame.
const gridToPixel = d3.geoTransform({
  point(gx, gy) {
    const px = Math.min(iw, Math.max(0, (gx - 0.5) * cellW));
    const py = Math.min(ih, Math.max(0, (gy - 0.5) * cellH));
    this.stream.point(px, py);
  },
});
const contourPath = d3.geoPath(gridToPixel);

// A distinct marker shape for the second class (in addition to color) so
// class is never signaled by color alone.
const squareSymbol = d3.symbol().type(d3.symbolSquare).size(190);

// --- SVG mount ----------------------------------------------------------
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// Decision regions (drawn first, everything else layers on top)
const regionsG = g.append("g");
regionGeos.forEach((geo, i) => {
  regionsG
    .append("path")
    .datum(geo)
    .attr("d", contourPath)
    .attr("fill", classColors[i])
    .attr("stroke", "none")
    .attr("opacity", 0.22);
});

// --- Axes -----------------------------------------------------------------
const xAxis = g
  .append("g")
  .attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(x).ticks(8));
const yAxis = g.append("g").call(d3.axisLeft(y).ticks(8));
for (const ax of [xAxis, yAxis]) {
  ax.selectAll("text").attr("fill", t.inkSoft).style("font-size", "15px");
  ax.selectAll("line").attr("stroke", t.grid);
  ax.select(".domain").attr("stroke", t.inkSoft);
}

g.append("text")
  .attr("x", iw / 2)
  .attr("y", ih + 64)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "18px")
  .text(X1);

g.append("text")
  .attr("transform", "rotate(-90)")
  .attr("x", -ih / 2)
  .attr("y", -96)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "18px")
  .text(X2);

// --- Training points: first class = filled circle, second = filled square
// (shape carries the class distinction alongside color); misclassified points
// also get an ink ring ------------------------------------------------------
const pointsG = g.append("g");
pointsG
  .selectAll("circle.sample")
  .data(trainWithPred.filter((d) => d.cls === 0))
  .join("circle")
  .attr("class", "sample")
  .attr("cx", (d) => x(d[X1]))
  .attr("cy", (d) => y(d[X2]))
  .attr("r", 8)
  .attr("fill", classColors[0])
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 1.5)
  .append("title")
  .text((d) => `${d[CLASS]}${d.correct ? "" : " (misclassified)"}: ${d3.format(".1f")(d[X1])} mm/s, ${d3.format(".1f")(d[X2])} °C`);

pointsG
  .selectAll("path.sample")
  .data(trainWithPred.filter((d) => d.cls === 1))
  .join("path")
  .attr("class", "sample")
  .attr("d", squareSymbol())
  .attr("transform", (d) => `translate(${x(d[X1])},${y(d[X2])})`)
  .attr("fill", classColors[1])
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 1.5)
  .append("title")
  .text((d) => `${d[CLASS]}${d.correct ? "" : " (misclassified)"}: ${d3.format(".1f")(d[X1])} mm/s, ${d3.format(".1f")(d[X2])} °C`);

pointsG
  .selectAll("circle.flag")
  .data(trainWithPred.filter((d) => !d.correct))
  .join("circle")
  .attr("class", "flag")
  .attr("cx", (d) => x(d[X1]))
  .attr("cy", (d) => y(d[X2]))
  .attr("r", 12.5)
  .attr("fill", "none")
  .attr("stroke", t.ink)
  .attr("stroke-width", 2);

// --- Legend (centered from its measured width) ------------------------------
const legend = svg.append("g");
const legendItems = [
  { label: classes[0], color: classColors[0], shape: "dot" },
  { label: classes[1], color: classColors[1], shape: "square" },
  { label: "Misclassified", color: t.ink, shape: "ring" },
];
let lx = 0;
for (const item of legendItems) {
  const entry = legend.append("g").attr("transform", `translate(${lx},0)`);
  if (item.shape === "dot") {
    entry.append("circle").attr("r", 9).attr("fill", item.color);
  } else if (item.shape === "square") {
    entry.append("path").attr("d", squareSymbol()).attr("fill", item.color);
  } else {
    entry.append("circle").attr("r", 9).attr("fill", "none").attr("stroke", item.color).attr("stroke-width", 2);
  }
  const label = entry
    .append("text")
    .attr("x", 18)
    .attr("y", 5)
    .attr("fill", t.inkSoft)
    .style("font-size", "16px")
    .text(item.label);
  lx += 18 + label.node().getComputedTextLength() + 38;
}
// Row spans from the first glyph's left edge (-9) to the last label's end.
const legendWidth = lx - 38 + 9;
legend.attr("transform", `translate(${(width - legendWidth) / 2 + 9},102)`);

// --- Title ------------------------------------------------------------------
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 54)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "26px")
  .style("font-weight", "600")
  .text("contour-decision-boundary · javascript · d3 · anyplot.ai");
