// anyplot.ai
// heatmap-clustered: Clustered Heatmap
// Library: echarts 6.1.0 | JavaScript 22.24.0
// Quality: pending | Updated: 2026-12-19

//# anyplot-orientation: square
// Columns: set these to your table's column names
const SHOP = "Shop";  // role: y
const CATEGORY = "Category";  // role: x
const ZSCORE = "Sales per customer (z-score per category)";  // role: value

// Data: replace this block with your own records, one object per cell (y, x, value)
// 20 invented shops and 10 product categories. Each shop sits somewhere on two
// continuous latent axes (transit-and-visitor trade vs. residential trade), so
// similarity between shops and between categories is graded, not split into
// tight blocks. Sales per customer are z-scored per category over all shops
// (mean 0, standard deviation 1). A fixed-seed LCG + Box-Muller stands in for
// a seeded RNG (the browser has none).
const data = (() => {
  const NOISE = 0.8;
  let state = 42;
  const uniform = () => {
    state = (state * 1664525 + 1013904223) % 4294967296;
    return state / 4294967296;
  };
  const gaussian = () => Math.sqrt(-2 * Math.log(Math.max(uniform(), 1e-9))) * Math.cos(2 * Math.PI * uniform());
  const shopNames = [
    "Main Station", "Airport", "Harbor Market", "Old Town", "University", "Riverside", "Central Plaza",
    "Hilltop", "Lakeside", "Westgate", "Maple Court", "Sunset Mall", "Park Avenue", "Elm Street",
    "Fairview", "Northfield", "Cedar Grove", "Brookside", "Greenway", "Oakridge",
  ];
  const categoryLoadings = [
    ["Snacks", 1.0, 0.1],
    ["Pet food", -0.6, 0.9],
    ["Beverages", 0.9, -0.3],
    ["Fresh produce", -0.8, 0.4],
    ["Bakery", 0.1, 0.8],
    ["Dairy", -0.7, 0.7],
    ["Frozen meals", 0.5, -0.8],
    ["Cleaning supplies", -0.9, -0.2],
    ["Baby care", -0.4, 0.5],
    ["Magazines", 0.8, -0.6],
  ];
  const factors = shopNames.map(() => [gaussian(), gaussian()]);
  const raw = factors.map(([f1, f2]) =>
    categoryLoadings.map(([, l1, l2]) => f1 * l1 + f2 * l2 + gaussian() * NOISE),
  );
  const stats = categoryLoadings.map((_, j) => {
    const mean = raw.reduce((s, row) => s + row[j], 0) / raw.length;
    const variance = raw.reduce((s, row) => s + (row[j] - mean) ** 2, 0) / raw.length;
    return { mean, std: Math.sqrt(variance) || 1 };
  });
  return raw.flatMap((row, i) =>
    categoryLoadings.map(([name], j) => ({
      [SHOP]: shopNames[i],
      [CATEGORY]: name,
      [ZSCORE]: (row[j] - stats[j].mean) / stats[j].std,
    })),
  );
})();

// Plot: reads only data and the constants above
const t = window.ANYPLOT_TOKENS;

// Pivot the long table: rows and columns in order of appearance, a missing
// cell stays null (drawn uncolored, never zero).
const shops = [...new Set(data.map((d) => d[SHOP]))];
const categories = [...new Set(data.map((d) => d[CATEGORY]))];
const cellValue = new Map(data.map((d) => [`${d[SHOP]}\u0000${d[CATEGORY]}`, d[ZSCORE]]));
const matrix = shops.map((c) =>
  categories.map((m) => {
    const v = cellValue.get(`${c}\u0000${m}`);
    return Number.isFinite(v) ? v : null;
  }),
);

// Ordering only: a missing cell takes its metric's mean over the cells present.
const columnMean = categories.map((_, j) => {
  const present = matrix.map((row) => row[j]).filter((v) => v != null);
  return present.length ? present.reduce((a, b) => a + b, 0) / present.length : 0;
});
const filled = matrix.map((row) => row.map((v, j) => v ?? columnMean[j]));

// --- Hierarchical clustering (Ward's method, Euclidean distance) ------------
// Agglomerative clustering over arbitrary vectors. Ward's linkage distance
// between two clusters is computed directly from their centroids and sizes —
// mathematically equivalent to the Lance-Williams recursion — so heights are
// non-decreasing and comparable across the whole tree.
const wardCluster = (vectors) => {
  const n = vectors.length;
  const euclidean = (a, b) => Math.sqrt(a.reduce((s, v, i) => s + (v - b[i]) ** 2, 0));

  const centroid = new Map();
  const size = new Map();
  const height = new Map();
  const left = new Map();
  const right = new Map();
  const active = new Set();
  for (let i = 0; i < n; i++) {
    centroid.set(i, vectors[i]);
    size.set(i, 1);
    height.set(i, 0);
    active.add(i);
  }

  const wardDistance = (i, j) => {
    const ni = size.get(i);
    const nj = size.get(j);
    const factor = Math.sqrt((2 * ni * nj) / (ni + nj));
    return factor * euclidean(centroid.get(i), centroid.get(j));
  };

  let nextId = n;
  for (let step = 0; step < n - 1; step++) {
    const activeList = [...active];
    let bestI = -1;
    let bestJ = -1;
    let bestDist = Infinity;
    for (let a = 0; a < activeList.length; a++) {
      for (let b = a + 1; b < activeList.length; b++) {
        const d = wardDistance(activeList[a], activeList[b]);
        if (d < bestDist) {
          bestDist = d;
          bestI = activeList[a];
          bestJ = activeList[b];
        }
      }
    }
    const ni = size.get(bestI);
    const nj = size.get(bestJ);
    const merged = centroid.get(bestI).map((v, k) => (v * ni + centroid.get(bestJ)[k] * nj) / (ni + nj));
    const id = nextId++;
    centroid.set(id, merged);
    size.set(id, ni + nj);
    height.set(id, bestDist);
    left.set(id, bestI);
    right.set(id, bestJ);
    active.delete(bestI);
    active.delete(bestJ);
    active.add(id);
  }

  const root = nextId - 1;
  const leafOrder = [];
  const collectLeaves = (id) => {
    if (id < n) {
      leafOrder.push(id);
      return;
    }
    collectLeaves(left.get(id));
    collectLeaves(right.get(id));
  };
  collectLeaves(root);

  const position = new Map();
  leafOrder.forEach((leafId, rank) => position.set(leafId, rank));
  const merges = [];
  for (let id = n; id < nextId; id++) {
    const l = left.get(id);
    const r = right.get(id);
    const parentPos = (position.get(l) + position.get(r)) / 2;
    position.set(id, parentPos);
    merges.push({
      posA: position.get(l),
      heightA: height.get(l),
      posB: position.get(r),
      heightB: height.get(r),
      heightP: height.get(id),
    });
  }

  return { leafOrder, merges, maxHeight: height.get(root) };
};

const rowClusters = wardCluster(filled);
const colVectors = categories.map((_, col) => filled.map((row) => row[col]));
const colClusters = wardCluster(colVectors);

const orderedRows = rowClusters.leafOrder.map((i) => shops[i]);
const orderedCols = colClusters.leafOrder.map((j) => categories[j]);
const orderedMatrix = rowClusters.leafOrder.map((i) => colClusters.leafOrder.map((j) => matrix[i][j]));

// --- Heatmap cells + colorbar range ------------------------------------------
const heatmapData = [];
const missingData = [];
let maxAbsValue = 0;
for (let r = 0; r < orderedRows.length; r++) {
  for (let c = 0; c < orderedCols.length; c++) {
    const value = orderedMatrix[r][c];
    if (value == null) {
      missingData.push([c, r, null]);
      continue;
    }
    heatmapData.push([c, r, value]);
    maxAbsValue = Math.max(maxAbsValue, Math.abs(value));
  }
}

// Diverging ramp: the Imprint stops sampled at 256 even steps for visualMap
const rampAt = (stops, v) => {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};
const even = (stops) => Array.from({ length: 256 }, (_, k) => rampAt(stops, k / 255));

// --- Dendrogram bracket data (one row per merge) -----------------------------
const colDendroData = colClusters.merges.map((m) => [m.posA, m.heightA, m.posB, m.heightB, m.heightP]);
const rowDendroData = rowClusters.merges.map((m) => [m.heightA, m.posA, m.heightB, m.posB, m.heightP]);

const colRenderItem = (params, api) => {
  const xA = api.value(0);
  const hA = api.value(1);
  const xB = api.value(2);
  const hB = api.value(3);
  const hP = api.value(4);
  return {
    type: "polyline",
    shape: { points: [api.coord([xA, hA]), api.coord([xA, hP]), api.coord([xB, hP]), api.coord([xB, hB])] },
    style: { stroke: t.inkSoft, lineWidth: 1.6, fill: "none" },
  };
};

const rowRenderItem = (params, api) => {
  const hA = api.value(0);
  const yA = api.value(1);
  const hB = api.value(2);
  const yB = api.value(3);
  const hP = api.value(4);
  return {
    type: "polyline",
    shape: { points: [api.coord([hA, yA]), api.coord([hP, yA]), api.coord([hP, yB]), api.coord([hB, yB])] },
    style: { stroke: t.inkSoft, lineWidth: 1.6, fill: "none" },
  };
};

// --- Init ---------------------------------------------------------------------
const chart = echarts.init(document.getElementById("container"));

// --- Title (scaled to length per anyplot title-fontsize rule) ---------------
const title = "heatmap-clustered · javascript · echarts · anyplot.ai";
const titleFontSize = Math.round(22 * Math.min(1, 67 / title.length));

// --- Layout: heatmap grid + a dendrogram grid on each of its two edges ------
const GRID_LEFT = 195;
const GRID_RIGHT = 250;
const GRID_TOP = 210;
const GRID_BOTTOM = 180;
const ROW_DENDRO_LEFT = 68;
const ROW_DENDRO_WIDTH = 108;
const COL_DENDRO_TOP = 98;
const COL_DENDRO_HEIGHT = 102;
const BAR_RIGHT = 100;
const BAR_WIDTH = 22;
const BAR_HEIGHT = 420;
// Symmetric color domain rounded up to a whole sigma, so integer ticks land on round values
const barMax = Math.max(1, Math.ceil(maxAbsValue));
const barStops = even(t.divFields).map((c, k, a) => ({ offset: k / (a.length - 1), color: c }));

// --- Option -------------------------------------------------------------------
chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: title,
    subtext: "Sales of 20 shops by category, reordered by Ward's hierarchical clustering (Euclidean distance)",
    left: "center",
    top: 22,
    textStyle: { color: t.ink, fontSize: titleFontSize, fontWeight: 500 },
    subtextStyle: { color: t.inkSoft, fontSize: 14 },
  },
  grid: [
    { left: GRID_LEFT, right: GRID_RIGHT, top: GRID_TOP, bottom: GRID_BOTTOM },
    { left: GRID_LEFT, right: GRID_RIGHT, top: COL_DENDRO_TOP, height: COL_DENDRO_HEIGHT },
    { left: ROW_DENDRO_LEFT, width: ROW_DENDRO_WIDTH, top: GRID_TOP, bottom: GRID_BOTTOM },
    { right: BAR_RIGHT, width: BAR_WIDTH, top: GRID_TOP, height: BAR_HEIGHT },
  ],
  xAxis: [
    {
      type: "category",
      gridIndex: 0,
      data: orderedCols,
      axisLine: { lineStyle: { color: t.inkSoft } },
      axisTick: { show: false },
      axisLabel: { color: t.inkSoft, fontSize: 14, rotate: 45 },
    },
    // Leaf i sits at position i, the centre of its cell: a value axis keeps a stem
    // midway between its two branches, which a category axis would snap to a cell.
    { type: "value", gridIndex: 1, min: -0.5, max: orderedCols.length - 0.5, show: false },
    {
      type: "value",
      gridIndex: 2,
      min: 0,
      max: rowClusters.maxHeight * 1.08,
      inverse: true,
      show: false,
    },
    { type: "value", gridIndex: 3, min: 0, max: 1, show: false },
  ],
  yAxis: [
    {
      type: "category",
      gridIndex: 0,
      data: orderedRows,
      inverse: true,
      position: "right",
      axisLine: { lineStyle: { color: t.inkSoft } },
      axisTick: { show: false },
      axisLabel: { color: t.inkSoft, fontSize: 13 },
    },
    {
      type: "value",
      gridIndex: 1,
      min: 0,
      max: colClusters.maxHeight * 1.08,
      show: false,
    },
    { type: "value", gridIndex: 2, min: -0.5, max: orderedRows.length - 0.5, inverse: true, show: false },
    {
      type: "value",
      gridIndex: 3,
      min: -barMax,
      max: barMax,
      position: "right",
      interval: 1,
      axisLine: { show: false },
      axisTick: { show: true, length: 5, lineStyle: { color: t.inkSoft } },
      splitLine: { show: false },
      axisLabel: { color: t.inkSoft, fontSize: 14, margin: 10, formatter: (v) => (v < 0 ? "−" : "") + Math.abs(v) },
    },
  ],
  graphic: [
    {
      type: "rect",
      right: BAR_RIGHT,
      top: GRID_TOP,
      shape: { width: BAR_WIDTH, height: BAR_HEIGHT },
      style: { fill: { type: "linear", x: 0, y: 0, x2: 0, y2: 1, colorStops: barStops.slice().reverse().map((s) => ({ offset: 1 - s.offset, color: s.color })) } },
    },
    {
      type: "text",
      right: BAR_RIGHT - 70,
      top: GRID_TOP + BAR_HEIGHT / 2,
      rotation: Math.PI / 2,
      style: { text: ZSCORE, fill: t.inkSoft, fontSize: 15, textAlign: "center", textVerticalAlign: "middle" },
    },
  ],
  tooltip: {
    trigger: "item",
    confine: true,
    formatter: (p) =>
      p.seriesType !== "heatmap"
        ? ""
        : `${orderedRows[p.value[1]]}<br>${orderedCols[p.value[0]]}<br>${ZSCORE}: ${p.value[2] == null ? "missing" : p.value[2].toFixed(2)}`,
  },
  visualMap: {
    type: "continuous",
    min: -barMax,
    max: barMax,
    show: false,
    seriesIndex: 0,
    inRange: { color: even(t.divFields) },
  },
  series: [
    {
      type: "heatmap",
      xAxisIndex: 0,
      yAxisIndex: 0,
      data: heatmapData,
      itemStyle: { borderColor: t.pageBg, borderWidth: 1 },
    },
    {
      // A missing cell still draws: a muted gray, never the color of a zero
      type: "heatmap",
      xAxisIndex: 0,
      yAxisIndex: 0,
      data: missingData,
      itemStyle: { color: t.inkSoft, opacity: 0.3, borderColor: t.pageBg, borderWidth: 1 },
    },
    {
      type: "custom",
      coordinateSystem: "cartesian2d",
      xAxisIndex: 1,
      yAxisIndex: 1,
      data: colDendroData,
      renderItem: colRenderItem,
      clip: false,
      silent: true,
    },
    {
      type: "custom",
      coordinateSystem: "cartesian2d",
      xAxisIndex: 2,
      yAxisIndex: 2,
      data: rowDendroData,
      renderItem: rowRenderItem,
      clip: false,
      silent: true,
    },
  ],
});
