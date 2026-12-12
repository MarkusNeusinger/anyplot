// anyplot.ai
// network-directed: Directed Network Graph
// Library: muix 9.18.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-12

import { ChartsContainer } from "@mui/x-charts/ChartsContainer";
import { LinePlot } from "@mui/x-charts/LineChart";
import { useDrawingArea } from "@mui/x-charts/hooks";

const t = window.ANYPLOT_TOKENS;

// Constants
const TITLE = "network-directed · javascript · muix · anyplot.ai";
const TITLE_HEIGHT = 64;
const MARGIN = { top: 28, right: 260, bottom: 32, left: 44 };
const NODE_HALF_HEIGHT = 21;
const NODE_PAD_X = 16;
const CHAR_WIDTH = 8.6;
const LABEL_SIZE = 15;
const END_GAP = 6;
const CURVE_STEPS = 24;
const PAD_X_SHARE = 0.14;
const PAD_Y_SHARE = 0.25;
const WIDTH_PER_CALL = 1.6;
const LAYER_TITLE = "Architecture layer";

// Columns: set these to your data's column names
const SOURCE = "Importer module"; // role: source
const TARGET = "Imported module"; // role: target
const WEIGHT = "Import calls"; // role: weight
const SOURCE_LAYER = "Importer layer"; // role: source_group
const TARGET_LAYER = "Imported layer"; // role: target_group

// Data: replace this block with your own records, one object per edge
const F = "Foundation";
const C = "Core Services";
const D = "Domain Logic";
const A = "API Layer";
const U = "UI & Apps";
const edgeRows: Array<[string, string, number, string, string]> = [
  ["config", "utils", 2, F, F],
  ["logger", "utils", 3, C, F],
  ["auth", "utils", 2, C, F],
  ["cache", "utils", 2, C, F],
  ["orders", "auth", 2, D, C],
  ["billing", "orders", 1, D, D],
  ["inventory", "cache", 2, D, C],
  ["rest-api", "orders", 3, A, D],
  ["graphql-api", "orders", 3, A, D],
  ["web-app", "rest-api", 3, U, A],
  ["mobile-app", "graphql-api", 2, U, A],
  ["admin-panel", "rest-api", 2, U, A],
  ["auth", "config", 1, C, F],
  ["orders", "logger", 3, D, C],
  ["orders", "cache", 2, D, C],
  ["inventory", "logger", 2, D, C],
  ["billing", "auth", 2, D, C],
  ["rest-api", "inventory", 2, A, D],
  ["rest-api", "billing", 2, A, D],
  ["graphql-api", "billing", 1, A, D],
  ["web-app", "graphql-api", 2, U, A],
  ["admin-panel", "inventory", 1, U, D],
  ["config", "auth", 1, F, C],
];
const data: Array<Record<string, string | number>> = edgeRows.map(([s, t2, w, sg, tg]) => ({
  [SOURCE]: s,
  [TARGET]: t2,
  [WEIGHT]: w,
  [SOURCE_LAYER]: sg,
  [TARGET_LAYER]: tg,
}));

// Plot: reads only data and the constants above
interface ModuleNode {
  id: string;
  layer: string;
  depth: number;
  x: number;
  y: number;
  halfWidth: number;
}

// Nodes and their layer, in order of first appearance (target before source within a row)
const moduleLayer = new Map<string, string>();
for (let i = 0; i < data.length; i++) {
  const row = data[i];
  if (!moduleLayer.has(String(row[TARGET]))) moduleLayer.set(String(row[TARGET]), String(row[TARGET_LAYER]));
  if (!moduleLayer.has(String(row[SOURCE]))) moduleLayer.set(String(row[SOURCE]), String(row[SOURCE_LAYER]));
}

const layerNames = [...new Set(moduleLayer.values())];

const rawModules = [...moduleLayer].map(([id, layer]) => ({ id, layer, depth: layerNames.indexOf(layer) }));

const flagColor = t.palette[4];
const layerPalette = t.palette.filter((_: string, i: number) => i !== 4);
const layerColors = new Map<string, string>();
for (let i = 0; i < layerNames.length; i++) {
  layerColors.set(layerNames[i], layerPalette[i % layerPalette.length]);
}

const depthCounts = new Map<number, number>();
for (let i = 0; i < rawModules.length; i++) {
  const d = rawModules[i].depth;
  depthCounts.set(d, (depthCounts.get(d) ?? 0) + 1);
}

const depthSeen = new Map<number, number>();
const layoutNodes: ModuleNode[] = [];
const nodeById = new Map<string, ModuleNode>();

for (let i = 0; i < rawModules.length; i++) {
  const m = rawModules[i];
  const seen = depthSeen.get(m.depth) ?? 0;
  depthSeen.set(m.depth, seen + 1);
  const count = Number(depthCounts.get(m.depth));
  const node: ModuleNode = {
    id: m.id,
    layer: m.layer,
    depth: m.depth,
    x: m.depth,
    y: seen - (count - 1) / 2,
    halfWidth: (m.id.length * CHAR_WIDTH) / 2 + NODE_PAD_X,
  };
  layoutNodes.push(node);
  nodeById.set(node.id, node);
}

const edgeKeys = new Set<string>();
for (let i = 0; i < data.length; i++) {
  edgeKeys.add(`${data[i][SOURCE]}>${data[i][TARGET]}`);
}

const edges = data.map((row) => {
  const source = String(row[SOURCE]);
  const target = String(row[TARGET]);
  const weight = Number(row[WEIGHT]);
  const srcNode = nodeById.get(source)!;
  const tgtNode = nodeById.get(target)!;
  const bidirectional = edgeKeys.has(`${target}>${source}`);
  const flagged = srcNode.depth < tgtNode.depth;
  return { source, target, weight, bidirectional, flagged };
});

const weightLevels = [...new Set(edges.map((e) => e.weight))].sort((a, b) => a - b);

// Pixel space of the drawing area: the axes below run over these units, so series values are pixels
const { width: CANVAS_W, height: CANVAS_H } = window.ANYPLOT_SIZE;
const drawW = CANVAS_W - MARGIN.left - MARGIN.right;
const drawH = CANVAS_H - TITLE_HEIGHT - MARGIN.top - MARGIN.bottom;

const xs = layoutNodes.map((n) => n.x);
const ys = layoutNodes.map((n) => n.y);
const minX = Math.min(...xs);
const maxX = Math.max(...xs);
const minY = Math.min(...ys);
const maxY = Math.max(...ys);
const xPad = (maxX - minX) * PAD_X_SHARE;
const yPad = (maxY - minY) * PAD_Y_SHARE;
const toPx = (n: ModuleNode): [number, number] => [
  ((n.x - (minX - xPad)) / (maxX + xPad - (minX - xPad))) * drawW,
  drawH - ((n.y - (minY - yPad)) / (maxY + yPad - (minY - yPad))) * drawH,
];

// Each edge is one line series: its path in pixel space, ending at the target box border
const edgeLines = edges.map((e, i) => {
  const [x1, y1] = toPx(nodeById.get(e.source)!);
  const d = nodeById.get(e.target)!;
  const [x2, y2] = toPx(d);
  let ctrl: [number, number] | null = null;
  let tdx = x2 - x1;
  let tdy = y2 - y1;
  if (e.bidirectional) {
    const s = nodeById.get(e.source)!;
    const canonFrom = toPx(e.source < e.target ? s : d);
    const canonTo = toPx(e.source < e.target ? d : s);
    const cdx = canonTo[0] - canonFrom[0];
    const cdy = canonTo[1] - canonFrom[1];
    const cdist = Math.hypot(cdx, cdy);
    const sign = e.source < e.target ? 1 : -1;
    const bow = Math.max(55, cdist * 0.4) * sign;
    ctrl = [(x1 + x2) / 2 + (-cdy / cdist) * bow, (y1 + y2) / 2 + (cdx / cdist) * bow];
    tdx = x2 - ctrl[0];
    tdy = y2 - ctrl[1];
  }
  const tdist = Math.hypot(tdx, tdy);
  const ux = Math.abs(tdx / tdist);
  const uy = Math.abs(tdy / tdist);
  const stop =
    Math.min(ux > 0 ? d.halfWidth / ux : Infinity, uy > 0 ? NODE_HALF_HEIGHT / uy : Infinity) + END_GAP;
  const dirX = tdx / tdist;
  const dirY = tdy / tdist;
  const ex = x2 - dirX * stop;
  const ey = y2 - dirY * stop;
  const pts: Array<[number, number]> = [[x1, y1]];
  if (ctrl) {
    for (let k = 1; k < CURVE_STEPS; k++) {
      const u = k / CURVE_STEPS;
      pts.push([
        (1 - u) * (1 - u) * x1 + 2 * (1 - u) * u * ctrl[0] + u * u * ex,
        (1 - u) * (1 - u) * y1 + 2 * (1 - u) * u * ctrl[1] + u * u * ey,
      ]);
    }
  }
  pts.push([ex, ey]);
  return { ...e, id: `edge-${i}`, pts, tip: [ex, ey] as [number, number], dir: [dirX, dirY] as [number, number] };
});

const edgeSeries = edgeLines.map((e) => ({
  type: "line" as const,
  id: e.id,
  xAxisId: e.id,
  data: e.pts.map((p) => drawH - p[1]),
  color: e.flagged ? flagColor : t.inkSoft,
  showMark: false,
  disableHighlight: true,
}));
const edgeXAxes = edgeLines.map((e) => ({
  id: e.id,
  position: "none" as const,
  scaleType: "linear" as const,
  min: 0,
  max: drawW,
  data: e.pts.map((p) => p[0]),
}));
const edgeStyles = Object.fromEntries(
  edgeLines.map((e) => [
    `& .MuiLineElement-root[data-series="${e.id}"], & .MuiLineChart-line[data-series="${e.id}"]`,
    {
      strokeWidth: e.weight * WIDTH_PER_CALL,
      strokeOpacity: e.flagged ? 0.95 : 0.68,
    },
  ]),
);

// Triangle arrowhead with its tip at the end of an edge
const arrowPoints = (
  tip: [number, number],
  dir: [number, number],
  len: number,
  half: number,
  ox: number,
  oy: number,
) => {
  const tx = ox + tip[0];
  const ty = oy + tip[1];
  const bx = tx - dir[0] * len;
  const by = ty - dir[1] * len;
  return `${tx},${ty} ${bx - dir[1] * half},${by + dir[0] * half} ${bx + dir[1] * half},${by - dir[0] * half}`;
};

function DirectedNetworkOverlay() {
  const { left, top, width } = useDrawingArea();

  const legendX = left + width + 36;
  const legendY = top + 12;

  return (
    <g>
      {edgeLines.map((e) => (
        <polygon
          key={`arrow-${e.id}`}
          points={arrowPoints(e.tip, e.dir, e.flagged ? 15 : 13, e.flagged ? 6.3 : 5.4, left, top)}
          fill={e.flagged ? flagColor : t.inkSoft}
        />
      ))}

      {layoutNodes.map((n) => {
        const [px, py] = toPx(n);
        const cx = left + px;
        const cy = top + py;
        const color = String(layerColors.get(n.layer));
        const box = {
          x: cx - n.halfWidth,
          y: cy - NODE_HALF_HEIGHT,
          width: n.halfWidth * 2,
          height: NODE_HALF_HEIGHT * 2,
          rx: 10,
        };
        return (
          <g key={`node-${n.id}`}>
            <rect {...box} fill={t.pageBg} />
            <rect {...box} fill={color} fillOpacity={0.24} stroke={color} strokeWidth={3} />
            <text
              x={cx}
              y={cy + 5}
              textAnchor="middle"
              fontSize={LABEL_SIZE}
              fontWeight={600}
              fill={t.ink}
            >
              {n.id}
            </text>
          </g>
        );
      })}

      <g transform={`translate(${legendX}, ${legendY})`}>
        <text x={0} y={14} fontSize={15} fontWeight={700} fill={t.ink}>
          {LAYER_TITLE}
        </text>
        {layerNames.map((lName, idx) => (
          <g key={lName} transform={`translate(0, ${38 + idx * 32})`}>
            <rect
              x={0}
              y={-9}
              width={20}
              height={18}
              rx={5}
              fill={String(layerColors.get(lName))}
              fillOpacity={0.24}
              stroke={String(layerColors.get(lName))}
              strokeWidth={2.5}
            />
            <text x={28} y={5} fontSize={15} fill={t.ink}>
              {lName}
            </text>
          </g>
        ))}

        <g transform={`translate(0, ${52 + layerNames.length * 32})`}>
          <line x1={0} y1={0} x2={22} y2={0} stroke={flagColor} strokeWidth={2.3} />
          <polygon points={arrowPoints([32, 0], [1, 0], 15, 6.3, 0, 0)} fill={flagColor} />
          <text x={44} y={5} fontSize={14} fontWeight={600} fill={t.ink}>
            Upward dependency
          </text>
        </g>

        <g transform={`translate(0, ${92 + layerNames.length * 32})`}>
          <text x={0} y={0} fontSize={14} fontWeight={700} fill={t.ink}>
            {`Edge width = ${WEIGHT}`}
          </text>
          {weightLevels.map((w, idx) => (
            <g key={`w-${w}`} transform={`translate(0, ${28 + idx * 26})`}>
              <line
                x1={0}
                y1={0}
                x2={44}
                y2={0}
                stroke={t.inkSoft}
                strokeOpacity={0.68}
                strokeWidth={w * WIDTH_PER_CALL}
              />
              <text x={56} y={5} fontSize={14} fill={t.ink}>
                {w}
              </text>
            </g>
          ))}
        </g>
      </g>
    </g>
  );
}

export default function Chart() {
  const { width, height } = window.ANYPLOT_SIZE;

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
          height: TITLE_HEIGHT,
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
      <ChartsContainer
        width={width}
        height={height - TITLE_HEIGHT}
        margin={MARGIN}
        skipAnimation
        series={edgeSeries}
        xAxis={edgeXAxes}
        yAxis={[{ position: "none", scaleType: "linear", min: 0, max: drawH }]}
        sx={edgeStyles}
      >
        <LinePlot />
        <DirectedNetworkOverlay />
      </ChartsContainer>
    </div>
  );
}
