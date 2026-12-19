// anyplot.ai
// dendrogram-basic: Basic Dendrogram
// Library: muix 9.16.0 | JavaScript 22.23.3
// Quality: pending | Updated: 2026-10-24

import { ChartsContainer } from "@mui/x-charts/ChartsContainer";
import { ScatterPlot } from "@mui/x-charts/ScatterChart";
import { ChartsXAxis } from "@mui/x-charts/ChartsXAxis";
import { ChartsYAxis } from "@mui/x-charts/ChartsYAxis";
import { ChartsGrid } from "@mui/x-charts/ChartsGrid";
import { useXScale, useYScale } from "@mui/x-charts/hooks";

const t = window.ANYPLOT_TOKENS;

// Constants
const TITLE = "dendrogram-basic · javascript · muix · anyplot.ai";
const FONT = "Inter, system-ui, -apple-system, sans-serif";
const DISTANCE_LABEL = "Euclidean distance (complete linkage)";
const Y_PAD_SHARE = 0.08;
const BRANCH_COLOR = t.palette[0];

// Columns: set these to your data's column names
const LABEL = "Sample ID"; // role: labels
const FEATURES = ["Sepal length (cm)", "Sepal width (cm)", "Petal length (cm)", "Petal width (cm)"]; // role: feature_

// Data: replace this block with your own records
const data = [
  { [LABEL]: "S-01", [FEATURES[0]]: 5.1, [FEATURES[1]]: 3.5, [FEATURES[2]]: 1.4, [FEATURES[3]]: 0.2 },
  { [LABEL]: "S-02", [FEATURES[0]]: 4.9, [FEATURES[1]]: 3.0, [FEATURES[2]]: 1.4, [FEATURES[3]]: 0.2 },
  { [LABEL]: "S-03", [FEATURES[0]]: 4.7, [FEATURES[1]]: 3.2, [FEATURES[2]]: 1.3, [FEATURES[3]]: 0.2 },
  { [LABEL]: "S-04", [FEATURES[0]]: 5.0, [FEATURES[1]]: 3.6, [FEATURES[2]]: 1.4, [FEATURES[3]]: 0.2 },
  { [LABEL]: "S-05", [FEATURES[0]]: 5.4, [FEATURES[1]]: 3.9, [FEATURES[2]]: 1.7, [FEATURES[3]]: 0.4 },
  { [LABEL]: "Ve-01", [FEATURES[0]]: 7.0, [FEATURES[1]]: 3.2, [FEATURES[2]]: 4.7, [FEATURES[3]]: 1.4 },
  { [LABEL]: "Ve-02", [FEATURES[0]]: 6.4, [FEATURES[1]]: 3.2, [FEATURES[2]]: 4.5, [FEATURES[3]]: 1.5 },
  { [LABEL]: "Ve-03", [FEATURES[0]]: 6.9, [FEATURES[1]]: 3.1, [FEATURES[2]]: 4.9, [FEATURES[3]]: 1.5 },
  { [LABEL]: "Ve-04", [FEATURES[0]]: 5.5, [FEATURES[1]]: 2.3, [FEATURES[2]]: 4.0, [FEATURES[3]]: 1.3 },
  { [LABEL]: "Ve-05", [FEATURES[0]]: 6.5, [FEATURES[1]]: 2.8, [FEATURES[2]]: 4.6, [FEATURES[3]]: 1.5 },
  { [LABEL]: "Vi-01", [FEATURES[0]]: 6.3, [FEATURES[1]]: 3.3, [FEATURES[2]]: 6.0, [FEATURES[3]]: 2.5 },
  { [LABEL]: "Vi-02", [FEATURES[0]]: 5.8, [FEATURES[1]]: 2.7, [FEATURES[2]]: 5.1, [FEATURES[3]]: 1.9 },
  { [LABEL]: "Vi-03", [FEATURES[0]]: 7.1, [FEATURES[1]]: 3.0, [FEATURES[2]]: 5.9, [FEATURES[3]]: 2.1 },
  { [LABEL]: "Vi-04", [FEATURES[0]]: 6.3, [FEATURES[1]]: 2.9, [FEATURES[2]]: 5.6, [FEATURES[3]]: 1.8 },
  { [LABEL]: "Vi-05", [FEATURES[0]]: 6.5, [FEATURES[1]]: 3.0, [FEATURES[2]]: 5.8, [FEATURES[3]]: 2.2 },
];

// Plot: reads only data and the constants above
const n = data.length;

const distMatrix = Array.from({ length: n }, () => new Array(n).fill(0));
for (let i = 0; i < n; i++) {
  for (let j = i + 1; j < n; j++) {
    let sumSq = 0;
    for (const col of FEATURES) {
      const diff = Number(data[i][col]) - Number(data[j][col]);
      sumSq += diff * diff;
    }
    const d = Math.sqrt(sumSq);
    distMatrix[i][j] = d;
    distMatrix[j][i] = d;
  }
}

type TreeNode = {
  id: number;
  height: number;
  leaves: number[];
  children: [TreeNode, TreeNode] | null;
  x: number;
};

const allNodes: TreeNode[] = data.map((_, i) => ({
  id: i,
  height: 0,
  leaves: [i],
  children: null,
  x: 0,
}));

const activeNodes: TreeNode[] = [...allNodes];
while (activeNodes.length > 1) {
  let minD = Infinity;
  let mi = 0;
  let mj = 1;
  for (let i = 0; i < activeNodes.length; i++) {
    for (let j = i + 1; j < activeNodes.length; j++) {
      let d = 0;
      for (const li of activeNodes[i].leaves) {
        for (const lj of activeNodes[j].leaves) {
          if (distMatrix[li][lj] > d) d = distMatrix[li][lj];
        }
      }
      if (d < minD) {
        minD = d;
        mi = i;
        mj = j;
      }
    }
  }
  const leftNode = activeNodes[mi];
  const rightNode = activeNodes[mj];
  const merged: TreeNode = {
    id: allNodes.length,
    height: minD,
    leaves: [...leftNode.leaves, ...rightNode.leaves],
    children: [leftNode, rightNode],
    x: 0,
  };
  allNodes.push(merged);
  activeNodes.splice(mj, 1);
  activeNodes.splice(mi, 1);
  activeNodes.push(merged);
}

const root = activeNodes[0];

const order: number[] = [];
const stack: TreeNode[] = [root];
while (stack.length > 0) {
  const cur = stack.pop()!;
  if (!cur.children) {
    order.push(cur.leaves[0]);
  } else {
    stack.push(cur.children[1]);
    stack.push(cur.children[0]);
  }
}

order.forEach((leafIdx, pos) => {
  allNodes[leafIdx].x = pos;
});
for (let id = n; id < allNodes.length; id++) {
  const node = allNodes[id];
  if (node.children) {
    node.x = (node.children[0].x + node.children[1].x) / 2;
  }
}

const segs: { x1: number; y1: number; x2: number; y2: number }[] = [];
for (let id = n; id < allNodes.length; id++) {
  const node = allNodes[id];
  if (!node.children) continue;
  const [l, r] = node.children;
  segs.push(
    { x1: l.x, y1: node.height, x2: r.x, y2: node.height },
    { x1: l.x, y1: l.height, x2: l.x, y2: node.height },
    { x1: r.x, y1: r.height, x2: r.x, y2: node.height },
  );
}

const maxH = root.height;
const X_MIN = -0.5;
const X_MAX = n - 0.5;
const Y_MAX = maxH * (1 + Y_PAD_SHARE);
const orderedLabels = order.map((li) => String(data[li][LABEL]));
const SUBTITLE = `${n} items clustered over ${FEATURES.length} features · root merge height ${maxH.toFixed(2)}`;

const scatterSeries = [
  {
    type: "scatter" as const,
    id: "leaves",
    data: order.map((li, pos) => ({ id: `${li}`, x: pos, y: 0 })),
    color: BRANCH_COLOR,
    markerSize: 7,
    xAxisId: "x",
    yAxisId: "y",
  },
];

function DendrogramBranches() {
  const xs = useXScale("x") as any;
  const ys = useYScale("y") as any;
  return (
    <g>
      {segs.map((s, i) => (
        <line
          key={i}
          x1={xs(s.x1)}
          y1={ys(s.y1)}
          x2={xs(s.x2)}
          y2={ys(s.y2)}
          stroke={BRANCH_COLOR}
          strokeWidth={2.4}
          strokeLinecap="round"
        />
      ))}
    </g>
  );
}

export default function Chart() {
  const W = window.ANYPLOT_SIZE.width;
  const H = window.ANYPLOT_SIZE.height;
  const HEADER_H = 84;

  return (
    <div
      style={{
        width: W,
        height: H,
        background: t.pageBg,
        fontFamily: FONT,
        display: "flex",
        flexDirection: "column",
        alignItems: "center",
      }}
    >
      <div
        style={{
          height: HEADER_H,
          display: "flex",
          flexDirection: "column",
          alignItems: "center",
          justifyContent: "center",
          gap: 4,
          paddingTop: 8,
        }}
      >
        <span style={{ fontSize: 22, fontWeight: 700, color: t.ink }}>{TITLE}</span>
        <span style={{ fontSize: 15, color: t.inkSoft }}>{SUBTITLE}</span>
      </div>

      <ChartsContainer
        width={W - 48}
        height={H - HEADER_H - 12}
        skipAnimation
        series={scatterSeries}
        margin={{ top: 18, right: 36, bottom: 20, left: 24 }}
        xAxis={[
          {
            id: "x",
            min: X_MIN,
            max: X_MAX,
            height: 60,
            label: LABEL,
            tickInterval: Array.from({ length: n }, (_, i) => i),
            valueFormatter: (v: number) => orderedLabels[Math.round(v)] ?? "",
            tickLabelStyle: {
              fontSize: 14,
              fill: t.inkSoft,
              fontFamily: FONT,
            },
            labelStyle: { fontSize: 15, fill: t.ink, fontFamily: FONT },
          },
        ]}
        yAxis={[
          {
            id: "y",
            min: 0,
            max: Y_MAX,
            width: 84,
            label: DISTANCE_LABEL,
            tickLabelStyle: { fontSize: 14, fill: t.inkSoft, fontFamily: FONT },
            labelStyle: { fontSize: 15, fill: t.ink, fontFamily: FONT },
          },
        ]}
        sx={{
          "& .MuiChartsAxis-line": { stroke: t.inkSoft },
          "& .MuiChartsAxis-tick": { stroke: t.inkSoft },
          "& .MuiChartsGrid-line": { stroke: t.grid, strokeDasharray: "4 4" },
        }}
      >
        <ChartsGrid horizontal />
        <DendrogramBranches />
        <ScatterPlot />
        <ChartsXAxis axisId="x" />
        <ChartsYAxis axisId="y" />
      </ChartsContainer>
    </div>
  );
}
