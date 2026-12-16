// anyplot.ai
// tree-phylogenetic: Phylogenetic Tree Diagram
// Library: chartjs 4.4.7 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-09

//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const NODE = "Node"; // role: newick_string
const PARENT = "Parent"; // parent node id (structure of the tree)
const LABEL = "Taxon"; // role: species_names
const LENGTH = "Branch length (substitutions per site)"; // role: branch_lengths
const CLADE = "Clade"; // clade highlighted from this node down

// Data: primate phylogeny (mitochondrial-DNA style), one row per node; children
// are drawn in row order, branch lengths are substitutions per site
const data = [
  { [NODE]: "root", [PARENT]: null, [LABEL]: null, [LENGTH]: 0, [CLADE]: null },
  { [NODE]: "streps", [PARENT]: "root", [LABEL]: null, [LENGTH]: 0.08, [CLADE]: "Strepsirrhini" },
  { [NODE]: "lemur", [PARENT]: "streps", [LABEL]: "Ring-tailed Lemur", [LENGTH]: 0.24, [CLADE]: null },
  { [NODE]: "loris", [PARENT]: "streps", [LABEL]: "Slender Loris", [LENGTH]: 0.24, [CLADE]: null },
  { [NODE]: "haplo", [PARENT]: "root", [LABEL]: null, [LENGTH]: 0.08, [CLADE]: null },
  { [NODE]: "tarsier", [PARENT]: "haplo", [LABEL]: "Philippine Tarsier", [LENGTH]: 0.4, [CLADE]: null },
  { [NODE]: "simii", [PARENT]: "haplo", [LABEL]: null, [LENGTH]: 0.04, [CLADE]: null },
  { [NODE]: "platy", [PARENT]: "simii", [LABEL]: null, [LENGTH]: 0.06, [CLADE]: "Platyrrhini" },
  { [NODE]: "marmoset", [PARENT]: "platy", [LABEL]: "Common Marmoset", [LENGTH]: 0.32, [CLADE]: null },
  { [NODE]: "squirrel", [PARENT]: "platy", [LABEL]: "Squirrel Monkey", [LENGTH]: 0.34, [CLADE]: null },
  { [NODE]: "catar", [PARENT]: "simii", [LABEL]: null, [LENGTH]: 0.06, [CLADE]: null },
  { [NODE]: "cerco", [PARENT]: "catar", [LABEL]: null, [LENGTH]: 0.05, [CLADE]: "Cercopithecidae" },
  { [NODE]: "macaque", [PARENT]: "cerco", [LABEL]: "Rhesus Macaque", [LENGTH]: 0.26, [CLADE]: null },
  { [NODE]: "baboon", [PARENT]: "cerco", [LABEL]: "Olive Baboon", [LENGTH]: 0.27, [CLADE]: null },
  { [NODE]: "hominoid", [PARENT]: "catar", [LABEL]: null, [LENGTH]: 0.05, [CLADE]: null },
  { [NODE]: "gibbon", [PARENT]: "hominoid", [LABEL]: "Lar Gibbon", [LENGTH]: 0.24, [CLADE]: null },
  { [NODE]: "hominid", [PARENT]: "hominoid", [LABEL]: null, [LENGTH]: 0.03, [CLADE]: "Hominidae (great apes)" },
  { [NODE]: "orangutan", [PARENT]: "hominid", [LABEL]: "Bornean Orangutan", [LENGTH]: 0.21, [CLADE]: null },
  { [NODE]: "homininae", [PARENT]: "hominid", [LABEL]: null, [LENGTH]: 0.02, [CLADE]: null },
  { [NODE]: "gorilla", [PARENT]: "homininae", [LABEL]: "Western Gorilla", [LENGTH]: 0.16, [CLADE]: null },
  { [NODE]: "hominini", [PARENT]: "homininae", [LABEL]: null, [LENGTH]: 0.02, [CLADE]: null },
  { [NODE]: "chimp", [PARENT]: "hominini", [LABEL]: "Chimpanzee", [LENGTH]: 0.13, [CLADE]: null },
  { [NODE]: "human", [PARENT]: "hominini", [LABEL]: "Human", [LENGTH]: 0.14, [CLADE]: null },
];

// Plot: tree layout, cumulative branch length -> x, leaf order -> y
const nodes = new Map(data.map((d) => [d[NODE], { ...d, children: [] }]));
nodes.forEach((n) => n[PARENT] !== null && nodes.get(n[PARENT]).children.push(n));
const root = nodes.get(data.find((d) => d[PARENT] === null)[NODE]);

let leafCount = 0;
let maxX = 0;
function layout(node, parentX) {
  node.x = parentX + node[LENGTH];
  maxX = Math.max(maxX, node.x);
  if (node.children.length) {
    node.children.forEach((c) => layout(c, node.x));
    const ys = node.children.map((c) => c.y);
    node.y = (Math.min(...ys) + Math.max(...ys)) / 2;
  } else {
    node.y = leafCount++;
  }
}
layout(root, 0);

// Clades take Imprint positions in order of appearance; the backbone stays neutral
const cladeNames = [...new Set(data.map((d) => d[CLADE]).filter((c) => c !== null))];
const cladeColor = Object.fromEntries(cladeNames.map((c, i) => [c, t.palette[i]]));

// Elbow segments: a horizontal branch plus the vertical connector of its children
const segments = [];
const tips = [];
function collect(node, parentX, inherited) {
  const color = node[CLADE] ? cladeColor[node[CLADE]] : inherited;
  const isTip = node.children.length === 0;
  segments.push({ points: [{ x: parentX, y: node.y }, { x: node.x, y: node.y }], color, isTip });
  if (isTip) {
    tips.push({ name: node[LABEL], x: node.x, y: node.y, color });
    return;
  }
  const ys = node.children.map((c) => c.y);
  segments.push({ points: [{ x: node.x, y: Math.min(...ys) }, { x: node.x, y: Math.max(...ys) }], color, isTip: false });
  node.children.forEach((c) => collect(c, node.x, color));
}
const rootYs = root.children.map((c) => c.y);
segments.push({ points: [{ x: 0, y: Math.min(...rootYs) }, { x: 0, y: Math.max(...rootYs) }], color: t.inkSoft, isTip: false });
root.children.forEach((c) => collect(c, 0, t.inkSoft));

// Tip names sit just right of each tip dot; the x range leaves room for the longest
const TIP_FONT = `500 15px ${Chart.defaults.font.family}`;
const tipLabels = {
  id: "tipLabels",
  afterDatasetsDraw(chart) {
    const { ctx, scales } = chart;
    ctx.save();
    ctx.font = TIP_FONT;
    ctx.textBaseline = "middle";
    tips.forEach((tip) => {
      ctx.fillStyle = tip.color;
      ctx.fillText(tip.name, scales.x.getPixelForValue(tip.x) + 12, scales.y.getPixelForValue(tip.y));
    });
    ctx.restore();
  },
};

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);
document.getElementById("container").style.background = t.pageBg;

const TICK_STEP = 0.1;
const tickCount = Math.floor(maxX / TICK_STEP + 1e-9);

new Chart(canvas, {
  type: "scatter",
  data: {
    datasets: segments.map((s) => ({
      data: s.points,
      showLine: true,
      borderColor: s.color,
      borderWidth: s.isTip ? 3 : 2.5,
      pointRadius: s.isTip ? [0, 5] : 0,
      pointBackgroundColor: s.color,
      pointBorderColor: t.pageBg,
      pointBorderWidth: 1.5,
      fill: false,
      tension: 0,
    })),
  },
  plugins: [tipLabels],
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { left: 20, right: 40, bottom: 10 } },
    plugins: {
      title: {
        display: true,
        text: "tree-phylogenetic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "500" },
        padding: { top: 20, bottom: 8 },
      },
      subtitle: {
        display: true,
        text: "Branch & label color marks family-level clades — see legend below",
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
            cladeNames.map((name) => ({
              text: name,
              fillStyle: cladeColor[name],
              strokeStyle: cladeColor[name],
              fontColor: t.ink,
              lineWidth: 0,
              pointStyle: "circle",
            })),
          color: t.ink,
          font: { size: 16 },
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
        min: -0.01,
        max: maxX + 0.12,
        border: { color: t.inkSoft },
        grid: { color: t.grid },
        title: { display: true, text: LENGTH, color: t.ink, font: { size: 16 } },
        afterBuildTicks: (axis) => {
          axis.ticks = Array.from({ length: tickCount + 1 }, (_, i) => ({ value: +(i * TICK_STEP).toFixed(2) }));
        },
        ticks: { color: t.inkSoft, font: { size: 14 } },
      },
      y: {
        type: "linear",
        reverse: true,
        min: -0.7,
        max: leafCount - 1 + 0.7,
        grid: { display: false },
        border: { display: false },
        ticks: { display: false },
      },
    },
  },
});
