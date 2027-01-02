// anyplot.ai
// tree-phylogenetic: Phylogenetic Tree Diagram
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-16

//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your table's column names
const NODE = "Node"; // role: extra
const PARENT = "Parent"; // role: extra
const LENGTH = "Branch length (substitutions per site)"; // role: branch_lengths
const NAME = "Species"; // role: species_names
const CLADE = "Clade"; // role: extra

// Data: replace this block with your own tree, one row per node (a Newick tree flattened)
// Illustrative primate phylogeny; the root has Parent null, tips carry a Species name.
const data = [
  { [NODE]: "root", [PARENT]: null, [LENGTH]: 0, [NAME]: null, [CLADE]: null },
  { [NODE]: "strep", [PARENT]: "root", [LENGTH]: 0.03, [NAME]: null, [CLADE]: "Strepsirrhini" },
  { [NODE]: "lemur", [PARENT]: "strep", [LENGTH]: 0.09, [NAME]: "Ring-tailed Lemur", [CLADE]: null },
  { [NODE]: "loris", [PARENT]: "strep", [LENGTH]: 0.09, [NAME]: "Slender Loris", [CLADE]: null },
  { [NODE]: "haplo", [PARENT]: "root", [LENGTH]: 0.03, [NAME]: null, [CLADE]: null },
  { [NODE]: "tarsier", [PARENT]: "haplo", [LENGTH]: 0.15, [NAME]: "Philippine Tarsier", [CLADE]: null },
  { [NODE]: "simii", [PARENT]: "haplo", [LENGTH]: 0.015, [NAME]: null, [CLADE]: null },
  { [NODE]: "platy", [PARENT]: "simii", [LENGTH]: 0.025, [NAME]: null, [CLADE]: "Platyrrhini" },
  { [NODE]: "marmoset", [PARENT]: "platy", [LENGTH]: 0.12, [NAME]: "Common Marmoset", [CLADE]: null },
  { [NODE]: "squirrel", [PARENT]: "platy", [LENGTH]: 0.125, [NAME]: "Squirrel Monkey", [CLADE]: null },
  { [NODE]: "catar", [PARENT]: "simii", [LENGTH]: 0.02, [NAME]: null, [CLADE]: null },
  { [NODE]: "cerco", [PARENT]: "catar", [LENGTH]: 0.02, [NAME]: null, [CLADE]: "Cercopithecidae" },
  { [NODE]: "macaque", [PARENT]: "cerco", [LENGTH]: 0.095, [NAME]: "Rhesus Macaque", [CLADE]: null },
  { [NODE]: "baboon", [PARENT]: "cerco", [LENGTH]: 0.105, [NAME]: "Olive Baboon", [CLADE]: null },
  { [NODE]: "hominoid", [PARENT]: "catar", [LENGTH]: 0.02, [NAME]: null, [CLADE]: null },
  { [NODE]: "gibbon", [PARENT]: "hominoid", [LENGTH]: 0.09, [NAME]: "Lar Gibbon", [CLADE]: null },
  { [NODE]: "hominid", [PARENT]: "hominoid", [LENGTH]: 0.01, [NAME]: null, [CLADE]: "Hominidae (great apes)" },
  { [NODE]: "orangutan", [PARENT]: "hominid", [LENGTH]: 0.08, [NAME]: "Bornean Orangutan", [CLADE]: null },
  { [NODE]: "homininae", [PARENT]: "hominid", [LENGTH]: 0.01, [NAME]: null, [CLADE]: null },
  { [NODE]: "gorilla", [PARENT]: "homininae", [LENGTH]: 0.06, [NAME]: "Western Gorilla", [CLADE]: null },
  { [NODE]: "hominini", [PARENT]: "homininae", [LENGTH]: 0.005, [NAME]: null, [CLADE]: null },
  { [NODE]: "chimp", [PARENT]: "hominini", [LENGTH]: 0.05, [NAME]: "Chimpanzee", [CLADE]: null },
  { [NODE]: "human", [PARENT]: "hominini", [LENGTH]: 0.05, [NAME]: "Human", [CLADE]: null },
];

// Plot: reads only data and the constants above
const nodes = new Map(data.map((d) => [d[NODE], { row: d, children: [] }]));
data.forEach((d) => d[PARENT] != null && nodes.get(d[PARENT]).children.push(nodes.get(d[NODE])));
const root = nodes.get(data.find((d) => d[PARENT] == null)[NODE]);

// Clade colors follow the Imprint order of first appearance; unmarked branches stay neutral
const cladeNames = [...new Set(data.map((d) => d[CLADE]).filter((c) => c != null))];
const cladeColor = (name) => (name == null ? t.inkSoft : t.palette[cladeNames.indexOf(name)]);

// Cumulative branch length -> x, leaf order -> y, clade color inherited downwards
let leafCount = 0;
function layout(node, parentX, inherited, inheritedClade) {
  node.x = parentX + node.row[LENGTH];
  node.clade = node.row[CLADE] != null ? node.row[CLADE] : inheritedClade;
  node.color = node.row[CLADE] != null ? cladeColor(node.row[CLADE]) : inherited;
  if (node.children.length) {
    node.children.forEach((c) => layout(c, node.x, node.color, node.clade));
    const ys = node.children.map((c) => c.y);
    node.y = (Math.min(...ys) + Math.max(...ys)) / 2;
  } else {
    node.y = leafCount++;
  }
}
layout(root, 0, t.inkSoft, null);

const all = [...nodes.values()];
const tips = all.filter((n) => !n.children.length).sort((a, b) => a.y - b.y);
const maxX = Math.max(...all.map((n) => n.x));

// Round tick step (1-2-5 series, at least 0.05): wider steps keep longer axes to about eight ticks
const steps = [-2, -1, 0, 1, 2, 3].flatMap((p) => [1, 2, 5].map((m) => m * 10 ** p)).filter((s) => s >= 0.05);
const tickStep = steps.find((s) => maxX / s <= 8) ?? steps[steps.length - 1];
const tickDecimals = (String(tickStep).split(".")[1] || "").length;
const xTop = Math.ceil(maxX / tickStep - 1e-9) * tickStep;

// One dataset per branch: horizontal run, plus a vertical connector at each internal node
const branches = [];
const parentOf = new Map(all.flatMap((n) => n.children.map((c) => [c, n])));
all.forEach((n) => {
  const px = parentOf.has(n) ? parentOf.get(n).x : n.x;
  if (n !== root) branches.push({ pts: [{ x: px, y: n.y }, { x: n.x, y: n.y }], color: n.color, tip: !n.children.length ? n : null });
  if (n.children.length) {
    const ys = n.children.map((c) => c.y);
    branches.push({ pts: [{ x: n.x, y: Math.min(...ys) }, { x: n.x, y: Math.max(...ys) }], color: n.color, tip: null });
  }
});

// Dotted leaders carry each tip to its name at the right edge
const xLimit = xTop;
const leaders = tips.map((n) => ({ pts: [{ x: n.x, y: n.y }, { x: xLimit, y: n.y }], color: n.color }));

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "scatter",
  data: {
    datasets: [
      ...leaders.map((l) => ({
        data: l.pts,
        showLine: true,
        borderColor: l.color,
        borderWidth: 1.5,
        borderDash: [2, 7],
        pointRadius: 0,
        pointHitRadius: 0,
        pointHoverRadius: 0,
      })),
      ...branches.map((b) => ({
        data: b.pts,
        tipNode: b.tip,
        showLine: true,
        borderColor: b.color,
        borderWidth: b.tip ? 3 : 2.5,
        pointRadius: b.tip ? [0, 5] : 0,
        pointHoverRadius: b.tip ? [0, 5] : 0,
        pointHitRadius: b.tip ? [0, 12] : 0,
        pointBackgroundColor: b.color,
        pointBorderColor: t.pageBg,
        pointBorderWidth: 1.5,
      })),
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { right: 40, left: 10 } },
    interaction: { mode: "nearest", intersect: true },
    plugins: {
      tooltip: {
        filter: (item) => item.dataset.tipNode != null && item.dataIndex === 1,
        backgroundColor: t.elevatedBg,
        titleColor: t.ink,
        bodyColor: t.inkSoft,
        borderColor: t.grid,
        borderWidth: 1,
        displayColors: false,
        titleFont: { size: 14, weight: "600" },
        bodyFont: { size: 13 },
        callbacks: {
          title: (items) => items[0].dataset.tipNode.row[NAME],
          label: (item) => {
            const n = item.dataset.tipNode;
            const lines = [`${n.x.toFixed(2)} substitutions per site from the root`];
            if (n.clade != null) lines.unshift(`Clade: ${n.clade}`);
            return lines;
          },
        },
      },
      title: {
        display: true,
        text: "tree-phylogenetic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "500" },
        padding: { top: 20, bottom: 8 },
      },
      subtitle: {
        display: true,
        text: "Branch and name color mark four clades; grey branches belong to no highlighted clade",
        color: t.inkSoft,
        font: { size: 14, style: "italic" },
        padding: { bottom: 18 },
      },
      legend: {
        position: "bottom",
        onClick: null,
        labels: {
          generateLabels: () =>
            cladeNames.map((name) => ({
              text: name,
              fillStyle: cladeColor(name),
              strokeStyle: cladeColor(name),
              fontColor: t.ink,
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
        min: 0,
        max: xLimit,
        border: { color: t.inkSoft },
        grid: { color: t.grid },
        title: { display: true, text: LENGTH, color: t.ink, font: { size: 16 } },
        afterBuildTicks: (axis) => {
          axis.ticks = Array.from({ length: Math.round(xTop / tickStep) + 1 }, (_, i) => ({ value: Number((i * tickStep).toFixed(6)) }));
        },
        ticks: { color: t.inkSoft, font: { size: 14 }, callback: (v) => v.toFixed(tickDecimals) },
      },
      y: {
        type: "linear",
        position: "right",
        reverse: true,
        min: -0.7,
        max: tips.length - 1 + 0.7,
        grid: { display: false },
        border: { display: false },
        afterBuildTicks: (axis) => {
          axis.ticks = tips.map((_, i) => ({ value: i }));
        },
        ticks: {
          color: (ctx) => tips[Math.round(ctx.tick.value)]?.color ?? t.inkSoft,
          font: { size: 14, weight: "500" },
          padding: 8,
          callback: (value) => tips[Math.round(value)]?.row[NAME] ?? "",
        },
      },
    },
  },
});
