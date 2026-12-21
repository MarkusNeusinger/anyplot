// anyplot.ai
// dendrogram-radial: Radial Dendrogram
// Library: chartjs 4.6.1 | JavaScript 22.24.0
// Quality: pending | Updated: 2026-12-21
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your table's column names
const LEAF = "Sample";  // role: labels
const FEATURES = ["CD3E", "CD19", "NKG7", "CD14", "CLEC9A"];  // role: feature_
const CELL_TYPE = "Cell type";  // role: clusters

// Data: replace this block with your own rows, one object per leaf
// Synthetic marker-gene expression per immune cell subtype, drawn with a
// fixed-seed LCG so the noise is reproducible without a browser RNG.
const data = (() => {
  let state = 42;
  const rng = () => {
    state = (Math.imul(1664525, state) + 1013904223) >>> 0;
    return state / 4294967296;
  };
  const gaussian = () => {
    const u1 = Math.max(rng(), 1e-9);
    const u2 = rng();
    return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
  };
  const types = [
    { name: "T cells", prefix: "T", center: [8.5, 0.5, 0.8, 0.6, 0.4] },
    { name: "B cells", prefix: "B", center: [0.6, 8.2, 0.5, 0.7, 0.9] },
    { name: "NK cells", prefix: "NK", center: [0.9, 0.4, 8.0, 0.5, 0.6] },
    { name: "Monocytes", prefix: "Mo", center: [0.5, 0.6, 0.4, 8.3, 1.2] },
    { name: "Dendritic cells", prefix: "DC", center: [0.7, 0.8, 0.6, 1.5, 7.9] },
  ];
  const rows = [];
  types.forEach((c) => {
    for (let s = 1; s <= 6; s++) {
      const row = { [LEAF]: `${c.prefix}-${String(s).padStart(2, "0")}`, [CELL_TYPE]: c.name };
      FEATURES.forEach((f, k) => {
        row[f] = c.center[k] + gaussian() * 0.8;
      });
      rows.push(row);
    }
  });
  return rows;
})();

// Plot: reads only data and the constants above
// A leaf with a missing measurement is left out before the linkage.
const rows = data.filter((d) => FEATURES.every((f) => d[f] != null));
const clusterNames = [...new Set(rows.map((d) => d[CELL_TYPE]))];
const samples = rows.map((d, id) => ({
  id,
  name: d[LEAF],
  cluster: clusterNames.indexOf(d[CELL_TYPE]),
  vec: FEATURES.map((f) => d[f]),
}));
const n = samples.length;
const nodeCount = 2 * n - 1;

// --- Hierarchical clustering (average linkage / UPGMA) ----------------------
// Produces a scipy-style linkage matrix: rows [childA, childB, distance, size].
const D = Array.from({ length: nodeCount }, () => new Array(nodeCount).fill(Infinity));
for (let i = 0; i < n; i++) {
  for (let j = i + 1; j < n; j++) {
    let sq = 0;
    for (let k = 0; k < samples[i].vec.length; k++) {
      const d = samples[i].vec[k] - samples[j].vec[k];
      sq += d * d;
    }
    const dist = Math.sqrt(sq);
    D[i][j] = dist;
    D[j][i] = dist;
  }
}

const clusterSize = new Array(nodeCount).fill(1);
const active = new Set(Array.from({ length: n }, (_, i) => i));
const linkage = [];
let nextId = n;
while (active.size > 1) {
  let best = { a: -1, b: -1, d: Infinity };
  const ids = Array.from(active);
  for (let i = 0; i < ids.length; i++) {
    for (let j = i + 1; j < ids.length; j++) {
      const a = ids[i], b = ids[j];
      if (D[a][b] < best.d) best = { a, b, d: D[a][b] };
    }
  }
  const { a, b, d } = best;
  const newId = nextId++;
  const newSize = clusterSize[a] + clusterSize[b];
  active.forEach((c) => {
    if (c === a || c === b) return;
    const avg = (clusterSize[a] * D[a][c] + clusterSize[b] * D[b][c]) / newSize;
    D[newId][c] = avg;
    D[c][newId] = avg;
  });
  clusterSize[newId] = newSize;
  active.delete(a);
  active.delete(b);
  active.add(newId);
  linkage.push([a, b, d, newSize]);
}
const root = nextId - 1;
const maxHeight = Math.max(...linkage.map((row) => row[2]));

// --- Radial layout: leaves on the rim, root at the center -------------------
// Leaf order follows a recursive left+right traversal from the root so every
// subtree occupies a contiguous angular span (standard dendrogram ordering).
function leafOrder(nodeId) {
  if (nodeId < n) return [nodeId];
  const [a, b] = linkage[nodeId - n];
  return leafOrder(a).concat(leafOrder(b));
}
const order = leafOrder(root);

const angleOf = new Array(nodeCount).fill(0);
const radiusOf = new Array(nodeCount).fill(0);
const clusterOf = new Array(nodeCount).fill(null);

order.forEach((leafId, idx) => {
  angleOf[leafId] = Math.PI / 2 - idx * ((2 * Math.PI) / n);
  radiusOf[leafId] = 1;
  clusterOf[leafId] = samples[leafId].cluster;
});
for (let id = n; id < nodeCount; id++) {
  const [a, b, height] = linkage[id - n];
  angleOf[id] = (angleOf[a] + angleOf[b]) / 2;
  radiusOf[id] = 1 - height / maxHeight;
  clusterOf[id] = clusterOf[a] === clusterOf[b] ? clusterOf[a] : null;
}

// --- Mount -------------------------------------------------------------------
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// --- Datasets: the tree itself, one line dataset per colour -----------------
// Every merge arc and radial branch is a polyline of scatter points (null
// points break the line between pieces); leaf points carry the markers.
const ARC_STEPS = 24;
const paths = clusterNames.map(() => []);
const backbone = [];
const pathOf = (cluster) => (cluster === null ? backbone : paths[cluster]);
const at = (r, theta) => ({ x: r * Math.cos(theta), y: r * Math.sin(theta) });
const GAP = { x: null, y: null };
for (let id = n; id < nodeCount; id++) {
  const [a, b] = linkage[id - n];
  const arc = pathOf(clusterOf[id]);
  for (let s = 0; s <= ARC_STEPS; s++) {
    arc.push(at(radiusOf[id], angleOf[a] + ((angleOf[b] - angleOf[a]) * s) / ARC_STEPS));
  }
  arc.push(GAP);
  [a, b].forEach((child) => {
    const seg = pathOf(clusterOf[child]);
    seg.push(at(radiusOf[id], angleOf[child]));
    if (child < n) seg.push({ ...at(1, angleOf[child]), leaf: true, name: samples[child].name });
    else seg.push(at(radiusOf[child], angleOf[child]));
    seg.push(GAP);
  });
}
const lineStyle = (color) => ({
  showLine: true,
  borderColor: color,
  borderWidth: 2.5,
  borderCapStyle: "round",
  borderJoinStyle: "round",
  backgroundColor: color,
  pointBorderColor: t.pageBg,
  pointBorderWidth: 1.5,
  pointStyle: "circle",
  pointRadius: (c) => (c.raw && c.raw.leaf ? 7 : 0),
  pointHoverRadius: (c) => (c.raw && c.raw.leaf ? 9 : 0),
  pointHitRadius: (c) => (c.raw && c.raw.leaf ? 8 : 0),
});
const datasets = [
  ...clusterNames.map((name, i) => ({ label: name, data: paths[i], ...lineStyle(t.palette[i]) })),
  { label: "Between clusters", data: backbone, ...lineStyle(t.inkSoft) },
];

// --- Plugin: force the x/y linear scales into an exact 1:1 pixel ratio ------
// The title + bottom legend consume unequal vertical space, so the naive
// scatter chart area is not a perfect square. Chart.js's own layout gives us
// the true chart area only after the first pass, so we widen the shorter axis
// once (in afterLayout) and trigger a single corrective update.
const squareAxesPlugin = {
  id: "squareAxes",
  afterLayout(chart) {
    if (chart.$anyplotSquared) return;
    const area = chart.chartArea;
    const w = area.right - area.left;
    const h = area.bottom - area.top;
    const xs = chart.scales.x;
    const xRange = xs.max - xs.min;
    const newYRange = xRange * (h / w);
    chart.options.scales.y.min = -newYRange / 2;
    chart.options.scales.y.max = newYRange / 2;
    chart.$anyplotSquared = true;
    chart.update();
  },
};

// --- Plugin: distance rings with their values, root dot, leaf labels -------
const dendrogramPlugin = {
  id: "radialDendrogram",
  beforeDatasetsDraw(chart) {
    const { ctx, scales } = chart;
    const xs = scales.x, ys = scales.y;
    const cx = xs.getPixelForValue(0);
    const cy = ys.getPixelForValue(0);
    const px = (r) => Math.abs(xs.getPixelForValue(r) - cx);

    // Distance reference rings (subtle, matches the style guide's grid opacity).
    ctx.save();
    ctx.strokeStyle = t.grid;
    ctx.lineWidth = 1;
    [0.25, 0.5, 0.75, 1.0].forEach((frac) => {
      ctx.beginPath();
      ctx.arc(cx, cy, px(frac), 0, Math.PI * 2);
      ctx.stroke();
    });
    ctx.restore();

    // Ring values: merge distance = maxHeight * (1 - radius), set in the gap
    // between the first two leaves where no branch runs.
    ctx.save();
    ctx.font = '12px -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif';
    ctx.fillStyle = t.inkSoft;
    ctx.strokeStyle = t.pageBg;
    ctx.lineWidth = 4;
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    const gapAngle = Math.PI / 2 - Math.PI / n;
    [0.25, 0.5, 0.75, 1.0].forEach((frac) => {
      const label = (maxHeight * (1 - frac)).toFixed(1);
      const x = cx + px(frac) * Math.cos(gapAngle);
      const y = cy - px(frac) * Math.sin(gapAngle);
      ctx.strokeText(label, x, y);
      ctx.fillText(label, x, y);
    });
    ctx.restore();

    // Root anchor.
    ctx.save();
    ctx.fillStyle = t.inkSoft;
    ctx.beginPath();
    ctx.arc(cx, cy, 5, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();
  },
  afterDatasetsDraw(chart) {
    const { ctx, scales } = chart;
    const xs = scales.x, ys = scales.y;
    const cx = xs.getPixelForValue(0);
    const cy = ys.getPixelForValue(0);
    const labelRadius = 1.14;

    ctx.save();
    ctx.font = '13px -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif';
    ctx.fillStyle = t.inkSoft;
    ctx.textBaseline = "middle";
    order.forEach((leafId) => {
      const theta = angleOf[leafId];
      const lx = xs.getPixelForValue(labelRadius * Math.cos(theta));
      const ly = ys.getPixelForValue(labelRadius * Math.sin(theta));
      const rot = Math.atan2(ly - cy, lx - cx);
      const flip = Math.cos(rot) < 0;
      ctx.save();
      ctx.translate(lx, ly);
      ctx.rotate(flip ? rot + Math.PI : rot);
      ctx.textAlign = flip ? "right" : "left";
      ctx.fillText(samples[leafId].name, flip ? -4 : 4, 0);
      ctx.restore();
    });
    ctx.restore();
  },
};

// --- Chart -------------------------------------------------------------------
new Chart(canvas, {
  type: "scatter",
  data: { datasets },
  plugins: [squareAxesPlugin, dendrogramPlugin],
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: 24 },
    scales: {
      x: { type: "linear", min: -1.42, max: 1.42, display: false, grid: { display: false } },
      y: { type: "linear", min: -1.42, max: 1.42, display: false, grid: { display: false } },
    },
    interaction: { mode: "nearest", intersect: true },
    plugins: {
      title: {
        display: true,
        text: "dendrogram-radial · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
        padding: { bottom: 16 },
      },
      legend: {
        display: true,
        position: "bottom",
        labels: {
          color: t.ink,
          font: { size: 14 },
          boxWidth: 14,
          usePointStyle: true,
          padding: 18,
          filter: (item) => item.text !== "Between clusters",
        },
      },
      tooltip: {
        backgroundColor: t.elevatedBg,
        titleColor: t.ink,
        bodyColor: t.inkSoft,
        borderColor: t.grid,
        borderWidth: 1,
        filter: (item) => Boolean(item.raw && item.raw.leaf),
        callbacks: {
          title: (items) => (items[0] ? items[0].raw.name : ""),
          label: (item) => item.dataset.label,
        },
      },
    },
  },
});
