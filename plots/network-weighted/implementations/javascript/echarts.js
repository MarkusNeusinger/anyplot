// anyplot.ai
// network-weighted: Weighted Network Graph with Edge Thickness
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const SOURCE = "source"; // role: source
const TARGET = "target"; // role: target
const WEIGHT = "co-authored papers"; // role: weight
const SOURCE_GROUP = "source field"; // role: source_group
const TARGET_GROUP = "target field"; // role: target_group

// Data: replace this block with your own edge list, one object per edge
// Research collaboration network: institutions grouped by field, edge weight
// = number of co-authored papers (2020-2024).
const data = [
  ["Stanford Bio Lab", "Biology", "MIT Genomics", "Biology", 9],
  ["Stanford Bio Lab", "Biology", "Broad Institute", "Biology", 14],
  ["MIT Genomics", "Biology", "Broad Institute", "Biology", 11],
  ["Broad Institute", "Biology", "Wellcome Sanger", "Biology", 7],
  ["MIT Genomics", "Biology", "Wellcome Sanger", "Biology", 5],
  ["MIT CSAIL", "Computer Science", "Berkeley AI Research", "Computer Science", 16],
  ["MIT CSAIL", "Computer Science", "DeepMind", "Computer Science", 12],
  ["MIT CSAIL", "Computer Science", "Carnegie Mellon", "Computer Science", 13],
  ["Berkeley AI Research", "Computer Science", "DeepMind", "Computer Science", 8],
  ["Berkeley AI Research", "Computer Science", "Carnegie Mellon", "Computer Science", 6],
  ["DeepMind", "Computer Science", "Carnegie Mellon", "Computer Science", 4],
  ["CERN", "Physics", "Fermilab", "Physics", 15],
  ["CERN", "Physics", "Max Planck Physics", "Physics", 10],
  ["CERN", "Physics", "Caltech Physics", "Physics", 9],
  ["Fermilab", "Physics", "Caltech Physics", "Physics", 6],
  ["Max Planck Physics", "Physics", "Caltech Physics", "Physics", 5],
  ["Scripps Research", "Chemistry", "ETH Zurich Chem", "Chemistry", 8],
  ["Scripps Research", "Chemistry", "Max Planck Chem", "Chemistry", 6],
  ["ETH Zurich Chem", "Chemistry", "Max Planck Chem", "Chemistry", 10],
  ["Max Planck Chem", "Chemistry", "Tokyo Chem Institute", "Chemistry", 7],
  ["Scripps Research", "Chemistry", "Tokyo Chem Institute", "Chemistry", 4],
  ["MIT Genomics", "Biology", "MIT CSAIL", "Computer Science", 5],
  ["Broad Institute", "Biology", "Max Planck Chem", "Chemistry", 3],
  ["CERN", "Physics", "MIT CSAIL", "Computer Science", 4],
  ["Scripps Research", "Chemistry", "Stanford Bio Lab", "Biology", 6],
  ["Max Planck Physics", "Physics", "Max Planck Chem", "Chemistry", 5],
].map(([source, sourceGroup, target, targetGroup, weight]) => ({
  [SOURCE]: source,
  [SOURCE_GROUP]: sourceGroup,
  [TARGET]: target,
  [TARGET_GROUP]: targetGroup,
  [WEIGHT]: weight,
}));

// Plot: reads only data and the constants above
// Nodes and their field come from the edge list, in order of appearance.
const nodeGroup = new Map();
for (const d of data) {
  if (!nodeGroup.has(d[SOURCE])) nodeGroup.set(d[SOURCE], d[SOURCE_GROUP]);
  if (!nodeGroup.has(d[TARGET])) nodeGroup.set(d[TARGET], d[TARGET_GROUP]);
}
const groups = [...new Set(nodeGroup.values())];

// Weighted degree (sum of incident edge weights) drives node size.
const weightedDegree = new Map();
for (const d of data) {
  for (const name of [d[SOURCE], d[TARGET]]) {
    weightedDegree.set(name, (weightedDegree.get(name) ?? 0) + d[WEIGHT]);
  }
}
const degrees = [...weightedDegree.values()];
const minDegree = Math.min(...degrees);
const maxDegree = Math.max(...degrees);
const weights = data.map((d) => d[WEIGHT]);
const minWeight = Math.min(...weights);
const maxWeight = Math.max(...weights);

const nodeSize = (name) =>
  34 + ((weightedDegree.get(name) - minDegree) / (maxDegree - minDegree)) * 46;
const edgeWidth = (weight) =>
  2 + ((weight - minWeight) / (maxWeight - minWeight)) * 13;

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "network-weighted · javascript · echarts · anyplot.ai",
    subtext: `Edge thickness = ${WEIGHT}, ${minWeight}–${maxWeight} (2020–2024) · node size = total collaborations`,
    left: "center",
    textStyle: { color: t.ink, fontSize: 22, fontWeight: 500 },
    subtextStyle: { color: t.inkSoft, fontSize: 15 },
  },
  legend: {
    data: groups,
    bottom: 8,
    left: "center",
    textStyle: { color: t.ink, fontSize: 16 },
    itemWidth: 16,
    itemHeight: 16,
  },
  series: [
    {
      type: "graph",
      layout: "force",
      top: 150,
      bottom: 170,
      left: 150,
      right: 210,
      roam: false,
      draggable: true,
      categories: groups.map((name) => ({ name })),
      force: {
        initLayout: "circular",
        repulsion: 1550,
        edgeLength: [100, 300],
        gravity: 0.06,
        friction: 0.6,
        layoutAnimation: false,
      },
      label: {
        show: true,
        position: "bottom",
        color: t.inkSoft,
        fontSize: 17,
        textBorderColor: t.pageBg,
        textBorderWidth: 5,
      },
      labelLayout: { moveOverlap: "shiftX" },
      lineStyle: {
        color: t.inkSoft,
        opacity: 0.45,
        curveness: 0.08,
      },
      emphasis: {
        focus: "adjacency",
        lineStyle: { opacity: 0.9 },
        label: { fontWeight: "bold" },
      },
      data: [...nodeGroup].map(([name, group]) => ({
        name,
        category: groups.indexOf(group),
        symbolSize: nodeSize(name),
      })),
      links: data.map((d) => ({
        source: d[SOURCE],
        target: d[TARGET],
        value: d[WEIGHT],
        lineStyle: { width: edgeWidth(d[WEIGHT]) },
      })),
    },
  ],
});
