// anyplot.ai
// network-weighted: Weighted Network Graph with Edge Thickness
// Library: muix 9.18.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-12
//# anyplot-orientation: square

import { ChartsContainer } from "@mui/x-charts/ChartsContainer";
import { ChartsTooltip } from "@mui/x-charts/ChartsTooltip";
import { LinePlot } from "@mui/x-charts/LineChart";
import { ScatterPlot } from "@mui/x-charts/ScatterChart";
import { useXScale, useYScale } from "@mui/x-charts/hooks";

const t = window.ANYPLOT_TOKENS;

// Constants
const TITLE = "network-weighted · javascript · muix · anyplot.ai";
const TITLE_H = 58;
const LEGEND_H = 112;
const AREA = 4.5;
const ITERATIONS = 500;
const INITIAL_TEMP = 0.12;
const COOLING_FACTOR = 0.99;
const PAD_MULT = 1.25;
const NODE_MIN_R = 15;
const NODE_MAX_R = 40;
const EDGE_MIN_W = 2;
const EDGE_MAX_W = 13;

// Columns: set these to your data's column names
const SOURCE = "Source lab"; // role: source
const TARGET = "Partner lab"; // role: target
const WEIGHT = "Co-authored papers"; // role: weight
const SOURCE_GROUP = "Source domain"; // role: source_group
const TARGET_GROUP = "Partner domain"; // role: target_group

// Data: replace this block with your own records, one row per collaboration
const data: Array<Record<string, string | number>> = [
  { [SOURCE]: "GEN", [TARGET]: "IMM", [WEIGHT]: 42, [SOURCE_GROUP]: "Life Sciences", [TARGET_GROUP]: "Life Sciences" },
  { [SOURCE]: "GEN", [TARGET]: "NEU", [WEIGHT]: 16, [SOURCE_GROUP]: "Life Sciences", [TARGET_GROUP]: "Life Sciences" },
  { [SOURCE]: "IMM", [TARGET]: "NEU", [WEIGHT]: 6, [SOURCE_GROUP]: "Life Sciences", [TARGET_GROUP]: "Life Sciences" },
  { [SOURCE]: "QPL", [TARGET]: "MAT", [WEIGHT]: 36, [SOURCE_GROUP]: "Physical Sciences", [TARGET_GROUP]: "Physical Sciences" },
  { [SOURCE]: "QPL", [TARGET]: "AST", [WEIGHT]: 21, [SOURCE_GROUP]: "Physical Sciences", [TARGET_GROUP]: "Physical Sciences" },
  { [SOURCE]: "MAR", [TARGET]: "CLI", [WEIGHT]: 31, [SOURCE_GROUP]: "Life Sciences", [TARGET_GROUP]: "Physical Sciences" },
  { [SOURCE]: "NEU", [TARGET]: "AIR", [WEIGHT]: 19, [SOURCE_GROUP]: "Life Sciences", [TARGET_GROUP]: "Computer Science" },
  { [SOURCE]: "AIR", [TARGET]: "DSI", [WEIGHT]: 45, [SOURCE_GROUP]: "Computer Science", [TARGET_GROUP]: "Computer Science" },
  { [SOURCE]: "AIR", [TARGET]: "ROB", [WEIGHT]: 29, [SOURCE_GROUP]: "Computer Science", [TARGET_GROUP]: "Computer Science" },
  { [SOURCE]: "MAT", [TARGET]: "CHE", [WEIGHT]: 33, [SOURCE_GROUP]: "Physical Sciences", [TARGET_GROUP]: "Engineering" },
  { [SOURCE]: "GEN", [TARGET]: "BIO", [WEIGHT]: 22, [SOURCE_GROUP]: "Life Sciences", [TARGET_GROUP]: "Engineering" },
  { [SOURCE]: "MAR", [TARGET]: "ENV", [WEIGHT]: 27, [SOURCE_GROUP]: "Life Sciences", [TARGET_GROUP]: "Engineering" },
  { [SOURCE]: "IMM", [TARGET]: "BIO", [WEIGHT]: 12, [SOURCE_GROUP]: "Life Sciences", [TARGET_GROUP]: "Engineering" },
  { [SOURCE]: "MAT", [TARGET]: "ENV", [WEIGHT]: 9, [SOURCE_GROUP]: "Physical Sciences", [TARGET_GROUP]: "Engineering" },
  { [SOURCE]: "AST", [TARGET]: "CLI", [WEIGHT]: 8, [SOURCE_GROUP]: "Physical Sciences", [TARGET_GROUP]: "Physical Sciences" },
  { [SOURCE]: "CLI", [TARGET]: "ENV", [WEIGHT]: 24, [SOURCE_GROUP]: "Physical Sciences", [TARGET_GROUP]: "Engineering" },
  { [SOURCE]: "DSI", [TARGET]: "ROB", [WEIGHT]: 18, [SOURCE_GROUP]: "Computer Science", [TARGET_GROUP]: "Computer Science" },
  { [SOURCE]: "DSI", [TARGET]: "GEN", [WEIGHT]: 15, [SOURCE_GROUP]: "Computer Science", [TARGET_GROUP]: "Life Sciences" },
  { [SOURCE]: "DSI", [TARGET]: "CLI", [WEIGHT]: 12, [SOURCE_GROUP]: "Computer Science", [TARGET_GROUP]: "Physical Sciences" },
  { [SOURCE]: "DSI", [TARGET]: "MAT", [WEIGHT]: 7, [SOURCE_GROUP]: "Computer Science", [TARGET_GROUP]: "Physical Sciences" },
  { [SOURCE]: "DSI", [TARGET]: "BIO", [WEIGHT]: 10, [SOURCE_GROUP]: "Computer Science", [TARGET_GROUP]: "Engineering" },
  { [SOURCE]: "ROB", [TARGET]: "BIO", [WEIGHT]: 14, [SOURCE_GROUP]: "Computer Science", [TARGET_GROUP]: "Engineering" },
  { [SOURCE]: "CHE", [TARGET]: "BIO", [WEIGHT]: 20, [SOURCE_GROUP]: "Engineering", [TARGET_GROUP]: "Engineering" },
  { [SOURCE]: "CHE", [TARGET]: "ENV", [WEIGHT]: 17, [SOURCE_GROUP]: "Engineering", [TARGET_GROUP]: "Engineering" },
];

// Plot: reads only data and the constants above
interface LabNode {
  id: string;
  domainName: string;
  domainIndex: number;
  weightedDegree: number;
  radius: number;
  x: number;
  y: number;
}

// Nodes come from the edge list; groups and nodes are ordered by first appearance
const domains: string[] = [];
const nodesById = new Map<string, LabNode>();
for (const row of data) {
  for (const [idCol, groupCol] of [
    [SOURCE, SOURCE_GROUP],
    [TARGET, TARGET_GROUP],
  ]) {
    const id = String(row[idCol]);
    const dom = String(row[groupCol]);
    if (!domains.includes(dom)) domains.push(dom);
    if (!nodesById.has(id)) {
      nodesById.set(id, {
        id,
        domainName: dom,
        domainIndex: domains.indexOf(dom),
        weightedDegree: 0,
        radius: NODE_MIN_R,
        x: 0,
        y: 0,
      });
    }
  }
}
const layoutNodes: LabNode[] = [...nodesById.values()].sort((a, b) => a.domainIndex - b.domainIndex);
const nodeIndexById = new Map<string, number>(layoutNodes.map((n, i) => [n.id, i]));

interface LabEdge {
  sourceIdx: number;
  targetIdx: number;
  weight: number;
  strokeWidth: number;
  ratio: number;
}

const edges: LabEdge[] = [];
for (const row of data) {
  const sIdx = nodeIndexById.get(String(row[SOURCE]))!;
  const tIdx = nodeIndexById.get(String(row[TARGET]))!;
  const weight = Number(row[WEIGHT]);
  layoutNodes[sIdx].weightedDegree += weight;
  layoutNodes[tIdx].weightedDegree += weight;
  edges.push({ sourceIdx: sIdx, targetIdx: tIdx, weight, strokeWidth: EDGE_MIN_W, ratio: 0 });
}

const edgeWeights = edges.map((e) => e.weight);
const minWeight = Math.min(...edgeWeights);
const maxWeight = Math.max(...edgeWeights);
const weightSpan = maxWeight - minWeight;

for (const edge of edges) {
  edge.ratio = (edge.weight - minWeight) / weightSpan;
  edge.strokeWidth = EDGE_MIN_W + edge.ratio * (EDGE_MAX_W - EDGE_MIN_W);
}

const degrees = layoutNodes.map((n) => n.weightedDegree);
const minDegree = Math.min(...degrees);
const maxDegree = Math.max(...degrees);
const degreeSpan = maxDegree - minDegree;

for (const node of layoutNodes) {
  const ratio = (node.weightedDegree - minDegree) / degreeSpan;
  node.radius = NODE_MIN_R + ratio * (NODE_MAX_R - NODE_MIN_R);
}

let lcgState = 42;
const nCount = layoutNodes.length;
const kForce = Math.sqrt(AREA / nCount);

for (let i = 0; i < nCount; i += 1) {
  lcgState = (lcgState * 1664525 + 1013904223) % 4294967296;
  const rx = (lcgState / 4294967296) * 2 - 1;
  lcgState = (lcgState * 1664525 + 1013904223) % 4294967296;
  const ry = (lcgState / 4294967296) * 2 - 1;
  layoutNodes[i].x = rx;
  layoutNodes[i].y = ry;
}

let temperature = INITIAL_TEMP;
for (let iter = 0; iter < ITERATIONS; iter += 1) {
  const dispX = new Array<number>(nCount).fill(0);
  const dispY = new Array<number>(nCount).fill(0);

  for (let i = 0; i < nCount; i += 1) {
    for (let j = i + 1; j < nCount; j += 1) {
      const dx = layoutNodes[i].x - layoutNodes[j].x;
      const dy = layoutNodes[i].y - layoutNodes[j].y;
      const dist = Math.sqrt(dx * dx + dy * dy) || 0.01;
      const force = (kForce * kForce) / dist;
      const ux = dx / dist;
      const uy = dy / dist;
      dispX[i] += ux * force;
      dispY[i] += uy * force;
      dispX[j] -= ux * force;
      dispY[j] -= uy * force;
    }
  }

  for (const edge of edges) {
    const i = edge.sourceIdx;
    const j = edge.targetIdx;
    const dx = layoutNodes[i].x - layoutNodes[j].x;
    const dy = layoutNodes[i].y - layoutNodes[j].y;
    const dist = Math.sqrt(dx * dx + dy * dy) || 0.01;
    const idealDist = kForce * (1.5 - 1.0 * edge.ratio);
    const force = (dist * dist) / idealDist;
    const ux = dx / dist;
    const uy = dy / dist;
    dispX[i] -= ux * force;
    dispY[i] -= uy * force;
    dispX[j] += ux * force;
    dispY[j] += uy * force;
  }

  for (let i = 0; i < nCount; i += 1) {
    const dx = dispX[i];
    const dy = dispY[i];
    const dist = Math.sqrt(dx * dx + dy * dy) || 0.01;
    const limited = Math.min(dist, temperature);
    layoutNodes[i].x += (dx / dist) * limited;
    layoutNodes[i].y += (dy / dist) * limited;
  }
  temperature *= COOLING_FACTOR;
}

const centroidX = layoutNodes.reduce((s, n) => s + n.x, 0) / nCount;
const centroidY = layoutNodes.reduce((s, n) => s + n.y, 0) / nCount;
for (const node of layoutNodes) {
  node.x -= centroidX;
  node.y -= centroidY;
}

const rangeX = Math.max(...layoutNodes.map((n) => Math.abs(n.x)));
const rangeY = Math.max(...layoutNodes.map((n) => Math.abs(n.y)));
const xHalf = rangeX * PAD_MULT;
const yHalf = rangeY * PAD_MULT;

const edgeOpacity = (ratio: number) => 0.22 + ratio * 0.4;

const sortedEdges = [...edges].sort((a, b) => a.weight - b.weight);
const midWeight = Math.round((minWeight + maxWeight) / 2);
const weightSamples = [minWeight, midWeight, maxWeight].map((weight) => {
  const ratio = (weight - minWeight) / weightSpan;
  return { weight, ratio, strokeWidth: EDGE_MIN_W + ratio * (EDGE_MAX_W - EDGE_MIN_W) };
});

// Label placement: the closest chip beside its node that touches no edge, node or earlier chip
const LABEL_GAP = 8;
const CHIP_H = 22;
const UPPER_LEFT = -(3 * Math.PI) / 4;
const PREFERRED_ANGLE: Record<string, number> = { GEN: UPPER_LEFT };

type Rect = { x0: number; y0: number; x1: number; y1: number };

function rectHitsSegment(r: Rect, a: [number, number], b: [number, number], halfW: number): boolean {
  for (let s = 0; s <= 80; s += 1) {
    const px = a[0] + ((b[0] - a[0]) * s) / 80;
    const py = a[1] + ((b[1] - a[1]) * s) / 80;
    if (px > r.x0 - halfW && px < r.x1 + halfW && py > r.y0 - halfW && py < r.y1 + halfW) return true;
  }
  return false;
}

function rectHitsCircle(r: Rect, c: [number, number], radius: number): boolean {
  const nx = Math.max(r.x0, Math.min(c[0], r.x1));
  const ny = Math.max(r.y0, Math.min(c[1], r.y1));
  return Math.hypot(nx - c[0], ny - c[1]) < radius + 2;
}

function placeLabels(px: (n: LabNode) => [number, number]): Map<string, Rect> {
  const centers = layoutNodes.map(px);
  const placed = new Map<string, Rect>();
  const order = [...layoutNodes.keys()].sort((a, b) => layoutNodes[b].radius - layoutNodes[a].radius);
  for (const idx of order) {
    const node = layoutNodes[idx];
    const [cx, cy] = centers[idx];
    const chipW = node.id.length * 11 + 10;
    const pref = PREFERRED_ANGLE[node.id];
    const angles = pref === undefined ? [] : [pref];
    // right side first, then sweeping around the node
    for (let step = 0; step < 36; step += 1) {
      const a = (step % 2 === 0 ? 1 : -1) * Math.ceil(step / 2) * (Math.PI / 18);
      angles.push(a);
    }
    let chosen: Rect | null = null;
    for (const gap of [LABEL_GAP, LABEL_GAP + 10, LABEL_GAP + 22]) {
      for (const angle of angles) {
        const cosA = Math.cos(angle);
        const sinA = Math.sin(angle);
        const reach =
          node.radius + gap + Math.min(chipW / 2 / Math.max(Math.abs(cosA), 1e-6), CHIP_H / 2 / Math.max(Math.abs(sinA), 1e-6));
        const lx = cx + cosA * reach;
        const ly = cy + sinA * reach;
        const rect = { x0: lx - chipW / 2, y0: ly - CHIP_H / 2, x1: lx + chipW / 2, y1: ly + CHIP_H / 2 };
        const free =
          edges.every((e) => !rectHitsSegment(rect, centers[e.sourceIdx], centers[e.targetIdx], e.strokeWidth / 2 + 3)) &&
          centers.every((c, i) => !rectHitsCircle(rect, c, layoutNodes[i].radius)) &&
          [...placed.values()].every((o) => rect.x1 + 4 < o.x0 || o.x1 + 4 < rect.x0 || rect.y1 + 4 < o.y0 || o.y1 + 4 < rect.y0);
        if (free) {
          chosen = rect;
          break;
        }
      }
      if (chosen) break;
    }
    if (!chosen) {
      chosen = { x0: cx + node.radius + LABEL_GAP, y0: cy - CHIP_H / 2, x1: cx + node.radius + LABEL_GAP + chipW, y1: cy + CHIP_H / 2 };
    }
    placed.set(node.id, chosen);
  }
  return placed;
}

// Node labels sit in the widest free angle around each node, beside the series-drawn marks
function NodeLabels() {
  const xScale = useXScale("nodes");
  const yScale = useYScale();
  const toPx = (n: LabNode): [number, number] => [Number(xScale(n.x)), Number(yScale(n.y))];
  const chips = placeLabels(toPx);
  return (
    <g style={{ pointerEvents: "none" }}>
      {layoutNodes.map((node) => {
        const r = chips.get(node.id)!;
        return (
          <g key={node.id}>
            <text
              x={(r.x0 + r.x1) / 2}
              y={(r.y0 + r.y1) / 2}
              textAnchor="middle"
              dominantBaseline="central"
              fontSize={16}
              fontWeight={600}
              fill={t.ink}
            >
              {node.id}
            </text>
          </g>
        );
      })}
    </g>
  );
}

// Series: one two-point line per edge (own x axis), one scatter point per node
const edgeAxes = sortedEdges.map((edge, k) => ({
  id: `edge-x-${k}`,
  scaleType: "linear" as const,
  data: [layoutNodes[edge.sourceIdx].x, layoutNodes[edge.targetIdx].x],
  min: -xHalf,
  max: xHalf,
  position: "none" as const,
}));
const edgeSeries = sortedEdges.map((edge, k) => ({
  type: "line" as const,
  id: `edge-${k}`,
  xAxisId: `edge-x-${k}`,
  yAxisId: "y",
  data: [layoutNodes[edge.sourceIdx].y, layoutNodes[edge.targetIdx].y],
  color: t.ink,
  label: `${layoutNodes[edge.sourceIdx].id} ↔ ${layoutNodes[edge.targetIdx].id}`,
  valueFormatter: () => `${edge.weight} ${WEIGHT}`,
}));
const nodeSeries = layoutNodes.map((node) => ({
  type: "scatter" as const,
  id: `node-${node.id}`,
  xAxisId: "nodes",
  yAxisId: "y",
  label: node.id,
  data: [{ x: node.x, y: node.y, id: node.id }],
  markerSize: node.radius,
  color: t.palette[node.domainIndex],
  valueFormatter: () => `${node.domainName} · weighted degree ${node.weightedDegree}`,
}));
const chartSx: Record<string, object> = {};
sortedEdges.forEach((edge, k) => {
  chartSx[`& .MuiLineChart-line[data-series="edge-${k}"]`] = {
    strokeWidth: edge.strokeWidth,
    strokeOpacity: edgeOpacity(edge.ratio),
    strokeLinecap: "round",
  };
});
chartSx["& .MuiScatterChart-marker"] = { stroke: t.pageBg, strokeWidth: 3 };

export default function Chart() {
  const { width, height } = window.ANYPLOT_SIZE;
  const chartHeight = height - TITLE_H - LEGEND_H;

  return (
    <div
      style={{
        width,
        height,
        backgroundColor: t.pageBg,
        display: "flex",
        flexDirection: "column",
        fontFamily: "Inter, system-ui, sans-serif",
      }}
    >
      <div
        style={{
          height: TITLE_H,
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
        }}
      >
        <span style={{ fontSize: 22, fontWeight: 600, color: t.ink }}>{TITLE}</span>
      </div>
      <ChartsContainer
        width={width}
        height={chartHeight}
        margin={{ top: 28, right: 60, bottom: 28, left: 60 }}
        series={[...edgeSeries, ...nodeSeries]}
        skipAnimation
        disableAxisListener
        xAxis={[{ id: "nodes", scaleType: "linear", min: -xHalf, max: xHalf, position: "none" }, ...edgeAxes]}
        yAxis={[{ id: "y", scaleType: "linear", min: -yHalf, max: yHalf, position: "none" }]}
        sx={chartSx}
      >
        <LinePlot />
        <ScatterPlot />
        <NodeLabels />
        <ChartsTooltip trigger="item" />
      </ChartsContainer>
      <div
        style={{
          minHeight: LEGEND_H,
          display: "flex",
          flexDirection: "column",
          alignItems: "center",
          justifyContent: "center",
          gap: 12,
          padding: "8px 40px 14px",
          boxSizing: "border-box",
        }}
      >
        <div
          style={{
            display: "flex",
            flexWrap: "wrap",
            alignItems: "center",
            justifyContent: "center",
            gap: 28,
          }}
        >
          {domains.map((name, i) => (
            <span
              key={name}
              style={{
                display: "inline-flex",
                alignItems: "center",
                gap: 8,
                fontSize: 15,
                color: t.inkSoft,
              }}
            >
              <span
                style={{
                  width: 14,
                  height: 14,
                  borderRadius: "50%",
                  backgroundColor: t.palette[i],
                  display: "inline-block",
                }}
              />
              <span>{name}</span>
            </span>
          ))}
        </div>
        <div
          style={{
            display: "flex",
            flexWrap: "wrap",
            alignItems: "center",
            justifyContent: "center",
            gap: 24,
            fontSize: 14,
            color: t.inkSoft,
          }}
        >
          <span>{`Edge width = ${WEIGHT}:`}</span>
          {weightSamples.map((sample) => (
            <span
              key={sample.weight}
              style={{ display: "inline-flex", alignItems: "center", gap: 8 }}
            >
              <svg width={64} height={20} style={{ overflow: "visible" }}>
                <line
                  x1={10}
                  y1={10}
                  x2={54}
                  y2={10}
                  stroke={t.ink}
                  strokeOpacity={edgeOpacity(sample.ratio)}
                  strokeWidth={sample.strokeWidth}
                  strokeLinecap="round"
                />
              </svg>
              <span>{sample.weight}</span>
            </span>
          ))}
          <span style={{ marginLeft: 16 }}>Node size = weighted degree</span>
        </div>
      </div>
    </div>
  );
}
