// anyplot.ai
// tree-decision: Decision Tree Visualization with Probabilities
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 120, right: 250, bottom: 60, left: 140 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Columns: set these to your data's column names
const NODE_ID = "node_id"; // role: node_id
const NODE_TYPE = "node_type"; // role: node_type
const PARENT_ID = "parent_id"; // role: parent_id
const BRANCH_LABEL = "branch_label"; // role: branch_label
const PROBABILITY = "probability"; // role: probability
const PAYOFF = "payoff"; // role: payoff
const EMV = "emv"; // role: emv
const PRUNED = "pruned"; // role: pruned
const NODE_LABEL = "node_label"; // role: extra

// Data: replace this block with your own records, one object per node (parent_id null for the root)
// Two-stage product-launch decision, in $ millions. Rollback EMVs are given per node:
// C3 = 0.7*12.0 + 0.3*1.0 = 8.7, D1 = max(Expand 8.7, Hold 6.0) = 8.7,
// C1 = 0.6*8.7 + 0.4*(-2.0) = 4.42, C2 = 0.6*3.5 + 0.4*1.0 = 2.5, D0 = max(4.42, 2.5, 0) = 4.42.
const node = (id, type, parent, branch, probability, payoff, emv, pruned, label) => ({
  [NODE_ID]: id,
  [NODE_TYPE]: type,
  [PARENT_ID]: parent,
  [BRANCH_LABEL]: branch,
  [PROBABILITY]: probability,
  [PAYOFF]: payoff,
  [EMV]: emv,
  [PRUNED]: pruned,
  [NODE_LABEL]: label,
});
const data = [
  node("D0", "decision", null, null, null, null, 4.42, false, "Launch Decision"),
  node("C1", "chance", "D0", "Invest", null, null, 4.42, false, "Market Demand"),
  node("D1", "decision", "C1", "High Demand", 0.6, null, 8.7, false, "Expand Capacity?"),
  node("C3", "chance", "D1", "Expand", null, null, 8.7, false, "Competitor Response"),
  node("T5", "terminal", "C3", "No Entry", 0.7, 12.0, null, false, null),
  node("T6", "terminal", "C3", "Entry", 0.3, 1.0, null, false, null),
  node("T4", "terminal", "D1", "Hold", null, 6.0, null, true, null),
  node("T3", "terminal", "C1", "Low Demand", 0.4, -2.0, null, false, null),
  node("C2", "chance", "D0", "License", null, null, 2.5, true, "Market Demand"),
  node("T1", "terminal", "C2", "High Demand", 0.6, 3.5, null, true, null),
  node("T2", "terminal", "C2", "Low Demand", 0.4, 1.0, null, true, null),
  node("T0", "terminal", "D0", "Do Nothing", null, 0.0, null, true, null),
];

// Plot: reads only data and the constants above
// Tolerate tables with repeated ids or missing parents: the first row of an id wins, the
// first row without a known parent is the root, and orphans hang from the root.
const rows = data.filter((d, i) => data.findIndex((e) => e[NODE_ID] === d[NODE_ID]) === i);
const known = new Set(rows.map((d) => d[NODE_ID]));
const rootRow = rows.find((d) => !known.has(d[PARENT_ID])) ?? rows[0];
const root = d3
  .stratify()
  .id((d) => d[NODE_ID])
  .parentId((d) => (d === rootRow ? null : known.has(d[PARENT_ID]) ? d[PARENT_ID] : rootRow[NODE_ID]))(rows);
d3.tree()
  .size([ih, iw])
  .separation((a, b) => (a.parent === b.parent ? 1.3 : 2.2))(root);
for (const d of root.descendants()) {
  d.px = margin.left + d.y;
  d.py = margin.top + d.x;
}
// Pruned terminals that stop short of the deepest live path are stretched to the same
// right edge, so pruned and live paths both use the full width.
for (const d of root.descendants()) {
  if (d.data[NODE_TYPE] === "terminal" && d.data[PRUNED]) d.px = margin.left + iw;
}

// --- Shape geometry -------------------------------------------------------
const SQ = 30; // decision square half-side
const CR = 32; // chance circle radius
const trianglePath = (cx, cy) => `M ${cx - 23},${cy - 22} L ${cx - 23},${cy + 22} L ${cx + 27},${cy} Z`;

const fmt = (v) => `${v < 0 ? "-$" : "$"}${Math.abs(v).toFixed(2)}M`;

// --- SVG mount --------------------------------------------------------------
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);

// --- Links (branches) --------------------------------------------------------
const linkGen = d3.linkHorizontal().x((d) => d.px).y((d) => d.py);
const linkLayer = svg.append("g");

linkLayer
  .selectAll("path.branch")
  .data(root.links())
  .join("path")
  .attr("class", "branch")
  .attr("fill", "none")
  .attr("d", linkGen)
  .attr("stroke", (l) => (l.target.data[PRUNED] ? t.inkSoft : t.palette[0]))
  .attr("stroke-width", (l) => (l.target.data[PRUNED] ? 2 : 3))
  .attr("stroke-dasharray", (l) => (l.target.data[PRUNED] ? "6,5" : null))
  .attr("opacity", (l) => (l.target.data[PRUNED] ? 0.4 : 0.9));

// Branch labels (option name for decision branches, probability for chance branches) sit
// on the curve at its midpoint; a wide page-bg halo interrupts the link behind the text,
// including the gaps between words, so the curve never strikes through a label.
const branchPaths = linkLayer.selectAll("path.branch").nodes();
const links = root.links();
const pointAt = (i, f) => {
  const path = branchPaths[i];
  return path.getPointAtLength(path.getTotalLength() * f);
};
linkLayer
  .selectAll("text.branch-label")
  .data(links)
  .join("text")
  .attr("class", "branch-label")
  .attr("x", (l, i) => pointAt(i, 0.5).x)
  .attr("y", (l, i) => pointAt(i, 0.5).y + 5)
  .attr("text-anchor", "middle")
  .attr("paint-order", "stroke")
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 14)
  .attr("stroke-linejoin", "round")
  .style("font-size", "16px")
  .style("font-weight", "500")
  .attr("fill", t.inkSoft)
  .text((l) => {
    const d = l.target.data;
    return d[PROBABILITY] != null ? `${d[BRANCH_LABEL]} (p=${d[PROBABILITY].toFixed(2)})` : d[BRANCH_LABEL];
  });

// Cross mark on pruned branches, on the curve between the label and the target node
linkLayer
  .selectAll("text.prune-mark")
  .data(links.map((l, i) => ({ l, i })).filter((o) => o.l.target.data[PRUNED]))
  .join("text")
  .attr("class", "prune-mark")
  .attr("x", (o) => pointAt(o.i, 0.8).x)
  .attr("y", (o) => pointAt(o.i, 0.8).y + 6)
  .attr("text-anchor", "middle")
  .attr("paint-order", "stroke")
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 8)
  .style("font-size", "20px")
  .style("font-weight", "700")
  .attr("fill", t.inkSoft)
  .text("✖");

// --- Nodes -------------------------------------------------------------
const nodeLayer = svg.append("g");
const nodeSel = nodeLayer
  .selectAll("g.node")
  .data(root.descendants())
  .join("g")
  .attr("class", "node")
  .attr("opacity", (d) => (d.data[PRUNED] ? 0.45 : 1));

// Decision nodes: squares (Imprint position 1 — always brand green)
nodeSel
  .filter((d) => d.data[NODE_TYPE] === "decision")
  .append("rect")
  .attr("x", (d) => d.px - SQ)
  .attr("y", (d) => d.py - SQ)
  .attr("width", SQ * 2)
  .attr("height", SQ * 2)
  .attr("rx", 6)
  .attr("fill", t.palette[0]);

// Chance nodes: circles (Imprint position 2), with an ink stroke for contrast
nodeSel
  .filter((d) => d.data[NODE_TYPE] === "chance")
  .append("circle")
  .attr("cx", (d) => d.px)
  .attr("cy", (d) => d.py)
  .attr("r", CR)
  .attr("fill", t.palette[1])
  .attr("stroke", t.ink)
  .attr("stroke-width", 1.5);

// Terminal nodes: right-pointing triangles (Imprint position 3)
nodeSel
  .filter((d) => d.data[NODE_TYPE] === "terminal")
  .append("path")
  .attr("d", (d) => trianglePath(d.px, d.py))
  .attr("fill", t.palette[2]);

// Titles above decision/chance nodes
nodeSel
  .filter((d) => d.data[NODE_TYPE] !== "terminal")
  .append("text")
  .attr("x", (d) => d.px)
  .attr("y", (d) => d.py - CR - 14)
  .attr("text-anchor", "middle")
  .style("font-size", "14px")
  .style("font-weight", "600")
  .attr("fill", t.ink)
  .text((d) => d.data[NODE_LABEL]);

// EMV adjacent below decision/chance nodes (spec: "inside or adjacent").
// Sized up from 13px so the rollback value — the single most information-dense
// label in the diagram — still reads at the 400px mobile thumbnail scale.
nodeSel
  .filter((d) => d.data[NODE_TYPE] !== "terminal")
  .append("text")
  .attr("x", (d) => d.px)
  .attr("y", (d) => d.py + CR + 20)
  .attr("text-anchor", "middle")
  .style("font-size", "16px")
  .style("font-weight", "700")
  .attr("fill", t.inkSoft)
  .text((d) => `EMV ${fmt(d.data[EMV])}`);

// Terminal payoff label to the right of the triangle tip
nodeSel
  .filter((d) => d.data[NODE_TYPE] === "terminal")
  .append("text")
  .attr("x", (d) => d.px + 36)
  .attr("y", (d) => d.py)
  .attr("dominant-baseline", "middle")
  .style("font-size", "17px")
  .style("font-weight", "700")
  .attr("fill", (d) => (d.data[PAYOFF] < 0 ? t.palette[4] : t.ink))
  .text((d) => fmt(d.data[PAYOFF]));

// --- Legend ---------------------------------------------------------------
const legend = svg.append("g").attr("transform", `translate(${margin.left}, ${height - 42})`);
const legendItems = [
  { shape: "square", fill: t.palette[0], label: "Decision" },
  { shape: "circle", fill: t.palette[1], label: "Chance" },
  { shape: "triangle", fill: t.palette[2], label: "Terminal" },
];
let lx = 0;
for (const item of legendItems) {
  const g = legend.append("g").attr("transform", `translate(${lx}, 0)`);
  if (item.shape === "square") {
    g.append("rect").attr("x", -10).attr("y", -10).attr("width", 20).attr("height", 20).attr("rx", 3).attr("fill", item.fill);
  } else if (item.shape === "circle") {
    g.append("circle").attr("r", 11).attr("fill", item.fill).attr("stroke", t.ink).attr("stroke-width", 1.2);
  } else {
    g.append("path").attr("d", trianglePath(0, 0)).attr("transform", "scale(0.45)").attr("fill", item.fill);
  }
  g.append("text").attr("x", 22).attr("y", 5).style("font-size", "14px").attr("fill", t.inkSoft).text(item.label);
  lx += 140;
}
legend
  .append("line")
  .attr("x1", lx)
  .attr("x2", lx + 32)
  .attr("y1", 0)
  .attr("y2", 0)
  .attr("stroke", t.inkSoft)
  .attr("stroke-width", 2)
  .attr("stroke-dasharray", "6,5")
  .attr("opacity", 0.6);
legend.append("text").attr("x", lx + 42).attr("y", 5).style("font-size", "14px").attr("fill", t.inkSoft).text("Pruned branch");

// --- Title ------------------------------------------------------------------
const TITLE = "Product Launch Decision · tree-decision · javascript · d3 · anyplot.ai";
const titleFontSize = Math.max(15, Math.round(22 * Math.min(1, 67 / TITLE.length)));
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 44)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", `${titleFontSize}px`)
  .style("font-weight", "600")
  .text(TITLE);
