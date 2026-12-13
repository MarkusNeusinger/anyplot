// anyplot.ai
// network-hierarchical: Hierarchical Network Graph with Tree Layout
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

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
// Rows are de-duplicated by node; a row whose parent is absent hangs off the first root
const rows = Array.from(d3.group(data, (d) => d[NODE]).values(), (g) => g[0]);
const ids = new Set(rows.map((d) => d[NODE]));
const rootId = (rows.find((d) => d[PARENT] == null || !ids.has(d[PARENT])) ?? rows[0])[NODE];
const root = d3
  .stratify()
  .id((d) => d[NODE])
  .parentId((d) => (d[NODE] === rootId ? null : ids.has(d[PARENT]) && d[PARENT] !== d[NODE] ? d[PARENT] : rootId))(rows);
const maxDepth = d3.max(root.descendants(), (d) => d.depth);

// Left-to-right tree: each depth level is one column, so depth reads from x
const margin = { top: 170, right: 190, bottom: 50, left: 70 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;
d3.tree().size([ih, iw]).separation((a, b) => (a.parent === b.parent ? 1 : 1.3))(root);

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// Depth is ordered, so levels step through the Imprint marks ramp (Root = low end)
const ramp = d3
  .scaleLinear()
  .domain(t.seqMarks.map((s) => s[0]))
  .range(t.seqMarks.map((s) => s[1]));
const depthColor = (depth) => ramp(maxDepth > 0 ? depth / maxDepth : 0);
const depthRadius = (depth) => [13, 10.5, 9, 7.5, 6.5][Math.min(depth, 4)];

// Edges: curved parent-child links, no arrows
g.selectAll("path.link")
  .data(root.links())
  .join("path")
  .attr("class", "link")
  .attr("d", d3.linkHorizontal().x((d) => d.y).y((d) => d.x))
  .attr("fill", "none")
  .attr("stroke", t.grid)
  .attr("stroke-width", 1.8);

const node = g
  .selectAll("g.node")
  .data(root.descendants())
  .join("g")
  .attr("class", "node")
  .attr("transform", (d) => `translate(${d.y},${d.x})`);

node
  .append("circle")
  .attr("r", (d) => depthRadius(d.depth))
  .attr("fill", (d) => depthColor(d.depth))
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 1.5);

// Leaf labels sit right of their node; folder labels sit above-left, clear of
// the child edges that leave to the right
node
  .append("text")
  .attr("x", (d) => (d.children ? (d.depth === 0 ? -4 : 2) : depthRadius(d.depth) + 8))
  .attr("y", (d) => (d.children ? -(depthRadius(d.depth) + 12) : 0))
  .attr("dy", "0.32em")
  .attr("text-anchor", (d) => (d.children ? (d.depth === 0 ? "start" : "middle") : "start"))
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 4)
  .attr("paint-order", "stroke")
  .attr("fill", t.inkSoft)
  .style("font-size", (d) => (d.depth === 0 ? "19px" : "16px"))
  .style("font-weight", (d) => (d.depth === 0 ? "600" : "400"))
  .text((d) => d.id);

// Legend: depth level meaning, one row under the title
const legendData = d3.range(maxDepth + 1).map((depth) => ({
  depth,
  label: depth === 0 ? "Root" : `Depth ${depth}`,
}));
const legendItemWidth = 150;
const legendY = 100;
const legendStartX = width / 2 - (legendData.length * legendItemWidth) / 2 + legendItemWidth / 2;

const legend = svg.append("g");
legendData.forEach((d, i) => {
  const gx = legendStartX + i * legendItemWidth;
  legend
    .append("circle")
    .attr("cx", gx)
    .attr("cy", legendY)
    .attr("r", 8)
    .attr("fill", depthColor(d.depth))
    .attr("stroke", t.pageBg)
    .attr("stroke-width", 1.5);
  legend
    .append("text")
    .attr("x", gx + 16)
    .attr("y", legendY)
    .attr("dy", "0.32em")
    .attr("fill", t.inkSoft)
    .style("font-size", "16px")
    .text(d.label);
});

// Title
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 50)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "26px")
  .style("font-weight", "600")
  .text("network-hierarchical · javascript · d3 · anyplot.ai");
