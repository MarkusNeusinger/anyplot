// anyplot.ai
// dendrogram-radial: Radial Dendrogram
// Library: highcharts 13.1.1 | JavaScript 22.24.0
// Quality: pending | Updated: 2026-12-21
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const LABEL = "species";  // role: labels
const FEATURES = ["wingspan_cm", "beak_length_mm"];  // role: feature_
const CLUSTER = "family";  // role: clusters
const [WINGSPAN, BEAK] = FEATURES;

// Data: one row per leaf (bird species), measurements plus a cluster assignment
const data = [
  { [LABEL]: "Golden Eagle", [WINGSPAN]: 204, [BEAK]: 48, [CLUSTER]: "Raptors" },
  { [LABEL]: "Red-tailed Hawk", [WINGSPAN]: 127, [BEAK]: 32, [CLUSTER]: "Raptors" },
  { [LABEL]: "Peregrine Falcon", [WINGSPAN]: 104, [BEAK]: 22, [CLUSTER]: "Raptors" },
  { [LABEL]: "Barn Owl", [WINGSPAN]: 107, [BEAK]: 22, [CLUSTER]: "Raptors" },
  { [LABEL]: "Osprey", [WINGSPAN]: 168, [BEAK]: 40, [CLUSTER]: "Raptors" },
  { [LABEL]: "Kestrel", [WINGSPAN]: 71, [BEAK]: 14, [CLUSTER]: "Raptors" },
  { [LABEL]: "Mallard Duck", [WINGSPAN]: 89, [BEAK]: 55, [CLUSTER]: "Waterfowl" },
  { [LABEL]: "Canada Goose", [WINGSPAN]: 155, [BEAK]: 50, [CLUSTER]: "Waterfowl" },
  { [LABEL]: "Trumpeter Swan", [WINGSPAN]: 200, [BEAK]: 70, [CLUSTER]: "Waterfowl" },
  { [LABEL]: "Wood Duck", [WINGSPAN]: 74, [BEAK]: 33, [CLUSTER]: "Waterfowl" },
  { [LABEL]: "Northern Pintail", [WINGSPAN]: 88, [BEAK]: 45, [CLUSTER]: "Waterfowl" },
  { [LABEL]: "Green-winged Teal", [WINGSPAN]: 61, [BEAK]: 28, [CLUSTER]: "Waterfowl" },
  { [LABEL]: "House Sparrow", [WINGSPAN]: 24, [BEAK]: 11, [CLUSTER]: "Songbirds" },
  { [LABEL]: "American Robin", [WINGSPAN]: 36, [BEAK]: 17, [CLUSTER]: "Songbirds" },
  { [LABEL]: "Blue Jay", [WINGSPAN]: 41, [BEAK]: 20, [CLUSTER]: "Songbirds" },
  { [LABEL]: "Northern Cardinal", [WINGSPAN]: 31, [BEAK]: 14, [CLUSTER]: "Songbirds" },
  { [LABEL]: "Black-capped Chickadee", [WINGSPAN]: 19, [BEAK]: 8, [CLUSTER]: "Songbirds" },
  { [LABEL]: "American Goldfinch", [WINGSPAN]: 22, [BEAK]: 9, [CLUSTER]: "Songbirds" },
  { [LABEL]: "Spotted Sandpiper", [WINGSPAN]: 37, [BEAK]: 22, [CLUSTER]: "Shorebirds" },
  { [LABEL]: "Semipalmated Plover", [WINGSPAN]: 43, [BEAK]: 13, [CLUSTER]: "Shorebirds" },
  { [LABEL]: "American Avocet", [WINGSPAN]: 71, [BEAK]: 40, [CLUSTER]: "Shorebirds" },
  { [LABEL]: "Marbled Godwit", [WINGSPAN]: 76, [BEAK]: 80, [CLUSTER]: "Shorebirds" },
  { [LABEL]: "Long-billed Curlew", [WINGSPAN]: 91, [BEAK]: 130, [CLUSTER]: "Shorebirds" },
  { [LABEL]: "Dunlin", [WINGSPAN]: 38, [BEAK]: 32, [CLUSTER]: "Shorebirds" },
];

// Plot: the linkage is computed from the feature columns, then drawn radially
// --- Standardize traits, then average-linkage (UPGMA) agglomerative clustering --------
const mean = (arr) => arr.reduce((sum, v) => sum + v, 0) / arr.length;
const std = (arr) => {
  const m = mean(arr);
  return Math.sqrt(mean(arr.map((v) => (v - m) ** 2)));
};
// Clusters in order of appearance; the palette goes to them in Imprint order
const FAMILY_NAMES = [...new Set(data.map((d) => d[CLUSTER]))];
const FAMILY_COLORS = FAMILY_NAMES.map((_, i) => t.palette[i % t.palette.length]);
const n = data.length;
// Features in different units are standardized (z-scores) before the linkage
const columns = FEATURES.map((f) => {
  const values = data.map((d) => d[f]);
  const m = mean(values);
  const sd = std(values);
  return values.map((v) => (v - m) / sd);
});
const points = data.map((_, i) => columns.map((col) => col[i]));
const euclidean = (a, b) => Math.hypot(...a.map((v, k) => v - b[k]));

// linkage rows in scipy format: [idA, idB, distance, mergedSize]
const linkage = [];
let clusters = points.map((_, i) => ({ id: i, members: [i] }));
let nextId = n;
while (clusters.length > 1) {
  let best = { i: 0, j: 1, d: Infinity };
  for (let i = 0; i < clusters.length; i += 1) {
    for (let j = i + 1; j < clusters.length; j += 1) {
      let total = 0;
      let count = 0;
      for (const a of clusters[i].members) {
        for (const b of clusters[j].members) {
          total += euclidean(points[a], points[b]);
          count += 1;
        }
      }
      const d = total / count;
      if (d < best.d) best = { i, j, d };
    }
  }
  const a = clusters[best.i];
  const b = clusters[best.j];
  const merged = { id: nextId, members: a.members.concat(b.members) };
  linkage.push([a.id, b.id, best.d, merged.members.length]);
  nextId += 1;
  clusters = clusters.filter((_, idx) => idx !== best.i && idx !== best.j).concat(merged);
}

// --- Tree structure: parent links, merge distance, family purity per node -------------
const parent = new Map();
const mergeDistance = new Map();
const children = new Map();
const family = new Map();
data.forEach((d, leafId) => family.set(leafId, FAMILY_NAMES.indexOf(d[CLUSTER])));
linkage.forEach((row, i) => {
  const nodeId = n + i;
  const [a, b, d] = row;
  parent.set(a, nodeId);
  parent.set(b, nodeId);
  mergeDistance.set(nodeId, d);
  children.set(nodeId, [a, b]);
  const fa = family.get(a);
  const fb = family.get(b);
  family.set(nodeId, fa === fb ? fa : null);
});
const rootId = n + linkage.length - 1;
const maxDistance = mergeDistance.get(rootId);

// --- Leaf ordering (in-order traversal) drives angular position -----------------------
const leafOrder = [];
const collectLeaves = (nodeId) => {
  if (nodeId < n) {
    leafOrder.push(nodeId);
    return;
  }
  const [a, b] = children.get(nodeId);
  collectLeaves(a);
  collectLeaves(b);
};
collectLeaves(rootId);

// --- Radial layout: leaves on the circumference, root at the center -------------------
const angle = new Map();
const radius = new Map();
leafOrder.forEach((leafId, i) => {
  angle.set(leafId, (2 * Math.PI * i) / n);
  radius.set(leafId, 1);
});
linkage.forEach((row, i) => {
  const nodeId = n + i;
  const [a, b, d] = row;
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
// Straight point-to-point connectors can visually cross unrelated branches once a
// subtree spans a wide angle; the arc+radial "elbow" (the classic circular-dendrogram
// convention) never does, because each segment stays either at a fixed radius or a
// fixed angle. Colored while a subtree stays within one family, gray once families merge.
const arcPoints = (r, angleFrom, angleTo) => {
  const steps = Math.max(6, Math.ceil((Math.abs(angleTo - angleFrom) * 180) / Math.PI / 2));
  const pts = [];
  for (let s = 0; s <= steps; s += 1) {
    const a = angleFrom + ((angleTo - angleFrom) * s) / steps;
    pts.push({ x: r * Math.cos(a), y: r * Math.sin(a) });
  }
  return pts;
};
const edgeColor = (childId) => {
  const f = family.get(childId);
  return f === null || f === undefined ? t.inkSoft : FAMILY_COLORS[f];
};
const branchSeries = [];
const totalNodes = 2 * n - 1;
for (let nodeId = 0; nodeId < totalNodes; nodeId += 1) {
  if (nodeId === rootId) continue;
  const parentId = parent.get(nodeId);
  const parentR = radius.get(parentId);
  const arc = arcPoints(parentR, nodeAngleRad(parentId), nodeAngleRad(nodeId));
  const childXY = toXY(nodeId);
  const pure = family.get(nodeId) !== null && family.get(nodeId) !== undefined;
  branchSeries.push({
    type: "line",
    data: [...arc, childXY],
    color: edgeColor(nodeId),
    lineWidth: pure ? 2.5 : 1.5,
    marker: { enabled: false },
    enableMouseTracking: false,
    showInLegend: false,
  });
}

// --- Leaves: one scatter series per family so the legend reads as cluster identity ----
const leafSeriesByFamily = FAMILY_NAMES.map((fname, fi) => ({
  type: "scatter",
  name: fname,
  color: FAMILY_COLORS[fi],
  marker: { radius: 5, symbol: "circle", lineWidth: 1, lineColor: t.pageBg },
  tooltip: { pointFormat: "<b>{point.name}</b>" },
  data: [],
}));
data.forEach((d, leafId) => {
  const name = d[LABEL];
  const fi = FAMILY_NAMES.indexOf(d[CLUSTER]);
  const { x, y } = toXY(leafId);
  const a = nodeAngleRad(leafId);
  const leftHalf = Math.cos(a) < -1e-9;
  const deg = (a * 180) / Math.PI;
  const rotation = leftHalf ? 180 - deg : -deg;
  // The label is centered on its own middle, so its center sits half a text length
  // (about 6.5 px per character at 13 px) plus a gap out along the outward direction
  const reach = 10 + (name.length * 6.5) / 2;
  const dx = reach * Math.cos(a);
  const dy = -reach * Math.sin(a);
  leafSeriesByFamily[fi].data.push({
    x,
    y,
    name,
    dataLabels: {
      enabled: true,
      format: "{point.name}",
      // Highcharts rotates clockwise on screen while the layout angle is counter-clockwise (y up)
      rotation,
      align: "center",
      verticalAlign: "middle",
      x: dx,
      y: dy,
      style: { color: t.ink, fontSize: "13px", fontWeight: "400", textOutline: "none" },
    },
  });
});

// --- Root marker --------------------------------------------------------------------
const rootPoint = toXY(rootId);
const rootSeries = {
  type: "scatter",
  name: "Root",
  data: [rootPoint],
  color: t.ink,
  marker: { radius: 6, symbol: "circle" },
  enableMouseTracking: false,
  showInLegend: false,
};

// --- Chart ----------------------------------------------------------------------------
Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "scatter",
    backgroundColor: "transparent",
    animation: false,
    margin: [150, 100, 50, 100],
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "dendrogram-radial · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: "Bird species clustered by wingspan and beak length (UPGMA linkage)",
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: { min: -1.4, max: 1.4, startOnTick: false, endOnTick: false, visible: false },
  yAxis: { min: -1.4, max: 1.4, startOnTick: false, endOnTick: false, visible: false, title: null },
  legend: {
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  tooltip: { backgroundColor: t.elevatedBg, style: { color: t.ink } },
  // allowOverlap: with 24 radiating labels, Highcharts' default overlap suppression
  // silently drops labels whose axis-aligned bounding box touches a neighbor's — even
  // though the rotated glyphs themselves diverge outward and rarely actually collide.
  // Every leaf must keep its label visible.
  plotOptions: { series: { animation: false, dataLabels: { allowOverlap: true } } },
  series: [...branchSeries, rootSeries, ...leafSeriesByFamily],
});
