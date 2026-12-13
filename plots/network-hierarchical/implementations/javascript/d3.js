// anyplot.ai
// network-hierarchical: Hierarchical Network Graph with Tree Layout
// Library: d3 7.9.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-02

//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Columns: set these to your data's column names
const NODE = "Node"; // role: node
const PARENT = "Parent"; // role: parent

// Data: a repository directory tree, one row per node (parent null at the root)
const data = [
  { [NODE]: "project/", [PARENT]: null },
  { [NODE]: "README.md", [PARENT]: "project/" },
  { [NODE]: "package.json", [PARENT]: "project/" },
  { [NODE]: "src/", [PARENT]: "project/" },
  { [NODE]: "components/", [PARENT]: "src/" },
  { [NODE]: "Button.tsx", [PARENT]: "components/" },
  { [NODE]: "Card.tsx", [PARENT]: "components/" },
  { [NODE]: "utils/", [PARENT]: "src/" },
  { [NODE]: "format.ts", [PARENT]: "utils/" },
  { [NODE]: "api/", [PARENT]: "src/" },
  { [NODE]: "client.ts", [PARENT]: "api/" },
  { [NODE]: "v2/", [PARENT]: "api/" },
  { [NODE]: "endpoints.ts", [PARENT]: "v2/" },
  { [NODE]: "hooks/", [PARENT]: "src/" },
  { [NODE]: "useAuth.ts", [PARENT]: "hooks/" },
  { [NODE]: "tests/", [PARENT]: "project/" },
  { [NODE]: "unit/", [PARENT]: "tests/" },
  { [NODE]: "button.test.ts", [PARENT]: "unit/" },
  { [NODE]: "integration/", [PARENT]: "tests/" },
  { [NODE]: "api.test.ts", [PARENT]: "integration/" },
  { [NODE]: "docs/", [PARENT]: "project/" },
  { [NODE]: "quickstart.md", [PARENT]: "docs/" },
  { [NODE]: "reference/", [PARENT]: "docs/" },
  { [NODE]: "api.md", [PARENT]: "reference/" },
  { [NODE]: "config/", [PARENT]: "project/" },
  { [NODE]: "env/", [PARENT]: "config/" },
  { [NODE]: ".env.example", [PARENT]: "env/" },
];

// Plot
// --- Layout: radial tree — angle spreads siblings around a full circle,
// radius directly encodes depth, giving leaf labels far more room than a
// linear column and making organizational depth read at a glance ----------
// Rows are de-duplicated by node; a row whose parent is absent hangs off the first root
const rows = Array.from(d3.group(data, (d) => d[NODE]).values(), (g) => g[0]);
const ids = new Set(rows.map((d) => d[NODE]));
const rootId = (rows.find((d) => d[PARENT] == null || !ids.has(d[PARENT])) ?? rows[0])[NODE];
const root = d3
  .stratify()
  .id((d) => d[NODE])
  .parentId((d) => (d[NODE] === rootId ? null : ids.has(d[PARENT]) && d[PARENT] !== d[NODE] ? d[PARENT] : rootId))(rows);
const maxDepth = d3.max(root.descendants(), (d) => d.depth);

const titleZone = 150; // title + horizontal legend row
const bottomMargin = 30;
const availableHeight = height - titleZone - bottomMargin;
const labelPadding = 110; // room for outward-pointing leaf labels
const maxRadius = Math.min(width, availableHeight) / 2 - labelPadding;
const cx = width / 2;
const cy = titleZone + availableHeight / 2;

const treeLayout = d3
  .tree()
  .size([2 * Math.PI, maxRadius])
  .separation((a, b) => (a.parent === b.parent ? 1 : 2) / a.depth);
treeLayout(root);

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${cx},${cy})`);

// --- Edges: radial parent-child links, no arrows ----------------------------
const linkGen = d3.linkRadial().angle((d) => d.x).radius((d) => d.y);

g.selectAll("path.link")
  .data(root.links())
  .join("path")
  .attr("class", "link")
  .attr("d", linkGen)
  .attr("fill", "none")
  .attr("stroke", t.grid)
  .attr("stroke-width", 1.5);

// --- Nodes: one categorical color per depth level (root always palette[0]) --
const depthColor = (depth) => t.palette[Math.min(depth, t.palette.length - 1)];
const depthRadius = (depth) => [12, 9.5, 8, 6.5, 5.5][Math.min(depth, 4)];

const node = g
  .selectAll("g.node")
  .data(root.descendants())
  .join("g")
  .attr("class", "node")
  .attr("transform", (d) => `rotate(${(d.x * 180) / Math.PI - 90}) translate(${d.y},0)`);

node
  .append("circle")
  .attr("r", (d) => depthRadius(d.depth))
  .attr("fill", (d) => depthColor(d.depth))
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 1.5);

// Leaf labels continue outward along their ray; folder labels sit beside the
// ray, above it, so the child nodes on the ray never cover them
const flip = (d) => d.x >= Math.PI;
node
  .append("text")
  .attr("x", (d) => (d.depth === 0 ? 0 : (flip(d) ? -1 : 1) * (d.children ? depthRadius(d.depth) + 2 : depthRadius(d.depth) + 8)))
  .attr("y", (d) => (d.depth === 0 ? 34 : d.children ? (flip(d) ? 1 : -1) * 14 : 0))
  .attr("dy", "0.32em")
  .attr("text-anchor", (d) => (d.depth === 0 ? "middle" : flip(d) ? "end" : "start"))
  .attr("transform", (d) => (d.depth === 0 ? `rotate(${90 - (d.x * 180) / Math.PI})` : flip(d) ? "rotate(180)" : null))
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 4)
  .attr("paint-order", "stroke")
  .attr("fill", t.inkSoft)
  .style("font-size", (d) => (d.depth === 0 ? "17px" : "14px"))
  .style("font-weight", (d) => (d.depth === 0 ? "600" : "400"))
  .text((d) => d.id);

// --- Legend: depth level meaning, one row under the title -------------------
const legendData = d3.range(maxDepth + 1).map((depth) => ({
  depth,
  label: depth === 0 ? "Root" : `Depth ${depth}`,
}));
const legendItemWidth = 140;
const legendY = 95;
const legendStartX = width / 2 - (legendData.length * legendItemWidth) / 2 + legendItemWidth / 2;

const legend = svg.append("g");
legendData.forEach((d, i) => {
  const gx = legendStartX + i * legendItemWidth;
  legend
    .append("circle")
    .attr("cx", gx)
    .attr("cy", legendY)
    .attr("r", 7)
    .attr("fill", depthColor(d.depth))
    .attr("stroke", t.pageBg)
    .attr("stroke-width", 1.5);
  legend
    .append("text")
    .attr("x", gx + 14)
    .attr("y", legendY)
    .attr("dy", "0.32em")
    .attr("fill", t.inkSoft)
    .style("font-size", "14px")
    .text(d.label);
});

// --- Title --------------------------------------------------------------
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 44)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text("network-hierarchical · javascript · d3 · anyplot.ai");
