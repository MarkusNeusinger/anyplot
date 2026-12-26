// anyplot.ai
// heatmap-clustered: Clustered Heatmap
// Library: chartjs 4.6.1 | JavaScript 22.24.0
// Quality: pending | Updated: 2026-12-19

//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;


// Columns: set these to your table's column names
const GENE = "Gene"; // role: y
const SAMPLE = "Sample"; // role: x
const EXPRESSION = "Expression (z-score per gene over all samples)"; // role: value
const PATHWAY = "Pathway"; // role: row_group
const SAMPLE_GROUP = "Sample group"; // role: extra

// Data: replace this block with your own records, one object per gene x sample cell
// (invented liver expression, fixed-seed LCG, standardized per gene over all samples)
const data = (() => {
  let state = 38;
  const rand = () => {
    state = (state * 1664525 + 1013904223) >>> 0;
    return state / 4294967296;
  };
  const gauss = () => Math.sqrt(-2 * Math.log(Math.max(rand(), 1e-9))) * Math.cos(2 * Math.PI * rand());
  const sampleNames = [
    ...Array.from({ length: 7 }, (_, i) => `Control ${i + 1}`),
    ...Array.from({ length: 7 }, (_, i) => `Treated ${i + 1}`),
  ];
  const sampleGroups = sampleNames.map((n) => n.split(" ")[0]);
  // gene, pathway, treatment effect, pathway-factor loading, own noise (graded similarity)
  const genes = [
    ["CYP3A4", "Drug metabolism", 1.3, 0.3, 0.45],
    ["CYP2D6", "Drug metabolism", 1.1, 0.3, 0.55],
    ["CYP2E1", "Drug metabolism", 0.9, 0.3, 0.65],
    ["CYP1A2", "Drug metabolism", 0.7, 0.3, 0.8],
    ["UGT1A1", "Drug metabolism", 0.4, 0.3, 0.9],
    ["GSTA1", "Drug metabolism", 0, 0, 1],
    ["HMGCR", "Cholesterol synthesis", -1.3, 0.3, 0.45],
    ["HMGCS1", "Cholesterol synthesis", -1.1, 0.3, 0.55],
    ["SQLE", "Cholesterol synthesis", -0.9, 0.3, 0.65],
    ["FDPS", "Cholesterol synthesis", -0.6, 0.3, 0.8],
    ["LDLR", "Cholesterol synthesis", 0, 0, 1],
    ["CPS1", "Urea cycle", 0.3, 1, 0.4],
    ["OTC", "Urea cycle", 0.3, 0.9, 0.5],
    ["ASS1", "Urea cycle", 0.2, 0.8, 0.6],
    ["ARG1", "Urea cycle", 0.2, 0.6, 0.8],
    ["ASL", "Urea cycle", 0, 0, 1],
  ];
  const pathwayFactor = {};
  const rows = [];
  genes.forEach(([gene, pathway, effect, loading, noise]) => {
    if (!pathwayFactor[pathway]) pathwayFactor[pathway] = sampleNames.map(() => gauss());
    const raw = sampleGroups.map((g, j) =>
      effect * (g === "Treated" ? 1 : -1) + loading * pathwayFactor[pathway][j] + noise * gauss());
    const mean = raw.reduce((s, v) => s + v, 0) / raw.length;
    const std = Math.sqrt(raw.reduce((s, v) => s + (v - mean) ** 2, 0) / raw.length) || 1;
    raw.forEach((v, j) => rows.push({
      [GENE]: gene,
      [SAMPLE]: sampleNames[j],
      [EXPRESSION]: (v - mean) / std,
      [PATHWAY]: pathway,
      [SAMPLE_GROUP]: sampleGroups[j],
    }));
  });
  return rows;
})();

// Plot: reads only data and the constants above
// Wide matrix from the long table, in the order of appearance
const rawRowLabels = [...new Set(data.map((d) => d[GENE]))];
const rawColLabels = [...new Set(data.map((d) => d[SAMPLE]))];
const N_ROWS = rawRowLabels.length;
const N_COLS = rawColLabels.length;
const zMatrix = rawRowLabels.map(() => rawColLabels.map(() => null));
const rawRowGroup = rawRowLabels.map(() => null);
const rawColGroup = rawColLabels.map(() => null);
data.forEach((d) => {
  const i = rawRowLabels.indexOf(d[GENE]);
  const j = rawColLabels.indexOf(d[SAMPLE]);
  zMatrix[i][j] = Number.isFinite(d[EXPRESSION]) ? d[EXPRESSION] : null;
  rawRowGroup[i] = d[PATHWAY];
  rawColGroup[j] = d[SAMPLE_GROUP];
});

// --- Hierarchical clustering (average-linkage / UPGMA, Euclidean) ---------
// UPGMA is used instead of Ward's method (the spec's suggested default): its
// merge-height update is a simple weighted average, which keeps the from-scratch
// clustering implementation compact and easy to verify, while still producing
// well-separated, valid dendrograms for this matrix.
// Missing cells are left out of a pair's distance (rescaled to the full length).
function euclidean(a, b) {
  let sum = 0;
  let used = 0;
  for (let i = 0; i < a.length; i++) {
    if (a[i] == null || b[i] == null) continue;
    sum += (a[i] - b[i]) ** 2;
    used++;
  }
  return used ? Math.sqrt((sum * a.length) / used) : 0;
}

function hierarchicalClustering(vectors) {
  const n = vectors.length;
  const key = (a, b) => (a < b ? `${a},${b}` : `${b},${a}`);
  const dist = new Map();
  for (let i = 0; i < n; i++) {
    for (let j = i + 1; j < n; j++) dist.set(key(i, j), euclidean(vectors[i], vectors[j]));
  }
  const size = {};
  for (let i = 0; i < n; i++) size[i] = 1;
  const nodes = {};
  let active = Array.from({ length: n }, (_, i) => i);
  let nextId = n;
  while (active.length > 1) {
    let best = null;
    for (let i = 0; i < active.length; i++) {
      for (let j = i + 1; j < active.length; j++) {
        const a = active[i];
        const b = active[j];
        const d = dist.get(key(a, b));
        if (best === null || d < best.d) best = { a, b, d };
      }
    }
    const { a, b, d } = best;
    const id = nextId++;
    nodes[id] = { left: a, right: b, height: d };
    size[id] = size[a] + size[b];
    for (const c of active) {
      if (c === a || c === b) continue;
      const merged = (size[a] * dist.get(key(a, c)) + size[b] * dist.get(key(b, c))) / (size[a] + size[b]);
      dist.set(key(id, c), merged);
    }
    active = active.filter((c) => c !== a && c !== b);
    active.push(id);
  }
  const root = active[0];
  const order = [];
  (function leafOrder(id) {
    if (id < n) { order.push(id); return; }
    leafOrder(nodes[id].left);
    leafOrder(nodes[id].right);
  })(root);
  return { n, nodes, root, order };
}

// Walks a cluster tree into dendrogram line segments (null-separated, ready
// for a Chart.js `line` dataset). `toPoint(position, normalizedHeight)` maps
// leaf order + merge height onto plot coordinates.
function dendrogramSegments(clusterResult, toPoint) {
  const { n, nodes, root } = clusterResult;
  const maxHeight = nodes[root].height || 1;
  const orderIndex = new Array(n);
  clusterResult.order.forEach((leaf, i) => { orderIndex[leaf] = i; });
  const points = [];
  function walk(id) {
    if (id < n) return { pos: orderIndex[id], h: 0 };
    const node = nodes[id];
    const left = walk(node.left);
    const right = walk(node.right);
    const h = node.height / maxHeight;
    const gap = (after) => ({ x: after.x, y: null });
    let p = toPoint(left.pos, left.h);
    points.push(p, (p = toPoint(left.pos, h)), gap(p));
    points.push((p = toPoint(right.pos, right.h)), (p = toPoint(right.pos, h)), gap(p));
    points.push((p = toPoint(left.pos, h)), (p = toPoint(right.pos, h)), gap(p));
    return { pos: (left.pos + right.pos) / 2, h };
  }
  walk(root);
  return points;
}

const rowClusters = hierarchicalClustering(zMatrix);
const colClusters = hierarchicalClustering(zMatrix[0].map((_, j) => zMatrix.map((row) => row[j])));

const rowOrder = rowClusters.order;
const colOrder = colClusters.order;
const matrix = rowOrder.map((ri) => colOrder.map((ci) => zMatrix[ri][ci]));
const rowLabels = rowOrder.map((ri) => rawRowLabels[ri]);
const colLabels = colOrder.map((ci) => rawColLabels[ci]);
const rowGeneGroup = rowOrder.map((ri) => rawRowGroup[ri]);
const colSampleGroup = colOrder.map((ci) => rawColGroup[ci]);

// color limit: the largest |z-score|, rounded to a whole step of the color bar
const maxAbs = Math.max(1, Math.round(Math.max(...matrix.flat().filter((v) => v != null).map(Math.abs))));
const LABEL_FONT = 14;

// --- Layout (data-unit coordinates: columns 0..N_COLS-1, rows top-to-bottom) --
const ANNO_W = 0.4;
const ANNO_GAP = 0; // strips touch the matrix
const DENDRO_GAP = 0; // and their tree
const DENDRO_BAND = 3.5;
const ROW_LABEL_GAP = 0.7;
const ROW_LABEL_W = 1.3;
const CBAR_GAP = 0.5;
const CBAR_W = 0.6;
const CBAR_LABEL_W = 1.9;
const COL_LABEL_GAP = 0.7;
const COL_LABEL_H = 1.5;
const PAD = 0.3;

const topRowY = N_ROWS - 1; // y-value of row 0 (top row of the heatmap)
const rowAnnoLeft = -0.5 - ANNO_GAP - ANNO_W;
const rowAnnoRight = -0.5 - ANNO_GAP; // strips sit outside the cell edges at +-0.5
const rowDendroLeafX = rowAnnoLeft - DENDRO_GAP;
const colAnnoBottom = topRowY + 0.5 + ANNO_GAP;
const colAnnoTop = colAnnoBottom + ANNO_W;
const colDendroLeafY = colAnnoTop + DENDRO_GAP;

const xMin = rowDendroLeafX - DENDRO_BAND - PAD;
const xMax = N_COLS - 1 + ROW_LABEL_GAP + ROW_LABEL_W + CBAR_GAP + CBAR_W + CBAR_LABEL_W + PAD;
const yMin = -(COL_LABEL_GAP + COL_LABEL_H + PAD);
const yMax = colDendroLeafY + DENDRO_BAND + PAD;

const colDendroPoints = dendrogramSegments(colClusters, (pos, h) => ({ x: pos, y: colDendroLeafY + h * DENDRO_BAND }));
const rowDendroPoints = dendrogramSegments(rowClusters, (pos, h) => ({ x: rowDendroLeafX - h * DENDRO_BAND, y: topRowY - pos }));

const cellPoints = [];
for (let i = 0; i < N_ROWS; i++) {
  for (let j = 0; j < N_COLS; j++) {
    cellPoints.push({ x: j, y: topRowY - i, v: matrix[i][j], row: rowLabels[i], col: colLabels[j] });
  }
}

const geneGroups = [...new Set(rawRowGroup)];
const sampleGroups = [...new Set(rawColGroup)];
// Imprint positions without the blue and the matte red, the colors of the ramp's two poles
const geneGroupColor = Object.fromEntries(geneGroups.map((g, i) => [g, t.palette[[0, 1, 3][i]]]));
const sampleGroupColor = Object.fromEntries(sampleGroups.map((g, i) => [g, t.palette[[6, 7][i]]]));

// --- Diverging color scale (Imprint imprint_div, theme-adaptive midpoint) --
// the color at v (0..1) along [position, hex] stops, blended linearly in sRGB
const rampAt = (stops, v) => {
  if (!Number.isFinite(v)) return "transparent";
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};
// blue (low) <-> red (high), page color at zero; the ramp runs red -> blue, so it is read backwards
const MISSING = t.inkSoft;
const divergingColor = (value) => (value == null ? MISSING : rampAt(t.divFields, (1 - value / maxAbs) / 2));

// --- Custom draw: annotation bars, labels, colorbar, legend (cells are the scatter dataset) --
const clusteredHeatmapPlugin = {
  id: "clusteredHeatmap",
  afterDatasetsDraw(chart) {
    const { ctx, chartArea, scales } = chart;
    const px = (x) => scales.x.getPixelForValue(x);
    const py = (y) => scales.y.getPixelForValue(y);

    ctx.save();

    // Gene-group annotation strip (left of the heatmap)
    const rowAnnoX1 = px(rowAnnoLeft);
    const rowAnnoX2 = px(rowAnnoRight);
    for (let i = 0; i < N_ROWS; i++) {
      const yTop = py(topRowY - i + 0.5);
      const yBottom = py(topRowY - i - 0.5);
      ctx.fillStyle = geneGroupColor[rowGeneGroup[i]];
      ctx.fillRect(Math.min(rowAnnoX1, rowAnnoX2), Math.min(yTop, yBottom), Math.abs(rowAnnoX2 - rowAnnoX1), Math.abs(yBottom - yTop));
    }

    // Sample-group annotation strip (above the heatmap)
    const colAnnoY1 = py(colAnnoBottom);
    const colAnnoY2 = py(colAnnoTop);
    for (let j = 0; j < N_COLS; j++) {
      const xLeft = px(j - 0.5);
      const xRight = px(j + 0.5);
      ctx.fillStyle = sampleGroupColor[colSampleGroup[j]];
      ctx.fillRect(Math.min(xLeft, xRight), Math.min(colAnnoY1, colAnnoY2), Math.abs(xRight - xLeft), Math.abs(colAnnoY2 - colAnnoY1));
    }

    // Row (gene) labels
    ctx.fillStyle = t.inkSoft;
    ctx.font = `${LABEL_FONT}px sans-serif`;
    ctx.textAlign = "left";
    ctx.textBaseline = "middle";
    const rowLabelX = px(N_COLS - 1 + ROW_LABEL_GAP);
    for (let i = 0; i < N_ROWS; i++) ctx.fillText(rowLabels[i], rowLabelX, py(topRowY - i));

    // Column (sample) labels, rotated
    ctx.textAlign = "right";
    const colLabelY = py(-COL_LABEL_GAP);
    for (let j = 0; j < N_COLS; j++) {
      ctx.save();
      ctx.translate(px(j), colLabelY);
      ctx.rotate(-Math.PI / 4);
      ctx.fillText(colLabels[j], 0, 0);
      ctx.restore();
    }

    // Colorbar (z-score scale)
    const cbarBase = N_COLS - 1 + ROW_LABEL_GAP + ROW_LABEL_W + CBAR_GAP;
    const cbarX1 = px(cbarBase);
    const cbarX2 = px(cbarBase + CBAR_W);
    const cbarYTop = py(topRowY + 0.5);
    const cbarYBottom = py(-0.5);
    const gradient = ctx.createLinearGradient(0, cbarYTop, 0, cbarYBottom);
    t.divFields.forEach(([p, hex]) => gradient.addColorStop(p, hex));
    ctx.fillStyle = gradient;
    ctx.fillRect(Math.min(cbarX1, cbarX2), cbarYTop, Math.abs(cbarX2 - cbarX1), cbarYBottom - cbarYTop);
    ctx.strokeStyle = t.ink;
    ctx.lineWidth = 1;
    ctx.strokeRect(Math.min(cbarX1, cbarX2), cbarYTop, Math.abs(cbarX2 - cbarX1), cbarYBottom - cbarYTop);

    ctx.fillStyle = t.inkSoft;
    ctx.font = `${LABEL_FONT}px sans-serif`;
    ctx.textAlign = "left";
    ctx.textBaseline = "middle";
    const cbarLabelX = Math.max(cbarX1, cbarX2) + 8;
    for (let v = -maxAbs; v <= maxAbs; v++) {
      const y = cbarYBottom + ((v + maxAbs) / (2 * maxAbs)) * (cbarYTop - cbarYBottom);
      ctx.fillText(v > 0 ? `+${v}` : `${v}`, cbarLabelX, y);
    }
    ctx.save();
    ctx.translate(cbarLabelX + 44, (cbarYTop + cbarYBottom) / 2);
    ctx.rotate(-Math.PI / 2);
    ctx.fillStyle = t.ink;
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText(EXPRESSION, 0, 0);
    ctx.restore();
    ctx.textAlign = "left";

    // Group legend (top-left corner, outside both dendrograms) — an elevated
    // panel with aligned swatch/label columns so it reads as one polished block.
    const swatchSize = 13;
    const swatchGap = 9;
    const rowStep = 20;
    const sectionGap = 12;
    const panelPad = 12;
    ctx.font = `${LABEL_FONT}px sans-serif`;
    const legendSections = [
      { header: PATHWAY, rows: geneGroups.map((g) => [g, geneGroupColor[g]]) },
      { header: SAMPLE_GROUP, rows: sampleGroups.map((g) => [g, sampleGroupColor[g]]) },
    ];
    if (cellPoints.some((p) => p.v == null)) legendSections.push({ header: "Value", rows: [["Missing", MISSING]] });
    let maxTextWidth = 0;
    legendSections.forEach((section) => {
      maxTextWidth = Math.max(maxTextWidth, ctx.measureText(section.header).width);
      section.rows.forEach(([label]) => {
        maxTextWidth = Math.max(maxTextWidth, ctx.measureText(label).width);
      });
    });
    const panelW = panelPad * 2 + swatchSize + swatchGap + maxTextWidth;
    const panelH =
      panelPad * 2 +
      legendSections.reduce((sum, section) => sum + rowStep * (1 + section.rows.length), 0) +
      sectionGap * (legendSections.length - 1);
    const panelX = chartArea.left + 4;
    const panelY = chartArea.top + 4;

    ctx.fillStyle = t.elevatedBg;
    ctx.strokeStyle = t.grid;
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.roundRect(panelX, panelY, panelW, panelH, 6);
    ctx.fill();
    ctx.stroke();

    ctx.textAlign = "left";
    ctx.textBaseline = "middle";
    const legendX = panelX + panelPad;
    let legendY = panelY + panelPad + rowStep * 0.7;
    legendSections.forEach((section, idx) => {
      ctx.fillStyle = t.ink;
      ctx.fillText(section.header, legendX, legendY);
      legendY += rowStep;
      section.rows.forEach(([label, color]) => {
        ctx.fillStyle = color;
        ctx.fillRect(legendX, legendY - swatchSize / 2, swatchSize, swatchSize);
        ctx.fillStyle = t.inkSoft;
        ctx.fillText(label, legendX + swatchSize + swatchGap, legendY);
        legendY += rowStep;
      });
      if (idx < legendSections.length - 1) legendY += sectionGap;
    });

    ctx.restore();
  },
};

// --- Mount + chart -----------------------------------------------------------
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

const title = "heatmap-clustered · javascript · chartjs · anyplot.ai";
const titleFontSize = Math.round(22 * Math.min(1, 67 / title.length));

new Chart(canvas, {
  type: "scatter",
  data: {
    datasets: [
      {
        label: "Expression",
        data: cellPoints,
        pointStyle: "rect",
        // a rect point has a side of radius * sqrt(2): size it to one cell of the axis units
        pointRadius: (c) => {
          const { x, y } = c.chart.scales;
          if (!x || !y) return 20;
          const cell = Math.min(Math.abs(x.getPixelForValue(1) - x.getPixelForValue(0)), Math.abs(y.getPixelForValue(1) - y.getPixelForValue(0)));
          return cell / Math.SQRT2;
        },
        pointHoverRadius: (c) => {
          const { x, y } = c.chart.scales;
          if (!x || !y) return 20;
          return Math.min(Math.abs(x.getPixelForValue(1) - x.getPixelForValue(0)), Math.abs(y.getPixelForValue(1) - y.getPixelForValue(0))) / Math.SQRT2;
        },
        backgroundColor: cellPoints.map((p) => divergingColor(p.v)),
        borderColor: t.pageBg, // page-colored separators between cells
        borderWidth: 3,
        hoverBackgroundColor: cellPoints.map((p) => divergingColor(p.v)),
        hoverBorderColor: t.pageBg,
        hoverBorderWidth: 3,
      },
      {
        type: "line",
        label: "Sample clustering",
        data: colDendroPoints,
        borderColor: t.inkSoft,
        borderWidth: 1.5,
        pointRadius: 0,
        fill: false,
        spanGaps: false,
        tension: 0,
      },
      {
        type: "line",
        label: "Gene clustering",
        data: rowDendroPoints,
        borderColor: t.inkSoft,
        borderWidth: 1.5,
        pointRadius: 0,
        fill: false,
        spanGaps: false,
        tension: 0,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    interaction: { mode: "nearest", intersect: true },
    layout: { padding: 8 },
    plugins: {
      title: { display: true, text: title, color: t.ink, font: { size: titleFontSize } },
      legend: { display: false },
      tooltip: {
        filter: (item) => item.datasetIndex === 0,
        titleFont: { size: LABEL_FONT },
        bodyFont: { size: LABEL_FONT },
        callbacks: {
          title: (items) => `${GENE}: ${items[0].raw.row} · ${SAMPLE}: ${items[0].raw.col}`,
          label: (item) => `${EXPRESSION}: ${item.raw.v == null ? "missing" : item.raw.v.toFixed(2)}`,
        },
      },
    },
    scales: {
      x: { type: "linear", min: xMin, max: xMax, display: false, grid: { display: false } },
      y: { type: "linear", min: yMin, max: yMax, display: false, grid: { display: false } },
    },
  },
  plugins: [clusteredHeatmapPlugin],
});
