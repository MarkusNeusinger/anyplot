// anyplot.ai
// contour-decision-boundary: Decision Boundary Classifier Visualization
// Library: d3 7.9.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-04

//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 150, right: 90, bottom: 110, left: 130 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Constants
const K = 5; // neighbors voting in the k-NN classifier
const GRID = 100; // mesh resolution of the decision regions (GRID x GRID)

// Columns: set these to your data's column names
const X1 = "Vibration Amplitude (mm/s)"; // role: X1
const X2 = "Temperature Deviation (°C)"; // role: X2
const LABEL = "Inspection result"; // role: y

// Data: replace this block with your own records, one object per row
// (for example rows parsed from a CSV with the three columns above)
const data = (() => {
  // A tiny fixed-seed LCG stands in for a seeded RNG (the browser has none).
  let state = 42;
  const rand = () => {
    state = (state * 1664525 + 1013904223) >>> 0;
    return state / 4294967296;
  };
  const gaussian = () => {
    const u1 = Math.max(rand(), 1e-9);
    const u2 = rand();
    return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
  };
  // Two crescent-shaped clusters (classic nonlinear separation) rescaled onto
  // inspection measurements from two batches of manufactured parts.
  const perClass = 125;
  const noise = 0.22;
  const rows = [];
  for (let i = 0; i < perClass; i++) {
    const angle = (Math.PI * i) / (perClass - 1);
    rows.push({
      [X1]: (Math.cos(angle) + gaussian() * noise) * 3.4 + 6.2,
      [X2]: (Math.sin(angle) + gaussian() * noise) * 4.6 + 3.0,
      [LABEL]: "Pass",
    });
  }
  for (let i = 0; i < perClass; i++) {
    const angle = (Math.PI * i) / (perClass - 1);
    rows.push({
      [X1]: (1 - Math.cos(angle) + gaussian() * noise) * 3.4 + 6.2,
      [X2]: (1 - Math.sin(angle) - 0.5 + gaussian() * noise) * 4.6 + 3.0,
      [LABEL]: "Fail",
    });
  }
  return rows;
})();

// Plot: reads only data and the constants above
const classes = Array.from(new Set(data.map((d) => d[LABEL])));
// Imprint positions: brand green first, semantic red second, then the canonical order
const classColors = classes.map((_, i) => t.palette[[0, 4, 1, 2, 3, 5, 6, 7][i % 8]]);
const classSymbols = [d3.symbolCircle, d3.symbolSquare, d3.symbolTriangle, d3.symbolDiamond, d3.symbolCross, d3.symbolStar, d3.symbolWye];
const classIdx = new Map(classes.map((c, i) => [c, i]));
const points = data
  .filter((d) => d[X1] != null && d[X2] != null && d[LABEL] != null)
  .map((d) => ({ x1: d[X1], x2: d[X2], label: classIdx.get(d[LABEL]) }));

// --- k-NN classifier (standardized feature space) ---------------------------
const mean1 = d3.mean(points, (d) => d.x1);
const mean2 = d3.mean(points, (d) => d.x2);
const std1 = d3.deviation(points, (d) => d.x1);
const std2 = d3.deviation(points, (d) => d.x2);
const trainZ = points.map((d) => ({ zx: (d.x1 - mean1) / std1, zy: (d.x2 - mean2) / std2, label: d.label }));

// Share of the k nearest neighbors in each class: a continuous field per class
// suitable for marching-squares contouring (1 = unanimous vote for that class).
function knnVotes(zx, zy, excludeIdx) {
  const dists = [];
  for (let i = 0; i < trainZ.length; i++) {
    if (i === excludeIdx) continue;
    const dx = zx - trainZ[i].zx;
    const dy = zy - trainZ[i].zy;
    dists.push([dx * dx + dy * dy, trainZ[i].label]);
  }
  dists.sort((a, b) => a[0] - b[0]);
  const votes = new Array(classes.length).fill(0);
  for (let i = 0; i < Math.min(K, dists.length); i++) votes[dists[i][1]] += 1 / K;
  return votes;
}

// Leave-one-out prediction flags which training points the classifier misses.
const trainWithPred = points.map((d, i) => {
  const votes = knnVotes(trainZ[i].zx, trainZ[i].zy, i);
  return { ...d, correct: votes.indexOf(d3.max(votes)) === d.label };
});

// --- Scales -------------------------------------------------------------
const x1Pad = (d3.max(points, (d) => d.x1) - d3.min(points, (d) => d.x1)) * 0.12;
const x2Pad = (d3.max(points, (d) => d.x2) - d3.min(points, (d) => d.x2)) * 0.12;
const x = d3
  .scaleLinear()
  .domain([d3.min(points, (d) => d.x1) - x1Pad, d3.max(points, (d) => d.x1) + x1Pad])
  .range([0, iw]);
const y = d3
  .scaleLinear()
  .domain([d3.min(points, (d) => d.x2) - x2Pad, d3.max(points, (d) => d.x2) + x2Pad])
  .range([ih, 0]);

// --- Decision regions: marching-squares contour of each class's vote field --
// Sample a dense grid (edge-to-edge, so the contoured fill reaches the plot
// borders), then let d3.contours() trace a smooth boundary per class.
const cellW = iw / (GRID - 1);
const cellH = ih / (GRID - 1);
const fields = classes.map(() => new Float64Array(GRID * GRID));
for (let row = 0; row < GRID; row++) {
  const zy = (y.invert(row * cellH) - mean2) / std2;
  for (let col = 0; col < GRID; col++) {
    const zx = (x.invert(col * cellW) - mean1) / std1;
    const votes = knnVotes(zx, zy, -1);
    // The winning class gets its vote share, the others zero, so each field's
    // 0.5 level is the class's own decision region (ties go to the first class).
    const winner = votes.indexOf(d3.max(votes));
    for (let c = 0; c < classes.length; c++) fields[c][row * GRID + col] = c === winner ? 1 : 0;
  }
}
const contourGen = d3.contours().size([GRID, GRID]);
const regionGeos = fields.map((f) => contourGen.contour(f, 0.5));

// Grid-index space -> plot-pixel space (grid samples are cellW/cellH apart).
const gridToPixel = d3.geoTransform({
  point(gx, gy) {
    this.stream.point(gx * cellW, gy * cellH);
  },
});
const contourPath = d3.geoPath(gridToPixel);

// A distinct marker shape per class (in addition to color) so class is never
// signaled by color alone.
const symbolFor = (c) => d3.symbol().type(classSymbols[c % classSymbols.length]).size(c === 0 ? 200 : 190);

// --- SVG mount ----------------------------------------------------------
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// Decision regions (drawn first, everything else layers on top)
g.append("g")
  .selectAll("path")
  .data(regionGeos)
  .join("path")
  .attr("d", contourPath)
  .attr("fill", (_, c) => classColors[c])
  .attr("stroke", "none")
  .attr("opacity", 0.22);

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

// --- Training points: one marker shape per class; misclassified points also
// get an ink ring -------------------------------------------------------
const pointsG = g.append("g");
pointsG
  .selectAll("path.sample")
  .data(trainWithPred)
  .join("path")
  .attr("class", "sample")
  .attr("d", (d) => symbolFor(d.label)())
  .attr("transform", (d) => `translate(${x(d.x1)},${y(d.x2)})`)
  .attr("fill", (d) => classColors[d.label])
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 1.5);

pointsG
  .selectAll("circle.flag")
  .data(trainWithPred.filter((d) => !d.correct))
  .join("circle")
  .attr("class", "flag")
  .attr("cx", (d) => x(d.x1))
  .attr("cy", (d) => y(d.x2))
  .attr("r", 12.5)
  .attr("fill", "none")
  .attr("stroke", t.ink)
  .attr("stroke-width", 2);

// --- Legend ---------------------------------------------------------------
const legendItems = [
  ...classes.map((c, i) => ({ label: c, color: classColors[i], cls: i })),
  { label: "Misclassified", color: t.ink, cls: null },
];
const legend = svg.append("g");
let lx = 0;
for (const item of legendItems) {
  const entry = legend.append("g").attr("transform", `translate(${lx},0)`);
  if (item.cls !== null) {
    entry.append("path").attr("d", symbolFor(item.cls)()).attr("fill", item.color);
  } else {
    entry.append("circle").attr("r", 9).attr("fill", "none").attr("stroke", item.color).attr("stroke-width", 2);
  }
  const label = entry.append("text").attr("x", 18).attr("y", 5).attr("fill", t.inkSoft).style("font-size", "16px").text(item.label);
  lx += 18 + label.node().getComputedTextLength() + 38;
}
// Center the finished legend row under the title
legend.attr("transform", `translate(${(width - (lx - 38 + 9)) / 2 + 9},102)`);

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
