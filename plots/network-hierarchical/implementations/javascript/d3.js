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
// --- Layout: left-to-right tree — one column per depth level, one row per leaf;
// a folder sits at the middle of its children, so equal depth lines up ---------
// Rows are de-duplicated by node; a row whose parent is absent hangs off the first root
const rows = Array.from(d3.group(data, (d) => d[NODE]).values(), (g) => g[0]);
const ids = new Set(rows.map((d) => d[NODE]));
const rootId = (rows.find((d) => d[PARENT] == null || !ids.has(d[PARENT])) ?? rows[0])[NODE];
const root = d3
  .stratify()
  .id((d) => d[NODE])
  .parentId((d) => (d[NODE] === rootId ? null : ids.has(d[PARENT]) && d[PARENT] !== d[NODE] ? d[PARENT] : rootId))(rows);
const maxDepth = d3.max(root.descendants(), (d) => d.depth);

const marginLeft = 70;
const labelRoom = 150; // room right of the deepest column for a leaf name
const top = 190; // title + horizontal legend row above
const bottom = height - 50;
const columnWidth = (width - marginLeft - labelRoom) / Math.max(maxDepth, 1);
const leaves = root.leaves();
const rowHeight = leaves.length > 1 ? (bottom - top) / (leaves.length - 1) : 0;
leaves.forEach((d, i) => {
  d.y = leaves.length > 1 ? top + i * rowHeight : (top + bottom) / 2;
});
root.eachAfter((d) => {
  if (d.children) d.y = (d.children[0].y + d.children[d.children.length - 1].y) / 2;
  d.x = marginLeft + d.depth * columnWidth;
});

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g");

// --- Edges: elbow lines, all children of a parent share one trunk -----------
const edgeColor = t.divMarks[1][1]; // the marks ramp's grey, at least 3:1 on the page in both themes
const elbow = (p) => {
  const trunkX = p.x + columnWidth / 2;
  const ys = p.children.map((c) => c.y);
  return (
    `M${p.x},${p.y}H${trunkX}M${trunkX},${d3.min(ys)}V${d3.max(ys)}` +
    p.children.map((c) => `M${trunkX},${c.y}H${c.x}`).join("")
  );
};
g.selectAll("path.link")
  .data(root.descendants().filter((d) => d.children))
  .join("path")
  .attr("class", "link")
  .attr("d", elbow)
  .attr("fill", "none")
  .attr("stroke", edgeColor)
  .attr("stroke-width", 1.5);

// --- Nodes: depth is ordered, so it runs through the Imprint marks ramp -----
const depthScale = d3
  .scaleLinear()
  .domain(t.seqMarks.map(([p]) => p * Math.max(maxDepth, 1)))
  .range(t.seqMarks.map(([, c]) => c))
  .clamp(true);
const depthColor = (depth) => depthScale(depth);
const depthRadius = (depth) => [12, 9.5, 8, 6.5, 5.5][Math.min(depth, 4)];

const node = g
  .selectAll("g.node")
  .data(root.descendants())
  .join("g")
  .attr("class", "node")
  .attr("transform", (d) => `translate(${d.x},${d.y})`);

node
  .append("circle")
  .attr("r", (d) => depthRadius(d.depth))
  .attr("fill", (d) => depthColor(d.depth))
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 1.5)
  .append("title")
  .text((d) => `${d.id}: depth ${d.depth}, ${d.children ? `${d.children.length} children` : "file"}${d.parent ? `, in ${d.parent.id}` : ""}`);

// Folder names stand centered above their node; file names sit right of theirs
const isFolder = (d) => d.children || d.depth === 0;
node
  .append("text")
  .attr("x", (d) => (isFolder(d) ? 0 : depthRadius(d.depth) + 8))
  .attr("y", (d) => (isFolder(d) ? -(depthRadius(d.depth) + 12) : 0))
  .attr("dy", "0.32em")
  .attr("text-anchor", (d) => (isFolder(d) ? "middle" : "start"))
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 4)
  .attr("paint-order", "stroke")
  .attr("fill", t.inkSoft)
  .style("font-size", (d) => (d.depth === 0 ? "19px" : "16px"))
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
