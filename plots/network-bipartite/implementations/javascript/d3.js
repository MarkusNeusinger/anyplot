// anyplot.ai
// network-bipartite: Bipartite Network Graph
// Library: d3 7.9.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-05

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Columns: set these to your data's column names
const SOURCE = "Genes"; // role: source
const TARGET = "Diseases"; // role: target
const WEIGHT = "Association strength"; // role: weight

// Data: gene-disease associations, one record per edge (replace with your own records)
const data = [
  { [SOURCE]: "BRCA1", [TARGET]: "Breast Cancer", [WEIGHT]: 0.95 },
  { [SOURCE]: "BRCA1", [TARGET]: "Ovarian Cancer", [WEIGHT]: 0.85 },
  { [SOURCE]: "BRCA2", [TARGET]: "Breast Cancer", [WEIGHT]: 0.9 },
  { [SOURCE]: "BRCA2", [TARGET]: "Ovarian Cancer", [WEIGHT]: 0.75 },
  { [SOURCE]: "BRCA2", [TARGET]: "Pancreatic Cancer", [WEIGHT]: 0.35 },
  { [SOURCE]: "TP53", [TARGET]: "Breast Cancer", [WEIGHT]: 0.6 },
  { [SOURCE]: "TP53", [TARGET]: "Lung Cancer", [WEIGHT]: 0.7 },
  { [SOURCE]: "TP53", [TARGET]: "Colorectal Cancer", [WEIGHT]: 0.55 },
  { [SOURCE]: "TP53", [TARGET]: "Pancreatic Cancer", [WEIGHT]: 0.4 },
  { [SOURCE]: "TP53", [TARGET]: "Melanoma", [WEIGHT]: 0.4 },
  { [SOURCE]: "EGFR", [TARGET]: "Lung Cancer", [WEIGHT]: 0.9 },
  { [SOURCE]: "EGFR", [TARGET]: "Colorectal Cancer", [WEIGHT]: 0.35 },
  { [SOURCE]: "KRAS", [TARGET]: "Lung Cancer", [WEIGHT]: 0.65 },
  { [SOURCE]: "KRAS", [TARGET]: "Colorectal Cancer", [WEIGHT]: 0.85 },
  { [SOURCE]: "KRAS", [TARGET]: "Pancreatic Cancer", [WEIGHT]: 0.6 },
  { [SOURCE]: "MYC", [TARGET]: "Breast Cancer", [WEIGHT]: 0.5 },
  { [SOURCE]: "MYC", [TARGET]: "Lung Cancer", [WEIGHT]: 0.45 },
  { [SOURCE]: "MYC", [TARGET]: "Colorectal Cancer", [WEIGHT]: 0.4 },
  { [SOURCE]: "PTEN", [TARGET]: "Breast Cancer", [WEIGHT]: 0.55 },
  { [SOURCE]: "PTEN", [TARGET]: "Melanoma", [WEIGHT]: 0.5 },
  { [SOURCE]: "PTEN", [TARGET]: "Renal Cell Carcinoma", [WEIGHT]: 0.3 },
  { [SOURCE]: "APC", [TARGET]: "Colorectal Cancer", [WEIGHT]: 0.95 },
  { [SOURCE]: "VHL", [TARGET]: "Renal Cell Carcinoma", [WEIGHT]: 0.9 },
  { [SOURCE]: "RB1", [TARGET]: "Retinoblastoma", [WEIGHT]: 0.95 },
  { [SOURCE]: "RB1", [TARGET]: "Lung Cancer", [WEIGHT]: 0.3 },
  { [SOURCE]: "ATM", [TARGET]: "Breast Cancer", [WEIGHT]: 0.45 },
  { [SOURCE]: "CDKN2A", [TARGET]: "Melanoma", [WEIGHT]: 0.85 },
  { [SOURCE]: "CDKN2A", [TARGET]: "Lung Cancer", [WEIGHT]: 0.3 },
  { [SOURCE]: "MLH1", [TARGET]: "Lynch Syndrome", [WEIGHT]: 0.95 },
  { [SOURCE]: "MLH1", [TARGET]: "Colorectal Cancer", [WEIGHT]: 0.7 },
  { [SOURCE]: "APOE", [TARGET]: "Alzheimer's Disease", [WEIGHT]: 0.9 },
];

// Plot: reads only data and the constants above
// Node sets, in order of appearance, and each node's degree (edge count)
const genes = Array.from(new Set(data.map((d) => d[SOURCE])));
const diseases = Array.from(new Set(data.map((d) => d[TARGET])));
const degree = new Map([...genes, ...diseases].map((name) => [name, 0]));
for (const d of data) {
  degree.set(d[SOURCE], degree.get(d[SOURCE]) + 1);
  degree.set(d[TARGET], degree.get(d[TARGET]) + 1);
}

// --- Reduce edge crossings: barycenter reordering within each column --------
// Alternately sort each column by the mean position of its neighbors in the
// opposite column, converging toward fewer crossing edges.
function barycenterOrder(names, neighbors, oppositeIndex) {
  return [...names].sort((a, b) => {
    const na = neighbors.get(a);
    const nb = neighbors.get(b);
    const ba = na.length ? d3.mean(na, (n) => oppositeIndex.get(n)) : Infinity;
    const bb = nb.length ? d3.mean(nb, (n) => oppositeIndex.get(n)) : Infinity;
    return ba - bb;
  });
}
const geneNeighbors = new Map(genes.map((g) => [g, data.filter((d) => d[SOURCE] === g).map((d) => d[TARGET])]));
const diseaseNeighbors = new Map(diseases.map((n) => [n, data.filter((d) => d[TARGET] === n).map((d) => d[SOURCE])]));

let orderedGenes = genes;
let orderedDiseases = diseases;
for (let i = 0; i < 4; i++) {
  const diseaseIndex = new Map(orderedDiseases.map((name, idx) => [name, idx]));
  orderedGenes = barycenterOrder(orderedGenes, geneNeighbors, diseaseIndex);
  const geneIndex = new Map(orderedGenes.map((name, idx) => [name, idx]));
  orderedDiseases = barycenterOrder(orderedDiseases, diseaseNeighbors, geneIndex);
}

// --- Layout ------------------------------------------------------------------
const margin = { top: 135, right: 230, bottom: 140, left: 130 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;
const leftX = 0;
const rightX = iw;

function columnPositions(names) {
  const step = ih / (names.length + 1);
  return new Map(names.map((name, i) => [name, (i + 1) * step]));
}
const genesY = columnPositions(orderedGenes);
const diseasesY = columnPositions(orderedDiseases);

const maxDegree = d3.max([...degree.values()]);
const radius = d3.scaleSqrt().domain([1, maxDegree]).range([9, 26]);
const weightExtent = d3.extent(data, (d) => d[WEIGHT]);
const edgeWidth = d3.scaleLinear().domain(weightExtent).range([1.25, 6]);
const edgeOpacity = d3.scaleLinear().domain(weightExtent).range([0.32, 0.8]);

// --- SVG mount -----------------------------------------------------------
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// --- Edges: d3-shape horizontal links between the two columns ---------------
const linkGenerator = d3.linkHorizontal()
  .source((d) => [leftX, genesY.get(d[SOURCE])])
  .target((d) => [rightX, diseasesY.get(d[TARGET])]);

g.append("g")
  .selectAll("path")
  .data(data)
  .join("path")
  .attr("d", linkGenerator)
  .attr("fill", "none")
  .attr("stroke", t.inkSoft)
  .attr("stroke-width", (d) => edgeWidth(d[WEIGHT]))
  .attr("stroke-opacity", (d) => edgeOpacity(d[WEIGHT]));

// --- Nodes: genes (left column) --------------------------------------------
g.append("g")
  .selectAll("circle")
  .data(orderedGenes)
  .join("circle")
  .attr("cx", leftX)
  .attr("cy", (d) => genesY.get(d))
  .attr("r", (d) => radius(degree.get(d)))
  .attr("fill", t.palette[0])
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 2);

g.append("g")
  .selectAll("text")
  .data(orderedGenes)
  .join("text")
  .attr("x", (d) => leftX - radius(degree.get(d)) - 12)
  .attr("y", (d) => genesY.get(d))
  .attr("dy", "0.35em")
  .attr("text-anchor", "end")
  .attr("fill", t.inkSoft)
  .style("font-size", "15px")
  .text((d) => d);

// --- Nodes: diseases (right column) -----------------------------------------
g.append("g")
  .selectAll("circle")
  .data(orderedDiseases)
  .join("circle")
  .attr("cx", rightX)
  .attr("cy", (d) => diseasesY.get(d))
  .attr("r", (d) => radius(degree.get(d)))
  .attr("fill", t.palette[1])
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 2);

g.append("g")
  .selectAll("text")
  .data(orderedDiseases)
  .join("text")
  .attr("x", (d) => rightX + radius(degree.get(d)) + 12)
  .attr("y", (d) => diseasesY.get(d))
  .attr("dy", "0.35em")
  .attr("text-anchor", "start")
  .attr("fill", t.inkSoft)
  .style("font-size", "15px")
  .text((d) => d);

// --- Column headers double as the set-membership legend ---------------------
g.append("text")
  .attr("x", leftX)
  .attr("y", -30)
  .attr("text-anchor", "middle")
  .attr("fill", t.palette[0])
  .style("font-size", "18px")
  .style("font-weight", "600")
  .text(SOURCE);

g.append("text")
  .attr("x", rightX)
  .attr("y", -30)
  .attr("text-anchor", "middle")
  .attr("fill", t.palette[1])
  .style("font-size", "18px")
  .style("font-weight", "600")
  .text(TARGET);

// --- Legend: degree -> radius and weight -> width/opacity keys --------------
const legend = g.append("g").attr("transform", `translate(0,${ih + 55})`);

legend.append("text")
  .attr("x", 0)
  .attr("y", -16)
  .attr("fill", t.inkSoft)
  .style("font-size", "13px")
  .style("font-weight", "600")
  .text("Node size = degree");

let sx = 0;
for (const d of [1, maxDegree]) {
  const r = radius(d);
  legend.append("circle")
    .attr("cx", sx + r)
    .attr("cy", 10)
    .attr("r", r)
    .attr("fill", "none")
    .attr("stroke", t.inkSoft)
    .attr("stroke-width", 1.5);
  legend.append("text")
    .attr("x", sx + 2 * r + 10)
    .attr("y", 10)
    .attr("dy", "0.35em")
    .attr("fill", t.inkSoft)
    .style("font-size", "12px")
    .text(`degree ${d}`);
  sx += 2 * r + 10 + 85;
}

const weightX = sx + 55;
legend.append("text")
  .attr("x", weightX)
  .attr("y", -16)
  .attr("fill", t.inkSoft)
  .style("font-size", "13px")
  .style("font-weight", "600")
  .text(`Edge width/opacity = ${WEIGHT.toLowerCase()}`);

let wx = weightX;
for (const w of weightExtent) {
  legend.append("line")
    .attr("x1", wx)
    .attr("x2", wx + 40)
    .attr("y1", 10)
    .attr("y2", 10)
    .attr("stroke", t.inkSoft)
    .attr("stroke-width", edgeWidth(w))
    .attr("stroke-opacity", edgeOpacity(w));
  legend.append("text")
    .attr("x", wx + 50)
    .attr("y", 10)
    .attr("dy", "0.35em")
    .attr("fill", t.inkSoft)
    .style("font-size", "12px")
    .text(w.toFixed(2));
  wx += 110;
}

// --- Title + subtitle --------------------------------------------------------
svg.append("text")
  .attr("x", width / 2)
  .attr("y", 52)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "26px")
  .style("font-weight", "600")
  .text("network-bipartite · javascript · d3 · anyplot.ai");

svg.append("text")
  .attr("x", width / 2)
  .attr("y", 84)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "16px")
  .text("Node size ∝ degree · edge width & opacity ∝ association strength");
