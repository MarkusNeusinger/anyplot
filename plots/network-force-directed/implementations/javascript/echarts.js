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
const edges = data.filter((d) => d[SOURCE] != null && d[TARGET] != null);

// Nodes are the distinct values of source and target; a node's group comes from its first appearance
const groupOf = new Map();
const degree = new Map();
edges.forEach((d) => {
  [[d[SOURCE], d[SOURCE_GROUP]], [d[TARGET], d[TARGET_GROUP]]].forEach(([name, group]) => {
    if (!groupOf.has(name)) groupOf.set(name, group);
    degree.set(name, (degree.get(name) ?? 0) + 1);
  });
});
const groups = [...new Set([...groupOf.values()].filter((g) => g != null))];
const hub = [...degree.entries()].reduce((best, e) => (e[1] > best[1] ? e : best))[0];

// Fixed start positions spread over the mount, so the force layout settles the same way in both themes
const rand = makeLcg(42);
const { width, height } = window.ANYPLOT_SIZE;
const startAt = (group) => {
  // start each group around its own point on a ring; the force layout then does the rest
  const angle = (2 * Math.PI * Math.max(0, groups.indexOf(group))) / groups.length + Math.PI / 4;
  return [
    width / 2 + width * 0.28 * Math.cos(angle) + width * 0.1 * (rand() - 0.5),
    height / 2 + 40 + height * 0.28 * Math.sin(angle) + height * 0.1 * (rand() - 0.5),
  ];
};
const nodes = [...groupOf.keys()].map((name) => {
  const [x, y] = startAt(groupOf.get(name));
  return { name, x, y };
}).map(({ name, x, y }) => ({
  name,
  value: degree.get(name),
  category: groups.indexOf(groupOf.get(name)),
  x,
  y,
  symbolSize: 12 + degree.get(name) * 4.5,
  itemStyle: name === hub ? { borderWidth: 4, borderColor: t.ink } : undefined,
}));
const links = edges.map((d) => ({
  source: d[SOURCE],
  target: d[TARGET],
  lineStyle: { color: t.palette[groups.indexOf(groupOf.get(d[SOURCE])) % t.palette.length] },
}));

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
      text: "Node size = number of dependencies · color = layer",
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
  series: [
    {
      type: "graph",
      layout: "force",
      top: 110,
      bottom: 60,
      left: 20,
      right: 20,
      data: nodes,
      links: links,
      categories: groups.map((name) => ({ name })),
      roam: false,
      label: {
        show: true,
        position: "right",
        fontSize: 14,
        color: t.inkSoft,
        textBorderColor: t.pageBg,
        textBorderWidth: 5,
      },
      labelLayout: { hideOverlap: true },
      lineStyle: {
        width: 1.5,
        opacity: 0.5,
        curveness: 0,
      },
      itemStyle: {
        borderColor: t.pageBg,
        borderWidth: 2,
      },
      emphasis: { scale: false },
      force: {
        repulsion: 340,
        gravity: 0.28,
        edgeLength: [70, 170],
        layoutAnimation: false,
      },
    },
  ],
});
