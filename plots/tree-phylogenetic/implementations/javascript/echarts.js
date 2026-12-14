// anyplot.ai
// tree-phylogenetic: Phylogenetic Tree Diagram
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14

const t = window.ANYPLOT_TOKENS;
const MUTED = window.ANYPLOT_THEME === "dark" ? "#A8A79F" : "#6B6A63"; // Imprint muted anchor

// Columns: set these to your data's column names
const NODE = "Node"; // role: species_names
const PARENT = "Parent"; // role: newick_string
const LENGTH = "Branch length (substitutions per site)"; // role: branch_lengths
const CLADE = "Clade"; // role: extra

// Data: replace this block with your own tree, one row per node in depth-first
// order (the root has Parent null). Branch length is the distance to the
// parent; CLADE names the root of a highlighted lineage, descendants inherit it.
// Primate phylogeny from mitochondrial DNA divergence; values are illustrative.
const data = [
  { [NODE]: "Root", [PARENT]: null, [LENGTH]: 0, [CLADE]: null },
  { [NODE]: "Prosimians", [PARENT]: "Root", [LENGTH]: 0.32, [CLADE]: "Prosimians" },
  { [NODE]: "Lemur", [PARENT]: "Prosimians", [LENGTH]: 0.28, [CLADE]: null },
  { [NODE]: "Galago", [PARENT]: "Prosimians", [LENGTH]: 0.3, [CLADE]: null },
  { [NODE]: "Anthropoidea", [PARENT]: "Root", [LENGTH]: 0.32, [CLADE]: null },
  { [NODE]: "New World Monkeys", [PARENT]: "Anthropoidea", [LENGTH]: 0.18, [CLADE]: "New World Monkeys" },
  { [NODE]: "Marmoset", [PARENT]: "New World Monkeys", [LENGTH]: 0.14, [CLADE]: null },
  { [NODE]: "Squirrel Monkey", [PARENT]: "New World Monkeys", [LENGTH]: 0.13, [CLADE]: null },
  { [NODE]: "Catarrhini", [PARENT]: "Anthropoidea", [LENGTH]: 0.14, [CLADE]: null },
  { [NODE]: "Old World Monkeys", [PARENT]: "Catarrhini", [LENGTH]: 0.1, [CLADE]: "Old World Monkeys" },
  { [NODE]: "Baboon", [PARENT]: "Old World Monkeys", [LENGTH]: 0.06, [CLADE]: null },
  { [NODE]: "Macaque", [PARENT]: "Old World Monkeys", [LENGTH]: 0.055, [CLADE]: null },
  { [NODE]: "Apes", [PARENT]: "Catarrhini", [LENGTH]: 0.09, [CLADE]: "Apes (Hominoidea)" },
  { [NODE]: "Gibbon", [PARENT]: "Apes", [LENGTH]: 0.085, [CLADE]: null },
  { [NODE]: "Great Apes", [PARENT]: "Apes", [LENGTH]: 0.045, [CLADE]: null },
  { [NODE]: "Orangutan", [PARENT]: "Great Apes", [LENGTH]: 0.065, [CLADE]: null },
  { [NODE]: "African Apes", [PARENT]: "Great Apes", [LENGTH]: 0.035, [CLADE]: null },
  { [NODE]: "Gorilla", [PARENT]: "African Apes", [LENGTH]: 0.045, [CLADE]: null },
  { [NODE]: "Human-Chimp", [PARENT]: "African Apes", [LENGTH]: 0.02, [CLADE]: null },
  { [NODE]: "Chimpanzee", [PARENT]: "Human-Chimp", [LENGTH]: 0.018, [CLADE]: null },
  { [NODE]: "Human", [PARENT]: "Human-Chimp", [LENGTH]: 0.018, [CLADE]: null },
];

// Plot: reads only data and the constants above
const cladeNames = [...new Set(data.map((d) => d[CLADE]).filter((c) => c != null))];
const childrenOf = new Map(data.map((d) => [d[NODE], []]));
data.forEach((d) => d[PARENT] != null && childrenOf.get(d[PARENT]).push(d));
const root = data.find((d) => d[PARENT] == null);

function colorFor(clade) {
  return clade == null ? MUTED : t.palette[clade];
}

// Layout: cumulative branch length -> x, leaf order -> y. Each parent/child
// pair is joined via an invisible corner node so branches meet at right angles.
const nodes = [];
const edges = [];
let leafCount = 0;

function walk(row, parentX, inheritedClade) {
  const x = parentX + row[LENGTH];
  const own = row[CLADE] != null ? cladeNames.indexOf(row[CLADE]) : null;
  const clade = own != null ? own : inheritedClade;
  const kids = childrenOf.get(row[NODE]);

  if (kids.length === 0) {
    const y = leafCount;
    leafCount += 1;
    nodes.push({
      name: row[NODE],
      x,
      y,
      length: row[LENGTH],
      symbolSize: 16,
      category: clade ?? undefined,
      itemStyle: clade == null ? { color: MUTED } : undefined,
      label: { show: true, position: "right", distance: 8, color: t.ink, fontSize: 15, fontWeight: 500 },
    });
    return { x, y, name: row[NODE] };
  }

  const childResults = kids.map((kid) => walk(kid, x, clade));
  const ys = childResults.map((c) => c.y);
  const y = (Math.min(...ys) + Math.max(...ys)) / 2;

  nodes.push({
    name: row[NODE],
    x,
    y,
    length: row[LENGTH],
    symbolSize: 9,
    category: clade ?? undefined,
    itemStyle: clade == null ? { color: MUTED } : undefined,
    label: { show: false },
  });

  childResults.forEach((child, i) => {
    const kid = kids[i];
    const childClade = kid[CLADE] != null ? cladeNames.indexOf(kid[CLADE]) : clade;
    const corner = `${row[NODE]}->${child.name}`;
    nodes.push({ name: corner, x, y: child.y, symbolSize: 0, silent: true, label: { show: false } });
    edges.push({ source: row[NODE], target: corner, color: colorFor(childClade) });
    edges.push({ source: corner, target: child.name, color: colorFor(childClade) });
  });

  return { x, y, name: row[NODE] };
}

walk(root, 0, null);

// Focal point: the internal branch with the smallest length (the root has none).
const internal = data.filter((d) => d[PARENT] != null && childrenOf.get(d[NODE]).length > 0);
const shortest = internal.reduce((a, b) => (b[LENGTH] < a[LENGTH] ? b : a));
const focalNode = nodes.find((n) => n.name === shortest[NODE]);

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "tree-phylogenetic · javascript · echarts · anyplot.ai",
    left: "center",
    top: 16,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: 600 },
  },
  legend: {
    data: cladeNames,
    top: 58,
    left: "center",
    itemWidth: 16,
    itemHeight: 12,
    textStyle: { color: t.ink, fontSize: 15 },
  },
  tooltip: {
    show: true,
    trigger: "item",
    backgroundColor: t.elevatedBg,
    borderColor: t.grid,
    textStyle: { color: t.ink, fontSize: 13 },
    formatter: (params) => {
      const d = params.data;
      if (!d || !d.symbolSize) return "";
      const cladeLabel = d.category != null ? cladeNames[d.category] : "Unclustered (basal split)";
      const branch = typeof d.length === "number" ? `${d.length.toFixed(3)} subst./site` : "—";
      return (
        `<b>${d.name}</b><br/>Clade: ${cladeLabel}<br/>` +
        `Branch length: ${branch}<br/>Cumulative distance: ${params.value[0].toFixed(3)}`
      );
    },
  },
  grid: { left: 24, right: 200, top: 108, bottom: 90 },
  xAxis: {
    type: "value",
    min: 0,
    name: "Evolutionary distance (substitutions per site)",
    nameLocation: "middle",
    nameGap: 42,
    nameTextStyle: { color: t.inkSoft, fontSize: 15 },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { onZero: false, lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { lineStyle: { color: t.grid } },
  },
  yAxis: {
    type: "value",
    show: false,
    min: -1,
    max: leafCount,
    inverse: true,
    axisLine: { onZero: false },
  },
  series: [
    {
      type: "graph",
      coordinateSystem: "cartesian2d",
      layout: "none",
      symbol: "circle",
      edgeSymbol: ["none", "none"],
      categories: cladeNames.map((name, i) => ({ name, itemStyle: { color: t.palette[i] } })),
      data: nodes.map((n) => ({
        name: n.name,
        value: [n.x, n.y],
        symbolSize: n.symbolSize,
        category: n.category,
        length: n.length,
        itemStyle: n.itemStyle,
        label: n.label,
        silent: n.silent,
      })),
      edges: edges.map((e) => ({
        source: e.source,
        target: e.target,
        lineStyle: { color: e.color, width: e.color === MUTED ? 2.2 : 3, curveness: 0, opacity: 1 },
      })),
      emphasis: {
        focus: "adjacency",
        lineStyle: { width: 5 },
        itemStyle: { borderColor: t.ink, borderWidth: 2 },
        label: { fontWeight: 700 },
      },
      blur: { itemStyle: { opacity: 0.2 }, lineStyle: { opacity: 0.15 }, label: { opacity: 0.3 } },
      z: 2,
    },
    {
      // Static callout on the shortest internal branch: a zero-size,
      // non-interactive scatter point used purely to place its label.
      type: "scatter",
      coordinateSystem: "cartesian2d",
      silent: true,
      z: 3,
      data: [
        {
          value: [focalNode.x, focalNode.y],
          symbolSize: 0,
          label: {
            show: true,
            formatter: `Shortest internal branch:\n${shortest[NODE]} (${shortest[LENGTH].toFixed(3)})`,
            position: "left",
            distance: 70,
            align: "right",
            color: t.inkSoft,
            fontSize: 14,
            fontStyle: "italic",
            lineHeight: 18,
          },
        },
      ],
    },
  ],
});
