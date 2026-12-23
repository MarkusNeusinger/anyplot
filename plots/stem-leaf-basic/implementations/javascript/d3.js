// anyplot.ai
// stem-leaf-basic: Stem-and-Leaf Plot for Small Numeric Samples
// Library: d3 7.9.2 | JavaScript 22.24.0
// Quality: 87/100 | Created: 2026-12-23
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const MONO = "'DejaVu Sans Mono', 'Liberation Mono', ui-monospace, monospace";

// Columns: set these to your data's column names
const TURNAROUND = "Truck turnaround time (min)";  // role: value
const HUB = "Distribution hub";  // role: group

// Data: replace this block with your own records, one object per row
const northHub = [42, 45, 47, 51, 52, 53, 55, 55, 56, 58, 59, 61, 62, 62, 63, 64, 66, 67, 68, 71, 73, 74, 76, 79, 83, 86];
const southHub = [48, 57, 59, 63, 65, 66, 68, 69, 71, 72, 72, 74, 75, 77, 78, 78, 81, 82, 84, 85, 86, 87, 88, 104];
const data = [
  ...northHub.map((v) => ({ [TURNAROUND]: v, [HUB]: "North Hub" })),
  ...southHub.map((v) => ({ [TURNAROUND]: v, [HUB]: "South Hub" })),
];

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[TURNAROUND] != null);
const groups = [...new Set(rows.map((d) => d[HUB] ?? "All"))];
const color = d3.scaleOrdinal().domain(groups).range(t.palette);

// Leaf unit: one tenth of the decade that spans the data, values rounded to it
const [lo, hi] = d3.extent(rows, (d) => d[TURNAROUND]);
const unit = 10 ** (Math.floor(Math.log10(Math.max(hi - lo, 1))) - 1);
const split = (v) => {
  const r = Math.round(v / unit);
  const stem = Math.floor(r / 10);
  return { stem, leaf: r - stem * 10 };
};
const leaves = rows.map((d) => ({ group: d[HUB] ?? "All", ...split(d[TURNAROUND]) }));
const stems = d3.range(d3.min(leaves, (d) => d.stem), d3.max(leaves, (d) => d.stem) + 1);
const byGroupStem = d3.group(leaves, (d) => d.group, (d) => d.stem);
const maxCount = d3.max(byGroupStem.values(), (m) => d3.max(m.values(), (l) => l.length));

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);

// Layout: two groups sit back to back around the stems, otherwise each group gets a panel to the right
const top = 170;
const bottom = height - 90;
const y = d3.scaleBand().domain(stems).range([top, bottom]).paddingInner(0.12);
const stemWidth = 110;
const backToBack = groups.length === 2;
const stemX = backToBack ? width / 2 : 90 + stemWidth / 2;
const sideWidth = backToBack ? width / 2 - stemWidth / 2 - 90 : (width - stemX - stemWidth / 2 - 80) / groups.length;
const step = Math.min(46, (sideWidth - 40) / maxCount);
const fontSize = Math.min(38, y.bandwidth() * 0.72, step * 1.45);
const panels = groups.map((group, i) => {
  const left = backToBack && i === 0;
  const offset = backToBack ? 0 : i * sideWidth;
  const edge = left ? stemX - stemWidth / 2 : stemX + stemWidth / 2 + offset;
  return { group, edge, dir: left ? -1 : 1 };
});

// Stem column
svg.append("g").selectAll("text").data(stems).join("text")
  .attr("x", stemX).attr("y", (s) => y(s) + y.bandwidth() / 2)
  .attr("text-anchor", "middle").attr("dominant-baseline", "central")
  .attr("fill", t.ink).style("font-family", MONO).style("font-size", `${fontSize}px`).style("font-weight", "600")
  .text((s) => s);

// Dividing lines between the stems and each side's leaves
svg.append("g").selectAll("line").data(panels).join("line")
  .attr("x1", (p) => p.edge).attr("x2", (p) => p.edge)
  .attr("y1", top - 6).attr("y2", bottom + 6)
  .attr("stroke", t.inkSoft).attr("stroke-width", 2.5);

// Leaves: sorted outward from the stem, smallest digit first, at a fixed step
for (const p of panels) {
  const cells = [...(byGroupStem.get(p.group) ?? new Map())].flatMap(([stem, list]) =>
    list.map((l) => l.leaf).sort(d3.ascending).map((leaf, k) => ({ stem, leaf, k })),
  );
  svg.append("g").selectAll("text").data(cells).join("text")
    .attr("x", (c) => p.edge + p.dir * (28 + c.k * step + step / 2))
    .attr("y", (c) => y(c.stem) + y.bandwidth() / 2)
    .attr("text-anchor", "middle").attr("dominant-baseline", "central")
    .attr("fill", color(p.group)).style("font-family", MONO).style("font-size", `${fontSize}px`)
    .text((c) => c.leaf);
  if (groups.length > 1) {
    svg.append("text")
      .attr("x", p.edge + p.dir * 28).attr("y", top - 28)
      .attr("text-anchor", p.dir < 0 ? "end" : "start")
      .attr("fill", color(p.group)).style("font-size", "22px").style("font-weight", "600")
      .text(p.group);
  }
}

// Stem header and reading key, built from the first observation
svg.append("text").attr("x", stemX).attr("y", top - 28).attr("text-anchor", "middle")
  .attr("fill", t.inkSoft).style("font-size", "18px").text("Stem");
const sample = rows[0][TURNAROUND];
const { stem: keyStem, leaf: keyLeaf } = split(sample);
const keyValue = (keyStem * 10 + keyLeaf) * unit;
svg.append("text").attr("x", width / 2).attr("y", height - 36).attr("text-anchor", "middle")
  .attr("fill", t.inkSoft).style("font-size", "18px")
  .text(`Key: ${keyStem} | ${keyLeaf} = ${d3.format(",")(keyValue)}   ·   ${TURNAROUND}, leaf unit ${d3.format(",")(unit)}`);

// Title
svg.append("text").attr("x", width / 2).attr("y", 56).attr("text-anchor", "middle")
  .attr("fill", t.ink).style("font-size", "22px").style("font-weight", "600")
  .text("stem-leaf-basic · javascript · d3 · anyplot.ai");
svg.append("text").attr("x", width / 2).attr("y", 90).attr("text-anchor", "middle")
  .attr("fill", t.inkSoft).style("font-size", "16px")
  .text(`${TURNAROUND} at the loading docks, by ${HUB.toLowerCase()}`);
