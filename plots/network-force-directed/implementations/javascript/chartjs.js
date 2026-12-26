// anyplot.ai
// network-force-directed: Force-Directed Graph
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Constants
const LABEL_FONT = "600 15px sans-serif"; // every module carries its name

// Columns: set these to your edge list's column names
const SOURCE = "Dependent module"; // role: source
const TARGET = "Dependency"; // role: target
const WEIGHT = "Coupling strength"; // role: weight
const SOURCE_GROUP = "Layer of dependent"; // role: source_group
const TARGET_GROUP = "Layer of dependency"; // role: target_group

// Data: a layered software dependency graph, one row per edge. Replace this
// block with your own edge list. Edges point from a dependent module to the
// module it depends on; weight (1-5) is the coupling strength.
const layerOf = {
  "db-driver": "Infrastructure", cache: "Infrastructure", queue: "Infrastructure",
  logger: "Infrastructure", config: "Infrastructure", "http-client": "Infrastructure",
  "user-repo": "Domain", "order-repo": "Domain", "payment-repo": "Domain",
  "inventory-repo": "Domain", "pricing-rules": "Domain", "auth-domain": "Domain",
  "checkout-svc": "Application", "catalog-svc": "Application", "user-svc": "Application",
  "notification-svc": "Application", "search-svc": "Application", "recommender-svc": "Application",
  "checkout-ui": "UI", "catalog-ui": "UI", "account-ui": "UI",
  "admin-ui": "UI", "search-ui": "UI", "mobile-app": "UI",
};
const data = [
  ["logger", "config", 2], ["http-client", "config", 2], ["queue", "config", 1],
  ["cache", "config", 1], ["db-driver", "config", 2],
  ["user-repo", "db-driver", 5], ["user-repo", "cache", 2],
  ["order-repo", "db-driver", 5], ["order-repo", "queue", 3],
  ["payment-repo", "db-driver", 4], ["payment-repo", "http-client", 3],
  ["inventory-repo", "db-driver", 4], ["inventory-repo", "cache", 2],
  ["pricing-rules", "cache", 2],
  ["auth-domain", "db-driver", 3], ["auth-domain", "cache", 3],
  ["order-repo", "pricing-rules", 3], ["order-repo", "inventory-repo", 2],
  ["payment-repo", "auth-domain", 2],
  ["checkout-svc", "order-repo", 5], ["checkout-svc", "payment-repo", 5],
  ["checkout-svc", "pricing-rules", 3], ["checkout-svc", "inventory-repo", 3],
  ["checkout-svc", "user-svc", 2],
  ["catalog-svc", "inventory-repo", 4], ["catalog-svc", "pricing-rules", 3],
  ["user-svc", "user-repo", 5], ["user-svc", "auth-domain", 4],
  ["notification-svc", "user-repo", 2], ["notification-svc", "order-repo", 2],
  ["notification-svc", "queue", 4],
  ["search-svc", "inventory-repo", 3], ["search-svc", "catalog-svc", 3],
  ["search-svc", "http-client", 2],
  ["recommender-svc", "catalog-svc", 2], ["recommender-svc", "user-svc", 2],
  ["checkout-ui", "checkout-svc", 5],
  ["catalog-ui", "catalog-svc", 5], ["catalog-ui", "search-svc", 3],
  ["account-ui", "user-svc", 5],
  ["admin-ui", "user-svc", 3], ["admin-ui", "catalog-svc", 3], ["admin-ui", "checkout-svc", 2],
  ["search-ui", "search-svc", 5],
  ["mobile-app", "checkout-svc", 4], ["mobile-app", "catalog-svc", 4],
  ["mobile-app", "user-svc", 4], ["mobile-app", "notification-svc", 2],
].map(([source, target, weight]) => ({
  [SOURCE]: source,
  [TARGET]: target,
  [WEIGHT]: weight,
  [SOURCE_GROUP]: layerOf[source],
  [TARGET_GROUP]: layerOf[target],
}));

// Plot: reads only data and the constants above
// Nodes are the distinct modules named in either column, grouped by layer in
// order of appearance; a row whose other end is empty is a node without links.
const groupOf = new Map();
data.forEach((d) => {
  if (d[SOURCE] != null && !groupOf.has(d[SOURCE])) groupOf.set(d[SOURCE], d[SOURCE_GROUP]);
  if (d[TARGET] != null && !groupOf.has(d[TARGET])) groupOf.set(d[TARGET], d[TARGET_GROUP]);
});
const LAYER_NAMES = [...new Set(groupOf.values())];
const nodes = [...groupOf.keys()]
  .map((name) => ({ name, layer: LAYER_NAMES.indexOf(groupOf.get(name)) }))
  .sort((a, b) => a.layer - b.layer)
  .map((node, id) => ({ ...node, id }));
const idOf = new Map(nodes.map((node) => [node.name, node.id]));
const edges = data
  .filter((d) => d[SOURCE] != null && d[TARGET] != null && d[SOURCE] !== d[TARGET])
  .map((d) => [idOf.get(d[SOURCE]), idOf.get(d[TARGET]), d[WEIGHT] ?? 1]);
const maxWeight = Math.max(1, ...edges.map((e) => e[2]));

// Degree (in + out) per node — drives marker size and hub-label selection
const degree = new Array(nodes.length).fill(0);
edges.forEach(([a, b]) => {
  degree[a] += 1;
  degree[b] += 1;
});
const nodeRadius = (id) => 9 + degree[id] * 1.9;

// --- Force-directed layout (Fruchterman-Reingold), deterministic via a
// fixed-seed LCG. Edge weight scales the attractive force so tightly-coupled
// modules are pulled closer together than loosely-coupled ones. ---
function lcg(seed) {
  let s = seed;
  return () => {
    s = (s * 1664525 + 1013904223) % 4294967296;
    return s / 4294967296;
  };
}
const rand = lcg(42);

const nodeCount = nodes.length;
const area = 4; // layout unfolds inside a [-1, 1] x [-1, 1] square
// A slightly stronger repulsion constant than the classic sqrt(area/n) gives
// dense hub neighborhoods (catalog-svc/checkout-svc/user-svc + shared infra)
// more breathing room so individual edges stay traceable at a glance.
const k = Math.sqrt(area / nodeCount) * 1.3;
const pos = nodes.map(() => ({ x: rand() * 2 - 1, y: rand() * 2 - 1 }));

let temperature = 0.15;
const iterations = 400;
for (let iter = 0; iter < iterations; iter++) {
  const disp = pos.map(() => ({ x: 0, y: 0 }));

  // Repulsion between every pair of nodes keeps clusters from collapsing
  for (let i = 0; i < nodeCount; i++) {
    for (let j = i + 1; j < nodeCount; j++) {
      let dx = pos[i].x - pos[j].x;
      let dy = pos[i].y - pos[j].y;
      const dist = Math.max(Math.sqrt(dx * dx + dy * dy), 0.01);
      const force = (k * k) / dist;
      dx = (dx / dist) * force;
      dy = (dy / dist) * force;
      disp[i].x += dx;
      disp[i].y += dy;
      disp[j].x -= dx;
      disp[j].y -= dy;
    }
  }

  // Attraction along edges, scaled by coupling weight
  edges.forEach(([a, b, weight]) => {
    let dx = pos[a].x - pos[b].x;
    let dy = pos[a].y - pos[b].y;
    const dist = Math.max(Math.sqrt(dx * dx + dy * dy), 0.01);
    const force = ((dist * dist) / k) * (0.5 + (weight / maxWeight));
    dx = (dx / dist) * force;
    dy = (dy / dist) * force;
    disp[a].x -= dx;
    disp[a].y -= dy;
    disp[b].x += dx;
    disp[b].y += dy;
  });

  // Weak centering (gravity) force pulls every node gently toward the
  // origin so no straggling branch drifts the whole point cloud toward one
  // corner, which otherwise leaves the opposite quadrant of the canvas
  // empty once the layout stabilizes.
  for (let i = 0; i < nodeCount; i++) {
    disp[i].x -= pos[i].x * 0.02;
    disp[i].y -= pos[i].y * 0.02;
  }

  // Clearance: a node that lies near an edge it does not join is pushed off
  // that edge (and the edge's ends are pulled the other way), so no arrow runs
  // behind a module it does not connect.
  const clearance = 0.18;
  edges.forEach(([a, b]) => {
    const ex = pos[b].x - pos[a].x;
    const ey = pos[b].y - pos[a].y;
    const len2 = Math.max(ex * ex + ey * ey, 1e-6);
    for (let c = 0; c < nodeCount; c++) {
      if (c === a || c === b) continue;
      const tt = ((pos[c].x - pos[a].x) * ex + (pos[c].y - pos[a].y) * ey) / len2;
      if (tt < -0.05 || tt > 1.05) continue;
      const px = pos[a].x + tt * ex;
      const py = pos[a].y + tt * ey;
      let ox = pos[c].x - px;
      let oy = pos[c].y - py;
      const od = Math.max(Math.sqrt(ox * ox + oy * oy), 1e-4);
      if (od >= clearance) continue;
      const push = (clearance - od) * (6 + 60 * (iter / iterations) ** 2);
      ox /= od;
      oy /= od;
      disp[c].x += ox * push;
      disp[c].y += oy * push;
      disp[a].x -= ox * push * 0.5;
      disp[a].y -= oy * push * 0.5;
      disp[b].x -= ox * push * 0.5;
      disp[b].y -= oy * push * 0.5;
    }
  });

  // Apply displacement, capped by the cooling temperature
  for (let i = 0; i < nodeCount; i++) {
    const d = Math.max(Math.sqrt(disp[i].x ** 2 + disp[i].y ** 2), 0.0001);
    pos[i].x += (disp[i].x / d) * Math.min(d, temperature);
    pos[i].y += (disp[i].y / d) * Math.min(d, temperature);
  }
  temperature = Math.max(temperature * 0.99, 0.004);
}

// Fit each axis to its own extent (rather than a shared symmetric bound) so
// a single peripheral node on one axis doesn't force empty padding on the
// other — network layout coordinates are arbitrary, so independent x/y
// scaling fills the canvas without implying a false distance metric.
const minX = Math.min(...pos.map((p) => p.x));
const maxX = Math.max(...pos.map((p) => p.x));
const minY = Math.min(...pos.map((p) => p.y));
const maxY = Math.max(...pos.map((p) => p.y));
const padX = (maxX - minX) * 0.08 || 1;
const padY = (maxY - minY) * 0.08 || 1;
const xRange = { min: minX - padX, max: maxX + padX };
const yRange = { min: minY - padY, max: maxY + padY };
nodes.forEach((node, i) => {
  node.x = pos[i].x;
  node.y = pos[i].y;
});

// --- Mount ---
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// An edge is drawn only while both of its layers are shown, so a legend click
// hides a layer's nodes, names and arrows together.
const edgeShown = (chart, [a, b]) =>
  chart.isDatasetVisible(nodes[a].layer) && chart.isDatasetVisible(nodes[b].layer);

// Pixel geometry of one edge: line start, arrow tip and arrowhead length.
function edgeGeometry(scales, [a, b, weight]) {
  const x1 = scales.x.getPixelForValue(nodes[a].x);
  const y1 = scales.y.getPixelForValue(nodes[a].y);
  const x2 = scales.x.getPixelForValue(nodes[b].x);
  const y2 = scales.y.getPixelForValue(nodes[b].y);
  const angle = Math.atan2(y2 - y1, x2 - x1);
  const rTarget = nodeRadius(b) + 2;
  const w = (weight / maxWeight) * 5;
  return {
    x1, y1, angle, w,
    tipX: x2 - Math.cos(angle) * rTarget,
    tipY: y2 - Math.sin(angle) * rTarget,
    arrowLen: 7 + w * 0.6,
  };
}

// --- Edges: drawn under the node markers via a lightweight inline plugin.
// Each edge carries a small arrowhead at the dependency (target) end so the
// static PNG conveys direction, not just adjacency. Thickness and opacity
// scale with coupling weight. ---
const edgePlugin = {
  id: "networkEdges",
  beforeDatasetsDraw(chart) {
    const { ctx, scales } = chart;
    ctx.save();
    ctx.strokeStyle = t.inkSoft;
    ctx.fillStyle = t.inkSoft;
    edges.filter((e) => edgeShown(chart, e)).forEach((e) => {
      const { x1, y1, angle, w, tipX, tipY, arrowLen } = edgeGeometry(scales, e);
      ctx.globalAlpha = 0.2 + w * 0.11;
      ctx.lineWidth = 1 + w * 0.45;
      ctx.beginPath();
      ctx.moveTo(x1, y1);
      ctx.lineTo(tipX, tipY);
      ctx.stroke();

      ctx.beginPath();
      ctx.moveTo(tipX, tipY);
      ctx.lineTo(tipX - arrowLen * Math.cos(angle - Math.PI / 7), tipY - arrowLen * Math.sin(angle - Math.PI / 7));
      ctx.lineTo(tipX - arrowLen * Math.cos(angle + Math.PI / 7), tipY - arrowLen * Math.sin(angle + Math.PI / 7));
      ctx.closePath();
      ctx.fill();
    });
    ctx.restore();
  },
};

// --- Name labels: every shown module carries its name right beside its node.
// Candidate spots around each node are scored against nodes, arrowheads, the
// labels already placed and the edges passing through; the clearest wins. A
// page-colored edge around the letters keeps them readable where an arrow
// passes. ---
const overlap = (r, s) =>
  Math.max(0, Math.min(r.x1, s.x1) - Math.max(r.x0, s.x0)) * Math.max(0, Math.min(r.y1, s.y1) - Math.max(r.y0, s.y0));

const nameLabelPlugin = {
  id: "networkNameLabels",
  afterDatasetsDraw(chart) {
    const { ctx, scales, chartArea } = chart;
    const shown = nodes.filter((node) => chart.isDatasetVisible(node.layer));
    const shownEdges = edges.filter((e) => edgeShown(chart, e)).map((e) => edgeGeometry(scales, e));
    const px = (node) => [scales.x.getPixelForValue(node.x), scales.y.getPixelForValue(node.y)];

    // Obstacles: node discs and arrowheads, as boxes
    const solids = shown.map((node) => {
      const [x, y] = px(node);
      const r = nodeRadius(node.id) + 3;
      return { x0: x - r, y0: y - r, x1: x + r, y1: y + r };
    });
    shownEdges.forEach((g) => {
      const r = g.arrowLen + 2;
      solids.push({ x0: g.tipX - r, y0: g.tipY - r, x1: g.tipX + r, y1: g.tipY + r });
    });

    ctx.save();
    ctx.font = LABEL_FONT;
    ctx.textBaseline = "middle";
    ctx.lineJoin = "round";
    const placed = [];
    [...shown].sort((a, b) => degree[b.id] - degree[a.id]).forEach((node) => {
      const [x, y] = px(node);
      const r = nodeRadius(node.id);
      const w = ctx.measureText(node.name).width + 4;
      const h = 20;
      const gap = 5;
      let best = null;
      [0, 8, 16].forEach((extra) => {
        [
          [1, 0], [-1, 0], [0, -1], [0, 1],
          [0.75, -0.75], [-0.75, -0.75], [0.75, 0.75], [-0.75, 0.75],
        ].forEach(([ux, uy]) => {
          const cx = x + ux * (r + gap + extra + (w / 2) * Math.abs(ux));
          const cy = y + uy * (r + gap + extra + (h / 2) * Math.abs(uy));
          const box = { x0: cx - w / 2, y0: cy - h / 2, x1: cx + w / 2, y1: cy + h / 2 };
          let cost = extra * 12;
          solids.forEach((s) => { cost += overlap(box, s) * 4; });
          placed.forEach((s) => { cost += overlap(box, s) * 6; });
          shownEdges.forEach((g) => {
            const len = Math.hypot(g.tipX - g.x1, g.tipY - g.y1);
            for (let s = 0; s <= len; s += 6) {
              const sx = g.x1 + Math.cos(g.angle) * s;
              const sy = g.y1 + Math.sin(g.angle) * s;
              if (sx > box.x0 && sx < box.x1 && sy > box.y0 && sy < box.y1) cost += 1.5;
            }
          });
          const out = box.x0 < chartArea.left - 20 || box.x1 > chartArea.right + 20 || box.y0 < chartArea.top - 10 || box.y1 > chartArea.bottom + 10;
          if (out) cost += 4000;
          if (!best || cost < best.cost) best = { cost, cx, cy, box };
        });
      });
      placed.push(best.box);
      ctx.textAlign = "center";
      ctx.lineWidth = 5;
      ctx.strokeStyle = t.pageBg;
      ctx.strokeText(node.name, best.cx, best.cy);
      ctx.fillStyle = t.ink;
      ctx.fillText(node.name, best.cx, best.cy);
    });
    ctx.restore();
  },
};

// --- Nodes: one dataset per architectural layer so the legend reads as
// layer color ---
const layerNodes = LAYER_NAMES.map((_, l) => nodes.filter((node) => node.layer === l));
const datasets = layerNodes.map((layer, l) => ({
  label: LAYER_NAMES[l],
  data: layer.map((node) => ({ x: node.x, y: node.y })),
  backgroundColor: t.palette[l],
  borderColor: t.pageBg,
  borderWidth: 2,
  pointRadius: layer.map((node) => nodeRadius(node.id)),
  pointHoverRadius: layer.map((node) => nodeRadius(node.id) + 4),
  showLine: false,
}));

// --- Chart ---
new Chart(canvas, {
  type: "scatter",
  data: { datasets },
  plugins: [edgePlugin, nameLabelPlugin],
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: {
      padding: { top: 10, right: 30, bottom: 20, left: 30 },
    },
    plugins: {
      title: {
        display: true,
        text: "network-force-directed · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "normal" },
        padding: { top: 12, bottom: 16 },
      },
      subtitle: {
        display: true,
        text: "Arrow = depends on · arrow width = coupling strength · node size = number of links · color = layer",
        color: t.inkSoft,
        font: { size: 16, weight: "normal" },
        padding: { bottom: 8 },
      },
      legend: {
        display: true,
        position: "bottom",
        labels: { color: t.ink, font: { size: 16 }, usePointStyle: true, boxWidth: 10 },
      },
      tooltip: {
        callbacks: {
          title: () => "",
          label: (item) => {
            const node = layerNodes[item.datasetIndex][item.dataIndex];
            const links = degree[node.id];
            return `${node.name} · ${LAYER_NAMES[node.layer]} · ${links} ${links === 1 ? "link" : "links"}`;
          },
        },
      },
    },
    scales: {
      x: { display: false, min: xRange.min, max: xRange.max },
      y: { display: false, min: yRange.min, max: yRange.max },
    },
  },
});
