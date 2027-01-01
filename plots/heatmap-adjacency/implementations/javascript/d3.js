// anyplot.ai
// heatmap-adjacency: Network Adjacency Matrix Heatmap
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Columns: set these to your data's column names
const SOURCE = "Source"; // role: source
const TARGET = "Target"; // role: target
const WEIGHT = "Collaboration strength"; // role: weight

// Data: replace this block with your own records, one row per edge (undirected,
// listed once; the plot fills both triangles). Workplace collaboration network,
// grouped by department.
const data = (() => {
  const edges = [];
  let seed = 42;
  const rand = () => {
    seed = (seed * 1664525 + 1013904223) % 4294967296;
    return seed / 4294967296;
  };
  const sizes = { Product: 8, Engineering: 14, Marketing: 9, Sales: 9 };
  const people = Object.entries(sizes).flatMap(([group, size]) =>
    Array.from({ length: size }, (_, k) => ({ name: `${group} ${String(k + 1).padStart(2, "0")}`, group })),
  );
  for (let i = 0; i < people.length; i++) {
    for (let j = i + 1; j < people.length; j++) {
      const sameGroup = people[i].group === people[j].group;
      let weight = null;
      if (sameGroup) {
        if (rand() < 0.72) weight = 0.35 + rand() * 0.6;
      } else if (rand() < 0.05) {
        weight = 0.1 + rand() * 0.3;
      }
      if (weight !== null) {
        edges.push({
          [SOURCE]: people[i].name,
          [TARGET]: people[j].name,
          [WEIGHT]: weight,
        });
      }
    }
  }
  return edges;
})();

// Plot: nodes ordered by group (order of appearance), then by name, so the
// block-diagonal structure is visible without a reordering step.
const groupOf = new Map();
// A node's department is its name without the trailing number.
data.forEach((d) => {
  for (const name of [d[SOURCE], d[TARGET]]) groupOf.set(name, String(name).replace(/ \d+$/, ""));
});
const groupNames = [...new Set(groupOf.values())];
const nodeNames = [...groupOf.keys()].sort(
  (a, b) => groupNames.indexOf(groupOf.get(a)) - groupNames.indexOf(groupOf.get(b)) || d3.ascending(a, b),
);
const n = nodeNames.length;
const index = new Map(nodeNames.map((name, k) => [name, k]));

// Symmetric weighted adjacency matrix; null = no collaboration recorded.
const matrix = Array.from({ length: n }, () => new Array(n).fill(null));
data.forEach((d) => {
  if (d[WEIGHT] == null) return;
  const i = index.get(d[SOURCE]);
  const j = index.get(d[TARGET]);
  matrix[i][j] = d[WEIGHT];
  matrix[j][i] = d[WEIGHT];
});
const [minWeight, maxWeight] = d3.extent(data, (d) => d[WEIGHT]);

// Group block boundaries (node index ranges) for separators + labels.
const blocks = groupNames.map((name) => {
  const members = nodeNames.map((nm, k) => (groupOf.get(nm) === name ? k : -1)).filter((k) => k >= 0);
  const start = members[0];
  const end = members[members.length - 1] + 1;
  return { name, start, end, mid: (start + end) / 2 };
});

// --- Insight: strongest average link inside a department + sparsest pair ----
// The department with the highest mean weight of its internal links (not the
// one with the largest share of linked pairs), and the pair of departments
// with the lowest share of linked cross-team pairs; both computed from the
// matrix, so the caption stays true for other names, sizes or weight scales.
const deptAvg = blocks.map((b) => {
  let sum = 0;
  let count = 0;
  for (let i = b.start; i < b.end; i++) {
    for (let j = b.start; j < b.end; j++) {
      if (i !== j && matrix[i][j] !== null) {
        sum += matrix[i][j];
        count++;
      }
    }
  }
  return { name: b.name, avg: count ? sum / count : 0 };
});
const strongest = deptAvg.reduce((best, d) => (d.avg > best.avg ? d : best));

let sparsestPair = null;
for (let a = 0; a < blocks.length; a++) {
  for (let b = a + 1; b < blocks.length; b++) {
    const ba = blocks[a];
    const bb = blocks[b];
    let count = 0;
    for (let i = ba.start; i < ba.end; i++) {
      for (let j = bb.start; j < bb.end; j++) {
        if (matrix[i][j] !== null) count++;
      }
    }
    const density = count / ((ba.end - ba.start) * (bb.end - bb.start));
    if (!sparsestPair || density < sparsestPair.density) {
      sparsestPair = { a: ba.name, b: bb.name, density };
    }
  }
}

// --- SVG mount ---------------------------------------------------------------
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);

// --- Layout -------------------------------------------------------------------
const margin = { top: 170, right: 140, bottom: 40, left: 80 };
const availW = width - margin.left - margin.right;
const availH = height - margin.top - margin.bottom;
const gridSize = Math.min(availW, availH);
const cell = gridSize / n;
const gridX = margin.left;
const gridY = margin.top;

// --- Color scale (Imprint sequential: brand green -> blue) ------------------
const color = d3
  .scaleLinear()
  .domain(t.seqFields.map(([p]) => minWeight + p * (maxWeight - minWeight)))
  .range(t.seqFields.map(([, c]) => c))
  .clamp(true);

// --- Cells --------------------------------------------------------------------
const cellData = [];
for (let i = 0; i < n; i++) {
  for (let j = 0; j < n; j++) {
    cellData.push({ i, j, value: matrix[i][j] });
  }
}

svg
  .append("g")
  .selectAll("rect")
  .data(cellData)
  .join("rect")
  .attr("x", (d) => gridX + d.j * cell)
  .attr("y", (d) => gridY + d.i * cell)
  .attr("width", cell)
  .attr("height", cell)
  .attr("fill", (d) => (d.value === null ? t.elevatedBg : color(d.value)))
  .append("title")
  .text((d) => `${nodeNames[d.i]} – ${nodeNames[d.j]}: ${d.value === null ? "no link" : `${WEIGHT} ${d.value.toFixed(2)}`}`);

// --- Block separators (mark cluster / department boundaries) ----------------
// Kept subtle (t.grid, the 15%-alpha ink rule token) so only the outer frame
// reads at full ink weight, per the Imprint "subtle structural line" convention.
const separators = svg.append("g");
blocks.forEach((b) => {
  if (b.start === 0) return;
  const pos = gridX + b.start * cell;
  separators
    .append("line")
    .attr("x1", pos)
    .attr("x2", pos)
    .attr("y1", gridY)
    .attr("y2", gridY + gridSize)
    .attr("stroke", t.grid)
    .attr("stroke-width", 1.5);
  separators
    .append("line")
    .attr("x1", gridX)
    .attr("x2", gridX + gridSize)
    .attr("y1", gridY + b.start * cell)
    .attr("y2", gridY + b.start * cell)
    .attr("stroke", t.grid)
    .attr("stroke-width", 1.5);
});
// Outer frame around the full matrix.
separators
  .append("rect")
  .attr("x", gridX)
  .attr("y", gridY)
  .attr("width", gridSize)
  .attr("height", gridSize)
  .attr("fill", "none")
  .attr("stroke", t.ink)
  .attr("stroke-width", 2);

// --- Group boundary labels (node count too large for per-node ticks) -------
svg
  .append("g")
  .selectAll("text")
  .data(blocks)
  .join("text")
  .attr("x", (d) => gridX + d.mid * cell)
  .attr("y", gridY - 16)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "16px")
  .text((d) => d.name);

svg
  .append("g")
  .selectAll("text")
  .data(blocks)
  .join("text")
  .attr("transform", (d) => `translate(${gridX - 16},${gridY + d.mid * cell}) rotate(-90)`)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "16px")
  .text((d) => d.name);

// --- Colorbar legend (weight scale) ------------------------------------------
const legendX = gridX + gridSize + 50;
const legendW = 26;
const legendH = gridSize * 0.6;
const legendY = gridY + (gridSize - legendH) / 2;

const defs = svg.append("defs");
const gradient = defs
  .append("linearGradient")
  .attr("id", "weight-gradient")
  .attr("x1", "0%")
  .attr("x2", "0%")
  .attr("y1", "100%")
  .attr("y2", "0%");
// d3.quantize samples the interpolator at N evenly-spaced points in one call,
// avoiding a hand-rolled d3.range/offset loop for the gradient stops.
const stopColors = d3.quantize((tt) => color(minWeight + tt * (maxWeight - minWeight)), 11);
gradient
  .selectAll("stop")
  .data(stopColors)
  .join("stop")
  .attr("offset", (d, i) => `${(i / (stopColors.length - 1)) * 100}%`)
  .attr("stop-color", (d) => d);

svg
  .append("rect")
  .attr("x", legendX)
  .attr("y", legendY)
  .attr("width", legendW)
  .attr("height", legendH)
  .attr("fill", "url(#weight-gradient)")
  .attr("stroke", t.inkSoft)
  .attr("stroke-width", 1);

const legendScale = d3.scaleLinear().domain([minWeight, maxWeight]).range([legendY + legendH, legendY]);
// Force a tick at the true data ceiling so the legend never appears to stop
// short of the actual max weight.
const legendTickValues = legendScale.ticks(4);
if (legendTickValues[legendTickValues.length - 1] < maxWeight * 0.97) {
  legendTickValues.push(maxWeight);
}
const legendAxis = d3.axisRight(legendScale).tickValues(legendTickValues).tickFormat(d3.format(".2f"));
const legendAxisG = svg
  .append("g")
  .attr("transform", `translate(${legendX + legendW},0)`)
  .call(legendAxis);
legendAxisG.selectAll("text").attr("fill", t.inkSoft).style("font-size", "13px");
legendAxisG.selectAll("line").attr("stroke", t.inkSoft);
legendAxisG.select(".domain").attr("stroke", t.inkSoft);

svg
  .append("text")
  .attr("transform", `translate(${legendX - 14},${legendY + legendH / 2}) rotate(-90)`)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "14px")
  .text(WEIGHT);

// No-data swatch, to disambiguate the near-background fill from a low weight.
const swatchY = legendY + legendH + 40;
svg
  .append("rect")
  .attr("x", legendX)
  .attr("y", swatchY)
  .attr("width", legendW)
  .attr("height", legendW)
  .attr("fill", t.elevatedBg)
  .attr("stroke", t.inkSoft)
  .attr("stroke-width", 1);
svg
  .append("text")
  .attr("x", legendX + legendW + 10)
  .attr("y", swatchY + legendW / 2 + 5)
  .attr("fill", t.inkSoft)
  .style("font-size", "13px")
  .text("No link");

// --- Title --------------------------------------------------------------------
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 54)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text("heatmap-adjacency · javascript · d3 · anyplot.ai");

svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 84)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "15px")
  .text(`${n}-person collaboration network across ${blocks.length} departments, reordered to reveal team clusters`);

svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 112)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "14px")
  .style("font-style", "italic")
  .text(
    `Strongest average link: ${strongest.name} (${strongest.avg.toFixed(2)})` +
      (sparsestPair ? ` · sparsest cross-team ties: ${sparsestPair.a}–${sparsestPair.b}` : ""),
  );
