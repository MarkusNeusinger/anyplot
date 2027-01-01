// anyplot.ai
// dendrogram-radial: Radial Dendrogram
// Library: highcharts 13.1.1 | JavaScript 22.24.0
// Quality: pending | Updated: 2026-12-21
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const LABEL = "species";  // role: labels
const FEATURES = ["wingspan_cm", "beak_length_mm"];  // role: feature_
// The known bird group is drawn as the outer ring
const GROUP = "family";  // role: clusters
const [WINGSPAN, BEAK] = FEATURES;

// Data: one row per leaf (bird species), measurements plus its known bird group
const data = [
  { [LABEL]: "Golden Eagle", [WINGSPAN]: 204, [BEAK]: 48, [GROUP]: "Raptors" },
  { [LABEL]: "Red-tailed Hawk", [WINGSPAN]: 127, [BEAK]: 32, [GROUP]: "Raptors" },
  { [LABEL]: "Peregrine Falcon", [WINGSPAN]: 104, [BEAK]: 22, [GROUP]: "Raptors" },
  { [LABEL]: "Barn Owl", [WINGSPAN]: 107, [BEAK]: 22, [GROUP]: "Raptors" },
  { [LABEL]: "Osprey", [WINGSPAN]: 168, [BEAK]: 40, [GROUP]: "Raptors" },
  { [LABEL]: "Kestrel", [WINGSPAN]: 71, [BEAK]: 14, [GROUP]: "Raptors" },
  { [LABEL]: "Mallard Duck", [WINGSPAN]: 89, [BEAK]: 55, [GROUP]: "Waterfowl" },
  { [LABEL]: "Canada Goose", [WINGSPAN]: 155, [BEAK]: 50, [GROUP]: "Waterfowl" },
  { [LABEL]: "Trumpeter Swan", [WINGSPAN]: 200, [BEAK]: 70, [GROUP]: "Waterfowl" },
  { [LABEL]: "Wood Duck", [WINGSPAN]: 74, [BEAK]: 33, [GROUP]: "Waterfowl" },
  { [LABEL]: "Northern Pintail", [WINGSPAN]: 88, [BEAK]: 45, [GROUP]: "Waterfowl" },
  { [LABEL]: "Green-winged Teal", [WINGSPAN]: 61, [BEAK]: 28, [GROUP]: "Waterfowl" },
  { [LABEL]: "House Sparrow", [WINGSPAN]: 24, [BEAK]: 11, [GROUP]: "Songbirds" },
  { [LABEL]: "American Robin", [WINGSPAN]: 36, [BEAK]: 17, [GROUP]: "Songbirds" },
  { [LABEL]: "Blue Jay", [WINGSPAN]: 41, [BEAK]: 20, [GROUP]: "Songbirds" },
  { [LABEL]: "Northern Cardinal", [WINGSPAN]: 31, [BEAK]: 14, [GROUP]: "Songbirds" },
  { [LABEL]: "Black-capped Chickadee", [WINGSPAN]: 19, [BEAK]: 8, [GROUP]: "Songbirds" },
  { [LABEL]: "American Goldfinch", [WINGSPAN]: 22, [BEAK]: 9, [GROUP]: "Songbirds" },
  { [LABEL]: "Spotted Sandpiper", [WINGSPAN]: 37, [BEAK]: 22, [GROUP]: "Shorebirds" },
  { [LABEL]: "Semipalmated Plover", [WINGSPAN]: 43, [BEAK]: 13, [GROUP]: "Shorebirds" },
  { [LABEL]: "American Avocet", [WINGSPAN]: 71, [BEAK]: 40, [GROUP]: "Shorebirds" },
  { [LABEL]: "Marbled Godwit", [WINGSPAN]: 76, [BEAK]: 80, [GROUP]: "Shorebirds" },
  { [LABEL]: "Long-billed Curlew", [WINGSPAN]: 91, [BEAK]: 130, [GROUP]: "Shorebirds" },
  { [LABEL]: "Dunlin", [WINGSPAN]: 38, [BEAK]: 32, [GROUP]: "Shorebirds" },
];

// Plot: Ward linkage from the feature columns, a cut into clusters, drawn radially
const N_CLUSTERS = 4;
const mean = (arr) => arr.reduce((sum, v) => sum + v, 0) / arr.length;
const std = (arr) => {
  const m = mean(arr);
  return Math.sqrt(mean(arr.map((v) => (v - m) ** 2)));
};
const n = data.length;
// Features in different units are standardized (z-scores) before the linkage
const columns = FEATURES.map((f) => {
  const values = data.map((d) => d[f]);
  const m = mean(values);
  const sd = std(values) || 1;
  return values.map((v) => (v - m) / sd);
});
const points = data.map((_, i) => columns.map((col) => col[i]));
const sqDist = (a, b) => a.reduce((sum, v, k) => sum + (v - b[k]) ** 2, 0);

// Ward linkage, rows in scipy format [idA, idB, distance, mergedSize]: each step merges
// the pair with the smallest increase of within-cluster variance
const linkage = [];
let active = points.map((p, i) => ({ id: i, size: 1, center: p }));
let nextId = n;
while (active.length > 1) {
  let best = { i: 0, j: 1, d: Infinity };
  for (let i = 0; i < active.length; i += 1) {
    for (let j = i + 1; j < active.length; j += 1) {
      const a = active[i];
      const b = active[j];
      const d = Math.sqrt(((2 * a.size * b.size) / (a.size + b.size)) * sqDist(a.center, b.center));
      if (d < best.d) best = { i, j, d };
    }
  }
  const a = active[best.i];
  const b = active[best.j];
  const size = a.size + b.size;
  const center = a.center.map((v, k) => (v * a.size + b.center[k] * b.size) / size);
  linkage.push([a.id, b.id, best.d, size]);
  active = active.filter((_, idx) => idx !== best.i && idx !== best.j).concat({ id: nextId, size, center });
  nextId += 1;
}

// --- Tree structure: parent links and children per node ------------------------------
const parent = new Map();
const mergeDistance = new Map();
const children = new Map();
linkage.forEach(([a, b, d], i) => {
  const nodeId = n + i;
  parent.set(a, nodeId);
  parent.set(b, nodeId);
  mergeDistance.set(nodeId, d);
  children.set(nodeId, [a, b]);
});
const rootId = n + linkage.length - 1;
const maxDistance = mergeDistance.get(rootId) || 1;

// --- Cut the tree into clusters: undo the last merges; every node below the cut belongs
// to one cluster, the nodes above it join clusters and stay gray
const nClusters = Math.min(N_CLUSTERS, n);
const cutId = 2 * n - nClusters;
const clusterRoots = [];
for (let nodeId = 0; nodeId < cutId; nodeId += 1) {
  if (!parent.has(nodeId) || parent.get(nodeId) >= cutId) clusterRoots.push(nodeId);
}
const leavesOf = (nodeId) => (nodeId < n ? [nodeId] : children.get(nodeId).flatMap(leavesOf));
// Cluster 1 is the largest, ties keep the order of the tree
clusterRoots.sort((a, b) => leavesOf(b).length - leavesOf(a).length);
const CLUSTER_NAMES = clusterRoots.map((_, i) => `Cluster ${i + 1}`);
const CLUSTER_COLORS = clusterRoots.map((_, i) => t.palette[i % t.palette.length]);
const cluster = new Map();
clusterRoots.forEach((rootOfCluster, ci) => {
  const stack = [rootOfCluster];
  while (stack.length) {
    const nodeId = stack.pop();
    cluster.set(nodeId, ci);
    if (nodeId >= n) stack.push(...children.get(nodeId));
  }
});

// Bird groups take the next four palette colors, for the outer ring
const GROUP_NAMES = [...new Set(data.map((d) => d[GROUP]))];
const GROUP_COLORS = GROUP_NAMES.map((_, i) => t.palette[(CLUSTER_NAMES.length + i) % t.palette.length]);

// --- Leaf ordering (in-order traversal) drives angular position -----------------------
const leafOrder = leavesOf(rootId);

// --- Radial layout: leaves on the circumference, root at the center -------------------
const angle = new Map();
const radius = new Map();
leafOrder.forEach((leafId, i) => {
  angle.set(leafId, (2 * Math.PI * i) / n);
  radius.set(leafId, 1);
});
linkage.forEach(([a, b, d], i) => {
  const nodeId = n + i;
  angle.set(nodeId, (angle.get(a) + angle.get(b)) / 2);
  radius.set(nodeId, (maxDistance - d) / maxDistance);
});

const nodeAngleRad = (nodeId) => angle.get(nodeId) - Math.PI / 2;
const toXY = (nodeId) => {
  const r = radius.get(nodeId);
  const a = nodeAngleRad(nodeId);
  return { x: r * Math.cos(a), y: r * Math.sin(a) };
};

// --- Branches: an arc at the parent's radius plus a radial segment out to the child.
// Each segment stays at a fixed radius or a fixed angle, so unrelated branches never cross.
// Colored inside a cluster, gray where clusters merge.
const arcPoints = (r, angleFrom, angleTo) => {
  const steps = Math.max(6, Math.ceil((Math.abs(angleTo - angleFrom) * 180) / Math.PI / 2));
  const pts = [];
  for (let s = 0; s <= steps; s += 1) {
    const a = angleFrom + ((angleTo - angleFrom) * s) / steps;
    pts.push({ x: r * Math.cos(a), y: r * Math.sin(a) });
  }
  return pts;
};
const branchSeries = [];
for (let nodeId = 0; nodeId < 2 * n - 1; nodeId += 1) {
  if (nodeId === rootId) continue;
  const parentId = parent.get(nodeId);
  const arc = arcPoints(radius.get(parentId), nodeAngleRad(parentId), nodeAngleRad(nodeId));
  const inCluster = cluster.has(nodeId) && cluster.has(parentId);
  branchSeries.push({
    type: "line",
    data: [...arc, toXY(nodeId)],
    color: cluster.has(nodeId) ? CLUSTER_COLORS[cluster.get(nodeId)] : t.inkSoft,
    lineWidth: inCluster || (nodeId < n && cluster.has(nodeId)) ? 2.5 : 1.5,
    marker: { enabled: false },
    enableMouseTracking: false,
    showInLegend: false,
  });
}

// --- Outer ring: one segment per leaf, centered on it, colored by bird group ----------
const RING_RADIUS = 1.08;
const halfStep = (0.44 * 2 * Math.PI) / n;
const ringSeries = GROUP_NAMES.map((gname, gi) => {
  const ringData = [];
  data.forEach((d, leafId) => {
    if (d[GROUP] !== gname) return;
    const a = nodeAngleRad(leafId);
    ringData.push(...arcPoints(RING_RADIUS, a - halfStep, a + halfStep), null);
  });
  return {
    type: "line",
    name: gname,
    data: ringData,
    color: GROUP_COLORS[gi],
    lineWidth: 16,
    linecap: "butt",
    marker: { enabled: false },
    enableMouseTracking: false,
    legendSymbol: "rectangle",
    legendIndex: CLUSTER_NAMES.length + gi,
  };
});

// --- Leaves: one scatter series per cluster, so the legend reads as the cluster key ---
const LABEL_GAP = 40; // px from the leaf dot, past the ring
const leafSeries = CLUSTER_NAMES.map((cname, ci) => ({
  type: "scatter",
  name: cname,
  color: CLUSTER_COLORS[ci],
  legendIndex: ci,
  marker: { radius: 5, symbol: "circle", lineWidth: 1, lineColor: t.pageBg },
  tooltip: {
    pointFormat: `<b>{point.name}</b><br/>Cluster: ${cname}<br/>Bird group: {point.options.group}`,
  },
  data: [],
}));
data.forEach((d, leafId) => {
  const name = d[LABEL];
  const { x, y } = toXY(leafId);
  const a = nodeAngleRad(leafId);
  const deg = (a * 180) / Math.PI;
  const rotation = Math.cos(a) < -1e-9 ? 180 - deg : -deg;
  // The label is centered on its own middle, so its center sits half a text length
  // (about 6.5 px per character at 13 px) plus the gap out along the outward direction
  const reach = LABEL_GAP + (name.length * 6.5) / 2;
  leafSeries[cluster.get(leafId)].data.push({
    x,
    y,
    name,
    group: d[GROUP],
    dataLabels: {
      enabled: true,
      format: "{point.name}",
      // Highcharts rotates clockwise on screen while the layout angle is counter-clockwise (y up)
      rotation,
      align: "center",
      verticalAlign: "middle",
      x: reach * Math.cos(a),
      y: -reach * Math.sin(a),
      style: { color: t.ink, fontSize: "13px", fontWeight: "400", textOutline: "none" },
    },
  });
});

// --- Root marker --------------------------------------------------------------------
const rootSeries = {
  type: "scatter",
  name: "Root",
  data: [toXY(rootId)],
  color: t.ink,
  marker: { radius: 6, symbol: "circle" },
  enableMouseTracking: false,
  showInLegend: false,
};

// --- Chart ----------------------------------------------------------------------------
// The plot area is square (margins sum to the same width and height), so the circle stays round
Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "scatter",
    backgroundColor: "transparent",
    animation: false,
    margin: [120, 100, 110, 100],
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "dendrogram-radial · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: "Bird species clustered by wingspan and beak length (Ward linkage) · outer ring: bird group",
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: { min: -1.6, max: 1.6, startOnTick: false, endOnTick: false, visible: false },
  yAxis: { min: -1.6, max: 1.6, startOnTick: false, endOnTick: false, visible: false, title: null },
  legend: {
    width: 640,
    itemWidth: 160,
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  tooltip: { backgroundColor: t.elevatedBg, style: { color: t.ink } },
  // allowOverlap: with many radiating labels, Highcharts' default overlap suppression
  // drops labels whose axis-aligned boxes touch, though the rotated glyphs diverge.
  plotOptions: { series: { animation: false, dataLabels: { allowOverlap: true } } },
  series: [...branchSeries, ...ringSeries, rootSeries, ...leafSeries],
});
