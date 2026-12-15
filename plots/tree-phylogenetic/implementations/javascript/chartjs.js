// anyplot.ai
// tree-phylogenetic: Phylogenetic Tree Diagram
// Library: chartjs 4.4.7 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-09

//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const NODE = "Node path"; // role: newick_string
const NAME = "Species or clade"; // role: species_names
const LENGTH = "Branch length (substitutions per site)"; // role: branch_lengths

// Data: illustrative primate phylogeny (mitochondrial-DNA style), one row per node.
// A node's path lists its ancestors, so a node's parent is its path without the last
// step; siblings keep the order of the rows, which sets the order of the tips. A named
// node with descendants is a highlighted clade; a named node without any is a tip.
const data = [
  { [NODE]: "root", [NAME]: null, [LENGTH]: 0 },
  { [NODE]: "root/strep", [NAME]: "Strepsirrhini", [LENGTH]: 1.0 },
  { [NODE]: "root/strep/lemur", [NAME]: "Ring-tailed Lemur", [LENGTH]: 3.0 },
  { [NODE]: "root/strep/loris", [NAME]: "Slender Loris", [LENGTH]: 3.0 },
  { [NODE]: "root/haplo", [NAME]: null, [LENGTH]: 1.0 },
  { [NODE]: "root/haplo/tarsier", [NAME]: "Philippine Tarsier", [LENGTH]: 5.0 },
  { [NODE]: "root/haplo/simii", [NAME]: null, [LENGTH]: 0.5 },
  { [NODE]: "root/haplo/simii/platy", [NAME]: "Platyrrhini", [LENGTH]: 0.8 },
  { [NODE]: "root/haplo/simii/platy/marmoset", [NAME]: "Common Marmoset", [LENGTH]: 4.0 },
  { [NODE]: "root/haplo/simii/platy/squirrel", [NAME]: "Squirrel Monkey", [LENGTH]: 4.2 },
  { [NODE]: "root/haplo/simii/catar", [NAME]: null, [LENGTH]: 0.7 },
  { [NODE]: "root/haplo/simii/catar/cerco", [NAME]: "Cercopithecidae", [LENGTH]: 0.6 },
  { [NODE]: "root/haplo/simii/catar/cerco/macaque", [NAME]: "Rhesus Macaque", [LENGTH]: 3.2 },
  { [NODE]: "root/haplo/simii/catar/cerco/baboon", [NAME]: "Olive Baboon", [LENGTH]: 3.4 },
  { [NODE]: "root/haplo/simii/catar/hominoid", [NAME]: null, [LENGTH]: 0.6 },
  { [NODE]: "root/haplo/simii/catar/hominoid/gibbon", [NAME]: "Lar Gibbon", [LENGTH]: 3.0 },
  { [NODE]: "root/haplo/simii/catar/hominoid/hominid", [NAME]: "Hominidae (great apes)", [LENGTH]: 0.4 },
  { [NODE]: "root/haplo/simii/catar/hominoid/hominid/orangutan", [NAME]: "Bornean Orangutan", [LENGTH]: 2.6 },
  { [NODE]: "root/haplo/simii/catar/hominoid/hominid/homininae", [NAME]: null, [LENGTH]: 0.3 },
  { [NODE]: "root/haplo/simii/catar/hominoid/hominid/homininae/gorilla", [NAME]: "Western Gorilla", [LENGTH]: 2.0 },
  { [NODE]: "root/haplo/simii/catar/hominoid/hominid/homininae/hominini", [NAME]: null, [LENGTH]: 0.2 },
  { [NODE]: "root/haplo/simii/catar/hominoid/hominid/homininae/hominini/chimp", [NAME]: "Chimpanzee", [LENGTH]: 1.6 },
  { [NODE]: "root/haplo/simii/catar/hominoid/hominid/homininae/hominini/human", [NAME]: "Human", [LENGTH]: 1.7 },
];

// Plot: reads only data and the constants above
// --- Tree from the rows: each node knows its children, in row order ---------
const nodes = new Map(data.map((d) => [d[NODE], { row: d, length: d[LENGTH] ?? 0, children: [] }]));
const roots = [];
nodes.forEach((node, path) => {
  const parent = nodes.get(path.slice(0, Math.max(0, path.lastIndexOf("/"))));
  (parent ? parent.children : roots).push(node);
});
const tree = roots.length === 1 ? roots[0] : { row: {}, length: 0, children: roots };

// --- Layout: cumulative branch length -> x, leaf order -> y ----------------
let leafCounter = 0;
let maxX = 0;
function layout(node, parentX) {
  node.x = parentX + node.length;
  maxX = Math.max(maxX, node.x);
  if (node.children.length) {
    node.children.forEach((c) => layout(c, node.x));
    const ys = node.children.map((c) => c.y);
    node.y = (Math.min(...ys) + Math.max(...ys)) / 2;
  } else {
    node.y = leafCounter++;
  }
}
layout(tree, 0);
const n = leafCounter;
const maxXTick = Math.ceil(maxX);

// --- Clade colors: Imprint palette positions in order of appearance ---------
const isCladeNode = (node) => node.children.length > 0 && node.row[NAME] != null;
const clades = [];
(function findClades(node) {
  if (isCladeNode(node)) clades.push(node.row[NAME]);
  node.children.forEach(findClades);
})(tree);
const cladeColors = Object.fromEntries(clades.map((c, i) => [c, t.palette[i]]));
const BACKBONE = t.inkSoft;

// --- Collect elbow segments (horizontal branch + vertical connector) -------
const segments = [];
const leaves = [];
function collect(node, parentX, inheritedColor) {
  const color = isCladeNode(node) ? cladeColors[node.row[NAME]] : inheritedColor;
  const isLeaf = node.children.length === 0;
  segments.push({
    points: [
      { x: parentX, y: node.y },
      { x: node.x, y: node.y },
    ],
    color,
    leaf: isLeaf,
  });
  if (isLeaf) {
    leaves.push({ name: node.row[NAME], y: node.y, color });
    return;
  }
  const ys = node.children.map((c) => c.y);
  segments.push({
    points: [
      { x: node.x, y: Math.min(...ys) },
      { x: node.x, y: Math.max(...ys) },
    ],
    color,
    leaf: false,
  });
  node.children.forEach((c) => collect(c, node.x, color));
}
const rootYs = tree.children.map((c) => c.y);
segments.push({
  points: [
    { x: tree.x, y: Math.min(...rootYs) },
    { x: tree.x, y: Math.max(...rootYs) },
  ],
  color: BACKBONE,
  leaf: false,
});
tree.children.forEach((c) => collect(c, tree.x, BACKBONE));

// --- Mount -------------------------------------------------------------
document.getElementById("container").style.background = t.pageBg;
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// --- Chart ---------------------------------------------------------------
const TITLE = "tree-phylogenetic · javascript · chartjs · anyplot.ai";
const SUBTITLE = "Branch & label color marks family-level clades — see legend below";

new Chart(canvas, {
  type: "scatter",
  data: {
    datasets: segments.map((s) => ({
      data: s.points,
      showLine: true,
      borderColor: s.color,
      borderWidth: s.leaf ? 3 : 2.5,
      pointRadius: s.leaf ? [0, 5] : 0,
      pointBackgroundColor: s.color,
      pointBorderColor: t.pageBg,
      pointBorderWidth: 1.5,
      fill: false,
      tension: 0,
    })),
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    plugins: {
      title: {
        display: true,
        text: TITLE,
        color: t.ink,
        font: { size: 22, weight: "500" },
        padding: { top: 20, bottom: 8 },
      },
      subtitle: {
        display: true,
        text: SUBTITLE,
        color: t.inkSoft,
        font: { size: 14, style: "italic" },
        padding: { bottom: 18 },
      },
      legend: {
        display: true,
        position: "bottom",
        onClick: () => {},
        labels: {
          generateLabels: () =>
            clades.map((c) => ({
              text: c,
              fontColor: t.ink,
              fillStyle: cladeColors[c],
              strokeStyle: cladeColors[c],
              lineWidth: 0,
              pointStyle: "circle",
            })),
          color: t.ink,
          font: { size: 14 },
          usePointStyle: true,
          boxWidth: 10,
          boxHeight: 10,
          padding: 20,
        },
      },
    },
    scales: {
      x: {
        type: "linear",
        min: -0.3,
        max: maxXTick + 0.3,
        border: { color: t.inkSoft },
        grid: { color: t.grid },
        title: {
          display: true,
          text: LENGTH,
          color: t.ink,
          font: { size: 16 },
        },
        afterBuildTicks: (axis) => {
          axis.ticks = Array.from({ length: maxXTick + 1 }, (_, i) => ({
            value: i,
          }));
        },
        ticks: { color: t.inkSoft, font: { size: 14 } },
      },
      y: {
        type: "linear",
        position: "right",
        reverse: true,
        min: -0.7,
        max: n - 1 + 0.7,
        grid: { display: false },
        border: { display: false },
        afterBuildTicks: (axis) => {
          axis.ticks = Array.from({ length: n }, (_, i) => ({ value: i }));
        },
        ticks: {
          color: (ctx) => {
            const idx = Math.round(ctx.tick.value);
            return leaves[idx] ? leaves[idx].color : t.inkSoft;
          },
          font: { size: 14, weight: "500" },
          padding: 8,
          callback: (value) => {
            const idx = Math.round(value);
            return leaves[idx] ? leaves[idx].name : "";
          },
        },
      },
    },
  },
});
