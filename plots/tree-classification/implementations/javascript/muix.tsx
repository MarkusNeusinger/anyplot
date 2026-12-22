// anyplot.ai
// tree-classification: Fitted Classification Tree Diagram with Split Rules
// Library: MUI X Charts | React | Node
// License: @mui/x-charts — MIT (community). Pro/Premium are out of scope.
// Quality: pending | Created: 2026-12-22
//# anyplot-orientation: landscape
import { ChartsDataProvider } from "@mui/x-charts/ChartsDataProvider";
import { ChartsWrapper } from "@mui/x-charts/ChartsWrapper";
import { ChartsSurface } from "@mui/x-charts/ChartsSurface";
import { ChartsLegend } from "@mui/x-charts/ChartsLegend";
import { ChartsTooltip } from "@mui/x-charts/ChartsTooltip";
import { LinePlot } from "@mui/x-charts/LineChart";
import { ScatterPlot } from "@mui/x-charts/ScatterChart";

const t = window.ANYPLOT_TOKENS;

// Constants
const TITLE = "tree-classification · javascript · muix · anyplot.ai";
const FONT = "Inter, system-ui, -apple-system, sans-serif";
const YES = "yes";
const MIN_TONE = 0.22; // fill strength of a node whose classes are evenly mixed

// Columns: set these to your data's column names
const NODE_ID = "Node"; // role: node_id
const PARENT_ID = "Parent"; // role: parent_id
const BRANCH = "Branch"; // role: branch
const SPLIT_RULE = "Split rule"; // role: split_rule
const N_SAMPLES = "Samples"; // role: n_samples
const PREDICTION = "Predicted species"; // role: prediction
const CLASS_SHARE = "Class share"; // role: class_share

// Data: replace this block with your own records, one object per node
// (a Gini tree fitted to the 150 Iris flowers, three levels of splits)
const data = [
  { [NODE_ID]: "n1", [PARENT_ID]: null, [BRANCH]: null, [SPLIT_RULE]: "petal length ≤ 2.45 cm", [N_SAMPLES]: 150, [PREDICTION]: "setosa", [CLASS_SHARE]: 0.333 },
  { [NODE_ID]: "n2", [PARENT_ID]: "n1", [BRANCH]: "yes", [SPLIT_RULE]: null, [N_SAMPLES]: 50, [PREDICTION]: "setosa", [CLASS_SHARE]: 1.0 },
  { [NODE_ID]: "n3", [PARENT_ID]: "n1", [BRANCH]: "no", [SPLIT_RULE]: "petal width ≤ 1.75 cm", [N_SAMPLES]: 100, [PREDICTION]: "versicolor", [CLASS_SHARE]: 0.5 },
  { [NODE_ID]: "n4", [PARENT_ID]: "n3", [BRANCH]: "yes", [SPLIT_RULE]: "petal length ≤ 4.95 cm", [N_SAMPLES]: 54, [PREDICTION]: "versicolor", [CLASS_SHARE]: 0.907 },
  { [NODE_ID]: "n5", [PARENT_ID]: "n3", [BRANCH]: "no", [SPLIT_RULE]: "petal length ≤ 4.85 cm", [N_SAMPLES]: 46, [PREDICTION]: "virginica", [CLASS_SHARE]: 0.978 },
  { [NODE_ID]: "n6", [PARENT_ID]: "n4", [BRANCH]: "yes", [SPLIT_RULE]: null, [N_SAMPLES]: 48, [PREDICTION]: "versicolor", [CLASS_SHARE]: 0.979 },
  { [NODE_ID]: "n7", [PARENT_ID]: "n4", [BRANCH]: "no", [SPLIT_RULE]: null, [N_SAMPLES]: 6, [PREDICTION]: "virginica", [CLASS_SHARE]: 0.667 },
  { [NODE_ID]: "n8", [PARENT_ID]: "n5", [BRANCH]: "yes", [SPLIT_RULE]: null, [N_SAMPLES]: 3, [PREDICTION]: "virginica", [CLASS_SHARE]: 0.667 },
  { [NODE_ID]: "n9", [PARENT_ID]: "n5", [BRANCH]: "no", [SPLIT_RULE]: null, [N_SAMPLES]: 43, [PREDICTION]: "virginica", [CLASS_SHARE]: 1.0 },
];

// Plot: reads only data and the constants above
const W = window.ANYPLOT_SIZE.width;
const H = window.ANYPLOT_SIZE.height;
const HEADER_H = 92;
const LEGEND_H = 44;
const CHART_H = H - HEADER_H - LEGEND_H;
const MARGIN = { top: 30, right: 30, bottom: 30, left: 30 };

const ids = new Set(data.map((d) => d[NODE_ID]));
const childrenOf = new Map<string, typeof data>();
data.forEach((d) => {
  if (d[PARENT_ID] != null && ids.has(d[PARENT_ID])) {
    const list = childrenOf.get(d[PARENT_ID]) ?? [];
    list.push(d);
    childrenOf.set(d[PARENT_ID], list);
  }
});
// The yes child always goes on the left
childrenOf.forEach((list) => list.sort((a, b) => Number(b[BRANCH] === YES) - Number(a[BRANCH] === YES)));
const roots = data.filter((d) => d[PARENT_ID] == null || !ids.has(d[PARENT_ID]));

// Tree layout: depth from the root, leaves in depth-first order, inner nodes centred over their children
const pos = new Map<string, { x: number; depth: number }>();
const visitOrder: typeof data = [];
const stack = [...roots].reverse().map((node) => ({ node, depth: 0 }));
let leafCount = 0;
while (stack.length > 0) {
  const { node, depth } = stack.pop()!;
  if (pos.has(node[NODE_ID])) continue;
  const kids = childrenOf.get(node[NODE_ID]) ?? [];
  pos.set(node[NODE_ID], { x: kids.length === 0 ? leafCount++ : NaN, depth });
  visitOrder.push(node);
  [...kids].reverse().forEach((kid) => stack.push({ node: kid, depth: depth + 1 }));
}
[...visitOrder].reverse().forEach((node) => {
  const kids = (childrenOf.get(node[NODE_ID]) ?? []).filter((k) => pos.has(k[NODE_ID]));
  if (kids.length > 0) pos.get(node[NODE_ID])!.x = kids.reduce((s, k) => s + pos.get(k[NODE_ID])!.x, 0) / kids.length;
});
const maxDepth = Math.max(...[...pos.values()].map((p) => p.depth));

// Pixel sizes of the boxes from the spacing the layout leaves them
const leafGap = (W - MARGIN.left - MARGIN.right) / Math.max(leafCount, 1);
const levelGap = (CHART_H - MARGIN.top - MARGIN.bottom) / (maxDepth + 0.7);
const BOX_W = Math.min(280, leafGap * 0.9);
const BOX_H = Math.min(96, levelGap * 0.5);

// Elbow edges, parent centre -> halfway level -> child centre, as one line series broken by nulls
const linkX: number[] = [];
const linkY: (number | null)[] = [];
const branchMarks: { x: number; y: number; id: string }[] = [];
const branchText: string[] = [];
visitOrder.forEach((node) => {
  const parent = node[PARENT_ID] != null ? pos.get(node[PARENT_ID]) : undefined;
  if (!parent) return;
  const child = pos.get(node[NODE_ID])!;
  const yMid = -parent.depth - 0.5;
  linkX.push(parent.x, parent.x, child.x, child.x, child.x);
  linkY.push(-parent.depth, yMid, yMid, -child.depth, null);
  if (node[BRANCH] != null) {
    branchMarks.push({ x: (parent.x + child.x) / 2, y: yMid, id: `${node[NODE_ID]}-branch` });
    branchText.push(String(node[BRANCH]));
  }
});

// Node fill: the class colour, mixed into the page by purity (share 1/k = evenly mixed, 1 = pure)
const classes = [...new Set(data.map((d) => String(d[PREDICTION] ?? "unknown")))];
const classColor = new Map(classes.map((c, i) => [c, t.palette[i]]));
const hexRgb = (c: string) => [0, 1, 2].map((k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16));
const mix = (a: string, b: string, f: number) =>
  "#" + hexRgb(a).map((v, k) => Math.round(v + (hexRgb(b)[k] - v) * f).toString(16).padStart(2, "0")).join("");
const luminance = (c: string) =>
  hexRgb(c)
    .map((v) => v / 255)
    .map((v) => (v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4))
    .reduce((s, v, k) => s + v * [0.2126, 0.7152, 0.0722][k], 0);
const contrast = (a: string, b: string) => {
  const [hi, lo] = [luminance(a), luminance(b)].sort((x, y) => y - x);
  return (hi + 0.05) / (lo + 0.05);
};
const chance = 1 / Math.max(classes.length, 2);
const nodeStyle = (d: (typeof data)[number]) => {
  const share = d[CLASS_SHARE];
  const purity = share == null ? 0 : Math.min(1, Math.max(0, (share - chance) / (1 - chance)));
  const base = classColor.get(String(d[PREDICTION] ?? "unknown")) ?? t.inkSoft;
  const fill = mix(t.pageBg, base, MIN_TONE + (1 - MIN_TONE) * purity);
  const text = contrast(fill, t.ink) >= contrast(fill, t.pageBg) ? t.ink : t.pageBg;
  return { base, fill, text };
};
const fmtShare = (v: number | null) => (v == null ? "–" : v.toFixed(2));
const fmtCount = (v: number | null) => (v == null ? "–" : String(v));

const nodesByClass = new Map(classes.map((c) => [c, data.filter((d) => String(d[PREDICTION] ?? "unknown") === c && pos.has(d[NODE_ID]))]));

const series = [
  {
    type: "line" as const,
    id: "edges",
    data: linkY,
    color: t.inkSoft,
    showMark: false,
    connectNulls: false,
    curve: "linear" as const,
  },
  {
    type: "scatter" as const,
    id: "branch",
    data: branchMarks,
    color: t.inkSoft,
    markerSize: 1,
    valueFormatter: (_v: unknown, { dataIndex }: { dataIndex: number }) => `branch: ${branchText[dataIndex]}`,
  },
  ...classes.map((c) => ({
    type: "scatter" as const,
    id: `class-${c}`,
    label: c,
    color: classColor.get(c),
    markerSize: 1,
    data: nodesByClass.get(c)!.map((d) => ({ x: pos.get(d[NODE_ID])!.x, y: -pos.get(d[NODE_ID])!.depth, id: d[NODE_ID] })),
    valueFormatter: (_v: unknown, { dataIndex }: { dataIndex: number }) => {
      const d = nodesByClass.get(c)![dataIndex];
      const rule = d[SPLIT_RULE] != null ? `${d[SPLIT_RULE]} · ` : "leaf · ";
      return `${rule}n = ${fmtCount(d[N_SAMPLES])} · ${c} ${fmtShare(d[CLASS_SHARE])}`;
    },
  })),
];

// Marker slot: a node box (rule, count, class and share) or a yes/no branch label
function TreeMark({ seriesId, dataIndex, x, y }: { seriesId: string; dataIndex: number; x: number; y: number }) {
  if (seriesId === "branch") {
    return (
      <text
        x={x}
        y={y - 10}
        textAnchor="middle"
        fontSize={16}
        fontWeight={600}
        fontFamily={FONT}
        fill={t.inkSoft}
        stroke={t.pageBg}
        strokeWidth={5}
        paintOrder="stroke"
      >
        {branchText[dataIndex]}
      </text>
    );
  }
  const d = nodesByClass.get(String(seriesId).slice("class-".length))![dataIndex];
  const { base, fill, text } = nodeStyle(d);
  const isLeaf = d[SPLIT_RULE] == null;
  const cls = String(d[PREDICTION] ?? "unknown");
  const headline = isLeaf ? cls : String(d[SPLIT_RULE]);
  const detail = isLeaf
    ? `n = ${fmtCount(d[N_SAMPLES])} · share ${fmtShare(d[CLASS_SHARE])}`
    : `n = ${fmtCount(d[N_SAMPLES])} · ${cls} ${fmtShare(d[CLASS_SHARE])}`;
  return (
    <g fontFamily={FONT}>
      <rect x={x - BOX_W / 2} y={y - BOX_H / 2} width={BOX_W} height={BOX_H} rx={10} fill={fill} stroke={base} strokeWidth={2.5} />
      <text x={x} y={y - BOX_H * 0.08} textAnchor="middle" fontSize={18} fontWeight={700} fill={text}>
        {headline}
      </text>
      <text x={x} y={y + BOX_H * 0.28} textAnchor="middle" fontSize={15} fill={text}>
        {detail}
      </text>
    </g>
  );
}

const rootNode = roots[0];
const SUBTITLE =
  `${rootNode ? fmtCount(rootNode[N_SAMPLES]) : "–"} samples · ${data.length} nodes · ` +
  `fill = predicted class, stronger tone = purer node · yes branch on the left`;

export default function Chart() {
  return (
    <div style={{ width: W, height: H, background: t.pageBg, fontFamily: FONT, display: "flex", flexDirection: "column" }}>
      <div
        style={{
          height: HEADER_H,
          display: "flex",
          flexDirection: "column",
          alignItems: "center",
          justifyContent: "center",
          gap: 6,
          paddingTop: 8,
        }}
      >
        <span style={{ fontSize: 22, fontWeight: 700, color: t.ink }}>{TITLE}</span>
        <span style={{ fontSize: 16, color: t.inkSoft }}>{SUBTITLE}</span>
      </div>
      <ChartsDataProvider
        width={W}
        height={CHART_H}
        margin={MARGIN}
        series={series}
        xAxis={[{ scaleType: "linear", data: linkX, min: -0.5, max: leafCount - 0.5, position: "none" }]}
        yAxis={[{ min: -maxDepth - 0.35, max: 0.35, position: "none" }]}
        skipAnimation
      >
        <ChartsWrapper legendPosition={{ vertical: "top", horizontal: "center" }} legendDirection="horizontal">
          <ChartsLegend sx={{ fontSize: 16, color: t.ink, height: LEGEND_H, alignItems: "center" }} />
          <ChartsSurface sx={{ "& .MuiLineChart-line": { strokeWidth: 2.5, strokeLinejoin: "round" } }}>
            <LinePlot />
            <ScatterPlot slots={{ marker: TreeMark }} />
          </ChartsSurface>
          <ChartsTooltip trigger="item" />
        </ChartsWrapper>
      </ChartsDataProvider>
    </div>
  );
}
