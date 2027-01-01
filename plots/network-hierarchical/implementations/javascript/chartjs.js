// anyplot.ai
// network-hierarchical: Hierarchical Network Graph with Tree Layout
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// Constants
const LEVEL_NAMES = ["Executive", "VP", "Manager", "Individual Contributor"]; // legend names by depth, "Level n" beyond

// Columns: set these to your data's column names
const NODE = "Node"; // role: node
const PARENT = "Reports to"; // role: parent
const LABEL = "Title"; // role: label

// Data: replace this block with your own records, one object per node (parent null for the root)
const data = [
  { [NODE]: "ceo", [PARENT]: null, [LABEL]: "CEO" },
  { [NODE]: "vp-eng", [PARENT]: "ceo", [LABEL]: "VP Engineering" },
  { [NODE]: "eng-a", [PARENT]: "vp-eng", [LABEL]: "Eng Mgr A" },
  { [NODE]: "eng-a1", [PARENT]: "eng-a", [LABEL]: "Sr Engineer" },
  { [NODE]: "eng-a2", [PARENT]: "eng-a", [LABEL]: "Engineer" },
  { [NODE]: "eng-a3", [PARENT]: "eng-a", [LABEL]: "QA Engineer" },
  { [NODE]: "eng-b", [PARENT]: "vp-eng", [LABEL]: "Eng Mgr B" },
  { [NODE]: "eng-b1", [PARENT]: "eng-b", [LABEL]: "Engineer" },
  { [NODE]: "eng-c", [PARENT]: "vp-eng", [LABEL]: "Eng Mgr C" },
  { [NODE]: "eng-c1", [PARENT]: "eng-c", [LABEL]: "Sr Engineer" },
  { [NODE]: "eng-c2", [PARENT]: "eng-c", [LABEL]: "DevOps Eng" },
  { [NODE]: "vp-sales", [PARENT]: "ceo", [LABEL]: "VP Sales" },
  { [NODE]: "sales-a", [PARENT]: "vp-sales", [LABEL]: "Sales Mgr A" },
  { [NODE]: "sales-a1", [PARENT]: "sales-a", [LABEL]: "Acct Exec" },
  { [NODE]: "sales-a2", [PARENT]: "sales-a", [LABEL]: "Sales Rep" },
  { [NODE]: "sales-b", [PARENT]: "vp-sales", [LABEL]: "Sales Mgr B" },
  { [NODE]: "sales-b1", [PARENT]: "sales-b", [LABEL]: "Sales Rep" },
  { [NODE]: "vp-prod", [PARENT]: "ceo", [LABEL]: "VP Product" },
  { [NODE]: "pm-core", [PARENT]: "vp-prod", [LABEL]: "PM Core" },
  { [NODE]: "pm-core1", [PARENT]: "pm-core", [LABEL]: "Designer" },
  { [NODE]: "pm-core2", [PARENT]: "pm-core", [LABEL]: "Analyst" },
  { [NODE]: "pm-growth", [PARENT]: "vp-prod", [LABEL]: "PM Growth" },
  { [NODE]: "pm-growth1", [PARENT]: "pm-growth", [LABEL]: "Designer" },
];

// Plot: reads only data and the constants above
const hexToRgba = (hex, alpha) => {
  const r = parseInt(hex.slice(1, 3), 16);
  const g = parseInt(hex.slice(3, 5), 16);
  const b = parseInt(hex.slice(5, 7), 16);
  return `rgba(${r}, ${g}, ${b}, ${alpha})`;
};

// Tree from the records: every node with its children, depth and label
const nodes = new Map(data.map((d) => [d[NODE], { id: d[NODE], label: d[LABEL] ?? d[NODE], children: [] }]));
const roots = [];
data.forEach((d) => {
  const parent = d[PARENT] == null ? null : nodes.get(d[PARENT]);
  if (parent) parent.children.push(nodes.get(d[NODE]));
  else roots.push(nodes.get(d[NODE]));
});

// Post-order layout: leaves get sequential x slots, parents center over their children
let leafCount = 0;
let depth = 0;
const place = (node, level) => {
  node.level = level;
  depth = Math.max(depth, level + 1);
  if (node.children.length === 0) {
    node.x = leafCount;
    leafCount += 1;
  } else {
    node.children.forEach((child) => place(child, level + 1));
    node.x = node.children.reduce((sum, child) => sum + child.x, 0) / node.children.length;
  }
};
roots.forEach((r) => place(r, 0));

const nodesByLevel = Array.from({ length: depth }, () => []);
const edges = [];
nodes.forEach((n) => {
  n.y = depth - 1 - n.level;
  nodesByLevel[n.level].push(n);
  n.children.forEach((child) => edges.push([n, child]));
});

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// Edges first (drawn below), node levels after (drawn on top)
const edgeDatasets = edges.map(([parent, child]) => ({
  type: "line",
  data: [
    { x: parent.x, y: parent.y },
    { x: child.x, y: child.y },
  ],
  showLine: true,
  fill: false,
  borderColor: hexToRgba(t.inkSoft, 0.35),
  borderWidth: 1.75,
  pointRadius: 0,
  pointHoverRadius: 0,
  tension: 0,
  isEdge: true,
  order: 2,
}));

const nodeRadius = (level) => Math.max(8, 24 - 4 * level);
const nodeDatasets = nodesByLevel.map((levelNodes, level) => ({
  type: "scatter",
  label: LEVEL_NAMES[level] ?? `Level ${level}`,
  data: levelNodes.map((n) => ({ x: n.x, y: n.y, label: n.label, hasReports: n.children.length > 0 })),
  backgroundColor: t.palette[level],
  borderColor: t.pageBg,
  borderWidth: 2.5,
  pointStyle: "circle",
  pointRadius: nodeRadius(level),
  pointHoverRadius: nodeRadius(level) + 2,
  isNodeSet: true,
  order: 1,
}));

const TITLE = "network-hierarchical · javascript · chartjs · anyplot.ai";
const TITLE_SIZE = TITLE.length > 67 ? Math.max(15, Math.round(22 * (67 / TITLE.length))) : 22;

// Role titles: right of nodes with reports (level with the center), below the leaves
const nodeLabelPlugin = {
  id: "nodeLabels",
  afterDatasetsDraw(chart) {
    const { ctx } = chart;
    chart.data.datasets.forEach((dataset, i) => {
      if (!dataset.isNodeSet) return;
      chart.getDatasetMeta(i).data.forEach((point, idx) => {
        ctx.save();
        ctx.fillStyle = t.ink;
        ctx.font = "600 15px sans-serif";
        const reports = dataset.data[idx].hasReports;
        ctx.textAlign = reports ? "left" : "center";
        ctx.textBaseline = reports ? "middle" : "top";
        if (reports) ctx.fillText(dataset.data[idx].label, point.x + dataset.pointRadius + 8, point.y);
        else ctx.fillText(dataset.data[idx].label, point.x, point.y + dataset.pointRadius + 6);
        ctx.restore();
      });
    });
  },
};

new Chart(canvas, {
  type: "scatter",
  data: { datasets: [...edgeDatasets, ...nodeDatasets] },
  plugins: [nodeLabelPlugin],
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 10, right: 30, bottom: 10, left: 30 } },
    interaction: { mode: "nearest", intersect: true },
    plugins: {
      tooltip: {
        filter: (item) => item.dataset.isNodeSet === true,
        backgroundColor: t.elevatedBg,
        titleColor: t.ink,
        bodyColor: t.ink,
        borderColor: t.inkSoft,
        borderWidth: 1,
        bodyFont: { size: 15, weight: "600" },
        padding: 10,
        displayColors: false,
        callbacks: {
          title: () => "",
          label: (item) => `${item.raw.label}, ${item.dataset.label}`,
        },
      },
      title: {
        display: true,
        text: TITLE,
        color: t.ink,
        font: { size: TITLE_SIZE, weight: "600" },
        padding: { bottom: 12 },
      },
      legend: {
        position: "bottom",
        onClick: null,
        labels: {
          color: t.ink,
          font: { size: 16 },
          usePointStyle: true,
          filter: (item, d) => !d.datasets[item.datasetIndex].isEdge,
        },
      },
    },
    scales: {
      x: { display: false, min: -1, max: leafCount },
      y: { display: false, min: -0.6, max: depth - 1 + 0.4 },
    },
  },
});
