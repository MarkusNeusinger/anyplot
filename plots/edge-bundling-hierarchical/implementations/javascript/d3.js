// anyplot.ai
// edge-bundling-hierarchical: Hierarchical Edge Bundling Diagram
// Library: d3 7.9.2 | JavaScript 22.24.0
// Quality: pending | Created: 2026-12-24
//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Constants
const BUNDLING = 0.85; // 0 = straight lines, 1 = full bundling along the hierarchy
const LINK_OPACITY = 0.38;

// Columns: set these to your data's column names
const SOURCE = "Skill offered"; // role: source
const SOURCE_GROUP = "Offering hobby"; // role: source_group
const TARGET = "Skill wanted"; // role: target
const TARGET_GROUP = "Wanted hobby"; // role: target_group
const WEIGHT = "Swap sessions"; // role: weight

// Data: replace this block with your own records, one object per row
// A neighbourhood hobby club's skill-swap board: each row pairs a member who offers
// one skill with a member who wants another, counted in swap sessions held.
const data = (() => {
  let seed = 20261224;
  const rand = () => {
    seed = (seed * 1664525 + 1013904223) % 4294967296;
    return seed / 4294967296;
  };
  const hobbies = {
    Garden: ["Tomato beds", "Herb spiral", "Compost bin", "Rain barrel", "Seed trays", "Fruit pruning"],
    Kitchen: ["Sourdough", "Fermenting", "Jam making", "Fresh pasta", "Spice blends", "Cake icing"],
    Textiles: ["Knitting", "Quilting", "Embroidery", "Machine sewing", "Natural dyeing", "Crochet"],
    Workshop: ["Woodturning", "Joinery", "Furniture repair", "Bike repair", "Soldering", "3D printing"],
    Music: ["Piano", "Ukulele", "Choir", "Home recording", "Guitar setup"],
    Outdoors: ["Birdwatching", "Hiking routes", "Foraging", "Camping", "Night sky", "Fly fishing"],
    Games: ["Board games", "Jigsaw puzzles", "Chess", "Model trains", "Card magic"],
  };
  const names = Object.keys(hobbies);
  // how often members of one hobby swap with each other hobby (rows: offering hobby)
  const affinity = [
    [3, 6, 1, 2, 0.3, 5, 0.3],
    [5, 3, 2, 0.5, 0.5, 2, 1],
    [1, 2, 4, 2, 0.3, 0.5, 1],
    [2, 0.5, 2, 3, 3, 1, 3],
    [0.3, 0.5, 0.3, 3, 4, 0.5, 1],
    [4, 2, 0.5, 1, 0.5, 3, 1],
    [0.3, 1, 1, 3, 1, 1, 3],
  ];
  const groupSize = [7, 6, 5, 6, 3, 5, 4];
  const pick = (weights) => {
    let r = rand() * weights.reduce((a, b) => a + b, 0);
    return weights.findIndex((w) => (r -= w) < 0);
  };
  const rows = [];
  const seen = new Set();
  while (rows.length < 190) {
    const gs = pick(groupSize);
    const gt = pick(affinity[gs]);
    const s = hobbies[names[gs]][Math.floor(rand() * hobbies[names[gs]].length)];
    const tg = hobbies[names[gt]][Math.floor(rand() * hobbies[names[gt]].length)];
    const key = [s, tg].sort().join("|");
    if (s === tg || seen.has(key)) continue;
    seen.add(key);
    rows.push({
      [SOURCE]: s,
      [SOURCE_GROUP]: names[gs],
      [TARGET]: tg,
      [TARGET_GROUP]: names[gt],
      [WEIGHT]: 1 + Math.floor(rand() * rand() * 9),
    });
  }
  return rows;
})();

// Plot: reads only data and the constants above
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const title = "Hobby Club Skill Swaps · edge-bundling-hierarchical · javascript · d3 · anyplot.ai";
const titleSize = Math.max(15, Math.round(22 * Math.min(1, 67 / title.length)));
svg.append("text").attr("x", width / 2).attr("y", 44).attr("text-anchor", "middle")
  .attr("fill", t.ink).style("font-size", `${titleSize}px`).style("font-weight", "600")
  .text(title);
svg.append("text").attr("x", width / 2).attr("y", 72).attr("text-anchor", "middle")
  .attr("fill", t.inkSoft).style("font-size", "16px")
  .text("Links take the color of the hobby that offers the skill");

// Hierarchy: root → hobby group → skill leaf, groups and leaves in the order they appear
const links = data.filter((d) => d[SOURCE] != null && d[TARGET] != null);
const groupOf = new Map();
for (const d of links) {
  if (!groupOf.has(d[SOURCE])) groupOf.set(d[SOURCE], d[SOURCE_GROUP] ?? "Ungrouped");
  if (!groupOf.has(d[TARGET])) groupOf.set(d[TARGET], d[TARGET_GROUP] ?? "Ungrouped");
}
const groups = [...new Set(groupOf.values())];
const color = d3.scaleOrdinal().domain(groups).range(t.palette);
const root = d3.hierarchy({
  children: groups.map((g) => ({
    name: g,
    children: [...groupOf].filter(([, grp]) => grp === g).map(([leaf]) => ({ name: leaf })),
  })),
});

// Layout radius: the circle shrinks by the longest leaf name so labels and group arcs fit
const cx = width / 2;
const cy = 70 + (height - 70) / 2;
const chart = svg.append("g").attr("transform", `translate(${cx},${cy})`);
const labelLayer = chart.append("g");
const labels = labelLayer.selectAll("text").data(root.leaves()).join("text")
  .attr("dy", "0.32em").attr("fill", t.inkSoft).style("font-size", "14px")
  .text((d) => d.data.name);
const maxLabel = d3.max(labels.nodes(), (n) => n.getComputedTextLength()) ?? 0;
const radius = (height - 70) / 2 - maxLabel - 70;

d3.cluster().size([2 * Math.PI, radius])
  .separation((a, b) => (a.parent === b.parent ? 1 : 3))(root);
const leafByName = new Map(root.leaves().map((n) => [n.data.name, n]));

// Links: each follows leaf → group → (center) → group → leaf, bundled with curveBundle
const weights = links.map((d) => d[WEIGHT]).filter((v) => v != null);
const widthScale = d3.scaleSqrt().domain([0, d3.max(weights) ?? 1]).range([0.3, 6]);
const line = d3.lineRadial().curve(d3.curveBundle.beta(BUNDLING))
  .radius((n) => n.y).angle((n) => n.x);
chart.append("g").attr("fill", "none").attr("stroke-linecap", "round")
  .selectAll("path")
  .data(links.slice().sort((a, b) => (a[WEIGHT] ?? 0) - (b[WEIGHT] ?? 0)))
  .join("path")
  .attr("d", (d) => line(leafByName.get(d[SOURCE]).path(leafByName.get(d[TARGET]))))
  .attr("stroke", (d) => color(groupOf.get(d[SOURCE])))
  .attr("stroke-width", (d) => (d[WEIGHT] == null ? 1.2 : widthScale(d[WEIGHT])))
  .attr("stroke-opacity", LINK_OPACITY);

// Leaf dots and names outside the circle, rotated along the radius
chart.append("g").selectAll("circle").data(root.leaves()).join("circle")
  .attr("transform", (d) => `rotate(${(d.x * 180) / Math.PI - 90}) translate(${d.y},0)`)
  .attr("r", 4).attr("fill", (d) => color(d.parent.data.name))
  .attr("stroke", t.pageBg).attr("stroke-width", 1);
labels
  .attr("transform", (d) => `rotate(${(d.x * 180) / Math.PI - 90}) translate(${d.y + 12},0)${d.x >= Math.PI ? " rotate(180)" : ""}`)
  .attr("text-anchor", (d) => (d.x < Math.PI ? "start" : "end"));
labelLayer.raise();

// Group arcs beyond the leaf names, each named along its arc
const step = (2 * Math.PI) / (root.leaves().length + 2 * groups.length);
const arcRadius = radius + maxLabel + 26;
const arcPoint = (r, a) => `${r * Math.sin(a)},${-r * Math.cos(a)}`;
const groupArcs = root.children.map((g) => {
  const xs = g.leaves().map((n) => n.x);
  return { name: g.data.name, a0: d3.min(xs) - step * 0.45, a1: d3.max(xs) + step * 0.45 };
});
chart.append("g").selectAll("path").data(groupArcs).join("path")
  .attr("d", (d) => `M${arcPoint(arcRadius, d.a0)}A${arcRadius},${arcRadius} 0 ${d.a1 - d.a0 > Math.PI ? 1 : 0},1 ${arcPoint(arcRadius, d.a1)}`)
  .attr("fill", "none").attr("stroke", (d) => color(d.name))
  .attr("stroke-width", 7).attr("stroke-linecap", "round");
const defs = svg.append("defs");
groupArcs.forEach((d, i) => {
  const mid = (d.a0 + d.a1) / 2;
  const bottom = mid > Math.PI / 2 && mid < (3 * Math.PI) / 2;
  const r = arcRadius + (bottom ? 26 : 14);
  const sweep = d.a1 - d.a0 > Math.PI ? 1 : 0;
  defs.append("path").attr("id", `group-arc-${i}`)
    .attr("d", bottom
      ? `M${arcPoint(r, d.a1)}A${r},${r} 0 ${sweep},0 ${arcPoint(r, d.a0)}`
      : `M${arcPoint(r, d.a0)}A${r},${r} 0 ${sweep},1 ${arcPoint(r, d.a1)}`);
  chart.append("text").attr("fill", t.ink).style("font-size", "17px").style("font-weight", "600")
    .append("textPath").attr("href", `#group-arc-${i}`)
    .attr("startOffset", "50%").attr("text-anchor", "middle").text(d.name);
});

// Line-width key for the weight
if (weights.length) {
  const key = svg.append("g").attr("transform", `translate(40,${height - 150})`);
  key.append("text").attr("fill", t.ink).style("font-size", "15px").style("font-weight", "600").text(WEIGHT);
  const [lo, hi] = d3.extent(weights);
  const ticks = [...new Set([lo, Math.round((lo + hi) / 2), hi])];
  ticks.forEach((v, i) => {
    const y = 26 + i * 26;
    key.append("line").attr("x1", 0).attr("x2", 48).attr("y1", y).attr("y2", y)
      .attr("stroke", t.inkSoft).attr("stroke-width", widthScale(v)).attr("stroke-linecap", "round");
    key.append("text").attr("x", 60).attr("y", y).attr("dy", "0.32em")
      .attr("fill", t.inkSoft).style("font-size", "14px").text(d3.format(",")(v));
  });
}
