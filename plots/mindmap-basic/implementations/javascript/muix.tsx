// anyplot.ai
// mindmap-basic: Mind Map with Colored Branches
// Library: MUI X Charts | React | Node
// License: @mui/x-charts — MIT (community). Pro/Premium are out of scope.
// Quality: pending | Created: 2026-12-23
//# anyplot-orientation: landscape
import { ChartsContainer } from "@mui/x-charts/ChartsContainer";
import { LinePlot } from "@mui/x-charts/LineChart";
import { ScatterPlot } from "@mui/x-charts/ScatterChart";
import { useXScale, useYScale } from "@mui/x-charts/hooks";
import Box from "@mui/material/Box";
import Typography from "@mui/material/Typography";

const t = window.ANYPLOT_TOKENS;
const FONT_FAMILY = '-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif';

// Constants
const GAP = 86; // horizontal run of each curve, in px
const LABEL_PAD = 16; // room around a label on its own line, in px
const BRANCH_GAP = 0.7; // extra slots between two main branches on one side
const LINE_WIDTH_TOP = 9; // line width of a main branch, in px
const LINE_WIDTH_FACTOR = 0.55; // each deeper level is this much thinner
const LINE_WIDTH_MIN = 1.6;
const DEPTH_FONT = [
  { size: 18, weight: 700 },
  { size: 15.5, weight: 600 },
  { size: 14.5, weight: 500 },
];
const CENTER_FONT = { size: 19, weight: 700 };

// Columns: set these to your data's column names
const NODE = "Node"; // role: node
const PARENT = "Parent"; // role: parent
const LABEL = "Label"; // role: label
const ORDER = "Sibling order"; // role: sibling_order

// Data: replace this block with your own records, one object per row
const data = [
  { [NODE]: "cruise", [PARENT]: null, [LABEL]: "Research Cruise Plan", [ORDER]: null },
  { [NODE]: "weather", [PARENT]: "cruise", [LABEL]: "Weather Watch", [ORDER]: 1 },
  { [NODE]: "instruments", [PARENT]: "cruise", [LABEL]: "Instruments", [ORDER]: 2 },
  { [NODE]: "sampling", [PARENT]: "cruise", [LABEL]: "Sampling", [ORDER]: 3 },
  { [NODE]: "crew", [PARENT]: "cruise", [LABEL]: "Crew & Safety", [ORDER]: 4 },
  { [NODE]: "logistics", [PARENT]: "cruise", [LABEL]: "Logistics", [ORDER]: 5 },
  { [NODE]: "data_flow", [PARENT]: "cruise", [LABEL]: "Data", [ORDER]: 6 },
  { [NODE]: "wind", [PARENT]: "weather", [LABEL]: "Wind forecast", [ORDER]: 1 },
  { [NODE]: "storms", [PARENT]: "weather", [LABEL]: "Storm tracking", [ORDER]: 2 },
  { [NODE]: "fog", [PARENT]: "weather", [LABEL]: "Sea fog", [ORDER]: 3 },
  { [NODE]: "gales", [PARENT]: "wind", [LABEL]: "Gale warnings", [ORDER]: 1 },
  { [NODE]: "swell", [PARENT]: "wind", [LABEL]: "Swell height", [ORDER]: 2 },
  { [NODE]: "ctd", [PARENT]: "instruments", [LABEL]: "CTD rosette", [ORDER]: 1 },
  { [NODE]: "argo", [PARENT]: "instruments", [LABEL]: "Argo floats", [ORDER]: 2 },
  { [NODE]: "buoy", [PARENT]: "instruments", [LABEL]: "Wave buoy", [ORDER]: 3 },
  { [NODE]: "adcp", [PARENT]: "instruments", [LABEL]: "Current profiler", [ORDER]: 4 },
  { [NODE]: "mooring", [PARENT]: "buoy", [LABEL]: "Mooring line", [ORDER]: 1 },
  { [NODE]: "water", [PARENT]: "sampling", [LABEL]: "Water samples", [ORDER]: 1 },
  { [NODE]: "plankton", [PARENT]: "sampling", [LABEL]: "Plankton nets", [ORDER]: 2 },
  { [NODE]: "cores", [PARENT]: "sampling", [LABEL]: "Sediment cores", [ORDER]: 3 },
  { [NODE]: "nutrients", [PARENT]: "water", [LABEL]: "Nutrients", [ORDER]: 1 },
  { [NODE]: "chlorophyll", [PARENT]: "water", [LABEL]: "Chlorophyll", [ORDER]: 2 },
  { [NODE]: "rota", [PARENT]: "crew", [LABEL]: "Watch rota", [ORDER]: 1 },
  { [NODE]: "drills", [PARENT]: "crew", [LABEL]: "Survival drills", [ORDER]: 2 },
  { [NODE]: "medical", [PARENT]: "crew", [LABEL]: "Medical kit", [ORDER]: 3 },
  { [NODE]: "fuel", [PARENT]: "logistics", [LABEL]: "Fuel & stores", [ORDER]: 1 },
  { [NODE]: "ports", [PARENT]: "logistics", [LABEL]: "Port calls", [ORDER]: 2 },
  { [NODE]: "permits", [PARENT]: "logistics", [LABEL]: "Research permits", [ORDER]: 3 },
  { [NODE]: "telemetry", [PARENT]: "data_flow", [LABEL]: "Live telemetry", [ORDER]: 1 },
  { [NODE]: "qc", [PARENT]: "data_flow", [LABEL]: "Quality control", [ORDER]: 2 },
  { [NODE]: "archive", [PARENT]: "data_flow", [LABEL]: "Open archive", [ORDER]: 3 },
];

// Plot: reads only data and the constants above
const HEADER_H = 72;
const MARGIN = { top: 24, bottom: 24, left: 24, right: 24 };
const { width: W, height: H } = window.ANYPLOT_SIZE;
const drawW = W - MARGIN.left - MARGIN.right;

const ctx = document.createElement("canvas").getContext("2d");
const textWidth = (text, font) => {
  ctx.font = `${font.weight} ${font.size}px ${FONT_FAMILY}`;
  return ctx.measureText(text).width;
};

// Tree from node and parent: the first row without a known parent is the centre, every other orphan joins it
const ids = new Set(data.map((d) => d[NODE]));
const root = (data.find((d) => d[PARENT] == null || !ids.has(d[PARENT])) ?? data[0])[NODE];
const parentOf = new Map(
  data.map((d) => [d[NODE], d[NODE] === root ? null : ids.has(d[PARENT]) ? d[PARENT] : root]),
);
const labelOf = new Map(data.map((d) => [d[NODE], String(d[LABEL] ?? d[NODE])]));
const rank = new Map(data.map((d, i) => [d[NODE], [d[ORDER] ?? Infinity, i]]));
const childrenOf = new Map(data.map((d) => [d[NODE], []]));
data.forEach((d) => parentOf.get(d[NODE]) != null && childrenOf.get(parentOf.get(d[NODE])).push(d[NODE]));
childrenOf.forEach((kids) =>
  kids.sort((a, b) => rank.get(a)[0] - rank.get(b)[0] || rank.get(a)[1] - rank.get(b)[1]),
);
const leavesUnder = (id) => {
  const kids = childrenOf.get(id);
  return kids.length ? kids.reduce((s, k) => s + leavesUnder(k), 0) : 1;
};

// Split the main branches in their order into a right and a left run with leaf counts as even as possible
const mains = childrenOf.get(root);
const weights = mains.map(leavesUnder);
const total = weights.reduce((s, v) => s + v, 0);
let split = Math.ceil(mains.length / 2);
let bestDiff = Infinity;
for (let k = 1, acc = 0; k <= Math.max(1, mains.length - 1); k++) {
  acc += weights[k - 1] ?? 0;
  if (Math.abs(2 * acc - total) < bestDiff) [bestDiff, split] = [Math.abs(2 * acc - total), k];
}
const sides = [
  { dir: 1, branches: mains.slice(0, split) },
  { dir: -1, branches: mains.slice(split).reverse() }, // clockwise: the left side runs bottom-up
];

// Positions: x in px from the centre, y in leaf slots; leaves stack top-down, a parent sits mid-way over its children
const centerLines = labelOf.get(root).split(" ").reduce((lines, word) => {
  const last = lines[lines.length - 1];
  return last && (last + " " + word).length <= 12 ? [...lines.slice(0, -1), last + " " + word] : [...lines, word];
}, []);
const CENTER_R = Math.max(...centerLines.map((l) => textWidth(l, CENTER_FONT))) / 2 + 18;
const pos = new Map([[root, { depth: 0, dir: 0, x0: 0, x1: 0, y: 0, color: t.ink }]]);
const place = (id, depth, dir, startX, color, cursor) => {
  const font = DEPTH_FONT[Math.min(depth, DEPTH_FONT.length) - 1];
  const x1 = startX + dir * (textWidth(labelOf.get(id), font) + 2 * LABEL_PAD);
  const kids = childrenOf.get(id);
  let y = cursor.slot;
  if (kids.length) {
    const ys = kids.map((k) => place(k, depth + 1, dir, x1 + dir * GAP, color, cursor));
    y = (ys[0] + ys[ys.length - 1]) / 2;
  } else cursor.slot += 1;
  pos.set(id, { depth, dir, x0: startX, x1, y, color, font });
  return y;
};
sides.forEach((side) => {
  const cursor = { slot: 0 };
  const start = pos.size;
  side.branches.forEach((id) => {
    place(id, 1, side.dir, side.dir * (CENTER_R + GAP), t.palette[mains.indexOf(id)], cursor);
    cursor.slot += BRANCH_GAP;
  });
  const placed = [...pos.values()].slice(start);
  const mid = (Math.min(...placed.map((p) => p.y)) + Math.max(...placed.map((p) => p.y))) / 2;
  placed.forEach((p) => (p.y = mid - p.y)); // centre the side on the topic, top slot up
});

const nodesOut = [...pos.entries()].filter(([id]) => id !== root);
const ySpan = Math.max(1, ...nodesOut.map(([, p]) => Math.abs(p.y)));
const xSpan = Math.max(drawW / 2, ...nodesOut.map(([, p]) => Math.abs(p.x1) + LABEL_PAD));

// Each idea is one line series: a curve from its parent's line end, then a straight run that carries its label
const edgePoints = nodesOut.map(([id, p]) => {
  const parent = pos.get(parentOf.get(id));
  return [
    [Math.round(parent.x1), parent.y],
    [Math.round(p.x0), p.y],
    [Math.round(p.x1), p.y],
  ];
});
const xs = [...new Set(edgePoints.flat().map(([x]) => x))].sort((a, b) => a - b);
const lineWidth = (depth) => Math.max(LINE_WIDTH_MIN, LINE_WIDTH_TOP * LINE_WIDTH_FACTOR ** (depth - 1));
const lineSeries = nodesOut.map(([id, p], i) => {
  const at = new Map(edgePoints[i].map(([x, y]) => [x, y]));
  return {
    type: "line",
    id: `edge-${i}`,
    data: xs.map((x) => (at.has(x) ? at.get(x) : null)),
    connectNulls: true,
    curve: "bumpX",
    color: p.color,
    label: labelOf.get(id),
  };
});
const lineSx = Object.fromEntries(
  nodesOut.map(([, p], i) => [
    `& .MuiLineChart-line[data-series="edge-${i}"]`,
    { strokeWidth: lineWidth(p.depth), strokeLinecap: "round" },
  ]),
);

function NodeLabels() {
  const xScale = useXScale();
  const yScale = useYScale();
  return (
    <g>
      {nodesOut.map(([id, p]) => (
        <text
          key={id}
          x={xScale(p.x0 + p.dir * LABEL_PAD)}
          y={yScale(p.y) - lineWidth(p.depth) / 2 - 6}
          textAnchor={p.dir > 0 ? "start" : "end"}
          fontFamily={FONT_FAMILY}
          fontSize={p.font.size}
          fontWeight={p.font.weight}
          fill={p.depth === 1 ? t.ink : t.inkSoft}
        >
          {labelOf.get(id)}
        </text>
      ))}
      {centerLines.map((line, i) => (
        <text
          key={line}
          x={xScale(0)}
          y={yScale(0) + (i - (centerLines.length - 1) / 2) * CENTER_FONT.size * 1.2}
          textAnchor="middle"
          dominantBaseline="central"
          fontFamily={FONT_FAMILY}
          fontSize={CENTER_FONT.size}
          fontWeight={CENTER_FONT.weight}
          fill={t.pageBg}
        >
          {line}
        </text>
      ))}
    </g>
  );
}

const TITLE = "mindmap-basic · javascript · muix · anyplot.ai";

export default function Chart() {
  return (
    <Box sx={{ width: W, height: H, bgcolor: t.pageBg, display: "flex", flexDirection: "column" }}>
      <Box sx={{ height: HEADER_H, px: "40px", pt: "22px", boxSizing: "border-box" }}>
        <Typography sx={{ color: t.ink, fontSize: "22px", fontWeight: 600, lineHeight: 1.2, fontFamily: FONT_FAMILY }}>
          {TITLE}
        </Typography>
      </Box>
      <ChartsContainer
        width={W}
        height={H - HEADER_H}
        skipAnimation
        margin={MARGIN}
        xAxis={[{ id: "x", scaleType: "linear", data: xs, min: -xSpan, max: xSpan, position: "none" }]}
        yAxis={[{ id: "y", scaleType: "linear", min: -ySpan - 0.6, max: ySpan + 0.9, position: "none" }]}
        series={[
          ...lineSeries,
          {
            type: "scatter",
            id: "centre",
            data: [{ x: 0, y: 0, id: root }],
            markerSize: CENTER_R,
            color: t.ink,
            label: labelOf.get(root),
          },
        ]}
        sx={lineSx}
      >
        <LinePlot skipAnimation />
        <ScatterPlot />
        <NodeLabels />
      </ChartsContainer>
    </Box>
  );
}
