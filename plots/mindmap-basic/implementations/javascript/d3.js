// anyplot.ai
// mindmap-basic: Mind Map with Colored Branches
// Library: d3 7.9.2 | JavaScript 22.24.0
// Quality: 90/100 | Created: 2026-12-23
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Constants
const FONT_SIZES = [26, 22, 18, 16]; // central topic, then one size per level, last repeats
const LINE_TOP = 13; // stroke width of a main branch; each deeper level is thinner
const LINE_TAPER = 0.5;

// Columns: set these to your data's column names
const NODE = "node"; // role: node
const PARENT = "parent"; // role: parent
const LABEL = "label"; // role: label
const ORDER = "sibling_order"; // role: sibling_order

// Data: replace this block with your own records, one object per row
const data = [
  { [NODE]: "cell", [PARENT]: null, [LABEL]: "Commission CNC cell", [ORDER]: null },
  { [NODE]: "equipment", [PARENT]: "cell", [LABEL]: "Equipment", [ORDER]: 1 },
  { [NODE]: "mill", [PARENT]: "equipment", [LABEL]: "5-axis mill", [ORDER]: 1 },
  { [NODE]: "spindle", [PARENT]: "mill", [LABEL]: "Spindle run-in", [ORDER]: 1 },
  { [NODE]: "probe", [PARENT]: "mill", [LABEL]: "Probe calibration", [ORDER]: 2 },
  { [NODE]: "robot", [PARENT]: "equipment", [LABEL]: "Robot loader", [ORDER]: 2 },
  { [NODE]: "coolant", [PARENT]: "equipment", [LABEL]: "Coolant filtration", [ORDER]: 3 },
  { [NODE]: "tooling", [PARENT]: "cell", [LABEL]: "Tooling", [ORDER]: 2 },
  { [NODE]: "fixtures", [PARENT]: "tooling", [LABEL]: "Fixtures", [ORDER]: 1 },
  { [NODE]: "zero_point", [PARENT]: "fixtures", [LABEL]: "Zero-point clamps", [ORDER]: 1 },
  { [NODE]: "soft_jaws", [PARENT]: "fixtures", [LABEL]: "Soft jaws", [ORDER]: 2 },
  { [NODE]: "cutters", [PARENT]: "tooling", [LABEL]: "Cutting tools", [ORDER]: 2 },
  { [NODE]: "presetter", [PARENT]: "tooling", [LABEL]: "Tool presetter", [ORDER]: 3 },
  { [NODE]: "quality", [PARENT]: "cell", [LABEL]: "Quality", [ORDER]: 3 },
  { [NODE]: "first_article", [PARENT]: "quality", [LABEL]: "First article", [ORDER]: 1 },
  { [NODE]: "cmm", [PARENT]: "quality", [LABEL]: "CMM program", [ORDER]: 2 },
  { [NODE]: "spc", [PARENT]: "quality", [LABEL]: "SPC charts", [ORDER]: 3 },
  { [NODE]: "safety", [PARENT]: "cell", [LABEL]: "Safety", [ORDER]: 4 },
  { [NODE]: "risk", [PARENT]: "safety", [LABEL]: "Risk assessment", [ORDER]: 1 },
  { [NODE]: "guarding", [PARENT]: "safety", [LABEL]: "Light curtains", [ORDER]: 2 },
  { [NODE]: "lockout", [PARENT]: "safety", [LABEL]: "Lockout / tagout", [ORDER]: 3 },
  { [NODE]: "staffing", [PARENT]: "cell", [LABEL]: "Staffing", [ORDER]: 5 },
  { [NODE]: "training", [PARENT]: "staffing", [LABEL]: "Operator training", [ORDER]: 1 },
  { [NODE]: "cam", [PARENT]: "training", [LABEL]: "CAM basics", [ORDER]: 1 },
  { [NODE]: "setup", [PARENT]: "training", [LABEL]: "Setup drills", [ORDER]: 2 },
  { [NODE]: "maintenance", [PARENT]: "staffing", [LABEL]: "Maintenance tech", [ORDER]: 2 },
  { [NODE]: "schedule", [PARENT]: "cell", [LABEL]: "Schedule", [ORDER]: 6 },
  { [NODE]: "install", [PARENT]: "schedule", [LABEL]: "Installation", [ORDER]: 1 },
  { [NODE]: "trials", [PARENT]: "schedule", [LABEL]: "Trial runs", [ORDER]: 2 },
  { [NODE]: "ramp_up", [PARENT]: "schedule", [LABEL]: "Ramp-up", [ORDER]: 3 },
];

// Plot: reads only data and the constants above
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);

svg.append("text").attr("x", width / 2).attr("y", 46).attr("text-anchor", "middle")
  .attr("fill", t.ink).style("font-size", "22px").style("font-weight", "600")
  .text("mindmap-basic · javascript · d3 · anyplot.ai");

// Tree from node and parent: the first row without a known parent is the central topic,
// and any further such row hangs from it, so a table with several roots still draws one map
const rows = [...d3.group(data.filter((d) => d[NODE] != null), (d) => d[NODE]).values()].map((g) => g[0]);
const ids = new Set(rows.map((d) => d[NODE]));
const hasParent = (d) => d[PARENT] != null && d[PARENT] !== d[NODE] && ids.has(d[PARENT]);
const topic = rows.find((d) => !hasParent(d));
const root = d3.stratify()
  .id((d) => d[NODE])
  .parentId((d) => (hasParent(d) ? d[PARENT] : d === topic ? null : topic[NODE]))(rows);
// siblings keep their sibling_order, rows without one follow in data order
root.sort((a, b) => {
  const oa = a.data[ORDER] ?? Infinity;
  const ob = b.data[ORDER] ?? Infinity;
  return oa === ob ? 0 : oa - ob;
});
const branches = root.children ?? [];
const color = d3.scaleOrdinal().domain(branches.map((b) => b.id)).range(t.palette);
const fontSize = (n) => FONT_SIZES[Math.min(n.depth, FONT_SIZES.length - 1)];
const lineWidth = (n) => LINE_TOP * LINE_TAPER ** (n.depth - 1);

// Main branches go to the side that holds fewer leaves so far, keeping both sides as even as possible
const sideLeaves = { right: 0, left: 0 };
for (const b of branches) {
  b.side = sideLeaves.right <= sideLeaves.left ? "right" : "left";
  sideLeaves[b.side] += b.leaves().length;
}

const map = svg.append("g").attr("transform", `translate(${width / 2},${(height + 70) / 2})`);
const linkLayer = map.append("g").attr("fill", "none").attr("stroke-linecap", "round").attr("stroke-linejoin", "round");
const labelLayer = map.append("g");

// Labels first, so each line can be as long as its measured text
const labels = labelLayer.selectAll("text").data(root.descendants().slice(1)).join("text")
  .attr("fill", t.ink)
  .style("font-size", (n) => `${fontSize(n)}px`)
  .style("font-weight", (n) => (n.depth === 1 ? 700 : 500))
  .text((n) => n.data[LABEL] ?? n.id);
const PAD = 10;
labels.each(function (n) { n.span = this.getComputedTextLength() + 2 * PAD; });

const centerText = map.append("text").attr("text-anchor", "middle").attr("dominant-baseline", "central")
  .attr("fill", t.pageBg).style("font-size", `${FONT_SIZES[0]}px`).style("font-weight", 700)
  .text(root.data[LABEL] ?? root.id);
const centerHalfW = centerText.node().getComputedTextLength() / 2 + 30;
const centerHalfH = FONT_SIZES[0] * 0.8 + 16;

// Horizontal gap between levels: what the longest label path leaves free on the wider side
const pathSpan = (n) => d3.sum(n.ancestors().slice(0, -1), (a) => a.span);
const maxDepth = d3.max(root.leaves(), (n) => n.depth) ?? 1;
const freeWidth = width / 2 - 40 - centerHalfW - (d3.max(root.leaves(), pathSpan) ?? 0);
const gap = Math.max(28, Math.min(150, freeWidth / maxDepth));

// Vertical positions per side from d3.tree, scaled so the busier side fills the height
const sides = ["right", "left"].map((side) => {
  const sideRoot = d3.hierarchy({ children: branches.filter((b) => b.side === side) }, (d) => d.children);
  d3.tree().nodeSize([1, 1]).separation((a, b) => (a.parent === b.parent ? 1 : 1.5))(sideRoot);
  return { side, sideRoot, extent: d3.extent(sideRoot.leaves(), (n) => n.x) };
});
const spread = d3.max(sides, (s) => s.extent[1] - s.extent[0]) || 1;
const rowH = Math.min(80, (height - 150) / spread);

for (const { side, sideRoot, extent } of sides) {
  const dir = side === "right" ? 1 : -1;
  const mid = (extent[0] + extent[1]) / 2;
  sideRoot.each((p) => {
    if (!p.parent) return;
    const n = p.data; // the stratified node this layout node stands for
    n.dir = dir;
    n.y = (p.x - mid) * rowH;
    const parentEnd = n.depth === 1 ? dir * centerHalfW * 0.5 : n.parent.endX;
    n.startX = n.depth === 1 ? dir * (centerHalfW + gap) : parentEnd + dir * gap;
    n.endX = n.startX + dir * n.span;
    n.fromX = parentEnd;
    n.fromY = n.depth === 1 ? 0 : n.parent.y;
  });
}

// Lines: a smooth curve from the parent's line end into a straight underline that carries the label
const curve = d3.linkHorizontal();
linkLayer.selectAll("path").data(root.descendants().slice(1).sort((a, b) => a.depth - b.depth)).join("path")
  .attr("d", (n) => `${curve({ source: [n.fromX, n.fromY], target: [n.startX, n.y] })}L${n.endX},${n.y}`)
  .attr("stroke", (n) => color(n.ancestors().at(-2).id))
  .attr("stroke-width", lineWidth);

labels
  .attr("x", (n) => n.startX + n.dir * PAD)
  .attr("y", (n) => n.y - lineWidth(n) / 2 - 7)
  .attr("text-anchor", (n) => (n.dir > 0 ? "start" : "end"));

// Central topic: the largest node, in the neutral ink, drawn over the line roots
map.append("rect")
  .attr("x", -centerHalfW).attr("y", -centerHalfH)
  .attr("width", 2 * centerHalfW).attr("height", 2 * centerHalfH)
  .attr("rx", centerHalfH).attr("fill", t.ink);
centerText.raise();
