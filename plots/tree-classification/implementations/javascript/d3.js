// anyplot.ai
// tree-classification: Fitted Classification Tree Diagram with Split Rules
// Library: d3 7.9.2 | JavaScript 22.24.0
// Quality: 90/100 | Created: 2026-12-22
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 150, right: 40, bottom: 40, left: 40 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Columns: set these to your data's column names
const NODE_ID = "Node";  // role: node_id
const PARENT_ID = "Parent";  // role: parent_id
const BRANCH = "Branch";  // role: branch
const SPLIT_RULE = "Split rule";  // role: split_rule
const N_SAMPLES = "Applicants";  // role: n_samples
const PREDICTION = "Predicted outcome";  // role: prediction
const CLASS_SHARE = "Share of predicted outcome";  // role: class_share

// Data: replace this block with your own records, one object per row
// A credit scoring tree fitted to 2,000 invented past loan applicants
const data = [
  { [NODE_ID]: "n1", [PARENT_ID]: null, [BRANCH]: null, [SPLIT_RULE]: "Debt-to-income ≤ 36 %", [N_SAMPLES]: 2000, [PREDICTION]: "repaid", [CLASS_SHARE]: 0.695 },
  { [NODE_ID]: "n2", [PARENT_ID]: "n1", [BRANCH]: "yes", [SPLIT_RULE]: "Late payments (12 mo) ≤ 1", [N_SAMPLES]: 1260, [PREDICTION]: "repaid", [CLASS_SHARE]: 0.817 },
  { [NODE_ID]: "n3", [PARENT_ID]: "n1", [BRANCH]: "no", [SPLIT_RULE]: "Annual income ≥ 60k USD", [N_SAMPLES]: 740, [PREDICTION]: "default", [CLASS_SHARE]: 0.514 },
  { [NODE_ID]: "n4", [PARENT_ID]: "n2", [BRANCH]: "yes", [SPLIT_RULE]: "Credit history ≥ 3 years", [N_SAMPLES]: 1080, [PREDICTION]: "repaid", [CLASS_SHARE]: 0.898 },
  { [NODE_ID]: "n5", [PARENT_ID]: "n2", [BRANCH]: "no", [SPLIT_RULE]: null, [N_SAMPLES]: 180, [PREDICTION]: "default", [CLASS_SHARE]: 0.667 },
  { [NODE_ID]: "n6", [PARENT_ID]: "n3", [BRANCH]: "yes", [SPLIT_RULE]: "Loan-to-value ≤ 80 %", [N_SAMPLES]: 440, [PREDICTION]: "repaid", [CLASS_SHARE]: 0.682 },
  { [NODE_ID]: "n7", [PARENT_ID]: "n3", [BRANCH]: "no", [SPLIT_RULE]: null, [N_SAMPLES]: 300, [PREDICTION]: "default", [CLASS_SHARE]: 0.8 },
  { [NODE_ID]: "n8", [PARENT_ID]: "n4", [BRANCH]: "yes", [SPLIT_RULE]: null, [N_SAMPLES]: 860, [PREDICTION]: "repaid", [CLASS_SHARE]: 0.953 },
  { [NODE_ID]: "n9", [PARENT_ID]: "n4", [BRANCH]: "no", [SPLIT_RULE]: null, [N_SAMPLES]: 220, [PREDICTION]: "repaid", [CLASS_SHARE]: 0.682 },
  { [NODE_ID]: "n10", [PARENT_ID]: "n6", [BRANCH]: "yes", [SPLIT_RULE]: null, [N_SAMPLES]: 280, [PREDICTION]: "repaid", [CLASS_SHARE]: 0.821 },
  { [NODE_ID]: "n11", [PARENT_ID]: "n6", [BRANCH]: "no", [SPLIT_RULE]: null, [N_SAMPLES]: 160, [PREDICTION]: "default", [CLASS_SHARE]: 0.563 },
];

// Plot: reads only data and the constants above
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// Classes in order of appearance; repaid / default take the semantic green and red of Imprint
const classes = [...new Set(data.map((d) => d[PREDICTION]))];
const SEMANTIC = { repaid: t.palette[0], default: t.palette[4] };
const pool = t.palette.filter((c) => !classes.some((k) => SEMANTIC[k] === c));
let next = 0;
const color = new Map(classes.map((k) => [k, SEMANTIC[k] ?? pool[next++]]));

// Purer nodes take a stronger tone: share from chance level (1 / classes) up to 1
const chance = 1 / Math.max(classes.length, 2);
const tone = d3.scaleLinear().domain([chance, 1]).range([0.22, 1]).clamp(true);
const fillOf = (d) => d3.interpolateRgb(t.pageBg, color.get(d[PREDICTION]))(d[CLASS_SHARE] == null ? 0.22 : tone(d[CLASS_SHARE]));
const luminance = (c) => {
  const { r, g: gr, b } = d3.rgb(c);
  const lin = (v) => ((v /= 255) <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4);
  return 0.2126 * lin(r) + 0.7152 * lin(gr) + 0.0722 * lin(b);
};
const isLight = window.ANYPLOT_THEME !== "dark";
const darkInk = isLight ? t.ink : t.pageBg;
const lightInk = isLight ? t.pageBg : t.ink;
const inkOn = (fill) => {
  const l = luminance(fill);
  return (l + 0.05) / (luminance(darkInk) + 0.05) >= (luminance(lightInk) + 0.05) / (l + 0.05) ? darkInk : lightInk;
};

// Tree layout: one row per node id; several roots (or unknown parents) hang under a hidden root
const byId = new Map();
for (const d of data) if (d[NODE_ID] != null && !byId.has(d[NODE_ID])) byId.set(d[NODE_ID], d);
const rows = [...byId.values()];
const forest = rows.filter((d) => !byId.has(d[PARENT_ID])).length > 1;
const HIDDEN = "\u0000root";
const root = d3.stratify()
  .id((d) => d[NODE_ID])
  .parentId((d) => (d[NODE_ID] === HIDDEN ? null : byId.has(d[PARENT_ID]) ? d[PARENT_ID] : forest ? HIDDEN : null))(
    forest ? [{ [NODE_ID]: HIDDEN }, ...rows] : rows,
  );
// The yes child always on the left
root.sort((a, b) => (a.data[BRANCH] === "yes" ? 0 : 1) - (b.data[BRANCH] === "yes" ? 0 : 1));
const top = forest ? 1 : 0;
const levels = root.height + 1 - top;
const boxH = Math.min(104, (ih / levels) * 0.62);
d3.tree().size([iw, 1]).separation((a, b) => (a.parent === b.parent ? 1 : 1.15))(root);
const nodes = root.descendants().filter((n) => n.depth >= top);
for (const n of nodes) n.y = ((n.depth - top) * (ih - boxH)) / Math.max(1, levels - 1);
const links = root.links().filter((l) => l.source.depth >= top);

// Box width from the tightest gap between neighbours on one level
let gap = iw;
for (const level of d3.group(nodes, (n) => n.depth).values()) {
  const xs = level.map((n) => n.x).sort((a, b) => a - b);
  for (let i = 1; i < xs.length; i++) gap = Math.min(gap, xs[i] - xs[i - 1]);
}
const boxW = Math.max(60, Math.min(280, gap - 22));
const fs = Math.max(12, Math.min(17, boxW / 15));
const fmt = d3.format(",");
const share = d3.format(".2f");

// Edges with yes / no labels
g.selectAll("path.edge").data(links).join("path")
  .attr("fill", "none").attr("stroke", t.inkSoft).attr("stroke-width", 2.2)
  .attr("d", d3.linkVertical().source((l) => [l.source.x, l.source.y + boxH]).target((l) => [l.target.x, l.target.y]));
g.selectAll("text.branch").data(links.filter((l) => l.target.data[BRANCH])).join("text")
  .attr("x", (l) => (l.source.x + l.target.x) / 2)
  .attr("y", (l) => (l.source.y + boxH + l.target.y) / 2)
  .attr("dy", "0.35em").attr("text-anchor", "middle")
  .attr("fill", t.ink).style("font-size", `${fs}px`).style("font-weight", "600").style("font-style", "italic")
  .attr("stroke", t.pageBg).attr("stroke-width", 7).attr("paint-order", "stroke")
  .text((l) => l.target.data[BRANCH]);

// Node boxes
const node = g.selectAll("g.node").data(nodes).join("g")
  .attr("transform", (n) => `translate(${n.x - boxW / 2},${n.y})`);
node.append("rect").attr("width", boxW).attr("height", boxH).attr("rx", 10)
  .attr("fill", (n) => fillOf(n.data))
  .attr("stroke", (n) => (n.children ? t.inkSoft : color.get(n.data[PREDICTION])))
  .attr("stroke-width", (n) => (n.children ? 1.5 : 3));
node.each(function (n) {
  const d = n.data;
  const ink = inkOn(fillOf(d));
  const lines = [
    ...(n.children ? [{ text: d[SPLIT_RULE] ?? "", weight: 700, size: fs * 1.05 }] : []),
    { text: `n = ${d[N_SAMPLES] == null ? "–" : fmt(d[N_SAMPLES])}`, weight: 400, size: fs },
    { text: `${d[PREDICTION]} · ${d[CLASS_SHARE] == null ? "–" : share(d[CLASS_SHARE])}`, weight: n.children ? 400 : 700, size: fs * (n.children ? 1 : 1.05) },
  ];
  const step = boxH / (lines.length + 1);
  d3.select(this).selectAll("text").data(lines).join("text")
    .attr("x", boxW / 2).attr("y", (_, i) => step * (i + 1)).attr("dy", "0.35em").attr("text-anchor", "middle")
    .attr("fill", ink).style("font-size", (l) => `${l.size}px`).style("font-weight", (l) => l.weight)
    .text((l) => l.text);
});

// Legend: one ramp per class, from a mixed node to a pure one
const legend = svg.append("g").attr("transform", `translate(${width - margin.right - 300},${58})`);
legend.append("text").attr("x", 0).attr("y", 0).attr("fill", t.ink)
  .style("font-size", "15px").style("font-weight", "600").text(PREDICTION);
const defs = svg.append("defs");
classes.forEach((k, i) => {
  const grad = defs.append("linearGradient").attr("id", `tone-${i}`);
  grad.append("stop").attr("offset", "0%").attr("stop-color", d3.interpolateRgb(t.pageBg, color.get(k))(0.22));
  grad.append("stop").attr("offset", "100%").attr("stop-color", color.get(k));
  const row = legend.append("g").attr("transform", `translate(0,${18 + i * 30})`);
  row.append("rect").attr("width", 150).attr("height", 20).attr("rx", 4)
    .attr("fill", `url(#tone-${i})`).attr("stroke", t.grid);
  row.append("text").attr("x", 162).attr("y", 10).attr("dy", "0.35em").attr("fill", t.inkSoft)
    .style("font-size", "15px").text(k);
});
const keyY = 18 + classes.length * 30 + 4;
legend.append("text").attr("x", 0).attr("y", keyY).attr("dy", "0.7em").attr("fill", t.inkSoft)
  .style("font-size", "13px").text(`share ${share(chance)} (mixed)`);
legend.append("text").attr("x", 150).attr("y", keyY).attr("dy", "0.7em").attr("text-anchor", "end").attr("fill", t.inkSoft)
  .style("font-size", "13px").text("1.00");

// Title
const title = "Loan Repayment Model · tree-classification · javascript · d3 · anyplot.ai";
svg.append("text").attr("x", margin.left).attr("y", 48).attr("fill", t.ink)
  .style("font-size", `${Math.round(24 * Math.min(1, 67 / title.length))}px`).style("font-weight", "600")
  .text(title);
svg.append("text").attr("x", margin.left).attr("y", 80).attr("fill", t.inkSoft).style("font-size", "16px")
  .text(`Each split sends ${N_SAMPLES.toLowerCase()} left when the rule holds (yes) · boxes show count, ${PREDICTION.toLowerCase()} and its share`);
