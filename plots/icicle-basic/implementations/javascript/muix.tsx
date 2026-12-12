// anyplot.ai
// icicle-basic: Basic Icicle Chart
// Library: muix 9.18.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-12

import { BarChart } from "@mui/x-charts/BarChart";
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
const ROW_GAP_RATIO = 0.04;
const LABEL_FONT_SIZE = [20, 16, 15, 14];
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
const unitSuffix = unitMatch ? ` ${unitMatch[1]}` : "";

// Layout: each node's depth, its summed size and its start along the width.
// A parent always precedes its children in the records, so one forward pass
// gives depth, one reverse pass sums the sizes bottom-up, and a second forward
// pass places each child after its earlier siblings.
const depth: Record<string, number> = {};
const size: Record<string, number> = {};
const start: Record<string, number> = {};
const cursor: Record<string, number> = {};
const fill: Record<string, string> = {};
const branch: Record<string, string> = {};
const topLevel: string[] = [];
// Keep only rows whose parent is present (earlier in the records) and that are named
const known = new Set<string>();
const up: Record<string, string | null> = {};
const nodes = data.filter((d) => {
  const isRoot = known.size === 0;
  const ok = d[NAME] != null && (isRoot || (d[PARENT] != null && known.has(d[PARENT])));
  if (ok) {
    known.add(d[NAME]);
    up[d[NAME]] = isRoot ? null : d[PARENT];
  }
  return ok;
});
nodes.forEach((d) => {
  const parent = up[d[NAME]];
  depth[d[NAME]] = parent === null ? 0 : depth[parent] + 1;
  size[d[NAME]] = d[VALUE] ?? 0;
});
[...nodes].reverse().forEach((d) => {
  const parent = up[d[NAME]];
  if (parent !== null) size[parent] += size[d[NAME]];
});
const total = size[nodes[0][NAME]];

nodes.forEach((d) => {
  const name = d[NAME];
  const parent = up[name];
  if (parent === null) {
    start[name] = 0;
    fill[name] = ROOT_FILL;
  } else {
    start[name] = cursor[parent];
    cursor[parent] += size[name];
    if (depth[name] === 1) {
      branch[name] = t.palette[topLevel.length % t.palette.length];
      topLevel.push(name);
    } else {
      branch[name] = branch[parent];
    }
    fill[name] = lighten(branch[name], (depth[name] - 1) * TINT_STEP);
  }
  cursor[name] = start[name];
});

// Rows of a stacked horizontal bar chart: one series per node (plus a
// transparent spacer where a branch ends early), valued only in its own row.
const rows = [...new Set(nodes.map((d) => depth[d[NAME]]))];
const series: Array<Record<string, unknown>> = [];
const labelColor: Record<string, string> = {};
rows.forEach((row) => {
  let filled = 0;
  nodes
    .filter((d) => depth[d[NAME]] === row)
    .sort((a, b) => start[a[NAME]] - start[b[NAME]])
    .forEach((d) => {
      const name = d[NAME];
      if (start[name] > filled) {
        series.push({
          id: `gap-${row}-${filled}`,
          stack: "tree",
          color: "transparent",
          data: rows.map((r) => (r === row ? start[name] - filled : null)),
        });
      }
      const pct = up[name] === null ? 100 : Math.round((size[name] / size[up[name]!]) * 100);
      const fontSize = LABEL_FONT_SIZE[Math.min(row, LABEL_FONT_SIZE.length - 1)];
      labelColor[name] = getLuminance(fill[name]) > 0.18 ? FIXED_DARK_TEXT : FIXED_LIGHT_TEXT;
      series.push({
        id: name,
        stack: "tree",
        label: name,
        color: fill[name],
        data: rows.map((r) => (r === row ? size[name] : null)),
        valueFormatter: (v: number | null) => `${v}${unitSuffix} (${pct}% of parent)`,
        barLabel: (_: unknown, ctx: { bar: { width: number } }) => {
          const text = row === 0 ? `${name} · ${size[name].toLocaleString()}${unitSuffix} total` : name;
          return ctx.bar.width - 16 >= text.length * fontSize * CHAR_WIDTH_RATIO ? text : null;
        },
      });
      filled = start[name] + size[name];
    });
});

// Label ink per node (by the fill's luminance) and font size per depth
const labelStyles: Record<string, unknown> = {};
nodes.forEach((d) => {
  labelStyles[`& [data-series="${d[NAME]}"] .MuiBarChart-label`] = {
    fill: labelColor[d[NAME]],
    fontSize: LABEL_FONT_SIZE[Math.min(depth[d[NAME]], LABEL_FONT_SIZE.length - 1)],
    fontWeight: depth[d[NAME]] <= 1 ? 600 : 500,
  };
});

export default function Chart() {
  const { width, height } = window.ANYPLOT_SIZE;
  const headerHeight = 84;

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
          <div style={{ fontSize: 22, fontWeight: 700, color: t.ink, lineHeight: 1.2 }}>
            icicle-basic · javascript · muix · anyplot.ai
          </div>
          <div style={{ fontSize: 14, color: t.inkSoft, marginTop: 4, fontFamily: MONO }}>
            {rows.length} levels · {nodes.filter((d) => !nodes.some((c) => up[c[NAME]] === d[NAME])).length} leaves ·{" "}
            {total.toLocaleString()}
            {unitSuffix} total · width ∝ {VALUE}
          </div>
        </div>

        <div style={{ display: "flex", alignItems: "center", gap: 20, fontSize: 14, color: t.ink }}>
          {topLevel.map((name) => (
            <div key={name} style={{ display: "flex", alignItems: "center", gap: 8 }}>
              <span
                style={{ width: 14, height: 14, borderRadius: 3, background: branch[name], display: "inline-block" }}
              />
              <span>
                <strong style={{ fontWeight: 600 }}>{name}</strong>{" "}
                <span style={{ color: t.inkSoft, fontFamily: MONO }}>
                  ({size[name].toLocaleString()}
                  {unitSuffix})
                </span>
              </span>
            </div>
          ))}
        </div>
      </div>

      <BarChart
        layout="horizontal"
        width={width}
        height={height - headerHeight}
        series={series as never}
        xAxis={[{ min: 0, max: total, position: "none" }]}
        yAxis={[{ scaleType: "band", data: rows, categoryGapRatio: ROW_GAP_RATIO, position: "none" }]}
        margin={{ top: 8, right: 24, bottom: 20, left: 24 }}
        hideLegend
        skipAnimation
        sx={{
          "& .MuiBarChart-element": { stroke: t.pageBg, strokeWidth: 1.5 },
          ...labelStyles,
        }}
      />
    </div>
  );
}
