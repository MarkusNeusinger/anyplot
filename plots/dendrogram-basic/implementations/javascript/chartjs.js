// anyplot.ai
// dendrogram-basic: Basic Dendrogram
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-16

//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const LABEL = "Specimen";  // role: labels
const FEATURES = ["Sepal length", "Sepal width", "Petal length", "Petal width"];  // role: feature_
const DISTANCE_TITLE = "Euclidean Distance (cm)";

// Data: iris measurements, one object per specimen
const data = [
  { [LABEL]: "Setosa 1", "Sepal length": 5.1, "Sepal width": 3.5, "Petal length": 1.4, "Petal width": 0.2 },
  { [LABEL]: "Setosa 2", "Sepal length": 4.9, "Sepal width": 3.0, "Petal length": 1.4, "Petal width": 0.2 },
  { [LABEL]: "Setosa 3", "Sepal length": 4.7, "Sepal width": 3.2, "Petal length": 1.3, "Petal width": 0.2 },
  { [LABEL]: "Setosa 4", "Sepal length": 5.0, "Sepal width": 3.6, "Petal length": 1.4, "Petal width": 0.2 },
  { [LABEL]: "Versicolor 1", "Sepal length": 7.0, "Sepal width": 3.2, "Petal length": 4.7, "Petal width": 1.4 },
  { [LABEL]: "Versicolor 2", "Sepal length": 6.4, "Sepal width": 3.2, "Petal length": 4.5, "Petal width": 1.5 },
  { [LABEL]: "Versicolor 3", "Sepal length": 6.9, "Sepal width": 3.1, "Petal length": 4.9, "Petal width": 1.5 },
  { [LABEL]: "Versicolor 4", "Sepal length": 5.5, "Sepal width": 2.3, "Petal length": 4.0, "Petal width": 1.3 },
  { [LABEL]: "Virginica 1", "Sepal length": 6.3, "Sepal width": 3.3, "Petal length": 6.0, "Petal width": 2.5 },
  { [LABEL]: "Virginica 2", "Sepal length": 5.8, "Sepal width": 2.7, "Petal length": 5.1, "Petal width": 1.9 },
  { [LABEL]: "Virginica 3", "Sepal length": 7.1, "Sepal width": 3.0, "Petal length": 5.9, "Petal width": 2.1 },
  { [LABEL]: "Virginica 4", "Sepal length": 6.3, "Sepal width": 2.9, "Petal length": 5.6, "Petal width": 1.8 },
];

// Plot: reads only data and the constants above
const n = data.length;
const speciesOf = (d) => d[LABEL].split(" ")[0];
const speciesList = [...new Set(data.map(speciesOf))];

// --- Pairwise Euclidean distances ---
const distMat = Array.from({ length: n }, (_, i) =>
  Array.from({ length: n }, (_, j) => {
    return Math.sqrt(FEATURES.reduce((s, f) => s + (data[i][f] - data[j][f]) ** 2, 0));
  })
);

// --- Average-linkage agglomerative clustering ---
function buildTree() {
  const leaves = data.map((_, i) => ({ type: "leaf", idx: i }));
  let active = leaves.map((node, i) => ({ node, members: [i] }));

  while (active.length > 1) {
    let minD = Infinity, mi = 0, mj = 1;
    for (let i = 0; i < active.length; i++) {
      for (let j = i + 1; j < active.length; j++) {
        let sum = 0;
        for (const a of active[i].members)
          for (const b of active[j].members)
            sum += distMat[a][b];
        const d = sum / (active[i].members.length * active[j].members.length);
        if (d < minD) { minD = d; mi = i; mj = j; }
      }
    }
    const merged = {
      node: {
        type: "internal",
        left: active[mi].node,
        right: active[mj].node,
        height: minD,
      },
      members: [...active[mi].members, ...active[mj].members],
    };
    active = active.filter((_, k) => k !== mi && k !== mj);
    active.push(merged);
  }
  return active[0].node;
}

const root = buildTree();

// --- DFS to determine left-to-right leaf order ---
const leafOrder = [];
(function dfs(node) {
  if (node.type === "leaf") { leafOrder.push(node.idx); return; }
  dfs(node.left);
  dfs(node.right);
})(root);

const leafPos = {};
leafOrder.forEach((idx, pos) => { leafPos[idx] = pos; });

// --- Species → Imprint palette color, one position per species in order of appearance ---
const speciesColor = (name) => t.palette[speciesList.indexOf(name)];

// --- Collect bridge segments (U-shaped connectors at each merge height) ---
const bridges = [];
(function collectBridges(node) {
  if (node.type === "leaf") {
    const species = speciesOf(data[node.idx]);
    return { x: leafPos[node.idx], topH: 0, species: new Set([species]) };
  }
  const left  = collectBridges(node.left);
  const right = collectBridges(node.right);
  const h     = node.height;
  const merged = new Set([...left.species, ...right.species]);
  const color  = merged.size === 1 ? speciesColor([...merged][0]) : t.inkSoft;

  bridges.push({
    points: [
      { x: left.x,  y: left.topH  },
      { x: left.x,  y: h          },
      { x: right.x, y: h          },
      { x: right.x, y: right.topH },
    ],
    color,
  });
  return { x: (left.x + right.x) / 2, topH: h, species: merged };
})(root);

const maxH = Math.max(...bridges.map(b => b.points[1].y)) * 1.12;

// --- Mount ---
document.getElementById("container").style.background = t.pageBg;
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// --- Chart ---
const TITLE = "dendrogram-basic · javascript · chartjs · anyplot.ai";

new Chart(canvas, {
  type: "scatter",
  data: {
    datasets: bridges.map((b) => ({
      data: b.points,
      showLine: true,
      borderColor: b.color,
      borderWidth: 2.5,
      pointRadius: 0,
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
        padding: { top: 20, bottom: 16 },
      },
      legend: { display: false },
    },
    scales: {
      x: {
        type: "linear",
        min: -0.5,
        max: n - 0.5,
        border: { color: t.inkSoft },
        grid: { display: false },
        afterBuildTicks: (axis) => {
          axis.ticks = Array.from({ length: n }, (_, i) => ({ value: i }));
        },
        ticks: {
          callback: (value) => {
            const idx = Math.round(value);
            if (idx >= 0 && idx < n) return data[leafOrder[idx]][LABEL];
            return null;
          },
          color: t.inkSoft,
          font: { size: 14 },
          maxRotation: 45,
          minRotation: 45,
        },
      },
      y: {
        min: 0,
        max: maxH,
        border: { color: t.inkSoft },
        grid: { color: t.grid },
        title: {
          display: true,
          text: DISTANCE_TITLE,
          color: t.ink,
          font: { size: 16 },
        },
        ticks: {
          color: t.inkSoft,
          font: { size: 14 },
        },
      },
    },
  },
});
