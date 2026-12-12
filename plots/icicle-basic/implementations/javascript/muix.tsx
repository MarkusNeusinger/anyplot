// anyplot.ai
// icicle-basic: Basic Icicle Chart
// Library: muix 9.16.0 | JavaScript 22.23.3
// Quality: pending | Updated: 2026-10-24

import { ChartsContainer } from "@mui/x-charts/ChartsContainer";
import { useDrawingArea } from "@mui/x-charts/hooks";
import { getLuminance, lighten } from "@mui/material/styles";

const t = window.ANYPLOT_TOKENS;

// Constants
const FONT = '"Plus Jakarta Sans", "Inter", -apple-system, BlinkMacSystemFont, sans-serif';
const MONO = '"JetBrains Mono", "SFMono-Regular", Menlo, monospace';
// Imprint theme-adaptive muted anchor (root block: neither a category nor a branch)
const ROOT_FILL = window.ANYPLOT_THEME === "dark" ? "#A8A79F" : "#6B6A63";
const FIXED_DARK_TEXT = "#1A1A17";
const FIXED_LIGHT_TEXT = "#FAF8F1";
const TINT_STEP = 0.24;
const ROW_GUTTER = 5;
const COL_GUTTER = 2;
const LABEL_FONT_SIZE = [20, 16, 15, 14];
const SUBLABEL_FONT_SIZE = 14;
const CHAR_WIDTH_RATIO = 0.56;

// Columns: set these to your data's column names
const NAME = "Node name"; // role: name
const PARENT = "Parent name"; // role: parent
const VALUE = "Size (KB)"; // role: value

// Data: replace this block with your own records
const data: Array<{
  [NAME]: string;
  [PARENT]: string | null;
  [VALUE]: number;
}> = [
  { [NAME]: "repo/", [PARENT]: null, [VALUE]: 0 },
  // Top-level directories
  { [NAME]: "dist/", [PARENT]: "repo/", [VALUE]: 0 },
  { [NAME]: "src/", [PARENT]: "repo/", [VALUE]: 0 },
  { [NAME]: "tests/", [PARENT]: "repo/", [VALUE]: 0 },
  { [NAME]: "docs/", [PARENT]: "repo/", [VALUE]: 0 },
  // Subdirectories under dist/ (build output)
  { [NAME]: "js/", [PARENT]: "dist/", [VALUE]: 0 },
  { [NAME]: "assets/", [PARENT]: "dist/", [VALUE]: 0 },
  { [NAME]: "fonts/", [PARENT]: "dist/", [VALUE]: 0 },
  { [NAME]: "css/", [PARENT]: "dist/", [VALUE]: 0 },
  // Subdirectories under src/
  { [NAME]: "components/", [PARENT]: "src/", [VALUE]: 0 },
  { [NAME]: "utils/", [PARENT]: "src/", [VALUE]: 0 },
  { [NAME]: "styles/", [PARENT]: "src/", [VALUE]: 0 },
  // Subdirectories under tests/
  { [NAME]: "unit/", [PARENT]: "tests/", [VALUE]: 0 },
  { [NAME]: "integration/", [PARENT]: "tests/", [VALUE]: 0 },
  // Subdirectories under docs/
  { [NAME]: "guides/", [PARENT]: "docs/", [VALUE]: 0 },
  { [NAME]: "reference/", [PARENT]: "docs/", [VALUE]: 0 },
  // Files under js/
  { [NAME]: "vendor.js", [PARENT]: "js/", [VALUE]: 180 },
  { [NAME]: "polyfills.js", [PARENT]: "js/", [VALUE]: 60 },
  { [NAME]: "main.js", [PARENT]: "js/", [VALUE]: 80 },
  // Files under assets/
  { [NAME]: "hero.webp", [PARENT]: "assets/", [VALUE]: 140 },
  { [NAME]: "logo.png", [PARENT]: "assets/", [VALUE]: 90 },
  { [NAME]: "icons.svg", [PARENT]: "assets/", [VALUE]: 50 },
  // Files under fonts/
  { [NAME]: "inter.woff2", [PARENT]: "fonts/", [VALUE]: 120 },
  { [NAME]: "jakarta.woff2", [PARENT]: "fonts/", [VALUE]: 70 },
  { [NAME]: "mono.woff2", [PARENT]: "fonts/", [VALUE]: 60 },
  // Files under css/
  { [NAME]: "main.css", [PARENT]: "css/", [VALUE]: 55 },
  { [NAME]: "vendor.css", [PARENT]: "css/", [VALUE]: 45 },
  // Files under components/
  { [NAME]: "Button.tsx", [PARENT]: "components/", [VALUE]: 90 },
  { [NAME]: "Modal.tsx", [PARENT]: "components/", [VALUE]: 110 },
  { [NAME]: "Chart.tsx", [PARENT]: "components/", [VALUE]: 80 },
  // Files under utils/
  { [NAME]: "format.ts", [PARENT]: "utils/", [VALUE]: 100 },
  { [NAME]: "api.ts", [PARENT]: "utils/", [VALUE]: 90 },
  // Files under styles/
  { [NAME]: "theme.css", [PARENT]: "styles/", [VALUE]: 75 },
  { [NAME]: "globals.css", [PARENT]: "styles/", [VALUE]: 55 },
  // Files under unit/
  { [NAME]: "button.test.ts", [PARENT]: "unit/", [VALUE]: 100 },
  { [NAME]: "utils.test.ts", [PARENT]: "unit/", [VALUE]: 90 },
  // Files under integration/
  { [NAME]: "api.test.ts", [PARENT]: "integration/", [VALUE]: 85 },
  { [NAME]: "flow.test.ts", [PARENT]: "integration/", [VALUE]: 75 },
  // Files under guides/
  { [NAME]: "getting-started.md", [PARENT]: "guides/", [VALUE]: 70 },
  { [NAME]: "deployment.md", [PARENT]: "guides/", [VALUE]: 60 },
  // Files under reference/
  { [NAME]: "api-reference.md", [PARENT]: "reference/", [VALUE]: 70 },
];

// Plot: reads only data and the constants above
const unitMatch = VALUE.match(/\(([^)]+)\)/);
const valueUnit = unitMatch ? unitMatch[1] : "";
const unitSuffix = valueUnit ? ` ${valueUnit}` : "";

interface IcicleNode {
  id: string;
  name: string;
  parentId: string;
  value: number;
  depth: number;
  childrenIds: string[];
  branchColor: string;
  x0Norm: number;
  x1Norm: number;
  fill: string;
  textFill: string;
  parentValue: number;
}

const nodeById = new Map<string, IcicleNode>();
for (let i = 0; i < data.length; i += 1) {
  const row = data[i];
  nodeById.set(row[NAME], {
    id: row[NAME],
    name: row[NAME],
    parentId: row[PARENT] ?? "",
    value: row[VALUE] ?? 0,
    depth: 0,
    childrenIds: [],
    branchColor: ROOT_FILL,
    x0Norm: 0,
    x1Norm: 1,
    fill: ROOT_FILL,
    textFill: FIXED_LIGHT_TEXT,
    parentValue: 0,
  });
}

let rootId = "";
for (let i = 0; i < data.length; i += 1) {
  const row = data[i];
  const node = nodeById.get(row[NAME])!;
  const parent = nodeById.get(node.parentId);
  if (parent) {
    parent.childrenIds.push(node.id);
  } else if (!rootId) {
    rootId = node.id;
  }
}

// Topological BFS order from root
const bfsOrder: IcicleNode[] = [];
const queue: string[] = [rootId];
while (queue.length > 0) {
  const curId = queue.shift()!;
  const cur = nodeById.get(curId)!;
  bfsOrder.push(cur);
  for (let c = 0; c < cur.childrenIds.length; c += 1) {
    const child = nodeById.get(cur.childrenIds[c])!;
    child.depth = cur.depth + 1;
    queue.push(child.id);
  }
}

// Bottom-up sum of leaf sizes
for (let i = bfsOrder.length - 1; i >= 0; i -= 1) {
  const node = bfsOrder[i];
  if (node.childrenIds.length > 0) {
    let sum = 0;
    for (let c = 0; c < node.childrenIds.length; c += 1) {
      sum += nodeById.get(node.childrenIds[c])!.value;
    }
    node.value = sum;
  }
}

// Top-down branch color assignment and normalized [0, 1] partition
const rootNode = nodeById.get(rootId)!;
const topDirs = rootNode.childrenIds.map((id, idx) => {
  const dir = nodeById.get(id)!;
  dir.branchColor = t.palette[idx % t.palette.length];
  return dir;
});

for (let i = 0; i < bfsOrder.length; i += 1) {
  const node = bfsOrder[i];
  if (node.depth >= 2) {
    const parent = nodeById.get(node.parentId)!;
    node.branchColor = parent.branchColor;
  }
  node.parentValue = nodeById.get(node.parentId)?.value ?? node.value;

  let cx = node.x0Norm;
  const span = node.x1Norm - node.x0Norm;
  for (let c = 0; c < node.childrenIds.length; c += 1) {
    const child = nodeById.get(node.childrenIds[c])!;
    const w = node.value > 0 ? (child.value / node.value) * span : 0;
    child.x0Norm = cx;
    child.x1Norm = cx + w;
    cx += w;
  }

  // Tint the branch hue lighter per depth; label ink by luminance
  const hex = node.depth === 0 ? ROOT_FILL : node.branchColor;
  const tintFactor = node.depth === 0 ? 0 : (node.depth - 1) * TINT_STEP;
  node.fill = lighten(hex, tintFactor);
  node.textFill = getLuminance(node.fill) > 0.18 ? FIXED_DARK_TEXT : FIXED_LIGHT_TEXT;
}

const maxDepth = Math.max(...bfsOrder.map((n) => n.depth));
const DEPTH_COUNT = maxDepth + 1;
const leafCount = bfsOrder.filter((n) => n.childrenIds.length === 0).length;

function IcicleLayer() {
  const { left, top, width, height } = useDrawingArea();
  const rowH = height / DEPTH_COUNT;

  return (
    <g>
      {bfsOrder.map((node) => {
        const x = left + node.x0Norm * width + COL_GUTTER / 2;
        const w = Math.max(0, (node.x1Norm - node.x0Norm) * width - COL_GUTTER);
        const y = top + node.depth * rowH + ROW_GUTTER / 2;
        const h = rowH - ROW_GUTTER;
        const fontSize =
          LABEL_FONT_SIZE[
            Math.min(node.depth, LABEL_FONT_SIZE.length - 1)
          ];

        const labelText =
          node.depth === 0
            ? `${node.name} · ${node.value.toLocaleString()}${unitSuffix} total`
            : node.name;
        const subText =
          node.depth === 0 ? "" : `${node.value.toLocaleString()}${unitSuffix}`;
        const pct =
          node.parentValue > 0
            ? ((node.value / node.parentValue) * 100).toFixed(0)
            : "100";

        const showLabel =
          w - 12 >= labelText.length * fontSize * CHAR_WIDTH_RATIO &&
          h >= fontSize + 6;
        const showSub =
          showLabel &&
          subText.length > 0 &&
          h >= fontSize + SUBLABEL_FONT_SIZE + 12 &&
          w - 12 >= subText.length * SUBLABEL_FONT_SIZE * CHAR_WIDTH_RATIO;

        return (
          <g key={node.id}>
            <rect
              x={x}
              y={y}
              width={w}
              height={h}
              fill={node.fill}
              stroke={t.pageBg}
              strokeWidth={1.5}
              rx={2}
            >
              <title>
                {node.id}: {node.value.toLocaleString()}
                {unitSuffix} ({pct}% of parent)
              </title>
            </rect>
            {showLabel && (
              <text
                x={x + 8}
                y={y + fontSize + 5}
                fontSize={fontSize}
                fontWeight={showSub || node.depth <= 1 ? 600 : 500}
                fill={node.textFill}
                pointerEvents="none"
              >
                {labelText}
              </text>
            )}
            {showSub && (
              <text
                x={x + 8}
                y={y + fontSize + SUBLABEL_FONT_SIZE + 9}
                fontSize={SUBLABEL_FONT_SIZE}
                fontFamily={MONO}
                fill={node.textFill}
                opacity={0.88}
                pointerEvents="none"
              >
                {subText}
              </text>
            )}
          </g>
        );
      })}
    </g>
  );
}

export default function Chart() {
  const { width, height } = window.ANYPLOT_SIZE;
  const headerHeight = 84;
  const chartHeight = height - headerHeight;

  return (
    <div
      style={{
        width,
        height,
        background: t.pageBg,
        color: t.ink,
        fontFamily: FONT,
        display: "flex",
        flexDirection: "column",
        boxSizing: "border-box",
      }}
    >
      <div
        style={{
          height: headerHeight,
          padding: "14px 28px 4px 28px",
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          boxSizing: "border-box",
        }}
      >
        <div>
          <div
            style={{
              fontSize: 22,
              fontWeight: 700,
              color: t.ink,
              lineHeight: 1.2,
            }}
          >
            icicle-basic · javascript · muix · anyplot.ai
          </div>
          <div
            style={{
              fontSize: 14,
              color: t.inkSoft,
              marginTop: 4,
              fontFamily: MONO,
            }}
          >
            {DEPTH_COUNT} levels · {leafCount} leaves ·{" "}
            {rootNode.value.toLocaleString()}
            {unitSuffix} total · width ∝ {VALUE}
          </div>
        </div>

        <div
          style={{
            display: "flex",
            alignItems: "center",
            gap: 20,
            fontSize: 14,
            color: t.ink,
          }}
        >
          {topDirs.map((dir) => (
            <div
              key={dir.id}
              style={{ display: "flex", alignItems: "center", gap: 8 }}
            >
              <span
                style={{
                  width: 14,
                  height: 14,
                  borderRadius: 3,
                  background: dir.branchColor,
                  display: "inline-block",
                }}
              />
              <span>
                <strong style={{ fontWeight: 600 }}>{dir.name}</strong>{" "}
                <span style={{ color: t.inkSoft, fontFamily: MONO }}>
                  ({dir.value.toLocaleString()}
                  {unitSuffix})
                </span>
              </span>
            </div>
          ))}
        </div>
      </div>

      <ChartsContainer
        width={width}
        height={chartHeight}
        series={[]}
        xAxis={[{ position: "none" }]}
        yAxis={[{ position: "none" }]}
        margin={{ top: 8, right: 24, bottom: 20, left: 24 }}
        skipAnimation
      >
        <IcicleLayer />
      </ChartsContainer>
    </div>
  );
}
