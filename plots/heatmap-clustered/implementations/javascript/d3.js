// anyplot.ai
// heatmap-clustered: Clustered Heatmap
// Library: d3 7.9.2 | JavaScript 22.24.0
// Quality: pending | Updated: 2026-12-19

//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Columns: set these to your table's column names
const SAMPLE = "Sample"; // role: y
const PROPERTY = "Property"; // role: x
const LEVEL = "Level (z-score per property)"; // role: value
const LAND_USE = "Land use"; // role: row_group

// Data: replace this block with your own long table, one record per sample and property
// (24 invented soil samples by 12 properties, each property standardized over all samples)
const data = (() => {
  // Fixed-seed LCG: the browser has no seeded RNG
  let state = 42;
  const rng = () => {
    state = (state * 16807) % 2147483647;
    return (state - 1) / 2147483646;
  };
  const randomNormal = () => Math.sqrt(-2 * Math.log(rng())) * Math.cos(2 * Math.PI * rng());
  // Four hidden gradients: organic matter, sandiness, wetness, fertilizer input
  const properties = [
    { name: "pH", load: [-0.4, 0, -0.5, 0.7] },
    { name: "Sand", load: [0, 1, -0.3, 0] },
    { name: "Silt", load: [0, -0.4, 0.3, 0] },
    { name: "Clay", load: [0.1, -0.8, 0.4, 0] },
    { name: "Organic carbon", load: [1, 0, 0.4, -0.3] },
    { name: "Nitrogen", load: [0.8, 0, 0.2, 0.5] },
    { name: "Phosphorus", load: [0.2, 0, 0, 0.9] },
    { name: "Potassium", load: [0, -0.4, 0, 0.7] },
    { name: "Moisture", load: [0.4, -0.6, 1, 0] },
    { name: "Bulk density", load: [-0.8, 0.4, -0.5, 0.2] },
    { name: "CEC", load: [0.6, -0.5, 0.2, 0.3] },
    { name: "Salinity", load: [0, 0, 0.5, 0.6] },
  ];
  const landUseMean = {
    Forest: [1.1, -0.2, -0.4, -0.9],
    Grassland: [0.2, 0.7, -0.6, 0],
    Cropland: [-0.9, 0.3, -0.5, 1.2],
    Wetland: [0.7, -0.9, 1.5, -0.2],
  };
  const landUses = [
    "Forest", "Grassland", "Cropland", "Wetland", "Cropland", "Forest",
    "Wetland", "Grassland", "Forest", "Cropland", "Grassland", "Forest",
    "Wetland", "Cropland", "Grassland", "Forest", "Cropland", "Wetland",
    "Grassland", "Forest", "Cropland", "Wetland", "Grassland", "Forest",
  ];
  const strays = new Set([5, 13, 20]); // samples that follow no land-use pattern
  const raw = landUses.map((use, i) => {
    const scores = landUseMean[use].map((m) =>
      strays.has(i) ? 2 * randomNormal() : m + 0.6 * randomNormal()
    );
    return properties.map(
      (p) => d3.sum(p.load, (w, k) => w * scores[k]) + 0.5 * randomNormal()
    );
  });
  const records = [];
  properties.forEach((p, j) => {
    const column = raw.map((row) => row[j]);
    const mean = d3.mean(column);
    const sd = d3.deviation(column);
    landUses.forEach((use, i) => {
      records.push({
        [SAMPLE]: `Site ${String(i + 1).padStart(2, "0")}`,
        [PROPERTY]: p.name,
        [LEVEL]: (column[i] - mean) / sd,
        [LAND_USE]: use,
      });
    });
  });
  return records;
})();

// Plot: reads only data and the constants above
// --- Pivot the long table into a grid (a missing cell stays null, a repeat is averaged)
const rowLabels = Array.from(new Set(data.map((d) => d[SAMPLE])));
const columnLabels = Array.from(new Set(data.map((d) => d[PROPERTY])));
const cellValue = d3.rollup(
  data,
  (v) => d3.mean(v, (d) => d[LEVEL]),
  (d) => d[SAMPLE],
  (d) => d[PROPERTY]
);
const matrix = rowLabels.map((s) => columnLabels.map((p) => cellValue.get(s)?.get(p) ?? null));
const landUseOf = d3.rollup(
  data,
  (v) => v[0][LAND_USE],
  (d) => d[SAMPLE]
);

function transpose(m) {
  return m[0].map((_, j) => m.map((row) => row[j]));
}

// --- Hierarchical clustering (UPGMA / average linkage, Euclidean distance) --
// d3 has no clustering; distances use the values both vectors have, rescaled
// to the full length, so a missing cell never counts as zero.
function euclideanDistance(a, b) {
  let sum = 0;
  let count = 0;
  for (let i = 0; i < a.length; i++) {
    if (a[i] == null || b[i] == null) continue;
    sum += (a[i] - b[i]) ** 2;
    count++;
  }
  return count === 0 ? 0 : Math.sqrt((sum * a.length) / count);
}

function averageLinkageCluster(vectors) {
  let active = vectors.map((v, i) => ({ indices: [i], height: 0, children: null }));
  while (active.length > 1) {
    let bestI = 0;
    let bestJ = 1;
    let bestD = Infinity;
    for (let i = 0; i < active.length; i++) {
      for (let j = i + 1; j < active.length; j++) {
        let total = 0;
        let count = 0;
        for (const ai of active[i].indices) {
          for (const aj of active[j].indices) {
            total += euclideanDistance(vectors[ai], vectors[aj]);
            count++;
          }
        }
        const d = total / count;
        if (d < bestD) {
          bestD = d;
          bestI = i;
          bestJ = j;
        }
      }
    }
    const a = active[bestI];
    const b = active[bestJ];
    const merged = { indices: a.indices.concat(b.indices), height: bestD, children: [a, b] };
    active = active.filter((_, k) => k !== bestI && k !== bestJ);
    active.push(merged);
  }
  return active[0];
}

// A merge below a tenth of the tree's height draws no joint: its leaves hang
// from the next joint up. Leaves take positions 0..n-1 in the leaf order.
function dendrogramLayout(vectors) {
  const tree = averageLinkageCluster(vectors);
  const cut = 0.1 * tree.height;
  const root = d3.hierarchy(tree, (n) =>
    n.children?.flatMap((c) =>
      c.children && c.height < cut ? d3.hierarchy(c, (m) => m.children).leaves().map((l) => l.data) : [c]
    )
  );
  const leaves = root.leaves();
  leaves.forEach((leaf, i) => {
    leaf.u = i;
    leaf.v = 0;
  });
  root.eachAfter((node) => {
    if (!node.children) return;
    node.u = d3.mean(node.children, (c) => c.u);
    node.v = node.data.height;
  });
  return { root, order: leaves.map((l) => l.data.indices[0]) };
}

const rowLayout = dendrogramLayout(matrix);
const colLayout = dendrogramLayout(transpose(matrix));
const rowOrder = rowLayout.order;
const colOrder = colLayout.order;

const orderedRowLabels = rowOrder.map((i) => rowLabels[i]);
const orderedColLabels = colOrder.map((i) => columnLabels[i]);
const orderedMatrix = rowOrder.map((ri) => colOrder.map((ci) => matrix[ri][ci]));

// --- Layout -------------------------------------------------------------
const marginLeft = 20;
const rowDendroWidth = 100;
const stripWidth = 18;
const rowNameWidth = 62;
const colorbarWidth = 26;
const colorbarAxisWidth = 36;
const colorbarTitleWidth = 26;
const marginRight = 14;

const marginTop = 66;
const colDendroHeight = 100;
const gapTop = 4;
const colLabelHeight = 110;
const marginBottom = 14;

const heatmapX = marginLeft + rowDendroWidth + stripWidth;
const heatmapWidth =
  width - heatmapX - 8 - rowNameWidth - 14 - colorbarWidth - colorbarAxisWidth - colorbarTitleWidth - marginRight;
const heatmapY = marginTop + colDendroHeight + gapTop;
const heatmapHeight = height - heatmapY - colLabelHeight - marginBottom;

const xCell = d3.scaleBand().domain(d3.range(colOrder.length)).range([0, heatmapWidth]);
const yCell = d3.scaleBand().domain(d3.range(rowOrder.length)).range([0, heatmapHeight]);

const rowLeafScale = d3
  .scaleLinear()
  .domain([0, rowOrder.length - 1])
  .range([yCell.bandwidth() / 2, heatmapHeight - yCell.bandwidth() / 2]);
const colLeafScale = d3
  .scaleLinear()
  .domain([0, colOrder.length - 1])
  .range([xCell.bandwidth() / 2, heatmapWidth - xCell.bandwidth() / 2]);
const rowHeightScale = d3.scaleLinear().domain([0, rowLayout.root.v]).range([rowDendroWidth, 0]);
const colHeightScale = d3.scaleLinear().domain([0, colLayout.root.v]).range([colDendroHeight, 0]);

// Diverging Imprint ramp for fields, its midpoint on zero, ticks from -3 to 3 at least
const maxAbs = d3.max(data, (d) => (d[LEVEL] == null ? null : Math.abs(d[LEVEL])));
const limit = Math.max(3, Math.ceil(maxAbs));
const colorScale = d3
  .scaleLinear()
  .domain([-limit, 0, limit])
  .range(t.divFields.map(([, c]) => c))
  .clamp(true);

// Land use takes its own Imprint colors; other groups follow the palette order
const landUseNames = Array.from(new Set(data.map((d) => d[LAND_USE])));
const landUseColors = { Forest: t.palette[0], Grassland: t.palette[1], Cropland: t.palette[3], Wetland: t.palette[5] };
const landUseColor = d3
  .scaleOrdinal()
  .domain(landUseNames)
  .range(landUseNames.map((n, i) => landUseColors[n] ?? t.palette[i % t.palette.length]));

// --- SVG mount ----------------------------------------------------------
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);

svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 40)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "26px")
  .style("font-weight", "600")
  .text("heatmap-clustered · javascript · d3 · anyplot.ai");

// --- Dendrograms: one elbow path per link, thin lines ----------------------
const elbow = (link, point) => {
  const { source: p, target: c } = link;
  return `M${point(c.u, c.v)}L${point(c.u, p.v)}L${point(p.u, p.v)}`;
};
svg
  .append("g")
  .attr("transform", `translate(${marginLeft},${heatmapY})`)
  .selectAll("path")
  .data(rowLayout.root.links())
  .join("path")
  .attr("d", (d) => elbow(d, (u, v) => `${rowHeightScale(v)},${rowLeafScale(u)}`))
  .attr("fill", "none")
  .attr("stroke", t.inkSoft)
  .attr("stroke-width", 1.2);
svg
  .append("g")
  .attr("transform", `translate(${heatmapX},${marginTop})`)
  .selectAll("path")
  .data(colLayout.root.links())
  .join("path")
  .attr("d", (d) => elbow(d, (u, v) => `${colLeafScale(u)},${colHeightScale(v)}`))
  .attr("fill", "none")
  .attr("stroke", t.inkSoft)
  .attr("stroke-width", 1.2);

// --- Land-use strip, touching the matrix on the left -----------------------
svg
  .append("g")
  .attr("transform", `translate(${heatmapX - stripWidth},${heatmapY})`)
  .selectAll("rect")
  .data(orderedRowLabels)
  .join("rect")
  .attr("y", (_, i) => yCell(i))
  .attr("width", stripWidth)
  .attr("height", yCell.bandwidth())
  .attr("fill", (s) => landUseColor(landUseOf.get(s)));

// --- Legend above the row dendrogram ---------------------------------------
const legend = svg.append("g").attr("transform", `translate(${marginLeft},${marginTop + 10})`);
legend
  .append("text")
  .attr("fill", t.ink)
  .style("font-size", "14px")
  .style("font-weight", "600")
  .text(LAND_USE);
const legendRows = legend
  .selectAll("g")
  .data(landUseNames)
  .join("g")
  .attr("transform", (_, i) => `translate(0,${14 + i * 22})`);
legendRows
  .append("rect")
  .attr("width", 16)
  .attr("height", 16)
  .attr("fill", (n) => landUseColor(n));
legendRows
  .append("text")
  .attr("x", 22)
  .attr("y", 8)
  .attr("dy", "0.35em")
  .attr("fill", t.inkSoft)
  .style("font-size", "14px")
  .text((n) => n);

// --- Row names (right of the matrix) and column names (below) --------------
svg
  .append("g")
  .attr("transform", `translate(${heatmapX + heatmapWidth + 8},${heatmapY})`)
  .selectAll("text")
  .data(orderedRowLabels)
  .join("text")
  .attr("y", (_, i) => yCell(i) + yCell.bandwidth() / 2)
  .attr("dy", "0.35em")
  .attr("fill", t.inkSoft)
  .style("font-size", "14px")
  .text((d) => d);

svg
  .append("g")
  .attr("transform", `translate(${heatmapX},${heatmapY + heatmapHeight + 10})`)
  .selectAll("text")
  .data(orderedColLabels)
  .join("text")
  .attr("transform", (_, j) => `translate(${xCell(j) + xCell.bandwidth() / 2},0) rotate(-40)`)
  .attr("text-anchor", "end")
  .attr("dy", "0.32em")
  .attr("fill", t.inkSoft)
  .style("font-size", "14px")
  .text((d) => d);

// --- Heatmap cells (a missing value stays an uncolored cell) ----------------
const heatmapG = svg.append("g").attr("transform", `translate(${heatmapX},${heatmapY})`);
const cells = [];
orderedMatrix.forEach((row, i) => {
  row.forEach((value, j) => {
    if (value != null) cells.push({ i, j, value });
  });
});
const cellRects = heatmapG
  .selectAll("rect")
  .data(cells)
  .join("rect")
  .attr("x", (d) => xCell(d.j))
  .attr("y", (d) => yCell(d.i))
  .attr("width", xCell.bandwidth())
  .attr("height", yCell.bandwidth())
  .attr("fill", (d) => colorScale(d.value));

heatmapG
  .append("rect")
  .attr("width", heatmapWidth)
  .attr("height", heatmapHeight)
  .attr("fill", "none")
  .attr("stroke", t.inkSoft)
  .attr("stroke-width", 1)
  .attr("pointer-events", "none");

// --- Colorbar legend --------------------------------------------------------
const colorbarX = heatmapX + heatmapWidth + 8 + rowNameWidth + 14;
svg
  .append("linearGradient")
  .attr("id", "imprint-div-gradient")
  .attr("x1", "0")
  .attr("x2", "0")
  .attr("y1", "1")
  .attr("y2", "0")
  .selectAll("stop")
  .data(d3.range(0, 1.001, 0.1))
  .join("stop")
  .attr("offset", (d) => `${d * 100}%`)
  .attr("stop-color", (d) => colorScale(-limit + d * 2 * limit));

svg
  .append("rect")
  .attr("x", colorbarX)
  .attr("y", heatmapY)
  .attr("width", colorbarWidth)
  .attr("height", heatmapHeight)
  .attr("fill", "url(#imprint-div-gradient)")
  .attr("stroke", t.inkSoft)
  .attr("stroke-width", 1);

const colorbarScale = d3.scaleLinear().domain([-limit, limit]).range([heatmapHeight, 0]);
const colorbarAxis = svg
  .append("g")
  .attr("transform", `translate(${colorbarX + colorbarWidth},${heatmapY})`)
  .call(d3.axisRight(colorbarScale).ticks(6).tickSize(6));
colorbarAxis.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
colorbarAxis.selectAll("line").attr("stroke", t.grid);
colorbarAxis.select(".domain").attr("stroke", t.inkSoft);

svg
  .append("text")
  .attr(
    "transform",
    `translate(${colorbarX + colorbarWidth + colorbarAxisWidth + 22},${heatmapY + heatmapHeight / 2}) rotate(90)`
  )
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "16px")
  .text(LEVEL);

// --- Hover text: sample, property, bar title and value, at the names' size ---
const tip = svg.append("g").attr("pointer-events", "none").style("display", "none");
const tipBox = tip
  .append("rect")
  .attr("fill", t.elevatedBg)
  .attr("stroke", t.inkSoft)
  .attr("rx", 4);
const tipText = tip.append("text").attr("fill", t.ink).style("font-size", "14px");
cellRects
  .on("mousemove", (event, d) => {
    const lines = [
      `${SAMPLE}: ${orderedRowLabels[d.i]}`,
      `${PROPERTY}: ${orderedColLabels[d.j]}`,
      `${LEVEL}: ${d3.format(".2f")(d.value)}`,
    ];
    tipText
      .selectAll("tspan")
      .data(lines)
      .join("tspan")
      .attr("x", 10)
      .attr("y", (_, k) => 22 + k * 20)
      .text((s) => s);
    const box = tipText.node().getBBox();
    tipBox.attr("x", 0).attr("y", 0).attr("width", box.width + 20).attr("height", box.height + 12);
    const [px, py] = d3.pointer(event, svg.node());
    const tx = Math.min(px + 14, width - box.width - 24);
    tip.attr("transform", `translate(${tx},${py + 14})`).style("display", null);
  })
  .on("mouseleave", () => tip.style("display", "none"));
