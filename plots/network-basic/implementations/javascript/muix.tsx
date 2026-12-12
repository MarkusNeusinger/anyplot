// anyplot.ai
// network-basic: Basic Network Graph
// Library: muix 9.18.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-12
//# anyplot-orientation: square

import { ChartsDataProvider } from "@mui/x-charts/ChartsDataProvider";
import { ChartsWrapper } from "@mui/x-charts/ChartsWrapper";
import { ChartsSurface } from "@mui/x-charts/ChartsSurface";
import { ChartsLegend } from "@mui/x-charts/ChartsLegend";
import { ScatterPlot } from "@mui/x-charts/ScatterChart";
import { LinePlot } from "@mui/x-charts/LineChart";
import { useXScale, useYScale } from "@mui/x-charts/hooks";

const t = window.ANYPLOT_TOKENS;

// Constants
const TITLE = "network-basic · javascript · muix · anyplot.ai";
const FONT = "Inter, system-ui, -apple-system, sans-serif";
const TITLE_H = 60;
const CAPTION_H = 34;
const SPRING_K = 0.32;
const ITERATIONS = 300;
const INITIAL_TEMP = 0.06;
const GRAVITY = 0.01;
const DOMAIN_PAD_RATIO = 1.32;
const BASE_RADIUS = 7;
const RADIUS_PER_DEGREE = 2.8;
const LABEL_SIZE = 18;
const LABEL_GAP = 8;

// Columns: set these to your data's column names
const PERSON_A = "Person A"; // role: source
const GROUP_A = "Circle A"; // role: source_group
const PERSON_B = "Person B"; // role: target
const GROUP_B = "Circle B"; // role: target_group

// Data: replace this block with your own records, one row per tie
const data: Array<Record<string, string>> = [
  { [PERSON_A]: "Maya", [GROUP_A]: "Family", [PERSON_B]: "Noah", [GROUP_B]: "Family" },
  { [PERSON_A]: "Maya", [GROUP_A]: "Family", [PERSON_B]: "Priya", [GROUP_B]: "Family" },
  { [PERSON_A]: "Maya", [GROUP_A]: "Family", [PERSON_B]: "Ethan", [GROUP_B]: "Family" },
  { [PERSON_A]: "Maya", [GROUP_A]: "Family", [PERSON_B]: "Sofia", [GROUP_B]: "Family" },
  { [PERSON_A]: "Priya", [GROUP_A]: "Family", [PERSON_B]: "Ethan", [GROUP_B]: "Family" },
  { [PERSON_A]: "Maya", [GROUP_A]: "Family", [PERSON_B]: "Liam", [GROUP_B]: "College" },
  { [PERSON_A]: "Maya", [GROUP_A]: "Family", [PERSON_B]: "Omar", [GROUP_B]: "Work" },
  { [PERSON_A]: "Maya", [GROUP_A]: "Family", [PERSON_B]: "Ruby", [GROUP_B]: "Neighbors" },
  { [PERSON_A]: "Liam", [GROUP_A]: "College", [PERSON_B]: "Aisha", [GROUP_B]: "College" },
  { [PERSON_A]: "Liam", [GROUP_A]: "College", [PERSON_B]: "Kenji", [GROUP_B]: "College" },
  { [PERSON_A]: "Liam", [GROUP_A]: "College", [PERSON_B]: "Grace", [GROUP_B]: "College" },
  { [PERSON_A]: "Liam", [GROUP_A]: "College", [PERSON_B]: "Diego", [GROUP_B]: "College" },
  { [PERSON_A]: "Kenji", [GROUP_A]: "College", [PERSON_B]: "Grace", [GROUP_B]: "College" },
  { [PERSON_A]: "Omar", [GROUP_A]: "Work", [PERSON_B]: "Isla", [GROUP_B]: "Work" },
  { [PERSON_A]: "Omar", [GROUP_A]: "Work", [PERSON_B]: "Victor", [GROUP_B]: "Work" },
  { [PERSON_A]: "Omar", [GROUP_A]: "Work", [PERSON_B]: "Nadia", [GROUP_B]: "Work" },
  { [PERSON_A]: "Omar", [GROUP_A]: "Work", [PERSON_B]: "Felix", [GROUP_B]: "Work" },
  { [PERSON_A]: "Victor", [GROUP_A]: "Work", [PERSON_B]: "Nadia", [GROUP_B]: "Work" },
  { [PERSON_A]: "Ruby", [GROUP_A]: "Neighbors", [PERSON_B]: "Hassan", [GROUP_B]: "Neighbors" },
  { [PERSON_A]: "Ruby", [GROUP_A]: "Neighbors", [PERSON_B]: "Chloe", [GROUP_B]: "Neighbors" },
  { [PERSON_A]: "Ruby", [GROUP_A]: "Neighbors", [PERSON_B]: "Marcus", [GROUP_B]: "Neighbors" },
  { [PERSON_A]: "Ruby", [GROUP_A]: "Neighbors", [PERSON_B]: "Elena", [GROUP_B]: "Neighbors" },
  { [PERSON_A]: "Chloe", [GROUP_A]: "Neighbors", [PERSON_B]: "Marcus", [GROUP_B]: "Neighbors" },
  { [PERSON_A]: "Victor", [GROUP_A]: "Work", [PERSON_B]: "Hassan", [GROUP_B]: "Neighbors" },
];

// Plot: reads only data and the constants above
const nodeNames: string[] = [];
const nodeGroupByName = new Map<string, string>();
const groups: string[] = [];

for (let i = 0; i < data.length; i++) {
  const ends = [
    [String(data[i][PERSON_A]), String(data[i][GROUP_A])],
    [String(data[i][PERSON_B]), String(data[i][GROUP_B])],
  ];
  for (const [name, grp] of ends) {
    if (!nodeGroupByName.has(name)) {
      nodeNames.push(name);
      nodeGroupByName.set(name, grp);
    }
    if (!groups.includes(grp)) groups.push(grp);
  }
}

const groupColors = new Map<string, string>();
for (let i = 0; i < groups.length; i++) {
  groupColors.set(groups[i], t.palette[i]);
}

const nodeIndexByName = new Map<string, number>();
for (let i = 0; i < nodeNames.length; i++) {
  nodeIndexByName.set(nodeNames[i], i);
}

const edgePairs: Array<[number, number]> = [];
const degrees = nodeNames.map(() => 0);
for (let i = 0; i < data.length; i++) {
  const a = Number(nodeIndexByName.get(String(data[i][PERSON_A])));
  const b = Number(nodeIndexByName.get(String(data[i][PERSON_B])));
  edgePairs.push([a, b]);
  degrees[a] += 1;
  degrees[b] += 1;
}

const layoutPositions: Array<{ x: number; y: number }> = [];
for (let i = 0; i < nodeNames.length; i++) {
  const name = nodeNames[i];
  const grp = String(nodeGroupByName.get(name));
  const grpIdx = groups.indexOf(grp);
  const grpAngle = (2 * Math.PI * grpIdx) / groups.length;
  const members = nodeNames.filter((n) => nodeGroupByName.get(n) === grp);
  const localIdx = members.indexOf(name);
  const localAngle = (2 * Math.PI * localIdx) / members.length;
  layoutPositions.push({
    x: Math.cos(grpAngle) * 0.6 + Math.cos(localAngle) * 0.18,
    y: Math.sin(grpAngle) * 0.6 + Math.sin(localAngle) * 0.18,
  });
}

const nodeCount = nodeNames.length;
const cooling = INITIAL_TEMP / ITERATIONS;
let temperature = INITIAL_TEMP;

for (let iter = 0; iter < ITERATIONS; iter++) {
  const disp = layoutPositions.map(() => ({ x: 0, y: 0 }));

  for (let i = 0; i < nodeCount; i++) {
    for (let j = i + 1; j < nodeCount; j++) {
      const dx = layoutPositions[i].x - layoutPositions[j].x;
      const dy = layoutPositions[i].y - layoutPositions[j].y;
      const dist = Math.sqrt(dx * dx + dy * dy) || 0.001;
      const force = (SPRING_K * SPRING_K) / dist;
      const fx = (dx / dist) * force;
      const fy = (dy / dist) * force;
      disp[i].x += fx;
      disp[i].y += fy;
      disp[j].x -= fx;
      disp[j].y -= fy;
    }
  }

  for (let e = 0; e < edgePairs.length; e++) {
    const [a, b] = edgePairs[e];
    const dx = layoutPositions[a].x - layoutPositions[b].x;
    const dy = layoutPositions[a].y - layoutPositions[b].y;
    const dist = Math.sqrt(dx * dx + dy * dy) || 0.001;
    const force = (dist * dist) / SPRING_K;
    const fx = (dx / dist) * force;
    const fy = (dy / dist) * force;
    disp[a].x -= fx;
    disp[a].y -= fy;
    disp[b].x += fx;
    disp[b].y += fy;
  }

  for (let i = 0; i < nodeCount; i++) {
    disp[i].x -= layoutPositions[i].x * GRAVITY;
    disp[i].y -= layoutPositions[i].y * GRAVITY;
    const dist = Math.sqrt(disp[i].x ** 2 + disp[i].y ** 2) || 0.001;
    const move = Math.min(dist, temperature);
    layoutPositions[i].x += (disp[i].x / dist) * move;
    layoutPositions[i].y += (disp[i].y / dist) * move;
  }
  temperature -= cooling;
}

const xs = layoutPositions.map((p) => p.x);
const ys = layoutPositions.map((p) => p.y);
const centerX = (Math.min(...xs) + Math.max(...xs)) / 2;
const centerY = (Math.min(...ys) + Math.max(...ys)) / 2;
const halfExtent =
  (Math.max(Math.max(...xs) - Math.min(...xs), Math.max(...ys) - Math.min(...ys)) / 2) *
  DOMAIN_PAD_RATIO;
const xAxisMin = centerX - halfExtent;
const xAxisMax = centerX + halfExtent;
const yAxisMin = centerY - halfExtent;
const yAxisMax = centerY + halfExtent;

// Each edge is a two-point line series on a shared x axis whose data are the node x values;
// connectNulls joins its two endpoints. Each node is a scatter series sized by its degree.
const axisX = [...new Set(layoutPositions.map((p) => p.x))].sort((a, b) => a - b);
const radii = degrees.map((d) => BASE_RADIUS + d * RADIUS_PER_DEGREE);
const firstOfGroup = new Set(groups.map((g) => nodeNames.find((n) => nodeGroupByName.get(n) === g)));

const edgeSeries = edgePairs.map(([a, b], i) => {
  const values: Array<number | null> = axisX.map(() => null);
  values[axisX.indexOf(layoutPositions[a].x)] = layoutPositions[a].y;
  values[axisX.indexOf(layoutPositions[b].x)] = layoutPositions[b].y;
  return {
    type: "line" as const,
    id: `edge-${i}`,
    data: values,
    connectNulls: true,
    curve: "linear" as const,
    showMark: false,
    disableHighlight: true,
    color: t.inkSoft,
  };
});

const nodeSeries = nodeNames.map((name, i) => ({
  type: "scatter" as const,
  id: `node-${name}`,
  label: firstOfGroup.has(name) ? String(nodeGroupByName.get(name)) : undefined,
  data: [{ x: layoutPositions[i].x, y: layoutPositions[i].y, id: name }],
  markerSize: radii[i],
  color: String(groupColors.get(String(nodeGroupByName.get(name)))),
}));

function NodeLabels() {
  const xScale = useXScale();
  const yScale = useYScale();
  const screenPos = layoutPositions.map((p) => ({
    x: Number(xScale(p.x)),
    y: Number(yScale(p.y)),
  }));

  return (
    <g fontFamily={FONT}>
      {nodeNames.map((label, i) => {
        const { x: cx, y: cy } = screenPos[i];
        const r = radii[i];

        const edgeAngles: number[] = [];
        for (let e = 0; e < edgePairs.length; e++) {
          const [a, b] = edgePairs[e];
          if (a === i) edgeAngles.push(Math.atan2(screenPos[b].y - cy, screenPos[b].x - cx));
          else if (b === i) edgeAngles.push(Math.atan2(screenPos[a].y - cy, screenPos[a].x - cx));
        }

        let labelAngle = Math.PI / 2;
        if (edgeAngles.length > 0) {
          edgeAngles.sort((a, b) => a - b);
          let bestGap = -1;
          for (let k = 0; k < edgeAngles.length; k++) {
            const start = edgeAngles[k];
            const end =
              edgeAngles[(k + 1) % edgeAngles.length] +
              (k === edgeAngles.length - 1 ? 2 * Math.PI : 0);
            const gap = end - start;
            if (gap > bestGap) {
              bestGap = gap;
              labelAngle = start + gap / 2;
            }
          }
        }

        // Anchor the text on the side facing the node so the label grows away from it
        const cosA = Math.cos(labelAngle);
        const sinA = Math.sin(labelAngle);
        const anchor = cosA > 0.3 ? "start" : cosA < -0.3 ? "end" : "middle";
        const labelDist = r + LABEL_GAP;
        const lx = cx + cosA * labelDist;
        const ly = cy + sinA * (labelDist + LABEL_SIZE * 0.55);

        return (
          <g key={label}>
            <text
              x={lx}
              y={ly}
              fontSize={LABEL_SIZE}
              fontWeight={500}
              fill={t.ink}
              textAnchor={anchor}
              dominantBaseline="middle"
              stroke={t.pageBg}
              strokeWidth={3.5}
              paintOrder="stroke"
            >
              {label}
            </text>
          </g>
        );
      })}
    </g>
  );
}

export default function Chart() {
  const W = window.ANYPLOT_SIZE.width;
  const H = window.ANYPLOT_SIZE.height;
  const chartH = H - TITLE_H - CAPTION_H;

  return (
    <div
      style={{
        width: W,
        height: H,
        backgroundColor: t.pageBg,
        fontFamily: FONT,
        display: "flex",
        flexDirection: "column",
      }}
    >
      <div
        style={{
          height: TITLE_H,
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          fontSize: 22,
          fontWeight: 600,
          color: t.ink,
        }}
      >
        {TITLE}
      </div>
      <ChartsDataProvider
        width={W}
        height={chartH}
        skipAnimation
        series={[...edgeSeries, ...nodeSeries]}
        margin={{ top: 16, right: 24, bottom: 16, left: 24 }}
        xAxis={[
          { data: axisX, position: "none", min: xAxisMin, max: xAxisMax, scaleType: "linear" },
        ]}
        yAxis={[{ position: "none", min: yAxisMin, max: yAxisMax, scaleType: "linear" }]}
      >
        <ChartsWrapper
          legendPosition={{ horizontal: "start", vertical: "top" }}
          legendDirection="vertical"
        >
          <ChartsLegend slotProps={{ legend: { sx: { fontSize: LABEL_SIZE } } }} />
          <ChartsSurface
            sx={{
              "& .MuiLineChart-line": { strokeWidth: 1.6, strokeOpacity: 0.42 },
              "& .MuiScatterChart-marker": { stroke: t.pageBg, strokeWidth: 2.2 },
            }}
          >
            <LinePlot skipAnimation />
            <ScatterPlot />
            <NodeLabels />
          </ChartsSurface>
        </ChartsWrapper>
      </ChartsDataProvider>
      <div
        style={{
          height: CAPTION_H,
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          fontSize: 16,
          color: t.inkSoft,
        }}
      >
        {`Fruchterman–Reingold force-directed layout · Node color = social circle · Node size = degree`}
      </div>
    </div>
  );
}
