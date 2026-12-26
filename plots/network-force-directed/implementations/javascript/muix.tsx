// anyplot.ai
// network-force-directed: Force-Directed Graph
// Library: muix 9.18.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-12
//# anyplot-orientation: square

import * as React from "react";
import { ChartsContainer } from "@mui/x-charts/ChartsContainer";
import { ScatterPlot } from "@mui/x-charts/ScatterChart";
import { useXScale, useYScale } from "@mui/x-charts/hooks";

const t = window.ANYPLOT_TOKENS;

// Constants
const TITLE = "network-force-directed · javascript · muix · anyplot.ai";
const TITLE_FONT_SIZE = 22;
const TITLE_H = 46;
const LEGEND_H = 36;
const CAPTION_H = 38;
const CHART_MARGIN = 8;
const SIM_AREA_SPAN = 1000;
const RING_RADIUS_SHARE = 0.26;
const SUBRING_RADIUS_SHARE = 0.07;
const JITTER_SHARE = 0.024;
const ITERATIONS = 300;
const INITIAL_TEMP_SHARE = 0.08;
const GRAVITY_FACTOR = 0.01;
const ROTATION_STEPS = 180;
const PAD_X_PX = 80;
const PAD_Y_PX = 56;
const MIN_NODE_R = 7;
const MAX_NODE_R_SPAN = 16;
const HUB_HALO_OFFSET = 7;
const LABEL_ANGLES = 24;
const LABEL_GAP = 3;

// Columns: set these to your data's column names
const SOURCE = "Source researcher"; // role: source
const TARGET = "Target researcher"; // role: target
const WEIGHT = "Co-authored papers"; // role: weight
const SOURCE_GROUP = "Source field"; // role: source_group
const TARGET_GROUP = "Target field"; // role: target_group

// Data: replace this block with your own records, one object per co-authorship
const ML = "Machine Learning";
const RO = "Robotics";
const BI = "Bioinformatics";
const NS = "Network Science";
const CR = "Cryptography";

const data: Array<Record<string, string | number>> = [
  // Machine Learning: a lab lead with a dense core and two sub-teams
  { [SOURCE]: "Okafor", [TARGET]: "Lindqvist", [WEIGHT]: 6, [SOURCE_GROUP]: ML, [TARGET_GROUP]: ML },
  { [SOURCE]: "Okafor", [TARGET]: "Tanaka", [WEIGHT]: 4, [SOURCE_GROUP]: ML, [TARGET_GROUP]: ML },
  { [SOURCE]: "Okafor", [TARGET]: "Moreau", [WEIGHT]: 3, [SOURCE_GROUP]: ML, [TARGET_GROUP]: ML },
  { [SOURCE]: "Okafor", [TARGET]: "Haddad", [WEIGHT]: 2, [SOURCE_GROUP]: ML, [TARGET_GROUP]: ML },
  { [SOURCE]: "Lindqvist", [TARGET]: "Tanaka", [WEIGHT]: 3, [SOURCE_GROUP]: ML, [TARGET_GROUP]: ML },
  { [SOURCE]: "Lindqvist", [TARGET]: "Silva", [WEIGHT]: 2, [SOURCE_GROUP]: ML, [TARGET_GROUP]: ML },
  { [SOURCE]: "Tanaka", [TARGET]: "Kowalski", [WEIGHT]: 1, [SOURCE_GROUP]: ML, [TARGET_GROUP]: ML },
  { [SOURCE]: "Silva", [TARGET]: "Kowalski", [WEIGHT]: 4, [SOURCE_GROUP]: ML, [TARGET_GROUP]: ML },
  { [SOURCE]: "Silva", [TARGET]: "Haddad", [WEIGHT]: 1, [SOURCE_GROUP]: ML, [TARGET_GROUP]: ML },
  { [SOURCE]: "Haddad", [TARGET]: "Brennan", [WEIGHT]: 2, [SOURCE_GROUP]: ML, [TARGET_GROUP]: ML },
  { [SOURCE]: "Moreau", [TARGET]: "Brennan", [WEIGHT]: 1, [SOURCE_GROUP]: ML, [TARGET_GROUP]: ML },

  // Robotics: two close collaborators carry the group
  { [SOURCE]: "Nakamura", [TARGET]: "Fischer", [WEIGHT]: 5, [SOURCE_GROUP]: RO, [TARGET_GROUP]: RO },
  { [SOURCE]: "Nakamura", [TARGET]: "Adeyemi", [WEIGHT]: 2, [SOURCE_GROUP]: RO, [TARGET_GROUP]: RO },
  { [SOURCE]: "Fischer", [TARGET]: "Rossi", [WEIGHT]: 3, [SOURCE_GROUP]: RO, [TARGET_GROUP]: RO },
  { [SOURCE]: "Fischer", [TARGET]: "Petrov", [WEIGHT]: 2, [SOURCE_GROUP]: RO, [TARGET_GROUP]: RO },
  { [SOURCE]: "Rossi", [TARGET]: "Petrov", [WEIGHT]: 4, [SOURCE_GROUP]: RO, [TARGET_GROUP]: RO },
  { [SOURCE]: "Adeyemi", [TARGET]: "Chen", [WEIGHT]: 1, [SOURCE_GROUP]: RO, [TARGET_GROUP]: RO },
  { [SOURCE]: "Petrov", [TARGET]: "Chen", [WEIGHT]: 2, [SOURCE_GROUP]: RO, [TARGET_GROUP]: RO },

  // Bioinformatics: a star around one core-facility head
  { [SOURCE]: "Iyer", [TARGET]: "Novak", [WEIGHT]: 4, [SOURCE_GROUP]: BI, [TARGET_GROUP]: BI },
  { [SOURCE]: "Iyer", [TARGET]: "Garcia", [WEIGHT]: 5, [SOURCE_GROUP]: BI, [TARGET_GROUP]: BI },
  { [SOURCE]: "Iyer", [TARGET]: "Holm", [WEIGHT]: 3, [SOURCE_GROUP]: BI, [TARGET_GROUP]: BI },
  { [SOURCE]: "Iyer", [TARGET]: "Abiodun", [WEIGHT]: 2, [SOURCE_GROUP]: BI, [TARGET_GROUP]: BI },
  { [SOURCE]: "Iyer", [TARGET]: "Larsen", [WEIGHT]: 3, [SOURCE_GROUP]: BI, [TARGET_GROUP]: BI },
  { [SOURCE]: "Iyer", [TARGET]: "Wojcik", [WEIGHT]: 1, [SOURCE_GROUP]: BI, [TARGET_GROUP]: BI },
  { [SOURCE]: "Novak", [TARGET]: "Garcia", [WEIGHT]: 2, [SOURCE_GROUP]: BI, [TARGET_GROUP]: BI },
  { [SOURCE]: "Holm", [TARGET]: "Larsen", [WEIGHT]: 2, [SOURCE_GROUP]: BI, [TARGET_GROUP]: BI },
  { [SOURCE]: "Abiodun", [TARGET]: "Wojcik", [WEIGHT]: 3, [SOURCE_GROUP]: BI, [TARGET_GROUP]: BI },

  // Network Science: a small loop with one outlier
  { [SOURCE]: "Varga", [TARGET]: "Duarte", [WEIGHT]: 3, [SOURCE_GROUP]: NS, [TARGET_GROUP]: NS },
  { [SOURCE]: "Duarte", [TARGET]: "Sato", [WEIGHT]: 2, [SOURCE_GROUP]: NS, [TARGET_GROUP]: NS },
  { [SOURCE]: "Sato", [TARGET]: "Keller", [WEIGHT]: 4, [SOURCE_GROUP]: NS, [TARGET_GROUP]: NS },
  { [SOURCE]: "Keller", [TARGET]: "Varga", [WEIGHT]: 1, [SOURCE_GROUP]: NS, [TARGET_GROUP]: NS },
  { [SOURCE]: "Duarte", [TARGET]: "Amari", [WEIGHT]: 2, [SOURCE_GROUP]: NS, [TARGET_GROUP]: NS },

  // Cryptography: a tight trio trailing into a chain
  { [SOURCE]: "Ivanova", [TARGET]: "Osei", [WEIGHT]: 5, [SOURCE_GROUP]: CR, [TARGET_GROUP]: CR },
  { [SOURCE]: "Ivanova", [TARGET]: "Bauer", [WEIGHT]: 4, [SOURCE_GROUP]: CR, [TARGET_GROUP]: CR },
  { [SOURCE]: "Osei", [TARGET]: "Bauer", [WEIGHT]: 3, [SOURCE_GROUP]: CR, [TARGET_GROUP]: CR },
  { [SOURCE]: "Bauer", [TARGET]: "Mendez", [WEIGHT]: 2, [SOURCE_GROUP]: CR, [TARGET_GROUP]: CR },
  { [SOURCE]: "Mendez", [TARGET]: "Park", [WEIGHT]: 3, [SOURCE_GROUP]: CR, [TARGET_GROUP]: CR },
  { [SOURCE]: "Park", [TARGET]: "Quinn", [WEIGHT]: 1, [SOURCE_GROUP]: CR, [TARGET_GROUP]: CR },

  // Cross-field collaborations
  { [SOURCE]: "Okafor", [TARGET]: "Nakamura", [WEIGHT]: 3, [SOURCE_GROUP]: ML, [TARGET_GROUP]: RO },
  { [SOURCE]: "Tanaka", [TARGET]: "Iyer", [WEIGHT]: 2, [SOURCE_GROUP]: ML, [TARGET_GROUP]: BI },
  { [SOURCE]: "Kowalski", [TARGET]: "Fischer", [WEIGHT]: 1, [SOURCE_GROUP]: ML, [TARGET_GROUP]: RO },
  { [SOURCE]: "Garcia", [TARGET]: "Duarte", [WEIGHT]: 2, [SOURCE_GROUP]: BI, [TARGET_GROUP]: NS },
  { [SOURCE]: "Sato", [TARGET]: "Silva", [WEIGHT]: 1, [SOURCE_GROUP]: NS, [TARGET_GROUP]: ML },
  { [SOURCE]: "Keller", [TARGET]: "Mendez", [WEIGHT]: 1, [SOURCE_GROUP]: NS, [TARGET_GROUP]: CR },
  { [SOURCE]: "Moreau", [TARGET]: "Osei", [WEIGHT]: 2, [SOURCE_GROUP]: ML, [TARGET_GROUP]: CR },
  { [SOURCE]: "Chen", [TARGET]: "Holm", [WEIGHT]: 1, [SOURCE_GROUP]: RO, [TARGET_GROUP]: BI },
];

// Plot: reads only data and the constants above
// Nodes and their fields come from the edge rows, in order of first appearance
const nodes: Array<{ id: string; group: string }> = [];
const seenNodes = new Set<string>();
for (const row of data) {
  for (const [idKey, groupKey] of [
    [SOURCE, SOURCE_GROUP],
    [TARGET, TARGET_GROUP],
  ]) {
    const id = String(row[idKey]);
    if (!seenNodes.has(id)) {
      seenNodes.add(id);
      nodes.push({ id, group: String(row[groupKey]) });
    }
  }
}

const groups: string[] = [];
for (const node of nodes) {
  if (!groups.includes(node.group)) groups.push(node.group);
}

interface ForceNode {
  id: string;
  groupIndex: number;
  groupName: string;
  isHub: boolean;
  withinIndex: number;
  degree: number;
  radius: number;
  x: number;
  y: number;
}

const nodeIndexById = new Map<string, number>();
const layoutNodes: ForceNode[] = [];
const groupCounts = new Array<number>(groups.length).fill(0);

for (const { id, group: grp } of nodes) {
  const groupIndex = groups.indexOf(grp);
  const withinIndex = groupCounts[groupIndex];
  groupCounts[groupIndex] += 1;
  nodeIndexById.set(id, layoutNodes.length);
  layoutNodes.push({
    id,
    groupIndex,
    groupName: grp,
    isHub: false,
    withinIndex,
    degree: 0,
    radius: MIN_NODE_R,
    x: 0,
    y: 0,
  });
}

interface ForceEdge {
  sourceIdx: number;
  targetIdx: number;
  weight: number;
  wRatio: number;
  isBridge: boolean;
}

const edges: ForceEdge[] = [];
for (const row of data) {
  const a = nodeIndexById.get(String(row[SOURCE]))!;
  const b = nodeIndexById.get(String(row[TARGET]))!;
  const weight = Number(row[WEIGHT]);
  const isBridge = layoutNodes[a].groupIndex !== layoutNodes[b].groupIndex;
  edges.push({ sourceIdx: a, targetIdx: b, weight, wRatio: 0, isBridge });
  layoutNodes[a].degree += 1;
  layoutNodes[b].degree += 1;
}

const minW = Math.min(...edges.map((e) => e.weight));
const maxW = Math.max(...edges.map((e) => e.weight));
const wSpan = maxW - minW || 1;
for (const edge of edges) {
  edge.wRatio = (edge.weight - minW) / wSpan;
}

// Every researcher whose link count equals the highest in their field is a hub (ties included)
const groupMaxDegree = groups.map((_, g) =>
  Math.max(...layoutNodes.filter((n) => n.groupIndex === g).map((n) => n.degree)),
);
for (const node of layoutNodes) {
  node.isHub = node.degree === groupMaxDegree[node.groupIndex];
}

const maxDegree = Math.max(...layoutNodes.map((n) => n.degree));
for (const node of layoutNodes) {
  node.radius = MIN_NODE_R + (node.degree / maxDegree) * MAX_NODE_R_SPAN;
}

let lcgState = 104729;
const ringRadius = SIM_AREA_SPAN * RING_RADIUS_SHARE;
const subringRadius = SIM_AREA_SPAN * SUBRING_RADIUS_SHARE;
const jitterSpan = SIM_AREA_SPAN * JITTER_SHARE;

for (const node of layoutNodes) {
  const groupAngle = (node.groupIndex / groups.length) * Math.PI * 2;
  const centerX = Math.cos(groupAngle) * ringRadius;
  const centerY = Math.sin(groupAngle) * ringRadius;
  const groupCount = groupCounts[node.groupIndex];
  const withinAngle = (node.withinIndex / groupCount) * Math.PI * 2;
  lcgState = (lcgState * 1664525 + 1013904223) % 4294967296;
  const jx = (lcgState / 4294967296 - 0.5) * jitterSpan;
  lcgState = (lcgState * 1664525 + 1013904223) % 4294967296;
  const jy = (lcgState / 4294967296 - 0.5) * jitterSpan;
  node.x = centerX + Math.cos(withinAngle) * subringRadius + jx;
  node.y = centerY + Math.sin(withinAngle) * subringRadius + jy;
}

const idealDistance = Math.sqrt((SIM_AREA_SPAN * SIM_AREA_SPAN) / layoutNodes.length);
let temperature = SIM_AREA_SPAN * INITIAL_TEMP_SHARE;
const cooling = temperature / ITERATIONS;

for (let iter = 0; iter < ITERATIONS; iter += 1) {
  const dispX = new Array<number>(layoutNodes.length).fill(0);
  const dispY = new Array<number>(layoutNodes.length).fill(0);

  for (let i = 0; i < layoutNodes.length; i += 1) {
    for (let j = i + 1; j < layoutNodes.length; j += 1) {
      const dx = layoutNodes[i].x - layoutNodes[j].x;
      const dy = layoutNodes[i].y - layoutNodes[j].y;
      const dist = Math.sqrt(dx * dx + dy * dy) || 0.01;
      const force = (idealDistance * idealDistance) / dist;
      const fx = (dx / dist) * force;
      const fy = (dy / dist) * force;
      dispX[i] += fx;
      dispY[i] += fy;
      dispX[j] -= fx;
      dispY[j] -= fy;
    }
  }

  for (const edge of edges) {
    const a = edge.sourceIdx;
    const b = edge.targetIdx;
    const dx = layoutNodes[a].x - layoutNodes[b].x;
    const dy = layoutNodes[a].y - layoutNodes[b].y;
    const dist = Math.sqrt(dx * dx + dy * dy) || 0.01;
    const force = ((dist * dist) / idealDistance) * (0.6 + edge.wRatio * 0.6);
    const fx = (dx / dist) * force;
    const fy = (dy / dist) * force;
    dispX[a] -= fx;
    dispY[a] -= fy;
    dispX[b] += fx;
    dispY[b] += fy;
  }

  for (let i = 0; i < layoutNodes.length; i += 1) {
    dispX[i] -= layoutNodes[i].x * GRAVITY_FACTOR;
    dispY[i] -= layoutNodes[i].y * GRAVITY_FACTOR;
    const dist = Math.sqrt(dispX[i] * dispX[i] + dispY[i] * dispY[i]) || 0.01;
    const capped = Math.min(dist, temperature);
    layoutNodes[i].x += (dispX[i] / dist) * capped;
    layoutNodes[i].y += (dispY[i] / dist) * capped;
  }

  temperature = Math.max(temperature - cooling, 1);
}

// A force layout has no meaningful orientation: rotate it to the angle that
// lets it fill the drawing area best, then fit the domain to the pixel aspect
const plotW = window.ANYPLOT_SIZE.width - CHART_MARGIN * 2;
const plotH = window.ANYPLOT_SIZE.height - TITLE_H - LEGEND_H - CAPTION_H - CHART_MARGIN * 2;
const fitW = plotW - PAD_X_PX * 2;
const fitH = plotH - PAD_Y_PX * 2;

let bestAngle = 0;
let bestScale = 0;
for (let step = 0; step < ROTATION_STEPS; step += 1) {
  const angle = (step / ROTATION_STEPS) * Math.PI;
  const cos = Math.cos(angle);
  const sin = Math.sin(angle);
  const rx = layoutNodes.map((n) => n.x * cos - n.y * sin);
  const ry = layoutNodes.map((n) => n.x * sin + n.y * cos);
  const scale = Math.min(
    fitW / (Math.max(...rx) - Math.min(...rx)),
    fitH / (Math.max(...ry) - Math.min(...ry)),
  );
  if (scale > bestScale) {
    bestScale = scale;
    bestAngle = angle;
  }
}

for (const node of layoutNodes) {
  const x = node.x * Math.cos(bestAngle) - node.y * Math.sin(bestAngle);
  const y = node.x * Math.sin(bestAngle) + node.y * Math.cos(bestAngle);
  node.x = x;
  node.y = y;
}

const xs = layoutNodes.map((n) => n.x);
const ys = layoutNodes.map((n) => n.y);
const xMid = (Math.min(...xs) + Math.max(...xs)) / 2;
const yMid = (Math.min(...ys) + Math.max(...ys)) / 2;
const halfSpanX = plotW / 2 / bestScale;
const halfSpanY = plotH / 2 / bestScale;
const domain = {
  xMin: xMid - halfSpanX,
  xMax: xMid + halfSpanX,
  yMin: yMid - halfSpanY,
  yMax: yMid + halfSpanY,
};

function ForceEdgesOverlay() {
  const xScale = useXScale();
  const yScale = useYScale();
  return (
    <g data-drawing-container>
      {edges.map((edge, i) => (
        <line
          key={`edge-${i}`}
          x1={xScale(layoutNodes[edge.sourceIdx].x)}
          y1={yScale(layoutNodes[edge.sourceIdx].y)}
          x2={xScale(layoutNodes[edge.targetIdx].x)}
          y2={yScale(layoutNodes[edge.targetIdx].y)}
          stroke={t.inkSoft}
          strokeOpacity={edge.isBridge ? 0.32 : 0.42}
          strokeWidth={1.1 + edge.wRatio * 2.2}
          strokeDasharray={edge.isBridge ? "5,4" : undefined}
        />
      ))}
    </g>
  );
}

function HubLabelsOverlay() {
  const xScale = useXScale();
  const yScale = useYScale();
  const [hovered, setHovered] = React.useState<number | null>(null);

  const px = layoutNodes.map((n) => ({ x: Number(xScale(n.x)), y: Number(yScale(n.y)) }));
  const [xLo, xHi] = (xScale.range() as number[]).slice().sort((p, q) => p - q);
  const [yLo, yHi] = (yScale.range() as number[]).slice().sort((p, q) => p - q);

  // Place each hub name right beside its node at the angle where it touches the fewest edges, nodes and names
  const placed: Array<{ x0: number; y0: number; x1: number; y1: number }> = [];
  const labels = layoutNodes
    .map((node, i) => ({ node, i }))
    .filter(({ node }) => node.isHub)
    .map(({ node, i }) => {
      const w = node.id.length * 8.6 + 6;
      const h = 20;
      let best = { cost: Infinity, x0: 0, y0: 0 };
      for (let k = 0; k < LABEL_ANGLES; k += 1) {
        const theta = (k / LABEL_ANGLES) * Math.PI * 2;
        for (const gap of [LABEL_GAP, LABEL_GAP + 10, LABEL_GAP + 22]) {
          const dist = node.radius + HUB_HALO_OFFSET + gap;
          const ax = px[i].x + Math.cos(theta) * dist;
          const ay = px[i].y + Math.sin(theta) * dist;
          const cx = ax + Math.cos(theta) * (w / 2);
          const cy = ay + Math.sin(theta) * (h / 2);
          const r = { x0: cx - w / 2, y0: cy - h / 2, x1: cx + w / 2, y1: cy + h / 2 };
          let cost = gap;
          if (r.x0 < xLo || r.x1 > xHi || r.y0 < yLo || r.y1 > yHi) cost += 1000;
          layoutNodes.forEach((other, j) => {
            const nx = Math.max(r.x0, Math.min(px[j].x, r.x1));
            const ny = Math.max(r.y0, Math.min(px[j].y, r.y1));
            const pad = other.radius + (other.isHub ? HUB_HALO_OFFSET : 0) + 2;
            if (j !== i && Math.hypot(nx - px[j].x, ny - px[j].y) < pad) cost += 500;
          });
          for (const edge of edges) {
            const p = px[edge.sourceIdx];
            const q = px[edge.targetIdx];
            const steps = Math.ceil(Math.hypot(q.x - p.x, q.y - p.y) / 3);
            for (let s = 0; s <= steps; s += 1) {
              const ex = p.x + ((q.x - p.x) * s) / steps;
              const ey = p.y + ((q.y - p.y) * s) / steps;
              if (ex > r.x0 - 3 && ex < r.x1 + 3 && ey > r.y0 - 3 && ey < r.y1 + 3) cost += 20;
            }
          }
          for (const o of placed) {
            if (r.x0 < o.x1 + 4 && r.x1 > o.x0 - 4 && r.y0 < o.y1 + 4 && r.y1 > o.y0 - 4) cost += 800;
          }
          if (cost < best.cost) best = { cost, x0: r.x0, y0: r.y0 };
        }
      }
      placed.push({ x0: best.x0, y0: best.y0, x1: best.x0 + w, y1: best.y0 + h });
      return { node, i, x: best.x0 + w / 2, y: best.y0 + h / 2 };
    });

  const tip = hovered === null ? null : layoutNodes[hovered];
  const tipLines = tip ? [tip.id, `${tip.groupName} · ${tip.degree} links`] : [];
  const tipW = tip ? Math.max(...tipLines.map((l) => l.length)) * 8.4 + 24 : 0;
  const tipH = 52;
  const tipX = tip ? Math.max(xLo, Math.min(px[hovered!].x + tip.radius + 10, xHi - tipW)) : 0;
  const tipY = tip ? Math.max(yLo, Math.min(px[hovered!].y - tipH / 2, yHi - tipH)) : 0;

  return (
    <g data-drawing-container>
      {layoutNodes.map((node, i) =>
        node.isHub ? (
          <circle
            key={`halo-${node.id}`}
            cx={px[i].x}
            cy={px[i].y}
            r={node.radius + HUB_HALO_OFFSET}
            fill={t.palette[node.groupIndex]}
            opacity={0.2}
          />
        ) : null,
      )}
      {labels.map(({ node, x, y }) => (
        <text
          key={`label-${node.id}`}
          x={x}
          y={y}
          textAnchor="middle"
          dominantBaseline="central"
          fontSize={15}
          fontWeight={600}
          fill={t.ink}
          stroke={t.pageBg}
          strokeWidth={3}
          paintOrder="stroke"
        >
          {node.id}
        </text>
      ))}
      {layoutNodes.map((node, i) => (
        <circle
          key={`hit-${node.id}`}
          cx={px[i].x}
          cy={px[i].y}
          r={node.radius + 2}
          fill="transparent"
          style={{ pointerEvents: "all", cursor: "pointer" }}
          onPointerEnter={() => setHovered(i)}
          onPointerLeave={() => setHovered(null)}
        />
      ))}
      {tip && (
        <g style={{ pointerEvents: "none" }}>
          <rect x={tipX} y={tipY} width={tipW} height={tipH} rx={6} fill={t.elevatedBg} stroke={t.inkSoft} strokeOpacity={0.5} />
          <text x={tipX + 12} y={tipY + 20} fontSize={15} fontWeight={600} fill={t.ink}>
            {tipLines[0]}
          </text>
          <text x={tipX + 12} y={tipY + 40} fontSize={14} fill={t.inkSoft}>
            {tipLines[1]}
          </text>
        </g>
      )}
    </g>
  );
}

export default function Chart() {
  const { width, height } = window.ANYPLOT_SIZE;
  const chartHeight = height - TITLE_H - LEGEND_H - CAPTION_H;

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
          height: `${TITLE_H}px`,
          lineHeight: `${TITLE_H}px`,
          fontSize: `${TITLE_FONT_SIZE}px`,
          fontWeight: 600,
          color: t.ink,
          paddingLeft: "16px",
        }}
      >
        {TITLE}
      </div>
      <div
        style={{
          height: LEGEND_H,
          display: "flex",
          alignItems: "center",
          gap: "20px",
          flexWrap: "wrap",
          paddingLeft: "16px",
        }}
      >
        {groups.map((groupName, i) => (
          <div key={groupName} style={{ display: "flex", alignItems: "center", gap: "7px" }}>
            <span
              style={{
                width: "12px",
                height: "12px",
                borderRadius: "50%",
                backgroundColor: t.palette[i],
                display: "inline-block",
              }}
            />
            <span style={{ fontSize: "14px", color: t.inkSoft }}>{groupName}</span>
          </div>
        ))}
      </div>
      <ChartsContainer
        width={width}
        height={chartHeight}
        series={layoutNodes.map((node) => ({
          type: "scatter" as const,
          id: node.id,
          label: node.id,
          color: t.palette[node.groupIndex],
          markerSize: node.radius,
          data: [{ x: node.x, y: node.y, id: node.id }],
        }))}
        margin={{ top: CHART_MARGIN, bottom: CHART_MARGIN, left: CHART_MARGIN, right: CHART_MARGIN }}
        xAxis={[{ id: "x", scaleType: "linear", min: domain.xMin, max: domain.xMax, position: "none" }]}
        yAxis={[{ id: "y", scaleType: "linear", min: domain.yMin, max: domain.yMax, position: "none" }]}
        skipAnimation
      >
        <ForceEdgesOverlay />
        <ScatterPlot />
        <HubLabelsOverlay />
      </ChartsContainer>
      <div
        style={{
          height: CAPTION_H,
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          fontSize: 15,
          color: t.inkSoft,
        }}
      >
        {`Node size = number of links · Halo & name = most links in a research field · Edge width = ${WEIGHT} · Dashed = cross-field link`}
      </div>
    </div>
  );
}
