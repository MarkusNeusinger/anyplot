// anyplot.ai
// network-weighted: Weighted Network Graph with Edge Thickness
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-26

//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const SOURCE = "Ingredient A"; // role: source
const TARGET = "Ingredient B"; // role: target
const WEIGHT = "Shared recipes"; // role: weight
const SOURCE_GROUP = "Kind A"; // role: source_group
const TARGET_GROUP = "Kind B"; // role: target_group

// Data: replace this block with your own edge list, one object per edge
// Ingredient pairing network of an invented cookbook: ingredients grouped by
// kind, edge weight = number of recipes in which two ingredients appear together.
const data = [
  ["Tomato", "Vegetable", "Onion", "Vegetable", 38],
  ["Onion", "Vegetable", "Garlic", "Vegetable", 33],
  ["Tomato", "Vegetable", "Garlic", "Vegetable", 30],
  ["Carrot", "Vegetable", "Onion", "Vegetable", 14],
  ["Spinach", "Vegetable", "Garlic", "Vegetable", 11],
  ["Cumin", "Spice", "Paprika", "Spice", 18],
  ["Cumin", "Spice", "Turmeric", "Spice", 16],
  ["Paprika", "Spice", "Black pepper", "Spice", 9],
  ["Turmeric", "Spice", "Black pepper", "Spice", 5],
  ["Butter", "Dairy", "Cream", "Dairy", 27],
  ["Cream", "Dairy", "Parmesan", "Dairy", 21],
  ["Butter", "Dairy", "Parmesan", "Dairy", 12],
  ["Yogurt", "Dairy", "Cream", "Dairy", 8],
  ["Rice", "Grain", "Barley", "Grain", 7],
  ["Flour", "Grain", "Barley", "Grain", 6],
  ["Garlic", "Vegetable", "Cumin", "Spice", 24],
  ["Onion", "Vegetable", "Cumin", "Spice", 21],
  ["Tomato", "Vegetable", "Paprika", "Spice", 19],
  ["Garlic", "Vegetable", "Black pepper", "Spice", 17],
  ["Spinach", "Vegetable", "Cream", "Dairy", 10],
  ["Tomato", "Vegetable", "Parmesan", "Dairy", 25],
  ["Onion", "Vegetable", "Butter", "Dairy", 15],
  ["Flour", "Grain", "Butter", "Dairy", 22],
  ["Rice", "Grain", "Onion", "Vegetable", 12],
  ["Rice", "Grain", "Turmeric", "Spice", 9],
  ["Carrot", "Vegetable", "Turmeric", "Spice", 4],
  ["Spinach", "Vegetable", "Parmesan", "Dairy", 13],
  ["Yogurt", "Dairy", "Cumin", "Spice", 21],
].map(([source, sourceGroup, target, targetGroup, weight]) => ({
  [SOURCE]: source,
  [SOURCE_GROUP]: sourceGroup,
  [TARGET]: target,
  [TARGET_GROUP]: targetGroup,
  [WEIGHT]: weight,
}));

// Plot: reads only data and the constants above
// Rows with a missing endpoint or weight draw no edge.
const rows = data.filter((d) => d[SOURCE] != null && d[TARGET] != null && d[WEIGHT] != null);
// Nodes and their kind come from the edge list, in order of appearance.
const nodeGroup = new Map();
for (const d of rows) {
  if (!nodeGroup.has(d[SOURCE])) nodeGroup.set(d[SOURCE], d[SOURCE_GROUP]);
  if (!nodeGroup.has(d[TARGET])) nodeGroup.set(d[TARGET], d[TARGET_GROUP]);
}
const names = [...nodeGroup.keys()];
const groups = [...new Set(nodeGroup.values())];

// Weighted degree (sum of incident edge weights) drives node size.
const weightedDegree = new Map(names.map((n) => [n, 0]));
for (const d of rows) {
  weightedDegree.set(d[SOURCE], weightedDegree.get(d[SOURCE]) + d[WEIGHT]);
  weightedDegree.set(d[TARGET], weightedDegree.get(d[TARGET]) + d[WEIGHT]);
}
const degrees = [...weightedDegree.values()];
const minDegree = Math.min(...degrees);
const maxDegree = Math.max(...degrees);
const weights = rows.map((d) => d[WEIGHT]);
const minWeight = Math.min(...weights);
const maxWeight = Math.max(...weights);

const nodeSize = (name) =>
  34 + ((weightedDegree.get(name) - minDegree) / (maxDegree - minDegree || 1)) * 46;
const edgeWidth = (weight) =>
  2 + (maxWeight > minWeight ? (weight - minWeight) / (maxWeight - minWeight) : 0.5) * 13;
const EDGE_OPACITY = 0.45;
const LABEL_FONT = 17;

const { width: W, height: H } = window.ANYPLOT_SIZE;

// Force layout: springs shorter for heavier edges, all nodes repel, and every
// node is pushed off the edges it is not part of. Deterministic: the start is a
// ring ordered by kind and nothing is random.
const idx = new Map(names.map((n, i) => [n, i]));
const links = rows.map((d) => [idx.get(d[SOURCE]), idx.get(d[TARGET]), d[WEIGHT]]);
const radius = names.map((n) => nodeSize(n) / 2);
const kind = names.map((n) => groups.indexOf(nodeGroup.get(n)));
const box = { x0: 190, x1: W - 190, y0: 160, y1: H - 230 };

// One layout run from a start ring whose order depends on the seed.
const layoutFor = (seed) => {
  let state = seed + 1;
  const ring = names.map((_, i) => i);
  for (let i = ring.length - 1; i > 0; i--) {
    state = (state * 1103515245 + 12345) % 2147483648;
    const j = state % (i + 1);
    [ring[i], ring[j]] = [ring[j], ring[i]];
  }
  const pos = names.map((_, i) => {
    const a = (2 * Math.PI * ring.indexOf(i)) / names.length;
    return { x: Math.cos(a), y: Math.sin(a) };
  });
  for (let step = 0; step < 900; step++) {
    const cool = 1 - step / 900;
    const force = pos.map(() => ({ x: 0, y: 0 }));
    for (let i = 0; i < pos.length; i++) {
      for (let j = i + 1; j < pos.length; j++) {
        const dx = pos[i].x - pos[j].x;
        const dy = pos[i].y - pos[j].y;
        const d2 = dx * dx + dy * dy + 1e-4;
        const f = 0.09 / d2;
        force[i].x += dx * f; force[i].y += dy * f;
        force[j].x -= dx * f; force[j].y -= dy * f;
      }
    }
    for (const [a, b, w] of links) {
      const dx = pos[b].x - pos[a].x;
      const dy = pos[b].y - pos[a].y;
      const dist = Math.hypot(dx, dy) + 1e-6;
      const rest = 0.9 - 0.5 * (w - minWeight) / (maxWeight - minWeight || 1);
      const f = 0.25 * (dist - rest) / dist;
      force[a].x += dx * f; force[a].y += dy * f;
      force[b].x -= dx * f; force[b].y -= dy * f;
      for (let k = 0; k < pos.length; k++) {
        if (k === a || k === b) continue;
        const len2 = dx * dx + dy * dy;
        const u = Math.max(0, Math.min(1, ((pos[k].x - pos[a].x) * dx + (pos[k].y - pos[a].y) * dy) / len2));
        const px = pos[a].x + u * dx;
        const py = pos[a].y + u * dy;
        const ox = pos[k].x - px;
        const oy = pos[k].y - py;
        const od = Math.hypot(ox, oy) + 1e-6;
        const clear = radius[k] / 240 + 0.09;
        if (od < clear) {
          const g = (clear - od) * 5 / od;
          force[k].x += ox * g; force[k].y += oy * g;
          force[a].x -= ox * g * (1 - u) * 0.5; force[a].y -= oy * g * (1 - u) * 0.5;
          force[b].x -= ox * g * u * 0.5; force[b].y -= oy * g * u * 0.5;
        }
      }
    }
    // Kinds pull toward their own centre so that each forms a cluster.
    const centre = groups.map((_, g) => {
      const m = pos.filter((_, i) => kind[i] === g);
      return { x: m.reduce((a, p) => a + p.x, 0) / m.length, y: m.reduce((a, p) => a + p.y, 0) / m.length };
    });
    for (let i = 0; i < pos.length; i++) {
      const move = 0.1 * cool + 0.002;
      const fx = force[i].x - 0.5 * pos[i].x + 0.35 * (centre[kind[i]].x - pos[i].x);
      const fy = force[i].y - 0.5 * pos[i].y + 0.35 * (centre[kind[i]].y - pos[i].y);
      const norm = Math.max(1, Math.hypot(fx, fy) / move);
      pos[i].x += fx / norm;
      pos[i].y += fy / norm;
    }
  }


  // Fit the layout between the subtitle and the sample key.
  const xs = pos.map((p) => p.x);
  const ys = pos.map((p) => p.y);
  const minX = Math.min(...xs);
  const minY = Math.min(...ys);
  const spanX = Math.max(...xs) - minX || 1;
  const spanY = Math.max(...ys) - minY || 1;
  return pos.map((p) => ({
    x: box.x0 + ((p.x - minX) / spanX) * (box.x1 - box.x0),
    y: box.y0 + ((p.y - minY) / spanY) * (box.y1 - box.y0),
  }));
};

// Smallest gap between a node and an edge it is not part of, in pixels.
const clearance = (layout) => {
  let worst = Infinity;
  for (const [a, b, w] of links) {
    const dx = layout[b].x - layout[a].x;
    const dy = layout[b].y - layout[a].y;
    for (let k = 0; k < layout.length; k++) {
      if (k === a || k === b) continue;
      const u = Math.max(0, Math.min(1, ((layout[k].x - layout[a].x) * dx + (layout[k].y - layout[a].y) * dy) / (dx * dx + dy * dy)));
      const gap = Math.hypot(layout[k].x - layout[a].x - u * dx, layout[k].y - layout[a].y - u * dy) - radius[k] - edgeWidth(w) / 2;
      worst = Math.min(worst, gap);
    }
  }
  return worst;
};

// Label side: the one of four around the node where the text meets the fewest
// edges, nodes and earlier labels, and stays on the canvas.
const labelBox = (layout, i, side) => {
  const w = names[i].length * LABEL_FONT * 0.56 + 8;
  const h = LABEL_FONT + 6;
  const gap = radius[i] + 4;
  const { x, y } = layout[i];
  if (side === "right") return { x0: x + gap, y0: y - h / 2, x1: x + gap + w, y1: y + h / 2 };
  if (side === "left") return { x0: x - gap - w, y0: y - h / 2, x1: x - gap, y1: y + h / 2 };
  if (side === "top") return { x0: x - w / 2, y0: y - gap - h, x1: x + w / 2, y1: y - gap };
  return { x0: x - w / 2, y0: y + gap, x1: x + w / 2, y1: y + gap + h };
};
const hitsBox = (b, x, y, pad) => x > b.x0 - pad && x < b.x1 + pad && y > b.y0 - pad && y < b.y1 + pad;
const overlaps = (a, b) => a.x0 < b.x1 && a.x1 > b.x0 && a.y0 < b.y1 && a.y1 > b.y0;
const order = names.map((_, i) => i).sort((a, b) => weightedDegree.get(names[b]) - weightedDegree.get(names[a]));
const placeLabels = (layout) => {
  const placed = [];
  const sides = names.map(() => "right");
  let total = 0;
  for (const i of order) {
    let best = null;
    for (const s of ["right", "left", "bottom", "top"]) {
      const b = labelBox(layout, i, s);
      let cost = 0;
      if (b.x0 < 12 || b.x1 > W - 12 || b.y0 < 110 || b.y1 > H - 120) cost += 1000;
      for (const [a, c, w] of links) {
        const pad = edgeWidth(w) / 2 + 3;
        const len = Math.hypot(layout[c].x - layout[a].x, layout[c].y - layout[a].y);
        for (let k = 0; k <= len; k += 3) {
          const u = k / len;
          if (hitsBox(b, layout[a].x + u * (layout[c].x - layout[a].x), layout[a].y + u * (layout[c].y - layout[a].y), pad)) cost += 3;
        }
      }
      layout.forEach((p, j) => {
        if (j !== i && hitsBox(b, p.x, p.y, radius[j])) cost += 500;
      });
      for (const o of placed) if (overlaps(b, o)) cost += 500;
      cost += s === "right" ? 0 : s === "left" ? 1 : 2;
      if (best === null || cost < best.cost) best = { cost, s, b };
    }
    sides[i] = best.s;
    placed.push(best.b);
    total += best.cost;
  }
  return { sides, total };
};

// Keep the start with the shortest weighted edges and the cleanest labels among
// those that leave room between nodes and the edges they are not part of.
const weightedLength = (layout) =>
  links.reduce((sum, [a, b, w]) => sum + (w / maxWeight) * Math.hypot(layout[a].x - layout[b].x, layout[a].y - layout[b].y), 0);
// Fewer starts for bigger graphs keeps the search fast.
const seeds = Math.max(3, Math.min(150, Math.floor((150 * 448) / (names.length * links.length))));
let px = null;
let side = null;
let bestScore = -Infinity;
for (let seed = 0; seed < seeds; seed++) {
  const candidate = layoutFor(seed);
  const labels = placeLabels(candidate);
  const score = Math.min(clearance(candidate), 10) * 1000 - weightedLength(candidate) - labels.total * 8;
  if (score > bestScore) {
    bestScore = score;
    px = candidate;
    side = labels.sides;
  }
}

const sampleWeights = [minWeight, Math.round((minWeight + maxWeight) / 2), maxWeight];
const sampleY = H - 78;
const sampleGap = 250;
const sampleLen = 70;
const sampleX0 = W / 2 - sampleGap - sampleLen / 2 - 30;
const sampleTitle = { type: "text", left: sampleX0 - 230, top: sampleY - 11, style: { text: `${WEIGHT}:`, fill: t.ink, font: "600 17px sans-serif" } };
const sampleKey = sampleWeights.flatMap((w, k) => [
  {
    type: "rect",
    left: sampleX0 + 20 + k * sampleGap,
    top: sampleY - edgeWidth(w) / 2,
    shape: { width: sampleLen, height: edgeWidth(w) },
    style: { fill: t.inkSoft, opacity: EDGE_OPACITY },
  },
  {
    type: "text",
    left: sampleX0 + 20 + k * sampleGap + sampleLen + 12,
    top: sampleY - 11,
    style: { text: `${w}`, fill: t.inkSoft, font: "500 17px sans-serif" },
  },
]);

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "network-weighted · javascript · echarts · anyplot.ai",
    subtext: "Edge thickness = shared recipes · node size = sum of the recipes on an ingredient's links",
    left: "center",
    textStyle: { color: t.ink, fontSize: 22, fontWeight: 500 },
    subtextStyle: { color: t.inkSoft, fontSize: 15 },
  },
  legend: {
    data: groups,
    bottom: 8,
    left: "center",
    textStyle: { color: t.ink, fontSize: 16 },
    itemWidth: 16,
    itemHeight: 16,
  },
  graphic: [sampleTitle, ...sampleKey],
  series: [
    {
      type: "graph",
      layout: "none",
      left: box.x0,
      top: box.y0,
      right: W - box.x1,
      bottom: H - box.y1,
      roam: false,
      categories: groups.map((name) => ({ name })),
      label: {
        show: true,
        color: t.inkSoft,
        fontSize: LABEL_FONT,
        textBorderColor: t.pageBg,
        textBorderWidth: 4,
        distance: 4,
      },
      lineStyle: { color: t.inkSoft, opacity: EDGE_OPACITY, curveness: 0 },
      emphasis: { focus: "adjacency", lineStyle: { opacity: 0.9 }, label: { fontWeight: "bold" } },
      data: names.map((name, i) => ({
        name,
        x: px[i].x,
        y: px[i].y,
        category: groups.indexOf(nodeGroup.get(name)),
        symbolSize: nodeSize(name),
        label: { position: side[i] },
      })),
      links: rows.map((d) => ({
        source: d[SOURCE],
        target: d[TARGET],
        value: d[WEIGHT],
        lineStyle: { width: edgeWidth(d[WEIGHT]) },
      })),
    },
  ],
});
