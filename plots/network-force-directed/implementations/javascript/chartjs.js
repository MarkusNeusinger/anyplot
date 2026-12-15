// anyplot.ai
// network-force-directed: Force-Directed Graph
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Constants
const HUB_COUNT = 3; // the most-connected modules get a name tag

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
// Nodes are the distinct endpoints, grouped by layer in order of appearance
const groupOf = new Map();
data.forEach((d) => {
  if (!groupOf.has(d[SOURCE])) groupOf.set(d[SOURCE], d[SOURCE_GROUP]);
  if (!groupOf.has(d[TARGET])) groupOf.set(d[TARGET], d[TARGET_GROUP]);
});
const LAYER_NAMES = [...new Set(groupOf.values())];
const nodes = [...groupOf.keys()]
  .map((name) => ({ name, layer: LAYER_NAMES.indexOf(groupOf.get(name)) }))
  .sort((a, b) => a.layer - b.layer)
  .map((node, id) => ({ ...node, id }));
const idOf = new Map(nodes.map((node) => [node.name, node.id]));
const edges = data.map((d) => [idOf.get(d[SOURCE]), idOf.get(d[TARGET]), d[WEIGHT] ?? 1]);
const maxWeight = Math.max(...edges.map((e) => e[2]));

// Degree (in + out) per node — drives marker size and hub-label selection
const degree = new Array(nodes.length).fill(0);
edges.forEach(([a, b]) => {
  degree[a] += 1;
  degree[b] += 1;
});
const nodeRadius = (id) => 9 + degree[id] * 1.9;

// The most-connected modules are labeled directly; naming all of them
// would clutter the canvas.
const hubs = [...nodes].sort((a, b) => degree[b.id] - degree[a.id]).slice(0, HUB_COUNT);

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

  // Apply displacement, capped by the cooling temperature
  for (let i = 0; i < nodeCount; i++) {
    const d = Math.max(Math.sqrt(disp[i].x ** 2 + disp[i].y ** 2), 0.0001);
    pos[i].x += (disp[i].x / d) * Math.min(d, temperature);
    pos[i].y += (disp[i].y / d) * Math.min(d, temperature);
  }
  temperature *= 0.99;
}

// Fit each axis to its own extent (rather than a shared symmetric bound) so
// a single peripheral node on one axis doesn't force empty padding on the
// other — network layout coordinates are arbitrary, so independent x/y
// scaling fills the canvas without implying a false distance metric.
const minX = Math.min(...pos.map((p) => p.x));
const maxX = Math.max(...pos.map((p) => p.x));
const minY = Math.min(...pos.map((p) => p.y));
const maxY = Math.max(...pos.map((p) => p.y));
const padX = (maxX - minX) * 0.08;
const padY = (maxY - minY) * 0.08;
const xRange = { min: minX - padX, max: maxX + padX };
const yRange = { min: minY - padY, max: maxY + padY };
nodes.forEach((node, i) => {
  node.x = pos[i].x;
  node.y = pos[i].y;
});

// --- Mount ---
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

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
    edges.forEach(([a, b, weight]) => {
      const x1 = scales.x.getPixelForValue(nodes[a].x);
      const y1 = scales.y.getPixelForValue(nodes[a].y);
      const x2 = scales.x.getPixelForValue(nodes[b].x);
      const y2 = scales.y.getPixelForValue(nodes[b].y);
      const angle = Math.atan2(y2 - y1, x2 - x1);
      const rTarget = nodeRadius(b) + 2;
      const tipX = x2 - Math.cos(angle) * rTarget;
      const tipY = y2 - Math.sin(angle) * rTarget;

      const w = (weight / maxWeight) * 5;
      ctx.globalAlpha = 0.2 + w * 0.11;
      ctx.lineWidth = 1 + w * 0.45;
      const arrowLen = 7 + w * 0.6;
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

// --- Hub labels: name tags for the three highest-degree modules, drawn on
// top of everything so the static PNG identifies the central dependencies ---
const hubLabelPlugin = {
  id: "networkHubLabels",
  afterDatasetsDraw(chart) {
    const { ctx, scales } = chart;
    ctx.save();
    ctx.font = "600 15px sans-serif";
    ctx.textAlign = "center";
    ctx.textBaseline = "bottom";
    hubs.forEach((node) => {
      const x = scales.x.getPixelForValue(node.x);
      const y = scales.y.getPixelForValue(node.y) - nodeRadius(node.id) - 6;
      const text = node.name;
      const padX = 5;
      const { width } = ctx.measureText(text);
      ctx.fillStyle = t.pageBg;
      ctx.globalAlpha = 0.85;
      ctx.fillRect(x - width / 2 - padX, y - 15, width + padX * 2, 18);
      ctx.globalAlpha = 1;
      ctx.fillStyle = t.ink;
      ctx.fillText(text, x, y);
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
  plugins: [edgePlugin, hubLabelPlugin],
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
        text: "Node size = degree (connections) · edge width = coupling strength · color = layer",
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
          title: (items) => (items.length ? LAYER_NAMES[items[0].datasetIndex] : ""),
          label: (item) => {
            const node = layerNodes[item.datasetIndex][item.dataIndex];
            return `${node.name} — ${degree[node.id]} dependencies`;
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
