// anyplot.ai
// biplot-pca: PCA Biplot with Scores and Loading Vectors
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Constants
// Cyclic Jacobi eigenvalue algorithm for the symmetric correlation matrix
function jacobiEigen(matrix) {
  const dim = matrix.length;
  const a = matrix.map((row) => row.slice());
  const v = Array.from({ length: dim }, (_, i) => Array.from({ length: dim }, (_, j) => (i === j ? 1 : 0)));
  for (let sweep = 0; sweep < 100; sweep++) {
    let offDiag = 0;
    for (let i = 0; i < dim; i++) for (let j = i + 1; j < dim; j++) offDiag += a[i][j] * a[i][j];
    if (offDiag < 1e-12) break;
    for (let pi = 0; pi < dim; pi++) {
      for (let qi = pi + 1; qi < dim; qi++) {
        if (Math.abs(a[pi][qi]) < 1e-14) continue;
        const theta = (a[qi][qi] - a[pi][pi]) / (2 * a[pi][qi]);
        const tt = Math.sign(theta || 1) / (Math.abs(theta) + Math.sqrt(theta * theta + 1));
        const c = 1 / Math.sqrt(tt * tt + 1);
        const s = tt * c;
        const app = a[pi][pi];
        const aqq = a[qi][qi];
        const apq = a[pi][qi];
        a[pi][pi] = c * c * app - 2 * s * c * apq + s * s * aqq;
        a[qi][qi] = s * s * app + 2 * s * c * apq + c * c * aqq;
        a[pi][qi] = 0;
        a[qi][pi] = 0;
        for (let i = 0; i < dim; i++) {
          if (i === pi || i === qi) continue;
          const aip = a[i][pi];
          const aiq = a[i][qi];
          a[i][pi] = c * aip - s * aiq;
          a[pi][i] = a[i][pi];
          a[i][qi] = s * aip + c * aiq;
          a[qi][i] = a[i][qi];
        }
        for (let i = 0; i < dim; i++) {
          const vip = v[i][pi];
          const viq = v[i][qi];
          v[i][pi] = c * vip - s * viq;
          v[i][qi] = s * vip + c * viq;
        }
      }
    }
  }
  return { eigenvalues: Array.from({ length: dim }, (_, i) => a[i][i]), eigenvectors: v };
}

// Columns: set these to your data's column names
const FEATURES = ["Sepal Length", "Petal Length", "Petal Width", "Sepal Width", "Leaf Area", "Stem Height"]; // role: feature_
const GROUP = "Growth habit"; // role: labels

// Data: replace this block with your own records, one object per row
function lcg(seed) {
  let state = seed >>> 0;
  return () => {
    state = (state * 1664525 + 1013904223) >>> 0;
    return state / 4294967296;
  };
}
const rand = lcg(42);
function gaussian() {
  let u1 = 0;
  while (u1 === 0) u1 = rand();
  const u2 = rand();
  return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
}
// Each feature loads on two latent factors (size, shape) at its own angle,
// so the six loading arrows fan out around the circle instead of bunching up.
const featureSpecs = [
  { mean: 5.0, spread: 0.7, angleDeg: 10 },
  { mean: 3.5, spread: 0.9, angleDeg: 55 },
  { mean: 1.2, spread: 0.35, angleDeg: 95 },
  { mean: 3.0, spread: 0.4, angleDeg: 150 },
  { mean: 15, spread: 3.5, angleDeg: 205 },
  { mean: 40, spread: 7, angleDeg: 320 },
];
const groupSpecs = [
  { name: "Compact", sizeMean: -1.3 },
  { name: "Standard", sizeMean: 0 },
  { name: "Vigorous", sizeMean: 1.3 },
];
const data = groupSpecs.flatMap((grp) =>
  Array.from({ length: 30 }, () => {
    const size = grp.sizeMean + gaussian() * 0.5;
    const shape = gaussian() * 0.5;
    const row = { [GROUP]: grp.name };
    featureSpecs.forEach((f, j) => {
      const angleRad = (f.angleDeg * Math.PI) / 180;
      const signal = Math.cos(angleRad) * size + Math.sin(angleRad) * shape;
      row[FEATURES[j]] = f.mean + f.spread * 0.9 * signal + gaussian() * f.spread * 0.45;
    });
    return row;
  })
);

// Plot: standardize columns, then PCA on the correlation matrix
const rows = data.filter((d) => FEATURES.every((f) => d[f] != null));
const n = rows.length;
const p = FEATURES.length;
const groups = Array.from(new Set(rows.map((d) => d[GROUP])));

const means = FEATURES.map((f) => d3.mean(rows, (d) => d[f]));
const stds = FEATURES.map((f) => d3.deviation(rows, (d) => d[f]) || 1);
const standardized = rows.map((d) => FEATURES.map((f, j) => (d[f] - means[j]) / stds[j]));

const corr = Array.from({ length: p }, (_, a) =>
  Array.from({ length: p }, (_, b) => d3.sum(standardized, (r) => r[a] * r[b]) / (n - 1))
);

const { eigenvalues, eigenvectors } = jacobiEigen(corr);
const order = eigenvalues.map((_, idx) => idx).sort((a, b) => eigenvalues[b] - eigenvalues[a]);
const [pc1Idx, pc2Idx] = order;
const totalVariance = d3.sum(eigenvalues);
const pc1Pct = (eigenvalues[pc1Idx] / totalVariance) * 100;
const pc2Pct = (eigenvalues[pc2Idx] / totalVariance) * 100;

const scores = rows.map((d, i) => ({
  group: d[GROUP],
  pc1: d3.sum(FEATURES, (_, j) => standardized[i][j] * eigenvectors[j][pc1Idx]),
  pc2: d3.sum(FEATURES, (_, j) => standardized[i][j] * eigenvectors[j][pc2Idx]),
}));

// Correlation-biplot loadings: variable-PC correlation, magnitude <= 1
const loadings = FEATURES.map((name, j) => ({
  name,
  pc1: eigenvectors[j][pc1Idx] * Math.sqrt(eigenvalues[pc1Idx]),
  pc2: eigenvectors[j][pc2Idx] * Math.sqrt(eigenvalues[pc2Idx]),
}));

// The feature most correlated with PC1 best explains the group separation
// along that axis, so it gets the visual emphasis.
const topDriver = loadings.reduce((best, d) => (Math.abs(d.pc1) > Math.abs(best.pc1) ? d : best), loadings[0]);

const maxScoreRadius = d3.max(scores, (d) => Math.hypot(d.pc1, d.pc2));
const arrowScale = 0.85 * maxScoreRadius;
const LABEL_PUSH = 1.1;
// Domain: every score, the unit circle and the label anchors, centered per axis at one common scale
const xs = [...scores.map((d) => d.pc1), ...loadings.map((d) => d.pc1 * arrowScale * LABEL_PUSH), -arrowScale, arrowScale];
const ys = [...scores.map((d) => d.pc2), ...loadings.map((d) => d.pc2 * arrowScale * LABEL_PUSH), -arrowScale, arrowScale];
const [xLo, xHi] = d3.extent(xs);
const [yLo, yHi] = d3.extent(ys);
const xPad = 0.7; // room for the label text beside its anchor
const yPad = 0.25;
const xDomain = [xLo - xPad, xHi + xPad];
const yDomain = [yLo - yPad, yHi + yPad];

// Layout: equal-aspect plot area (same pixels per unit on both axes) so loading-vector angles read true
const margin = { top: 150, right: 230, bottom: 110, left: 130 };
const availW = width - margin.left - margin.right;
const availH = height - margin.top - margin.bottom;
const pxPerUnit = Math.min(availW / (xDomain[1] - xDomain[0]), availH / (yDomain[1] - yDomain[0]));
const plotW = pxPerUnit * (xDomain[1] - xDomain[0]);
const plotH = pxPerUnit * (yDomain[1] - yDomain[0]);
const xOffset = margin.left + (availW - plotW) / 2;
const yOffset = margin.top + (availH - plotH) / 2;

const x = d3.scaleLinear().domain(xDomain).range([xOffset, xOffset + plotW]);
const y = d3.scaleLinear().domain(yDomain).range([yOffset + plotH, yOffset]);
const color = d3.scaleOrdinal().domain(groups).range(t.palette);

// SVG mount
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);

svg
  .append("defs")
  .append("marker")
  .attr("id", "loading-arrowhead")
  .attr("viewBox", "0 0 10 10")
  .attr("refX", 8)
  .attr("refY", 5)
  .attr("markerWidth", 7)
  .attr("markerHeight", 7)
  .attr("orient", "auto-start-reverse")
  .append("path")
  .attr("d", "M 0 0 L 10 5 L 0 10 z")
  .attr("fill", t.ink);

// Unit circle: reference for correlation-loading magnitude
svg
  .append("circle")
  .attr("cx", x(0))
  .attr("cy", y(0))
  .attr("r", x(arrowScale) - x(0))
  .attr("fill", "none")
  .attr("stroke", t.grid)
  .attr("stroke-width", 1.5)
  .attr("stroke-dasharray", "6,5");

// Axes
const xAxisG = svg.append("g").attr("transform", `translate(0,${yOffset + plotH})`).call(d3.axisBottom(x).ticks(6));
const yAxisG = svg.append("g").attr("transform", `translate(${xOffset},0)`).call(d3.axisLeft(y).ticks(6));
for (const axisG of [xAxisG, yAxisG]) {
  axisG.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
  axisG.selectAll("line").attr("stroke", t.grid);
  axisG.select(".domain").attr("stroke", t.inkSoft);
}

svg
  .append("text")
  .attr("x", xOffset + plotW / 2)
  .attr("y", yOffset + plotH + 70)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "17px")
  .text(`PC1 (${pc1Pct.toFixed(1)}%)`);

svg
  .append("text")
  .attr("transform", `translate(${xOffset - 80},${yOffset + plotH / 2}) rotate(-90)`)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "17px")
  .text(`PC2 (${pc2Pct.toFixed(1)}%)`);

// Observation scores (drawn first so loading arrows/labels stay on top)
svg
  .selectAll(".score-point")
  .data(scores)
  .join("circle")
  .attr("cx", (d) => x(d.pc1))
  .attr("cy", (d) => y(d.pc2))
  .attr("r", 6)
  .attr("fill", (d) => color(d.group))
  .attr("fill-opacity", 0.65)
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 1);

// Loading arrows + labels
svg
  .selectAll(".loading-arrow")
  .data(loadings)
  .join("line")
  .attr("x1", x(0))
  .attr("y1", y(0))
  .attr("x2", (d) => x(d.pc1 * arrowScale))
  .attr("y2", (d) => y(d.pc2 * arrowScale))
  .attr("stroke", t.ink)
  .attr("stroke-width", (d) => (d.name === topDriver.name ? 3.5 : 2.5))
  .attr("marker-end", "url(#loading-arrowhead)");

svg
  .selectAll(".loading-label")
  .data(loadings)
  .join("text")
  .attr("x", (d) => x(d.pc1 * arrowScale * LABEL_PUSH))
  .attr("y", (d) => y(d.pc2 * arrowScale * LABEL_PUSH))
  .attr("text-anchor", (d) => (d.pc1 >= 0 ? "start" : "end"))
  .attr("dominant-baseline", (d) => (d.pc2 >= 0 ? "auto" : "hanging"))
  .attr("fill", t.ink)
  .style("font-size", (d) => (d.name === topDriver.name ? "17px" : "15px"))
  .style("font-weight", (d) => (d.name === topDriver.name ? "700" : "600"))
  .style("paint-order", "stroke")
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 6.5)
  .text((d) => d.name);

// Legend
const legendX = xOffset + plotW + 70;
const legendY = yOffset + plotH / 2 - (groups.length * 44) / 2;
svg
  .append("text")
  .attr("x", legendX)
  .attr("y", legendY - 22)
  .attr("fill", t.inkSoft)
  .style("font-size", "14px")
  .style("font-weight", "600")
  .text(GROUP);
groups.forEach((grp, i) => {
  const rowY = legendY + i * 44;
  svg.append("rect").attr("x", legendX).attr("y", rowY).attr("width", 22).attr("height", 22).attr("fill", color(grp));
  svg
    .append("text")
    .attr("x", legendX + 32)
    .attr("y", rowY + 16)
    .attr("fill", t.ink)
    .style("font-size", "16px")
    .text(grp);
});

// Title
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 60)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "26px")
  .style("font-weight", "600")
  .text("biplot-pca · javascript · d3 · anyplot.ai");

// Subtitle: names the strongest driver of the PC1 separation seen in the scores
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 92)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "15px")
  .style("font-style", "italic")
  .text(`${topDriver.name} loads most strongly on PC1 — the axis separating ${GROUP.toLowerCase()} groups`);
