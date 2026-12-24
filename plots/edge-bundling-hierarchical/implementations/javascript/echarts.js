// anyplot.ai
// edge-bundling-hierarchical: Hierarchical Edge Bundling Diagram
// Library: echarts 6.1.0 | JavaScript 22.24.0
// Quality: pending | Created: 2026-12-24
//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;

// Constants
const BUNDLING = 0.85; // 0 = straight lines, 1 = full bundling along the hierarchy
const GROUP_GAP = 1.6; // empty leaf slots between two groups on the circle
const GROUP_DEPTH = 0.5; // radius of a group's control point, as a share of the circle

// Columns: set these to your data's column names
const SOURCE = "Supplier"; // role: source
const SOURCE_GROUP = "Supplier sector"; // role: source_group
const TARGET = "Buyer"; // role: target
const TARGET_GROUP = "Buyer sector"; // role: target_group
const WEIGHT = "Weekly delivery (t)"; // role: weight

// Data: replace this block with your own records, one object per row
const data = (() => {
  let seed = 20261224;
  const rand = () => (seed = (seed * 1664525 + 1013904223) % 4294967296) / 4294967296;
  const sectors = {
    "Grain farms": ["Wheat field", "Barley field", "Rye field", "Oat field", "Maize field", "Spelt field"],
    Dairy: ["Milk herd", "Goat herd", "Creamery", "Cheese cellar", "Yogurt plant"],
    "Fruit & vegetables": ["Apple orchard", "Berry farm", "Potato farm", "Greenhouse", "Carrot farm", "Onion farm", "Herb garden"],
    Livestock: ["Pig farm", "Poultry farm", "Beef ranch", "Lamb farm", "Egg farm"],
    Processing: ["Flour mill", "Malt house", "Abattoir", "Juice press", "Feed mill", "Packing shed", "Cold store"],
    "Bakeries & kitchens": ["Town bakery", "Pastry shop", "School kitchen", "Hospital canteen", "Restaurant", "Brewery"],
    Retail: ["Farmers market", "Grocery co-op", "Farm shop", "Supermarket", "Box scheme", "Wholesale hub"],
  };
  const sectorOf = (leaf) => Object.keys(sectors).find((s) => sectors[s].includes(leaf));
  const S = sectors;
  // The feed mill sells feed, so it only supplies farms with animals, never kitchens or shops
  const FOOD_PROCESSORS = S.Processing.filter((leaf) => leaf !== "Feed mill");
  // [suppliers, buyers, number of links, largest weekly delivery in tonnes]
  const flows = [
    [S["Grain farms"], ["Flour mill", "Malt house", "Feed mill"], 16, 12],
    [S["Grain farms"], S["Grain farms"], 4, 2],
    [["Milk herd", "Goat herd"], ["Creamery", "Cheese cellar", "Yogurt plant"], 6, 10],
    [S.Dairy, S.Retail, 10, 4],
    [S.Dairy, S["Bakeries & kitchens"], 8, 3],
    [S["Fruit & vegetables"], S.Retail, 18, 5],
    [S["Fruit & vegetables"], ["Juice press", "Packing shed", "Cold store"], 14, 8],
    [S["Fruit & vegetables"], S["Bakeries & kitchens"], 10, 3],
    [S.Livestock, ["Abattoir", "Cold store", "Packing shed"], 12, 7],
    [S.Livestock, ["Farmers market", "Farm shop", "Box scheme"], 6, 2],
    [["Egg farm", "Poultry farm"], S["Bakeries & kitchens"], 5, 2],
    [FOOD_PROCESSORS, S["Bakeries & kitchens"], 20, 6],
    [FOOD_PROCESSORS, S.Retail, 22, 9],
    [["Feed mill"], S.Livestock, 5, 6],
    [["Feed mill"], ["Milk herd", "Goat herd"], 2, 5],
    [["Flour mill", "Malt house", "Abattoir", "Juice press"], ["Packing shed", "Cold store"], 6, 4],
    [["Town bakery", "Pastry shop", "Brewery"], S.Retail, 8, 2],
    [["Wholesale hub"], S.Retail, 5, 6],
    [S.Livestock, ["Potato farm", "Carrot farm", "Onion farm", "Apple orchard"], 5, 3],
  ];
  const pick = (list) => list[Math.floor(rand() * list.length)];
  const seen = new Set();
  const rows = [];
  for (const [suppliers, buyers, count, maxWeight] of flows) {
    let made = 0;
    for (let k = 0; k < count * 4 && made < count; k++) {
      const from = pick(suppliers);
      const to = pick(buyers);
      if (from === to || seen.has(from + "|" + to)) continue;
      seen.add(from + "|" + to);
      rows.push({ from, to, weight: 1 + Math.round(rand() * (maxWeight - 1)) });
      made++;
    }
  }
  const leafOrder = Object.values(sectors).flat();
  rows.sort((a, b) => leafOrder.indexOf(a.from) - leafOrder.indexOf(b.from));
  return rows.map((r) => ({
    [SOURCE]: r.from,
    [SOURCE_GROUP]: sectorOf(r.from),
    [TARGET]: r.to,
    [TARGET_GROUP]: sectorOf(r.to),
    [WEIGHT]: r.weight,
  }));
})();

// Plot: reads only data and the constants above
// A link needs both leaves and their groups to be placed on the circle
const links = data.filter((d) => [SOURCE, SOURCE_GROUP, TARGET, TARGET_GROUP].every((k) => d[k] != null));

// Hierarchy from the records: groups and their leaves in order of appearance, sources first
const groupLeaves = new Map();
for (const [leafKey, groupKey] of [[SOURCE, SOURCE_GROUP], [TARGET, TARGET_GROUP]]) {
  for (const d of links) {
    if (!groupLeaves.has(d[groupKey])) groupLeaves.set(d[groupKey], []);
    const leaves = groupLeaves.get(d[groupKey]);
    if (!leaves.includes(d[leafKey])) leaves.push(d[leafKey]);
  }
}
const groups = [...groupLeaves.keys()];
const leafCount = groups.reduce((n, g) => n + groupLeaves.get(g).length, 0);
const slots = leafCount + GROUP_GAP * groups.length;

// Leaf angles clockwise from the top, a gap before each group
const leafAngle = new Map();
const leafGroup = new Map();
const groupAngle = new Map();
let slot = GROUP_GAP / 2;
for (const g of groups) {
  const angles = groupLeaves.get(g).map((leaf, i) => {
    const a = Math.PI / 2 - (2 * Math.PI * (slot + i + 0.5)) / slots;
    leafAngle.set(leaf, a);
    leafGroup.set(leaf, g);
    return a;
  });
  groupAngle.set(g, angles.reduce((s, a) => s + a, 0) / angles.length);
  slot += angles.length + GROUP_GAP;
}
const polar = (a, r) => [r * Math.cos(a), r * Math.sin(a)];

// Bundled path: control points leaf → group → center → group → leaf, straightened by BUNDLING,
// then drawn as a clamped uniform cubic B-spline
const bundle = (source, target) => {
  const gs = leafGroup.get(source);
  const gt = leafGroup.get(target);
  const ends = [polar(leafAngle.get(source), 1), polar(leafAngle.get(target), 1)];
  const inner =
    gs === gt
      ? [polar(groupAngle.get(gs), GROUP_DEPTH)]
      : [polar(groupAngle.get(gs), GROUP_DEPTH), [0, 0], polar(groupAngle.get(gt), GROUP_DEPTH)];
  const ctrl = [ends[0], ...inner, ends[1]].map((p, i, all) => {
    const f = i / (all.length - 1);
    return [0, 1].map((k) => BUNDLING * p[k] + (1 - BUNDLING) * (ends[0][k] + f * (ends[1][k] - ends[0][k])));
  });
  const q = [ctrl[0], ctrl[0], ...ctrl, ctrl[ctrl.length - 1], ctrl[ctrl.length - 1]];
  const path = [];
  for (let s = 0; s + 3 < q.length; s++) {
    for (let step = s === 0 ? 0 : 1; step <= 16; step++) {
      const u = step / 16;
      const b = [(1 - u) ** 3, 3 * u ** 3 - 6 * u ** 2 + 4, -3 * u ** 3 + 3 * u ** 2 + 3 * u + 1, u ** 3];
      path.push([0, 1].map((k) => b.reduce((acc, w, j) => acc + w * q[s + j][k], 0) / 6));
    }
  }
  return path;
};

// Line width from the weight; a missing weight draws a thin line
const weights = links.map((d) => d[WEIGHT]).filter((w) => Number.isFinite(w));
const wMin = weights.length ? Math.min(...weights) : 0;
const wMax = weights.length ? Math.max(...weights) : 0;
const lineWidth = (w) => (Number.isFinite(w) && wMax > wMin ? 0.7 + (2.6 * (w - wMin)) / (wMax - wMin) : 0.9);

const arcSpan = (2 * Math.PI) / slots;
const linkSeries = groups.map((g, gi) => ({
  type: "lines",
  name: g,
  coordinateSystem: "cartesian2d",
  polyline: true,
  z: 2,
  lineStyle: { color: t.palette[gi], opacity: window.ANYPLOT_THEME === "dark" ? 0.5 : 0.38, cap: "round" },
  emphasis: { lineStyle: { opacity: 0.95 } },
  data: [
    ...links
      .filter((d) => d[SOURCE_GROUP] === g)
      .map((d) => ({
        name: `${d[SOURCE]} → ${d[TARGET]}`,
        value: d[WEIGHT],
        coords: bundle(d[SOURCE], d[TARGET]),
        lineStyle: { width: lineWidth(d[WEIGHT]) },
      })),
    {
      name: g,
      coords: Array.from({ length: 41 }, (_, k) => {
        const leaves = groupLeaves.get(g);
        const a0 = leafAngle.get(leaves[0]) + arcSpan * 0.45;
        const a1 = leafAngle.get(leaves[leaves.length - 1]) - arcSpan * 0.45;
        return polar(a0 + ((a1 - a0) * k) / 40, 1.035);
      }),
      lineStyle: { width: 7, opacity: 1, cap: "round" },
    },
  ],
}));

const leafDots = [...leafAngle.entries()].map(([leaf, a]) => ({
  name: leaf,
  value: polar(a, 1),
  itemStyle: { color: t.palette[groups.indexOf(leafGroup.get(leaf))] },
}));
// Names outside the arcs, each rotated about its own start so it reads along the radius
const leafNames = [...leafAngle.entries()].map(([leaf, a]) => {
  const right = Math.cos(a) >= -1e-9;
  const deg = (a * 180) / Math.PI;
  return {
    name: leaf,
    value: polar(a, 1.075),
    label: { align: right ? "left" : "right", rotate: right ? deg : deg - 180 },
  };
});

const title = "edge-bundling-hierarchical · javascript · echarts · anyplot.ai";
const chart = echarts.init(document.getElementById("container"));
chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: title,
    left: "center",
    top: 18,
    textStyle: { color: t.ink, fontSize: Math.round((22 * 67) / Math.max(67, title.length)), fontWeight: 500 },
    subtext: "Link color = supplier's sector · wider link = more tonnes delivered per week",
    subtextStyle: { color: t.inkSoft, fontSize: 16 },
    itemGap: 8,
  },
  tooltip: {
    trigger: "item",
    formatter: (p) => (p.seriesType === "lines" && p.value != null ? `${p.name}<br/>${WEIGHT}: ${p.value}` : p.name),
  },
  legend: {
    data: groups,
    bottom: 22,
    icon: "roundRect",
    itemWidth: 22,
    itemHeight: 10,
    itemGap: 22,
    textStyle: { color: t.ink, fontSize: 15 },
    inactiveColor: t.grid,
  },
  grid: { left: 85, top: 85, width: 1030, height: 1030 },
  xAxis: { type: "value", min: -1.34, max: 1.34, show: false },
  yAxis: { type: "value", min: -1.34, max: 1.34, show: false },
  series: [
    ...linkSeries,
    {
      type: "scatter",
      name: "Leaves",
      z: 3,
      symbolSize: 7,
      data: leafDots,
      tooltip: { formatter: (p) => `${p.name} · ${leafGroup.get(p.name)}` },
    },
    {
      type: "scatter",
      name: "Leaf names",
      z: 3,
      symbolSize: 0,
      silent: true,
      data: leafNames,
      label: { show: true, position: "inside", verticalAlign: "middle", formatter: "{b}", color: t.ink, fontSize: 14 },
    },
  ],
});
