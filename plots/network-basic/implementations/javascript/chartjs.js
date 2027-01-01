// anyplot.ai
// network-basic: Basic Network Graph
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your edge list's column names
const SOURCE = "source"; // role: source
const TARGET = "target"; // role: target
const WEIGHT = "weight"; // role: weight
const SOURCE_GROUP = "source_group"; // role: source_group
const TARGET_GROUP = "target_group"; // role: target_group

// Data: replace this block with your own edge list, one object per edge
// (weight is a 1-5 tie-strength, e.g. weekly collaboration touchpoints;
// cross-department bridges carry a low weight since they are occasional handoffs)
const data = (() => {
  const people = [
    ["Ava", "Engineering"], ["Noah", "Engineering"], ["Mia", "Engineering"], ["Ethan", "Engineering"], ["Zoe", "Engineering"],
    ["Liam", "Design"], ["Grace", "Design"], ["Kai", "Design"], ["Nora", "Design"], ["Owen", "Design"],
    ["Maya", "Product"], ["Leo", "Product"], ["Ivy", "Product"], ["Finn", "Product"], ["Ruby", "Product"],
    ["Jack", "Marketing"], ["Elena", "Marketing"], ["Theo", "Marketing"], ["Luna", "Marketing"], ["Max", "Marketing"],
  ];
  const ties = [
    [0, 1, 4], [0, 2, 3], [1, 2, 5], [1, 3, 3], [2, 3, 4], [3, 4, 3], [2, 4, 2], [0, 4, 3],
    [5, 6, 4], [5, 7, 3], [6, 7, 5], [6, 8, 3], [7, 8, 4], [8, 9, 3], [7, 9, 2],
    [10, 11, 3], [10, 12, 4], [11, 12, 3], [11, 13, 5], [12, 13, 3], [13, 14, 4], [12, 14, 2],
    [15, 16, 4], [15, 17, 3], [16, 17, 5], [16, 18, 3], [17, 18, 4], [18, 19, 3], [17, 19, 2],
    [0, 5, 1], [2, 10, 1], [6, 11, 2], [8, 15, 1], [12, 16, 1], [4, 17, 2],
  ];
  return ties.map(([a, b, w]) => ({
    [SOURCE]: people[a][0],
    [TARGET]: people[b][0],
    [WEIGHT]: w,
    [SOURCE_GROUP]: people[a][1],
    [TARGET_GROUP]: people[b][1],
  }));
})();

// Plot: reads only data and the constants above
// Nodes are the distinct names in the edge list, in order of appearance
const nodes = [];
const nodeIndex = new Map();
data.forEach((d) => {
  [[d[SOURCE], d[SOURCE_GROUP]], [d[TARGET], d[TARGET_GROUP]]].forEach(([name, groupName]) => {
    if (!nodeIndex.has(name)) {
      nodeIndex.set(name, nodes.length);
      nodes.push({ id: nodes.length, name, groupName });
    }
  });
});
const GROUP_NAMES = [...new Set(nodes.map((node) => node.groupName))];
nodes.forEach((node) => {
  node.group = GROUP_NAMES.indexOf(node.groupName);
});

// Edge tuples are [source, target, weight scaled so the strongest tie is 5]
const maxWeight = Math.max(...data.map((d) => d[WEIGHT]).filter((w) => w != null));
const edges = data.map((d) => [
  nodeIndex.get(d[SOURCE]),
  nodeIndex.get(d[TARGET]),
  ((d[WEIGHT] ?? 1) / maxWeight) * 5,
]);

// Degree (connection count) per node — drives marker size
const degree = new Array(nodes.length).fill(0);
edges.forEach(([a, b]) => {
  degree[a] += 1;
  degree[b] += 1;
});

// Radius follows degree so hub nodes read as visually larger — shared by the
// node datasets below and the label plugin so both stay in sync.
const nodeRadius = (id) => 9 + degree[id] * 2;

// --- Force-directed layout (Fruchterman-Reingold), deterministic via a fixed-seed LCG ---
function lcg(seed) {
  let s = seed;
  return () => {
    s = (s * 1664525 + 1013904223) % 4294967296;
    return s / 4294967296;
  };
}
const rand = lcg(50);

const nodeCount = nodes.length;
const area = 4; // layout unfolds inside a [-1, 1] x [-1, 1] square
const k = Math.sqrt(area / nodeCount);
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

  // Attraction along edges pulls connected nodes together
  edges.forEach(([a, b]) => {
    let dx = pos[a].x - pos[b].x;
    let dy = pos[a].y - pos[b].y;
    const dist = Math.max(Math.sqrt(dx * dx + dy * dy), 0.01);
    const force = (dist * dist) / k;
    dx = (dx / dist) * force;
    dy = (dy / dist) * force;
    disp[a].x -= dx;
    disp[a].y -= dy;
    disp[b].x += dx;
    disp[b].y += dy;
  });

  // Apply displacement, capped by the cooling temperature
  for (let i = 0; i < nodeCount; i++) {
    const d = Math.max(Math.sqrt(disp[i].x ** 2 + disp[i].y ** 2), 0.0001);
    pos[i].x += (disp[i].x / d) * Math.min(d, temperature);
    pos[i].y += (disp[i].y / d) * Math.min(d, temperature);
  }
  temperature *= 0.99;
}

// Symmetric bound (with padding) so the square canvas isn't stretched
const bound =
  Math.max(...pos.map((p) => Math.max(Math.abs(p.x), Math.abs(p.y)))) * 1.08;
nodes.forEach((node, i) => {
  node.x = pos[i].x;
  node.y = pos[i].y;
});

// --- Mount ---
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// --- Edges: drawn under the node markers via a lightweight inline plugin ---
// Every tie is styled by its weight alone: stronger ties are heavier and darker.
const edgePlugin = {
  id: "networkEdges",
  beforeDatasetsDraw(chart) {
    const { ctx, scales } = chart;
    ctx.save();
    ctx.strokeStyle = t.inkSoft;
    edges.forEach(([a, b, weight]) => {
      ctx.globalAlpha = 0.22 + weight * 0.035;
      ctx.lineWidth = 1.4 + weight * 0.3;
      ctx.beginPath();
      ctx.moveTo(scales.x.getPixelForValue(nodes[a].x), scales.y.getPixelForValue(nodes[a].y));
      ctx.lineTo(scales.x.getPixelForValue(nodes[b].x), scales.y.getPixelForValue(nodes[b].y));
      ctx.stroke();
    });
    ctx.restore();
  },
};

// --- Node labels: every node is named, drawn on top of everything ---
const nodeLabelPlugin = {
  id: "networkNodeLabels",
  afterDatasetsDraw(chart) {
    const { ctx, scales } = chart;
    ctx.save();
    ctx.font = "600 16px sans-serif";
    ctx.textAlign = "center";
    ctx.textBaseline = "bottom";
    const px = (node) => ({ x: scales.x.getPixelForValue(node.x), y: scales.y.getPixelForValue(node.y) });
    const segHitsRect = (p, q, r) => {
      // Liang-Barsky clip of segment p-q against rect r
      let t0 = 0;
      let t1 = 1;
      const dx = q.x - p.x;
      const dy = q.y - p.y;
      const checks = [[-dx, p.x - r.x0], [dx, r.x1 - p.x], [-dy, p.y - r.y0], [dy, r.y1 - p.y]];
      for (const [pp, qq] of checks) {
        if (pp === 0) {
          if (qq < 0) return false;
        } else {
          const tt = qq / pp;
          if (pp < 0) t0 = Math.max(t0, tt);
          else t1 = Math.min(t1, tt);
          if (t0 > t1) return false;
        }
      }
      return true;
    };
    const P = nodes.map(px);
    const placed = [];
    nodes.forEach((node) => {
      const { x, y } = P[node.id];
      const r = nodeRadius(node.id);
      const w = ctx.measureText(node.name).width;
      const h = 18;
      const gap = 6;
      const options = [
        { align: "center", base: "bottom", x0: x - w / 2, y0: y - r - gap - h, tx: x, ty: y - r - gap },
        { align: "center", base: "top", x0: x - w / 2, y0: y + r + gap, tx: x, ty: y + r + gap },
        { align: "left", base: "middle", x0: x + r + gap, y0: y - h / 2, tx: x + r + gap, ty: y },
        { align: "right", base: "middle", x0: x - r - gap - w, y0: y - h / 2, tx: x - r - gap, ty: y },
      ].map((o) => ({ ...o, x1: o.x0 + w, y1: o.y0 + h }));
      const cost = (o) => {
        let c = 0;
        edges.forEach(([a, b]) => {
          if (segHitsRect(P[a], P[b], o)) c += 10;
        });
        nodes.forEach((m) => {
          const q = P[m.id];
          const rr = nodeRadius(m.id);
          if (q.x + rr > o.x0 && q.x - rr < o.x1 && q.y + rr > o.y0 && q.y - rr < o.y1) c += 100;
        });
        placed.forEach((p) => {
          if (p.x0 < o.x1 && p.x1 > o.x0 && p.y0 < o.y1 && p.y1 > o.y0) c += 100;
        });
        return c;
      };
      const best = options.reduce((m, o) => (cost(o) < cost(m) ? o : m));
      placed.push(best);
      ctx.textAlign = best.align;
      ctx.textBaseline = best.base;
      ctx.fillStyle = t.ink;
      ctx.fillText(node.name, best.tx, best.ty);
    });
    ctx.restore();
  },
};

// --- Nodes: one dataset per department so the legend reads as group color ---
const groupNodes = GROUP_NAMES.map((_, g) => nodes.filter((node) => node.group === g));
const datasets = groupNodes.map((group, g) => ({
  label: GROUP_NAMES[g],
  data: group.map((node) => ({ x: node.x, y: node.y })),
  backgroundColor: t.palette[g],
  borderColor: t.pageBg,
  borderWidth: 2,
  pointRadius: group.map((node) => nodeRadius(node.id)),
  pointHoverRadius: group.map((node) => nodeRadius(node.id) + 4),
  showLine: false,
}));

// --- Chart ---
new Chart(canvas, {
  type: "scatter",
  data: { datasets },
  plugins: [edgePlugin, nodeLabelPlugin],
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
        text: "network-basic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 24, weight: "normal" },
        padding: { top: 12, bottom: 16 },
      },
      subtitle: {
        display: true,
        text: "Node size = number of connections · edge width = tie strength",
        color: t.inkSoft,
        font: { size: 18 },
        padding: { bottom: 12 },
      },
      legend: {
        display: true,
        position: "bottom",
        labels: { color: t.ink, font: { size: 16 }, usePointStyle: true, boxWidth: 10 },
      },
      tooltip: {
        callbacks: {
          title: (items) => (items.length ? GROUP_NAMES[items[0].datasetIndex] : ""),
          label: (item) => {
            const node = groupNodes[item.datasetIndex][item.dataIndex];
            return `${node.name} — ${degree[node.id]} connections`;
          },
        },
      },
    },
    scales: {
      x: { display: false, min: -bound, max: bound },
      y: { display: false, min: -bound, max: bound },
    },
  },
});
