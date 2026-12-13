// anyplot.ai
// network-bipartite: Bipartite Network Graph
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const theme = window.ANYPLOT_THEME;
const t = window.ANYPLOT_TOKENS;
const muted = theme === "dark" ? "#A8A79F" : "#6B6A63";

// Columns: set these to your data's column names
const AUTHOR = "Researcher"; // role: source
const PAPER = "Paper"; // role: target
const WEIGHT = "Shared authorship credits"; // role: weight

// Data: author-paper affiliation network, one record per edge
const data = [
  { [AUTHOR]: "A. Chen", [PAPER]: "Graph Embeddings", [WEIGHT]: 3 },
  { [AUTHOR]: "A. Chen", [PAPER]: "Federated Learning", [WEIGHT]: 2 },
  { [AUTHOR]: "A. Chen", [PAPER]: "Robotic Grasping", [WEIGHT]: 4 },
  { [AUTHOR]: "A. Chen", [PAPER]: "Protein Folding", [WEIGHT]: 1 },
  { [AUTHOR]: "A. Chen", [PAPER]: "Time Series Forecasting", [WEIGHT]: 1 },
  { [AUTHOR]: "B. Diallo", [PAPER]: "Graph Embeddings", [WEIGHT]: 2 },
  { [AUTHOR]: "B. Diallo", [PAPER]: "Attention Mechanisms", [WEIGHT]: 3 },
  { [AUTHOR]: "C. Kowalski", [PAPER]: "Federated Learning", [WEIGHT]: 4 },
  { [AUTHOR]: "C. Kowalski", [PAPER]: "Climate Modeling", [WEIGHT]: 2 },
  { [AUTHOR]: "C. Kowalski", [PAPER]: "Speech Synthesis", [WEIGHT]: 3 },
  { [AUTHOR]: "D. Nakamura", [PAPER]: "Robotic Grasping", [WEIGHT]: 1 },
  { [AUTHOR]: "D. Nakamura", [PAPER]: "Autonomous Driving", [WEIGHT]: 2 },
  { [AUTHOR]: "D. Nakamura", [PAPER]: "Drug Discovery", [WEIGHT]: 3 },
  { [AUTHOR]: "D. Nakamura", [PAPER]: "Quantum Computing", [WEIGHT]: 1 },
  { [AUTHOR]: "E. Osei", [PAPER]: "Attention Mechanisms", [WEIGHT]: 2 },
  { [AUTHOR]: "E. Osei", [PAPER]: "Protein Folding", [WEIGHT]: 3 },
  { [AUTHOR]: "F. Petrova", [PAPER]: "Speech Synthesis", [WEIGHT]: 4 },
  { [AUTHOR]: "F. Petrova", [PAPER]: "Computer Vision", [WEIGHT]: 2 },
  { [AUTHOR]: "F. Petrova", [PAPER]: "Natural Language", [WEIGHT]: 1 },
  { [AUTHOR]: "G. Reyes", [PAPER]: "Climate Modeling", [WEIGHT]: 3 },
  { [AUTHOR]: "G. Reyes", [PAPER]: "Quantum Computing", [WEIGHT]: 2 },
  { [AUTHOR]: "H. Singh", [PAPER]: "Drug Discovery", [WEIGHT]: 2 },
  { [AUTHOR]: "H. Singh", [PAPER]: "Computer Vision", [WEIGHT]: 3 },
  { [AUTHOR]: "H. Singh", [PAPER]: "Recommender Systems", [WEIGHT]: 1 },
  { [AUTHOR]: "I. Tanaka", [PAPER]: "Autonomous Driving", [WEIGHT]: 1 },
  { [AUTHOR]: "I. Tanaka", [PAPER]: "Time Series Forecasting", [WEIGHT]: 4 },
  { [AUTHOR]: "J. Volkov", [PAPER]: "Natural Language", [WEIGHT]: 2 },
  { [AUTHOR]: "J. Volkov", [PAPER]: "Recommender Systems", [WEIGHT]: 3 },
  { [AUTHOR]: "J. Volkov", [PAPER]: "Time Series Forecasting", [WEIGHT]: 2 },
];

// Plot: layout in two fixed columns, degree-weighted node size
const researchers = [...new Set(data.map((d) => d[AUTHOR]))];
const papers = [...new Set(data.map((d) => d[PAPER]))];
const researcherDegree = researchers.map((r) => data.filter((d) => d[AUTHOR] === r).length);
const paperDegree = papers.map((p) => data.filter((d) => d[PAPER] === p).length);

// Crossing minimization: barycenter heuristic, alternating sweeps between the
// two columns so each side settles near the average position of its neighbors.
const researcherLinks = researchers.map((r) =>
  data.filter((d) => d[AUTHOR] === r).map((d) => papers.indexOf(d[PAPER])),
);
const paperLinks = papers.map((p) =>
  data.filter((d) => d[PAPER] === p).map((d) => researchers.indexOf(d[AUTHOR])),
);

const barycenterSort = (order, neighborLists, otherOrder) => {
  const otherRank = new Map(otherOrder.map((idx, pos) => [idx, pos]));
  return order
    .map((idx, pos) => {
      const neighbors = neighborLists[idx];
      const avg = neighbors.length
        ? neighbors.reduce((sum, n) => sum + otherRank.get(n), 0) / neighbors.length
        : pos;
      return { idx, avg };
    })
    .sort((a, b) => a.avg - b.avg)
    .map((e) => e.idx);
};

let researcherOrder = researchers.map((_, i) => i);
let paperOrder = papers.map((_, j) => j);
for (let sweep = 0; sweep < 8; sweep++) {
  paperOrder = barycenterSort(paperOrder, paperLinks, researcherOrder);
  researcherOrder = barycenterSort(researcherOrder, researcherLinks, paperOrder);
}
const researcherPos = new Map(researcherOrder.map((idx, pos) => [idx, pos]));
const paperPos = new Map(paperOrder.map((idx, pos) => [idx, pos]));

const yFor = (i, n) => (n === 1 ? 0.5 : i / (n - 1));
const sizeFor = (degree) => 16 + degree * 6;

const nodes = [
  ...researchers.map((name, i) => ({
    id: `r${i}`,
    name,
    category: 0,
    x: 0,
    y: yFor(researcherPos.get(i), researchers.length),
    symbolSize: sizeFor(researcherDegree[i]),
    label: { position: "left" },
  })),
  ...papers.map((name, j) => ({
    id: `p${j}`,
    name,
    category: 1,
    x: 1.65,
    y: yFor(paperPos.get(j), papers.length),
    symbolSize: sizeFor(paperDegree[j]),
    label: { position: "right" },
  })),
];

const maxWeight = Math.max(...data.map((d) => d[WEIGHT]));
const edges = data.map((d) => {
  const weight = d[WEIGHT];
  return {
    source: `r${researchers.indexOf(d[AUTHOR])}`,
    target: `p${papers.indexOf(d[PAPER])}`,
    value: weight,
    lineStyle: {
      color: muted,
      width: 1 + (weight / maxWeight) * 4,
      opacity: 0.35 + (weight / maxWeight) * 0.3,
      curveness: 0.08,
    },
    emphasis: {
      lineStyle: { opacity: 1, width: 2 + (weight / maxWeight) * 4 },
      label: { show: true, formatter: "{c}", color: t.ink, fontSize: 12 },
    },
  };
});

const chart = echarts.init(document.getElementById("container"));

// --- Option ---------------------------------------------------------------
chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: "network-bipartite · javascript · echarts · anyplot.ai",
    left: "center",
    top: 24,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: 500 },
    subtext: "Node size = number of links · edge width = shared authorship credits (1–4)",
    subtextStyle: { color: t.inkSoft, fontSize: 15 },
    itemGap: 10,
  },
  legend: {
    data: ["Researchers", "Papers"],
    top: 100,
    left: "center",
    itemGap: 32,
    textStyle: { color: t.inkSoft, fontSize: 15 },
  },
  series: [
    {
      type: "graph",
      layout: "none",
      preserveAspect: "contain",
      roam: false,
      left: "16%",
      right: "16%",
      top: "20%",
      bottom: "8%",
      symbol: "circle",
      categories: [
        { name: "Researchers", itemStyle: { color: t.palette[0] } },
        { name: "Papers", itemStyle: { color: t.palette[1] } },
      ],
      label: {
        show: true,
        color: t.inkSoft,
        fontSize: 14,
        distance: 10,
      },
      itemStyle: { borderColor: t.pageBg, borderWidth: 2 },
      emphasis: { focus: "adjacency", scale: false, lineStyle: { opacity: 1 } },
      blur: { itemStyle: { opacity: 0.25 }, lineStyle: { opacity: 0.1 } },
      data: nodes,
      links: edges,
    },
  ],
});
