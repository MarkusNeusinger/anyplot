// anyplot.ai
// circlepacking-basic: Circle Packing Chart
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14
//# anyplot-orientation: square

// Highcharts' packed-bubble / circle-packing series lives in the
// highcharts-more add-on module, which is not vendored here — only the core
// bundle (with its SVGRenderer) is loaded. So the hierarchy below is packed
// with a deterministic front-chain algorithm (largest circle first, each next
// circle touching two placed ones, no RNG) and drawn natively with
// `chart.renderer`: a root ring, one ring per directory, and (for one
// directory) a nested sub-ring for its files, three levels deep. No other
// charting library is used.

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const ID = "id"; // role: id
const PARENT = "parent"; // role: parent
const VALUE = "Size (KB)"; // role: value
const LABEL = "label"; // role: label

// Constants
const LEAF_GAP = 4; // px between sibling files inside a directory
const CATEGORY_GAP = 10; // px between top-level directories
const RING_PADDING = 8; // px between a directory ring and what it holds
const ROOT_PADDING = 0.03; // the root circle is 3 % larger than its contents

// Data: replace this block with your own records, one object per row.
// A repository's directory sizes (KB), up to 3 levels deep; parent is null for
// a top-level directory, and only leaf rows carry a value.
const data = [
  { [ID]: "src", [PARENT]: null, [VALUE]: null, [LABEL]: "src/" },
  { [ID]: "src-components", [PARENT]: "src", [VALUE]: null, [LABEL]: "components/" },
  { [ID]: "src-components-table", [PARENT]: "src-components", [VALUE]: 150, [LABEL]: "Table.jsx" },
  { [ID]: "src-components-modal", [PARENT]: "src-components", [VALUE]: 130, [LABEL]: "Modal.jsx" },
  { [ID]: "src-components-form", [PARENT]: "src-components", [VALUE]: 120, [LABEL]: "Form.jsx" },
  { [ID]: "src-components-button", [PARENT]: "src-components", [VALUE]: 80, [LABEL]: "Button.jsx" },
  { [ID]: "src-api", [PARENT]: "src", [VALUE]: 340, [LABEL]: "api.js" },
  { [ID]: "src-store", [PARENT]: "src", [VALUE]: 210, [LABEL]: "store.js" },
  { [ID]: "src-utils", [PARENT]: "src", [VALUE]: 120, [LABEL]: "utils.js" },
  { [ID]: "src-hooks", [PARENT]: "src", [VALUE]: 95, [LABEL]: "hooks.js" },
  { [ID]: "src-styles", [PARENT]: "src", [VALUE]: 70, [LABEL]: "styles.css" },
  { [ID]: "src-types", [PARENT]: "src", [VALUE]: 55, [LABEL]: "types.d.ts" },
  { [ID]: "tests", [PARENT]: null, [VALUE]: null, [LABEL]: "tests/" },
  { [ID]: "tests-unit", [PARENT]: "tests", [VALUE]: 200, [LABEL]: "unit/" },
  { [ID]: "tests-integration", [PARENT]: "tests", [VALUE]: 150, [LABEL]: "integration/" },
  { [ID]: "tests-e2e", [PARENT]: "tests", [VALUE]: 90, [LABEL]: "e2e/" },
  { [ID]: "tests-fixtures", [PARENT]: "tests", [VALUE]: 60, [LABEL]: "fixtures/" },
  { [ID]: "tests-mocks", [PARENT]: "tests", [VALUE]: 45, [LABEL]: "mocks/" },
  { [ID]: "docs", [PARENT]: null, [VALUE]: null, [LABEL]: "docs/" },
  { [ID]: "docs-api", [PARENT]: "docs", [VALUE]: 130, [LABEL]: "api-reference.md" },
  { [ID]: "docs-guide", [PARENT]: "docs", [VALUE]: 85, [LABEL]: "guide.md" },
  { [ID]: "docs-changelog", [PARENT]: "docs", [VALUE]: 50, [LABEL]: "changelog.md" },
  { [ID]: "docs-readme", [PARENT]: "docs", [VALUE]: 45, [LABEL]: "readme.md" },
  { [ID]: "assets", [PARENT]: null, [VALUE]: null, [LABEL]: "assets/" },
  { [ID]: "assets-images", [PARENT]: "assets", [VALUE]: 380, [LABEL]: "images/" },
  { [ID]: "assets-fonts", [PARENT]: "assets", [VALUE]: 190, [LABEL]: "fonts/" },
  { [ID]: "assets-videos", [PARENT]: "assets", [VALUE]: 140, [LABEL]: "videos/" },
  { [ID]: "assets-icons", [PARENT]: "assets", [VALUE]: 95, [LABEL]: "icons/" },
  { [ID]: "assets-logo", [PARENT]: "assets", [VALUE]: 40, [LABEL]: "logo.svg" },
  { [ID]: "build", [PARENT]: null, [VALUE]: null, [LABEL]: "build/" },
  { [ID]: "build-bundle", [PARENT]: "build", [VALUE]: 600, [LABEL]: "bundle.js" },
  { [ID]: "build-vendor", [PARENT]: "build", [VALUE]: 420, [LABEL]: "vendor.js" },
  { [ID]: "build-maps", [PARENT]: "build", [VALUE]: 210, [LABEL]: "sourcemaps/" },
  { [ID]: "build-manifest", [PARENT]: "build", [VALUE]: 45, [LABEL]: "manifest.json" },
];

// Plot: reads only data and the constants above
// Rebuild the nested hierarchy from the id / parent records, keeping row order.
const childrenOf = new Map();
data.forEach((d) => {
  const key = d[PARENT] ?? null;
  if (!childrenOf.has(key)) childrenOf.set(key, []);
  childrenOf.get(key).push(d);
});
const toNode = (d) => {
  const kids = d[ID] == null ? undefined : childrenOf.get(d[ID]);
  return kids
    ? { id: d[ID], label: d[LABEL], children: kids.map(toNode) }
    : { id: d[ID], label: d[LABEL], value: d[VALUE] ?? 0 };
};
const hierarchy = { id: "root", label: "repository", children: (childrenOf.get(null) ?? []).map(toNode) };

// Directories are abstract categories, so the Imprint palette is used in
// canonical order — src = brand green (palette[0]).
const categoryColor = (i) => t.palette[i % t.palette.length];

const formatSize = (kb) => (kb >= 1000 ? `${(kb / 1000).toFixed(1)} MB` : `${kb} KB`);

function hexToRgba(hex, alpha) {
  const r = parseInt(hex.slice(1, 3), 16);
  const g = parseInt(hex.slice(3, 5), 16);
  const b = parseInt(hex.slice(5, 7), 16);
  return `rgba(${r}, ${g}, ${b}, ${alpha})`;
}

// Label ink for a fill: whichever of the two INK tokens has the higher WCAG
// contrast ratio against that fill. A leaf's colour is the same in both themes,
// so the ink follows the fill, not the page.
const DARK_INK = "#1A1A17";
const LIGHT_INK = "#F0EFE8";
const luminance = (hex) => {
  const lin = (v) => (v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4);
  const [r, g, b] = [1, 3, 5].map((i) => lin(parseInt(hex.slice(i, i + 2), 16) / 255));
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
};
const contrast = (a, b) => (Math.max(luminance(a), luminance(b)) + 0.05) / (Math.min(luminance(a), luminance(b)) + 0.05);
const contrastInk = (hex) => (contrast(hex, DARK_INK) >= contrast(hex, LIGHT_INK) ? DARK_INK : LIGHT_INK);

// --- Circle packing: front-chain, largest first ------------------------------
// Smallest circle around a set of circles (pattern search on a convex function).
function enclosingCircle(cs) {
  if (cs.length === 0) return { x: 0, y: 0, r: 0 };
  const reach = (x, y) => Math.max(...cs.map((c) => Math.hypot(c.x - x, c.y - y) + c.r));
  let x = cs.reduce((s, c) => s + c.x, 0) / cs.length;
  let y = cs.reduce((s, c) => s + c.y, 0) / cs.length;
  let best = reach(x, y);
  let step = best;
  while (step > 1e-4) {
    let moved = false;
    for (let a = 0; a < 180 && !moved; a += 1) {
      const nx = x + step * Math.cos((a * Math.PI) / 90);
      const ny = y + step * Math.sin((a * Math.PI) / 90);
      const v = reach(nx, ny);
      if (v < best - 1e-12) {
        [x, y, best, moved] = [nx, ny, v, true];
      }
    }
    if (!moved) step /= 2;
  }
  return { x, y, r: best };
}

// Place circles largest first; every new circle touches two placed ones (the
// second touches the first) and takes the spot that keeps the group smallest.
function packCircles(items, gap) {
  const order = [...items].sort((a, b) => b.r - a.r);
  const placed = [];
  order.forEach((it) => {
    if (placed.length === 0) return placed.push({ ...it, x: 0, y: 0 });
    if (placed.length === 1) return placed.push({ ...it, x: placed[0].r + it.r + gap, y: 0 });
    let bestSpot = null;
    const centre = enclosingCircle(placed);
    // Only the last 14 placed circles form candidate pairs, which keeps large groups fast.
    const front = placed.slice(-14);
    for (let i = 0; i < front.length; i += 1) {
      for (let j = i + 1; j < front.length; j += 1) {
        const a = front[i];
        const b = front[j];
        const da = a.r + it.r + gap;
        const db = b.r + it.r + gap;
        const d = Math.hypot(b.x - a.x, b.y - a.y);
        if (d > da + db || d < Math.abs(da - db) || d < 1e-9) continue;
        const along = (da * da - db * db + d * d) / (2 * d);
        const off = Math.sqrt(Math.max(0, da * da - along * along));
        const mx = a.x + ((b.x - a.x) * along) / d;
        const my = a.y + ((b.y - a.y) * along) / d;
        [-1, 1].forEach((sign) => {
          const spot = { ...it, x: mx - ((b.y - a.y) * off * sign) / d, y: my + ((b.x - a.x) * off * sign) / d };
          if (placed.some((p) => Math.hypot(p.x - spot.x, p.y - spot.y) < p.r + it.r + gap - 1e-6)) return;
          const size = Math.max(centre.r, Math.hypot(spot.x - centre.x, spot.y - centre.y) + it.r);
          if (!bestSpot || size < bestSpot.size - 1e-9) bestSpot = { spot, size };
        });
      }
    }
    // A free spot always exists; the fallback only guards degenerate input.
    return placed.push(bestSpot ? bestSpot.spot : { ...it, x: enclosingCircle(placed).r + it.r + gap, y: 0 });
  });
  const enc = enclosingCircle(placed);
  return { placed, enc };
}

// --- Layout in pixels, one pixel-per-sqrt(KB) factor k for the whole tree -----
// Circle area, not radius, encodes size: a leaf's radius is k * sqrt(value).
// Every node below the root inherits its top-level directory's colour index,
// so a nested sub-directory (components/) reads as part of src/. A directory
// ring keeps a band at its top for its own name; its files sit below that band.
function layoutNode(node, depth, categoryIndex, k) {
  if (!node.children) {
    return { id: node.id, label: node.label, value: node.value, r: k * Math.sqrt(node.value), depth, categoryIndex, leaf: true };
  }
  const kids = node.children.map((child, i) => layoutNode(child, depth + 1, depth === 0 ? i : categoryIndex, k));
  const { placed, enc } = packCircles(kids, depth === 0 ? CATEGORY_GAP : LEAF_GAP);
  const value = kids.reduce((s, c) => s + c.value, 0);
  const at = (dy) => placed.map((p) => ({ ...p, x: p.x - enc.x, y: p.y - enc.y + dy }));
  if (depth === 0) {
    return { id: node.id, label: node.label, value, r: enc.r * (1 + ROOT_PADDING), depth, categoryIndex, leaf: false, children: at(0) };
  }
  const fontSize = depth === 1 ? 16 : 13;
  const labelText = `${node.label} · ${formatSize(value)}`;
  const halfWidth = (labelText.length * fontSize * 0.6) / 2;
  // The name sits this far below the ring's top edge: deep enough that its
  // corners are inside the circle, where the chord is wide enough for it.
  const topGap = (r) => Math.max(RING_PADDING, r - Math.sqrt(Math.max(0, (r - 3) ** 2 - halfWidth ** 2)));
  const bandOf = (r) => topGap(r) + fontSize * 1.25 + 4;
  let r = Math.max(halfWidth + 4, enc.r);
  while (r < enc.r + (bandOf(r) + RING_PADDING) / 2) r += 1;
  return {
    id: node.id, label: node.label, value, r, depth, categoryIndex, leaf: false,
    children: at(enc.r - r + bandOf(r)), labelText, fontSize, topGap: topGap(r),
  };
}

const chart = Highcharts.chart("container", {
  chart: {
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    marginTop: 100,
    marginBottom: 40,
    marginLeft: 40,
    marginRight: 40,
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "circlepacking-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: `Repository directory sizes — circle area = file/folder size (${VALUE.match(/\(([^)]*)\)/)?.[1] ?? VALUE}), colour = directory`,
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: { visible: false },
  yAxis: { visible: false },
  legend: { enabled: false },
  plotOptions: { series: { animation: false } },
  series: [],
});

// Every circle is drawn with the renderer (no series), so find the factor k
// whose root circle fills the plot area: the root radius grows with k.
const cx = chart.plotLeft + chart.plotWidth / 2;
const cy = chart.plotTop + chart.plotHeight / 2;
const targetRadius = Math.min(chart.plotWidth, chart.plotHeight) / 2 - 12;
let [kLow, kHigh] = [0.001, 1000];
for (let i = 0; i < 28; i += 1) {
  const kMid = (kLow + kHigh) / 2;
  if (layoutNode(hierarchy, 0, null, kMid).r > targetRadius) kHigh = kMid;
  else kLow = kMid;
}
const tree = layoutNode(hierarchy, 0, null, kLow);

// Flatten the laid-out tree into absolute pixel positions, parents first.
function flatten(node, originX, originY, prefix, out) {
  const x = originX + (node.x ?? 0);
  const y = originY + (node.y ?? 0);
  out.push({ ...node, x, y, prefix });
  (node.children ?? []).forEach((child) => flatten(child, x, y, node.depth === 0 ? "" : `${prefix}${node.label}`, out));
  return out;
}
const shapes = flatten(tree, cx, cy, "", []);

// Two lines where a name is long: split after - _ . or / nearest the middle.
function leafLabel(name, r) {
  const fits = (lines, fs) => {
    const w = Math.max(...lines.map((l) => l.length)) * fs * 0.58;
    return Math.hypot(w / 2, (lines.length * fs * 1.15) / 2) <= r * 0.96;
  };
  const cuts = [...name.matchAll(/[-_./]/g)].map((m) => m.index + 1).filter((i) => i < name.length);
  const cut = cuts.sort((a, b) => Math.abs(a - name.length / 2) - Math.abs(b - name.length / 2))[0];
  const variants = cut ? [[name], [name.slice(0, cut), name.slice(cut)]] : [[name]];
  for (const lines of variants) {
    for (const fs of [15, 14, 13, 12]) {
      if (fits(lines, fs)) return { lines, fs };
    }
  }
  return null;
}

// --- Draw: rings first, then leaves and their names ---------------------------
const g = chart.renderer.g("circle-packing").add();
const withTip = (el, text) => {
  const tip = document.createElementNS("http://www.w3.org/2000/svg", "title");
  tip.textContent = text;
  el.element.appendChild(tip);
};

for (const s of shapes.filter((n) => !n.leaf)) {
  if (s.depth === 0) {
    withTip(chart.renderer.circle(s.x, s.y, s.r).attr({ fill: "transparent", stroke: t.grid, "stroke-width": 1.5 }).add(g), `repository — ${formatSize(s.value)} total`);
    continue;
  }
  const color = categoryColor(s.categoryIndex);
  const ring = chart.renderer
    .circle(s.x, s.y, s.r)
    .attr({ fill: hexToRgba(color, s.depth === 1 ? 0.1 : 0.17), stroke: color, "stroke-width": s.depth === 1 ? 2.5 : 1.8 })
    .add(g);
  withTip(ring, `${s.prefix}${s.label} — ${formatSize(s.value)} total`);
}

for (const s of shapes.filter((n) => !n.leaf && n.depth > 0)) {
  chart.renderer
    .text(s.labelText, s.x, s.y - s.r + s.topGap + s.fontSize)
    .attr({ align: "center" })
    .css({ color: t.ink, fontSize: `${s.fontSize}px`, fontWeight: "600" })
    .add(g);
}

for (const s of shapes.filter((n) => n.leaf)) {
  const color = categoryColor(s.categoryIndex);
  const dot = chart.renderer.circle(s.x, s.y, s.r).attr({ fill: color, stroke: t.pageBg, "stroke-width": 1.5 }).add(g);
  withTip(dot, `${s.prefix}${s.label} — ${formatSize(s.value)}`);
  const fit = leafLabel(s.label, s.r);
  if (!fit) continue;
  const lineHeight = fit.fs * 1.15;
  fit.lines.forEach((line, i) => {
    const centre = s.y + (i - (fit.lines.length - 1) / 2) * lineHeight;
    chart.renderer
      .text(line, s.x, centre + fit.fs * 0.35)
      .attr({ align: "center" })
      .css({ color: contrastInk(color), fontSize: `${fit.fs}px`, fontWeight: "500" })
      .add(g);
  });
}

// Static-frame timing signal for the harness.
window.__anyplotReady = true;
