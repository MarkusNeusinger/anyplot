// anyplot.ai
// circlepacking-basic: Circle Packing Chart
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Columns: set these to your data's column names
const ID = "Path";  // role: id
const PARENT = "Parent";  // role: parent
const VALUE = "Size (KB)";  // role: value
const LABEL = "Name";  // role: label

// Data: repository storage breakdown (folders + files, KB)
// Deterministic LCG so file sizes are reproducible without a real RNG.
let seed = 42;
const nextSize = (min, max) => {
  seed = (Math.imul(seed, 1103515245) + 12345) & 0x7fffffff;
  return min + Math.round((seed / 0x7fffffff) * (max - min));
};

const categories = [
  { id: "src", label: "src/" },
  { id: "assets", label: "assets/" },
  { id: "docs", label: "docs/" },
  { id: "tests", label: "tests/" },
  { id: "config", label: "config/" },
];

const folders = [
  { id: "src-components", parent: "src", label: "components/" },
  { id: "src-hooks", parent: "src", label: "hooks/" },
  { id: "src-utils", parent: "src", label: "utils/" },
  { id: "src-services", parent: "src", label: "services/" },
  { id: "assets-images", parent: "assets", label: "images/" },
  { id: "assets-fonts", parent: "assets", label: "fonts/" },
  { id: "assets-icons", parent: "assets", label: "icons/" },
  { id: "docs-guides", parent: "docs", label: "guides/" },
  { id: "docs-api", parent: "docs", label: "api/" },
  { id: "tests-unit", parent: "tests", label: "unit/" },
  { id: "tests-integration", parent: "tests", label: "integration/" },
];

const filesByParent = {
  "src-components": ["Header.tsx", "Footer.tsx", "Sidebar.tsx", "Chart.tsx", "Modal.tsx", "Button.tsx"],
  "src-hooks": ["useAuth.ts", "useFetch.ts", "useTheme.ts", "useDebounce.ts"],
  "src-utils": ["format.ts", "validate.ts", "parse.ts", "colors.ts", "dates.ts"],
  "src-services": ["api.ts", "storage.ts", "analytics.ts", "sockets.ts"],
  "assets-images": ["hero.png", "logo.png", "banner.png", "avatar.png", "og-image.png"],
  "assets-fonts": ["Inter.woff2", "Mono.woff2", "Serif.woff2"],
  "assets-icons": ["arrow.svg", "check.svg", "close.svg", "search.svg"],
  "docs-guides": ["quickstart.md", "deployment.md", "theming.md", "faq.md"],
  "docs-api": ["reference.md", "changelog.md", "migration.md"],
  "tests-unit": ["format.test.ts", "validate.test.ts", "parse.test.ts", "colors.test.ts", "dates.test.ts", "api.test.ts"],
  "tests-integration": ["auth.spec.ts", "checkout.spec.ts", "search.spec.ts", "onboarding.spec.ts"],
  config: ["tsconfig.json", "eslint.config.js", "vite.config.ts"],
};

const rows = [{ id: "repo", parent: null, value: null, label: "repo/" }];
for (const c of categories) rows.push({ id: c.id, parent: "repo", value: null, label: c.label });
for (const f of folders) rows.push({ id: f.id, parent: f.parent, value: null, label: f.label });
for (const [parent, files] of Object.entries(filesByParent)) {
  const sizeRange = parent === "assets-images" ? [60, 480] : parent.startsWith("assets") ? [10, 90] : [4, 60];
  for (const name of files) {
    rows.push({ id: `${parent}/${name}`, parent, value: nextSize(...sizeRange), label: name });
  }
}
const data = rows.map((r) => ({ [ID]: r.id, [PARENT]: r.parent, [VALUE]: r.value, [LABEL]: r.label }));

// Plot: reads only data and the constants above
// Hierarchy + pack layout
const margin = { top: 110, right: 50, bottom: 50, left: 50 };
const diameter = Math.min(width - margin.left - margin.right, height - margin.top - margin.bottom);

// A table without exactly one top row gets a synthetic root above its top rows.
const ids = new Set(data.map((d) => d[ID]));
const isTop = (d) => d[PARENT] == null || !ids.has(d[PARENT]);
const SYNTHETIC_ROOT = "(root)";
const rowsToPack =
  data.filter(isTop).length === 1
    ? data
    : [
        { [ID]: SYNTHETIC_ROOT, [PARENT]: null, [VALUE]: null, [LABEL]: SYNTHETIC_ROOT },
        ...data.map((d) => (isTop(d) ? { ...d, [PARENT]: SYNTHETIC_ROOT } : d)),
      ];

const root = d3
  .stratify()
  .id((d) => d[ID])
  .parentId((d) => d[PARENT])(rowsToPack)
  .sum((d) => d[VALUE] || 0)
  .sort((a, b) => b.value - a.value);

// Rows without any size cannot be packed: drop them, and folders left empty.
root.eachAfter((d) => {
  if (d.parent && !(d.value > 0)) {
    d.parent.children = d.parent.children.filter((c) => c !== d);
    if (d.parent.children.length === 0) delete d.parent.children;
  }
});

d3.pack().size([diameter, diameter]).padding((d) => (d.depth === 0 ? 12 : d.depth === 1 ? 30 : d.depth === 2 ? 12 + 5 * d.children.length : 3))(root);

// --- Color: hue by top-level category, opacity deepens with nesting --------
const topLevel = rowsToPack.filter((d) => d[PARENT] === root.id).map((d) => d[ID]);
const color = d3.scaleOrdinal(topLevel, t.palette);
const categoryOf = (d) => d.ancestors().find((a) => a.depth === 1);
const opacityByDepth = { 1: 0.16, 2: 0.4, 3: 0.9 };

// --- SVG mount ----------------------------------------------------------------
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg
  .append("g")
  .attr("transform", `translate(${(width - diameter) / 2},${margin.top + (height - margin.top - margin.bottom - diameter) / 2})`);

// Root boundary — outline only, no fill, encompasses every child circle.
g.append("circle")
  .attr("cx", root.x)
  .attr("cy", root.y)
  .attr("r", root.r || 0)
  .attr("fill", "none")
  .attr("stroke", t.grid)
  .attr("stroke-width", 1.5);

const packNodes = root.descendants().filter((d) => d.depth > 0);

// Circles only — nested children are drawn after (and on top of) their parent,
// matching the pack layout's visual containment.
g.selectAll("circle.node")
  .data(packNodes)
  .join("circle")
  .attr("class", "node")
  .attr("cx", (d) => d.x)
  .attr("cy", (d) => d.y)
  .attr("r", (d) => d.r)
  .attr("fill", (d) => color(categoryOf(d).id))
  .attr("fill-opacity", (d) => opacityByDepth[d.depth] ?? 0.9)
  .attr("stroke", (d) => (!d.children ? t.pageBg : t.grid))
  .attr("stroke-width", (d) => (!d.children ? 1.5 : 1));

// Labels are drawn in a later pass so every label paints on top of every
// circle — including a category label that would otherwise sit under its own
// packed children.
const estCharWidth = 0.56;
const fitLabel = (d, fontSize) => {
  const label = String(d.data[LABEL] ?? "");
  const maxChars = Math.max(3, Math.floor((d.r * 1.7) / (fontSize * estCharWidth)));
  return label.length > maxChars ? `${label.slice(0, maxChars - 1)}…` : label;
};

// A label goes where its whole box lies inside the circle it names and clear of
// every circle nested in it: scan candidate positions, take the topmost one.
const boxFits = (node, cx, cy, w, h) => {
  const corners = [[-w / 2, -h / 2], [w / 2, -h / 2], [-w / 2, h / 2], [w / 2, h / 2]];
  if (corners.some(([dx, dy]) => Math.hypot(cx + dx - node.x, cy + dy - node.y) > node.r - 1)) return false;
  return node.descendants().every((n) => {
    if (n === node) return true;
    const nx = Math.max(cx - w / 2, Math.min(n.x, cx + w / 2));
    const ny = Math.max(cy - h / 2, Math.min(n.y, cy + h / 2));
    return Math.hypot(nx - n.x, ny - n.y) > n.r + 1;
  });
};
const clearSpot = (node, w, h) => {
  for (let y = node.y - node.r; y <= node.y + node.r; y += 2) {
    const xs = d3.range(-node.r, node.r + 1, 2).sort((a, b) => Math.abs(a) - Math.abs(b));
    for (const dx of xs) if (boxFits(node, node.x + dx, y + h / 2, w, h)) return { x: node.x + dx, y: y + h / 2 };
  }
  return null;
};

// Folder labels: categories (bold) and the large folders, each placed in clear space.
const labelSizes = [[17, 700], [15, 700], [14, 600], [13, 600], [12, 600]];
const folderLabels = packNodes
  .filter((d) => d.children && d.depth <= 2 && d.r > (d.depth === 1 ? 30 : 60))
  .map((d) => {
    const text = String(d.data[LABEL] ?? "");
    for (const [size, weight] of d.depth === 1 ? labelSizes : labelSizes.slice(1)) {
      const spot = clearSpot(d, text.length * size * 0.56, size * 1.25);
      if (spot) return { ...spot, text, size, weight };
    }
    return null;
  })
  .filter(Boolean);
g.selectAll("text.folder")
  .data(folderLabels)
  .join("text")
  .attr("class", "folder")
  .attr("x", (d) => d.x)
  .attr("y", (d) => d.y)
  .attr("dy", "0.35em")
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", (d) => `${d.size}px`)
  .style("font-weight", (d) => d.weight)
  .text((d) => d.text);

// Leaf labels sit centered — leaves have no children to be covered by. Only
// leaves large enough to stay legible once the PNG is scaled down to a
// mobile-width thumbnail get a label; the font-size floor is raised to match.
// The text color is whichever of ink / page color contrasts more with the fill.
const luminance = (c) => {
  const [r, gr, b] = [c.r, c.g, c.b].map((v) => {
    v /= 255;
    return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4;
  });
  return 0.2126 * r + 0.7152 * gr + 0.0722 * b;
};
const contrast = (a, b) => (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05);
const leafInk = (d) => {
  const fill = d3.interpolateRgb(t.pageBg, color(categoryOf(d).id))(opacityByDepth[3]);
  const lf = luminance(d3.rgb(fill));
  return contrast(lf, luminance(d3.rgb(t.ink))) > contrast(lf, luminance(d3.rgb(t.pageBg))) ? t.ink : t.pageBg;
};
const leafFontSize = (d) => Math.min(16, Math.max(13, d.r / 3));
g.selectAll("text.leaf")
  .data(packNodes.filter((d) => !d.children && d.r > 34))
  .join("text")
  .attr("class", "leaf")
  .attr("x", (d) => d.x)
  .attr("y", (d) => d.y)
  .attr("dy", "0.35em")
  .attr("text-anchor", "middle")
  .attr("fill", leafInk)
  .style("font-size", (d) => `${leafFontSize(d)}px`)
  .text((d) => fitLabel(d, leafFontSize(d)));

// Hover: each circle shows its path and size; labels ignore the pointer.
g.selectAll("text").style("pointer-events", "none");
g.selectAll("circle.node")
  .append("title")
  .text(
    (d) =>
      `${d
        .ancestors()
        .slice(0, -1)
        .reverse()
        .map((a) => String(a.data[LABEL] ?? "").replace(/\/$/, ""))
        .join("/")}${d.children ? "/" : ""}: ${d3.format(",.0f")(d.value)} KB`
  );

// --- Title --------------------------------------------------------------------
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 60)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "24px")
  .style("font-weight", "600")
  .text("circlepacking-basic · javascript · d3 · anyplot.ai");
