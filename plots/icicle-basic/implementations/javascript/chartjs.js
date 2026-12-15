// anyplot.ai
// icicle-basic: Basic Icicle Chart
// Library: chartjs 4.4.7 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-05

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const NAME = "name"; // role: name
const PARENT = "parent"; // role: parent
const VALUE = "value"; // role: value

// Data: file system hierarchy, project -> folders -> files, value = size (KB)
const data = [
  { [NAME]: "project", [PARENT]: null, [VALUE]: 100 },
  { [NAME]: "src", [PARENT]: "project", [VALUE]: 55 },
  { [NAME]: "tests", [PARENT]: "project", [VALUE]: 25 },
  { [NAME]: "docs", [PARENT]: "project", [VALUE]: 12 },
  { [NAME]: "config", [PARENT]: "project", [VALUE]: 8 },
  { [NAME]: "components", [PARENT]: "src", [VALUE]: 20 },
  { [NAME]: "utils", [PARENT]: "src", [VALUE]: 15 },
  { [NAME]: "api", [PARENT]: "src", [VALUE]: 12 },
  { [NAME]: "styles", [PARENT]: "src", [VALUE]: 8 },
  { [NAME]: "unit", [PARENT]: "tests", [VALUE]: 15 },
  { [NAME]: "integration", [PARENT]: "tests", [VALUE]: 10 },
  { [NAME]: "guides", [PARENT]: "docs", [VALUE]: 7 },
  { [NAME]: "reference", [PARENT]: "docs", [VALUE]: 5 },
  { [NAME]: "webpack", [PARENT]: "config", [VALUE]: 5 },
  { [NAME]: "eslint", [PARENT]: "config", [VALUE]: 3 },
];

// Plot: partition layout. Each node gets a span [x0, x1] inside its parent's
// span, proportional to its value (the idea of d3's partition layout).
const nodes = data.map((d) => ({ name: d[NAME], parent: d[PARENT], value: d[VALUE] }));
const names = new Set(nodes.map((n) => n.name));
const tops = nodes.filter((n) => n.parent == null || !names.has(n.parent));
// One top node is the root; several (or none) get a synthetic root above them.
const root =
  tops.length === 1 ? tops[0] : { name: "All", parent: null, value: tops.reduce((s, n) => s + n.value, 0) };
if (root !== tops[0] || tops.length !== 1) {
  tops.forEach((n) => (n.parent = root.name));
  nodes.unshift(root);
}
const byName = new Map(nodes.map((n) => [n.name, n]));
const childrenOf = (name) => nodes.filter((n) => n.parent === name && n !== root);
root.level = 0;
root.x0 = 0;
root.x1 = root.value;
const queue = [root];
while (queue.length) {
  const parent = queue.shift();
  const children = childrenOf(parent.name);
  const total = children.reduce((sum, c) => sum + c.value, 0);
  let cursor = parent.x0;
  for (const child of children) {
    child.level = parent.level + 1;
    child.x0 = cursor;
    child.x1 = cursor + (child.value / total) * (parent.x1 - parent.x0);
    cursor = child.x1;
    queue.push(child);
  }
}
const drawn = nodes.filter((n) => n.level !== undefined);
const depth = Math.max(...drawn.map((n) => n.level)) + 1;
const rowLabels = Array.from({ length: depth }, (_, i) => `Level ${i + 1}`);

// Color by top-level branch: the root takes the theme ink, each first-level
// node its own Imprint position, and deeper nodes inherit their branch color.
const branches = childrenOf(root.name);
const colorOf = (n) => {
  if (n === root) return t.ink;
  let top = n;
  while (top.parent !== root.name) top = byName.get(top.parent);
  return t.palette[branches.indexOf(top) % t.palette.length];
};

// Label color: whichever of the dark or light ink has more contrast on the fill.
const luminance = (hex) => {
  const v = parseInt(hex.slice(1), 16);
  const lin = (c) => ((c /= 255) <= 0.03928 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4));
  return 0.2126 * lin(v >> 16) + 0.7152 * lin((v >> 8) & 255) + 0.0722 * lin(v & 255);
};
const labelColorOn = (hex) => {
  const l = luminance(hex);
  const contrast = (other) => (Math.max(l, other) + 0.05) / (Math.min(l, other) + 0.05);
  return contrast(luminance("#1A1A17")) >= contrast(luminance("#F0EFE8")) ? "#1A1A17" : "#F0EFE8";
};

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// Writes each node's name on its rectangle when the rectangle has room for it.
const rectLabelPlugin = {
  id: "icicleRectLabels",
  afterDatasetsDraw(chart) {
    const { ctx } = chart;
    ctx.save();
    ctx.font = `600 15px ${Chart.defaults.font.family}`;
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    drawn.forEach((node, i) => {
      const el = chart.getDatasetMeta(i).data[node.level];
      if (!el) return;
      const { x, base, y } = el.getProps(["x", "base", "y"], true);
      if (Math.abs(x - base) < ctx.measureText(node.name).width + 16) return;
      ctx.fillStyle = node === root ? t.pageBg : labelColorOn(colorOf(node));
      ctx.fillText(node.name, (x + base) / 2, y);
    });
    ctx.restore();
  },
};

new Chart(canvas, {
  type: "bar",
  data: {
    labels: rowLabels,
    datasets: drawn.map((node) => ({
      label: node.name,
      data: rowLabels.map((_, i) => (i === node.level ? [node.x0, node.x1] : null)),
      backgroundColor: colorOf(node),
      borderColor: t.pageBg,
      borderWidth: 2,
      borderSkipped: false,
      grouped: false,
      barPercentage: 1,
      categoryPercentage: 0.9,
    })),
  },
  options: {
    indexAxis: "y",
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { right: 24 } },
    plugins: {
      title: {
        display: true,
        text: "icicle-basic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
      },
      legend: { display: false },
      tooltip: { enabled: false },
    },
    scales: {
      // Position comes from the hierarchy layout, so the value axis is hidden.
      x: { display: false, min: root.x0, max: root.x1 },
      y: {
        ticks: { color: t.inkSoft, font: { size: 16 } },
        grid: { display: false },
        border: { display: false },
        title: { display: true, text: "Hierarchy level", color: t.ink, font: { size: 18 } },
      },
    },
  },
  plugins: [rectLabelPlugin],
});
