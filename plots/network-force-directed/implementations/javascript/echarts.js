// anyplot.ai
// network-force-directed: Force-Directed Graph
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Seeded generator: ECharts' force layout has no seed, so the start positions come from here
const makeLcg = (seed) => {
  let s = seed;
  return () => {
    s = (s * 1664525 + 1013904223) % 4294967296;
    return s / 4294967296;
  };
};

// Columns: set these to your data's column names
const SOURCE = "source";  // role: source
const TARGET = "target";  // role: target
const SOURCE_GROUP = "source_group";  // role: source_group
const TARGET_GROUP = "target_group";  // role: target_group

// Data: replace this block with your own edge list, one object per edge
// Software module dependency network: 30 modules in 4 layers, 44 dependencies
const edgeRows = [
  // Frontend
  ["App", "Router", "Frontend", "Frontend"], ["App", "Pages", "Frontend", "Frontend"],
  ["App", "Components", "Frontend", "Frontend"], ["App", "Store", "Frontend", "Frontend"],
  ["Pages", "Components", "Frontend", "Frontend"], ["Pages", "Styles", "Frontend", "Frontend"],
  ["Components", "Styles", "Frontend", "Frontend"], ["Components", "Assets", "Frontend", "Frontend"],
  // Backend
  ["API", "Auth", "Backend", "Backend"], ["API", "Users", "Backend", "Backend"],
  ["API", "Products", "Backend", "Backend"], ["API", "Orders", "Backend", "Backend"],
  ["API", "Search", "Backend", "Backend"], ["Auth", "Users", "Backend", "Backend"],
  ["Auth", "Config", "Backend", "Backend"], ["Users", "Cache", "Backend", "Backend"],
  ["Products", "Cache", "Backend", "Backend"],
  // Data Layer
  ["Database", "Analytics", "Data Layer", "Data Layer"], ["Database", "DataStore", "Data Layer", "Data Layer"],
  ["Analytics", "Reports", "Data Layer", "Data Layer"], ["ETL", "Database", "Data Layer", "Data Layer"],
  ["ETL", "DataStore", "Data Layer", "Data Layer"], ["Queue", "ETL", "Data Layer", "Data Layer"],
  ["Metrics", "Analytics", "Data Layer", "Data Layer"], ["DataStore", "Reports", "Data Layer", "Data Layer"],
  // Infrastructure
  ["K8s", "Docker", "Infrastructure", "Infrastructure"], ["K8s", "Deploy", "Infrastructure", "Infrastructure"],
  ["CI/CD", "Docker", "Infrastructure", "Infrastructure"], ["CI/CD", "Registry", "Infrastructure", "Infrastructure"],
  ["Deploy", "Monitor", "Infrastructure", "Infrastructure"], ["Deploy", "K8s", "Infrastructure", "Infrastructure"],
  ["Monitor", "Logging", "Infrastructure", "Infrastructure"], ["Gateway", "Monitor", "Infrastructure", "Infrastructure"],
  ["Gateway", "K8s", "Infrastructure", "Infrastructure"], ["Registry", "Docker", "Infrastructure", "Infrastructure"],
  // Across layers
  ["App", "API", "Frontend", "Backend"], ["API", "Database", "Backend", "Data Layer"],
  ["API", "Cache", "Backend", "Backend"], ["Auth", "Database", "Backend", "Data Layer"],
  ["Orders", "Queue", "Backend", "Data Layer"], ["CI/CD", "API", "Infrastructure", "Backend"],
  ["Gateway", "API", "Infrastructure", "Backend"], ["Monitor", "Metrics", "Infrastructure", "Data Layer"],
  ["Logging", "DataStore", "Infrastructure", "Data Layer"],
];
const data = edgeRows.map(([s, tg, sg, tgg]) => ({
  [SOURCE]: s,
  [TARGET]: tg,
  [SOURCE_GROUP]: sg,
  [TARGET_GROUP]: tgg,
}));

// Plot: reads only data and the constants above
// Nodes are the distinct values of source and target; a node's group comes from its first appearance
const groupOf = new Map();
const neighbours = new Map();
const addNode = (name, group) => {
  if (name == null) return;
  if (!groupOf.has(name)) groupOf.set(name, group);
  if (!neighbours.has(name)) neighbours.set(name, new Set());
};
data.forEach((d) => {
  addNode(d[SOURCE], d[SOURCE_GROUP]);
  addNode(d[TARGET], d[TARGET_GROUP]);
});

// One link per pair of modules, whichever way the rows list it
const linkKeys = new Set();
const pairs = [];
data.forEach((d) => {
  const [a, b] = [d[SOURCE], d[TARGET]];
  if (a == null || b == null || a === b) return;
  const key = JSON.stringify([a, b].sort());
  if (linkKeys.has(key)) return;
  linkKeys.add(key);
  pairs.push([a, b]);
  neighbours.get(a).add(b);
  neighbours.get(b).add(a);
});
const degree = (name) => neighbours.get(name).size;
const groups = [...new Set([...groupOf.values()].filter((g) => g != null))];
const names = [...groupOf.keys()];
const radius = (name) => (12 + degree(name) * 4.5) / 2;

// Fixed start positions spread over the mount, so the force layout settles the same way in both themes
const rand = makeLcg(42);
const { width, height } = window.ANYPLOT_SIZE;
const startAt = (group) => {
  // start each group around its own point on a ring; the force layout then does the rest
  const angle = (2 * Math.PI * Math.max(0, groups.indexOf(group))) / groups.length + Math.PI / 4;
  return [
    width / 2 + width * 0.28 * Math.cos(angle) + width * 0.1 * (rand() - 0.5),
    height / 2 + height * 0.28 * Math.sin(angle) + height * 0.1 * (rand() - 0.5),
  ];
};
const nodes = names.map((name) => {
  const [x, y] = startAt(groupOf.get(name));
  return {
    name,
    x,
    y,
    value: degree(name),
    category: Math.max(0, groups.indexOf(groupOf.get(name))),
    symbol: "circle",
    symbolKeepAspect: true,
    symbolSize: radius(name) * 2,
  };
});
const links = pairs.map(([source, target]) => ({ source, target }));

// Frame: legend under the title, caption at the bottom, the network in between
const frame = { left: 40, right: 40, top: 120, bottom: 70 };

const chart = echarts.init(document.getElementById("container"));
chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "network-force-directed · javascript · echarts · anyplot.ai",
    left: "center",
    top: 24,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: "bold" },
  },
  graphic: {
    type: "text",
    left: "center",
    bottom: 22,
    style: {
      text: "Line = dependency · node size = number of links · color = layer",
      fill: t.inkSoft,
      fontSize: 16,
    },
  },
  legend: {
    data: groups,
    top: 66,
    left: "center",
    orient: "horizontal",
    textStyle: { color: t.inkSoft, fontSize: 16 },
    icon: "circle",
    itemWidth: 14,
    itemHeight: 14,
    itemGap: 32,
  },
  tooltip: {
    trigger: "item",
    formatter: (p) => {
      if (p.dataType !== "node") return "";
      const n = p.data.value;
      return `${p.name} · ${groups[p.data.category]} · ${n} ${n === 1 ? "link" : "links"}`;
    },
  },
  series: [
    {
      type: "graph",
      layout: "force",
      ...frame,
      data: nodes,
      links,
      categories: groups.map((name) => ({ name })),
      roam: false,
      label: {
        show: true,
        position: "right",
        distance: 4,
        fontSize: 14,
        color: t.inkSoft,
        textBorderColor: t.pageBg,
        textBorderWidth: 4,
      },
      lineStyle: { width: 1.5, opacity: 0.55, color: t.inkSoft, curveness: 0 },
      itemStyle: { borderWidth: 0 },
      emphasis: { scale: false, focus: "adjacency" },
      force: {
        repulsion: 340,
        gravity: 0.28,
        edgeLength: [70, 170],
        layoutAnimation: false,
      },
    },
  ],
});

// Second pass: the settled force layout, stretched to fill the frame between legend and caption
const placed = chart.getModel().getSeriesByIndex(0).getData();
const raw = names.map((_, i) => placed.getItemLayout(i));
const margin = 70;
const area = {
  left: frame.left + margin,
  top: frame.top + margin / 2,
  right: width - frame.right - margin * 1.6,
  bottom: height - frame.bottom - margin / 2,
};
const span = (k) => [Math.min(...raw.map((p) => p[k])), Math.max(...raw.map((p) => p[k]))];
const [xs, ys] = [span(0), span(1)];
const pos = raw.map((p) => [
  area.left + ((p[0] - xs[0]) / (xs[1] - xs[0] || 1)) * (area.right - area.left),
  area.top + ((p[1] - ys[0]) / (ys[1] - ys[0] || 1)) * (area.bottom - area.top),
]);
const index = new Map(names.map((n, i) => [n, i]));

// Label side: right of the node when free, else the side where no line, node or name is in the way
const segDist = ([px, py], [ax, ay], [bx, by]) => {
  const len2 = (bx - ax) ** 2 + (by - ay) ** 2 || 1;
  const u = Math.max(0, Math.min(1, ((px - ax) * (bx - ax) + (py - ay) * (by - ay)) / len2));
  return Math.hypot(px - ax - u * (bx - ax), py - ay - u * (by - ay));
};
// A line never runs behind a node it does not join: push such a node sideways off the line
for (let round = 0; round < 200; round++) {
  let moved = false;
  pairs.forEach(([p, q]) => names.forEach((n, j) => {
    if (n === p || n === q) return;
    const [a, b] = [pos[index.get(p)], pos[index.get(q)]];
    const gap = radius(n) + 14;
    const d = segDist(pos[j], a, b);
    if (d >= gap) return;
    const len = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1;
    const side = Math.sign((pos[j][0] - a[0]) * (b[1] - a[1]) - (pos[j][1] - a[1]) * (b[0] - a[0])) || 1;
    pos[j][0] += (-(b[1] - a[1]) / len) * -side * (gap - d + 1);
    pos[j][1] += ((b[0] - a[0]) / len) * -side * (gap - d + 1);
    moved = true;
  }));
  if (!moved) break;
}

const spots = [
  ["right", 0], ["left", 0], ["top", 0], ["bottom", 0],
  ["right", -16], ["right", 16], ["left", -16], ["left", 16],
];
const labelBox = (i, [sd, dy]) => {
  const [x, y] = pos[i];
  const w = names[i].length * 8 + 8;
  const h = 22;
  const r = radius(names[i]) + 4;
  if (sd === "right") return [x + r, y + dy - h / 2, x + r + w, y + dy + h / 2];
  if (sd === "left") return [x - r - w, y + dy - h / 2, x - r, y + dy + h / 2];
  if (sd === "top") return [x - w / 2, y - r - h, x + w / 2, y - r];
  return [x - w / 2, y + r, x + w / 2, y + r + h];
};
const hitsBox = (b, a, c) => {
  // does the segment a-c cross box b? sample along it
  for (let k = 0; k <= 40; k++) {
    const px = a[0] + ((c[0] - a[0]) * k) / 40;
    const py = a[1] + ((c[1] - a[1]) * k) / 40;
    if (px > b[0] && px < b[2] && py > b[1] && py < b[3]) return true;
  }
  return false;
};
const boxesMeet = (a, b) => a[0] < b[2] && b[0] < a[2] && a[1] < b[3] && b[1] < a[3];
const side = new Array(names.length).fill(spots[0]);
const taken = [];
[...names.keys()]
  .sort((a, b) => degree(names[b]) - degree(names[a]))
  .forEach((i) => {
    const cost = (sd) => {
      const b = labelBox(i, sd);
      let c = spots.indexOf(sd) * 0.3;
      pairs.forEach(([p, q]) => { if (hitsBox(b, pos[index.get(p)], pos[index.get(q)])) c += 4; });
      names.forEach((n, j) => {
        const r = radius(n);
        if (j !== i && boxesMeet(b, [pos[j][0] - r, pos[j][1] - r, pos[j][0] + r, pos[j][1] + r])) c += 6;
      });
      taken.forEach((o) => { if (boxesMeet(b, o)) c += 6; });
      if (b[0] < 0 || b[2] > width || b[3] > height - frame.bottom + 10) c += 6;
      return c;
    };
    side[i] = spots.reduce((best, sd) => (cost(sd) < cost(best) ? sd : best), spots[0]);
    taken.push(labelBox(i, side[i]));
  });
let crossings = 0;
pairs.forEach(([p, q]) => names.forEach((n, j) => {
  if (n !== p && n !== q && segDist(pos[j], pos[index.get(p)], pos[index.get(q)]) < radius(n) + 5) crossings += 1;
}));

chart.setOption({
  series: [
    {
      layout: "none",
      left: area.left,
      top: area.top,
      right: width - area.right,
      bottom: height - area.bottom,
      data: nodes.map((n, i) => ({ ...n, x: pos[i][0], y: pos[i][1], label: { position: side[i][0], offset: [0, side[i][1]] } })),
    },
  ],
});
