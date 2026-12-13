// anyplot.ai
// icicle-basic: Basic Icicle Chart
// Library: d3 7.9.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-05

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 90, right: 24, bottom: 24, left: 24 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Columns: set these to your data's column names
const NAME = "name"; // role: name
const PARENT = "parent"; // role: parent
const SIZE = "size_kb"; // role: value

// Data: a small project file tree, one row per node. SIZE is the approximate
// file size in KB on files; folders carry null and sum their children.
const data = [
  { [NAME]: "project", [PARENT]: null, [SIZE]: null },
  { [NAME]: "src", [PARENT]: "project", [SIZE]: null },
  { [NAME]: "components", [PARENT]: "src", [SIZE]: null },
  { [NAME]: "Button.js", [PARENT]: "components", [SIZE]: 23 },
  { [NAME]: "Header.js", [PARENT]: "components", [SIZE]: 17 },
  { [NAME]: "Footer.js", [PARENT]: "components", [SIZE]: 11 },
  { [NAME]: "utils", [PARENT]: "src", [SIZE]: null },
  { [NAME]: "format.js", [PARENT]: "utils", [SIZE]: 12 },
  { [NAME]: "validate.js", [PARENT]: "utils", [SIZE]: 19 },
  { [NAME]: "index.js", [PARENT]: "src", [SIZE]: 6 },
  { [NAME]: "docs", [PARENT]: "project", [SIZE]: null },
  { [NAME]: "README.md", [PARENT]: "docs", [SIZE]: 28 },
  { [NAME]: "CHANGELOG.md", [PARENT]: "docs", [SIZE]: 9 },
  { [NAME]: "tests", [PARENT]: "project", [SIZE]: null },
  { [NAME]: "unit", [PARENT]: "tests", [SIZE]: null },
  { [NAME]: "button.test.js", [PARENT]: "unit", [SIZE]: 15 },
  { [NAME]: "utils.test.js", [PARENT]: "unit", [SIZE]: 10 },
  { [NAME]: "integration", [PARENT]: "tests", [SIZE]: null },
  { [NAME]: "api.test.js", [PARENT]: "integration", [SIZE]: 21 },
  { [NAME]: "assets", [PARENT]: "project", [SIZE]: null },
  { [NAME]: "logo.svg", [PARENT]: "assets", [SIZE]: 34 },
  { [NAME]: "styles.css", [PARENT]: "assets", [SIZE]: 16 },
  { [NAME]: "fonts", [PARENT]: "assets", [SIZE]: null },
  { [NAME]: "Inter.woff2", [PARENT]: "fonts", [SIZE]: 41 },
  { [NAME]: "Mono.woff2", [PARENT]: "fonts", [SIZE]: 26 },
];

// Plot: reads only data and the constants above
// Hierarchy + icicle layout: x-extent encodes value (breadth), y-extent encodes
// depth (root at top, children stacked below).
// Rows whose parent is absent are top-level; several of them share one
// virtual root so any table with a parent column still forms a single tree.
const names = new Set(data.map((d) => d[NAME]));
const isTop = (d) => d[PARENT] == null || !names.has(d[PARENT]);
const tops = data.filter(isTop);
const virtual = { [NAME]: "all", [PARENT]: null, [SIZE]: null };
const single = tops.length === 1;
const rows = single ? data : [virtual, ...data];
const parentOf = (d) => (d === virtual ? null : isTop(d) ? (single ? null : virtual[NAME]) : d[PARENT]);
const root = d3
  .stratify()
  .id((d) => d[NAME])
  .parentId(parentOf)(rows)
  .sum((d) => d[SIZE] || 0)
  .sort((a, b) => b.value - a.value);

d3.partition().size([iw, ih]).padding(1.5)(root);

const nodes = root.descendants();

// --- Color: brand green + Imprint order for each top-level category --------
const categoryScale = d3
  .scaleOrdinal()
  .domain(root.children.map((d) => d.data[NAME]))
  .range(t.palette);

const categoryOf = (node) => {
  let ancestor = node;
  while (ancestor.depth > 1) ancestor = ancestor.parent;
  return ancestor.data[NAME];
};

// Root uses a muted neutral (not raw t.ink) so it doesn't flip between a
// stark black block (light) and a stark white block (dark) like the rest
// of the chrome — a softer, less dominant theme transition.
const fillOf = (node) => (node.depth === 0 ? t.inkSoft : categoryScale(categoryOf(node)));

// --- Label contrast: pick dark/light ink from the cell's own fill luminance
const LABEL_DARK = "#1A1A17";
const LABEL_LIGHT = "#F0EFE8";
const relLuminance = (hex) => {
  const c = d3.color(hex).rgb();
  const chan = (v) => {
    v /= 255;
    return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4);
  };
  return 0.2126 * chan(c.r) + 0.7152 * chan(c.g) + 0.0722 * chan(c.b);
};
const labelColorOf = (node) => (relLuminance(fillOf(node)) > 0.18 ? LABEL_DARK : LABEL_LIGHT);

const truncate = (name, cellWidth) => {
  const maxChars = Math.floor((cellWidth - 12) / 6.4);
  return name.length > maxChars ? `${name.slice(0, Math.max(0, maxChars - 1))}…` : name;
};

// --- SVG mount ---------------------------------------------------------------
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// --- Cells --------------------------------------------------------------------
g.selectAll("rect")
  .data(nodes)
  .join("rect")
  .attr("x", (d) => d.x0)
  .attr("y", (d) => d.y0)
  .attr("width", (d) => Math.max(0, d.x1 - d.x0))
  .attr("height", (d) => Math.max(0, d.y1 - d.y0))
  .attr("fill", (d) => fillOf(d))
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 2);

// --- Labels: only where a cell has room ---------------------------------------
g.selectAll("text")
  .data(nodes.filter((d) => d.x1 - d.x0 > 60 && d.y1 - d.y0 > 22))
  .join("text")
  .attr("x", (d) => d.x0 + 8)
  .attr("y", (d) => (d.y0 + d.y1) / 2)
  .attr("dominant-baseline", "middle")
  .style("font-size", "14px")
  .style("font-weight", (d) => (d.depth === 0 ? "600" : "400"))
  .attr("fill", (d) => labelColorOf(d))
  .text((d) => truncate(d.data[NAME],d.x1 - d.x0));

// --- Title ----------------------------------------------------------------
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 44)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text("icicle-basic · javascript · d3 · anyplot.ai");
