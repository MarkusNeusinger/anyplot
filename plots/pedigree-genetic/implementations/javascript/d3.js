// anyplot.ai
// pedigree-genetic: Pedigree Chart for Genetic Inheritance
// Library: d3 7.9.2 | JavaScript 22.24.0
// Quality: pending | Created: 2026-12-23
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 120, right: 320, bottom: 70, left: 120 };

// Constants: pedigree notation, true for any family
const SHAPES = { male: d3.symbolSquare, female: d3.symbolCircle, unknown: d3.symbolSquare };
const SEX_ORDER = { male: 0, unknown: 1, female: 2 };
const SEX_LABELS = { male: "Male", female: "Female", unknown: "Unknown sex" };
const UNKNOWN_SEX = "unknown";
const LEGEND_SEX = "male";  // the shape the legend uses for markings that apply to every sex
const ID_SEPARATOR = "-";  // between generation and position in an ID such as "III-2"

// Columns: set these to your data's column names
const PERSON = "Person";  // role: person_id
const FATHER = "Father";  // role: father_id
const MOTHER = "Mother";  // role: mother_id
const SEX = "Sex";  // role: sex
const AFFECTED = "Affected";  // role: affected
const DECEASED = "Deceased";  // role: deceased
const PROBAND = "Proband";  // role: proband
const TRAIT = "merle";  // the dominant trait the filled symbols carry, named in the key

// Data: replace this block with your own records, one object per row
// An invented sled-dog breeding line tracing a dominant trait over four generations
const rows = [
  ["I-1", null, null, "male", true, true, false],
  ["I-2", null, null, "female", false, true, false],
  ["II-1", null, null, "male", false, false, false],
  ["II-2", "I-1", "I-2", "female", true, false, false],
  ["II-3", "I-1", "I-2", "male", false, true, false],
  ["II-4", "I-1", "I-2", "male", true, false, false],
  ["II-5", null, null, "female", false, false, false],
  ["II-6", "I-1", "I-2", "female", false, false, false],
  ["III-1", "II-1", "II-2", "male", false, false, false],
  ["III-2", null, null, "male", false, false, false],
  ["III-3", "II-1", "II-2", "female", true, false, false],
  ["III-4", "II-1", "II-2", "female", false, false, false],
  ["III-5", "II-4", "II-5", "male", true, false, false],
  ["III-6", null, null, "female", false, false, false],
  ["III-7", "II-4", "II-5", "female", false, false, false],
  ["III-8", "II-4", "II-5", "unknown", true, true, false],
  ["III-9", "II-4", "II-5", "male", false, false, false],
  ["IV-1", "III-2", "III-3", "female", true, false, true],
  ["IV-2", "III-2", "III-3", "male", false, false, false],
  ["IV-3", "III-2", "III-3", "male", true, false, false],
  ["IV-4", "III-5", "III-6", "female", false, false, false],
  ["IV-5", "III-5", "III-6", "male", true, false, false],
];
const data = rows.map(([id, father, mother, sex, affected, deceased, proband]) => ({
  [PERSON]: id, [FATHER]: father, [MOTHER]: mother, [SEX]: sex,
  [AFFECTED]: affected, [DECEASED]: deceased, [PROBAND]: proband,
}));

// Plot: reads only data and the constants above
// People, with generation label and position number split from the ID ("III-2" → "III", 2)
const people = data.filter((d) => d[PERSON] != null).map((d, i) => {
  const id = String(d[PERSON]);
  const cut = id.indexOf(ID_SEPARATOR);
  const [prefix, num] = cut >= 0 ? [id.slice(0, cut), id.slice(cut + 1)] : ["", id];
  const sex = String(d[SEX] ?? UNKNOWN_SEX).toLowerCase();
  return {
    id, prefix, label: num, order: Number.isFinite(+num) ? +num : i,
    father: d[FATHER] == null ? null : String(d[FATHER]),
    mother: d[MOTHER] == null ? null : String(d[MOTHER]),
    sex: sex in SHAPES ? sex : UNKNOWN_SEX,
    affected: d[AFFECTED] === true, deceased: d[DECEASED] === true, proband: d[PROBAND] === true,
  };
});
const byId = new Map(people.map((p) => [p.id, p]));
for (const p of people) p.parents = [p.father, p.mother].filter((id) => id != null && byId.has(id) && id !== p.id);

// Couples follow from shared children; each person has at most one partner
const partner = new Map();
for (const p of people.filter((q) => q.parents.length === 2)) {
  partner.set(p.parents[0], p.parents[1]);
  partner.set(p.parents[1], p.parents[0]);
}

// Generation rows from the parent links: a child sits one row below its parents, a partner in the same row
const gen = new Map(people.map((p) => [p.id, 0]));
for (let pass = 0; pass < people.length; pass++) {
  for (const p of people) {
    let g = p.parents.length ? d3.max(p.parents, (id) => gen.get(id)) + 1 : gen.get(p.id);
    if (partner.has(p.id)) g = Math.max(g, gen.get(partner.get(p.id)));
    gen.set(p.id, Math.min(g, people.length));
  }
}

// Family units: a person with their partner, male on the left; each unit owns the children of its couple
const units = new Map();
const unitOf = (id) => {
  const key = partner.has(id) ? [id, partner.get(id)].sort().join("|") : id;
  if (!units.has(key)) {
    const members = key.split("|").map((m) => byId.get(m))
      .sort((a, b) => SEX_ORDER[a.sex] - SEX_ORDER[b.sex] || a.order - b.order);
    units.set(key, { key, members, children: [], gen: gen.get(id), width: members.length });
  }
  return units.get(key);
};
for (const p of people) unitOf(p.id);
for (const p of people.filter((q) => q.parents.length)) unitOf(p.parents[0]).children.push(p);
for (const u of units.values()) {
  u.children.sort((a, b) => a.order - b.order);
  u.childUnits = [...new Set(u.children.map((c) => unitOf(c.id)))].filter((c) => c !== u);
}

// Widths bottom-up (in slots), then positions top-down: each unit is centred over its children
const byGenDesc = [...units.values()].sort((a, b) => b.gen - a.gen);
for (const u of byGenDesc) u.width = Math.max(u.members.length, d3.sum(u.childUnits, (c) => c.width));
const roots = [...units.values()]
  .filter((u) => u.members.every((m) => m.parents.length === 0))
  .sort((a, b) => a.gen - b.gen || a.members[0].order - b.members[0].order);
const xSlot = new Map();
let cursor = 0;
for (const root of roots) {
  if (root.members.some((m) => xSlot.has(m.id))) continue;
  const queue = [[root, cursor]];
  cursor += root.width + 0.5;
  while (queue.length) {
    const [u, left] = queue.shift();
    u.members.forEach((m, k) => xSlot.set(m.id, left + u.width / 2 + k - (u.members.length - 1) / 2));
    let start = left + (u.width - d3.sum(u.childUnits, (c) => c.width)) / 2;
    for (const c of u.childUnits) {
      if (!c.members.some((m) => xSlot.has(m.id))) queue.push([c, start]);
      start += c.width;
    }
  }
}
const placed = people.filter((p) => xSlot.has(p.id));

// Scales: slots across the plot area, one row per generation
const genRows = [...new Set(placed.map((p) => gen.get(p.id)))].sort(d3.ascending);
const totalSlots = Math.max(1, d3.max(placed, (p) => xSlot.get(p.id)) + 0.5);
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;
const pitch = Math.min(iw / totalSlots, 140);
const x0 = margin.left + (iw - pitch * totalSlots) / 2;
const xOf = (p) => x0 + pitch * xSlot.get(p.id);
const y = d3.scalePoint().domain(genRows).range([margin.top + 30, margin.top + ih - 40]).padding(0.1);
const rowGap = genRows.length > 1 ? y(genRows[1]) - y(genRows[0]) : ih / 2;
const size = Math.min(44, pitch * 0.46, rowGap * 0.3);
const yOf = (p) => y(gen.get(p.id));

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);

// Lines: mating line, drop to the sibship line, short drop to each child, all at right angles
const lines = svg.append("g").attr("stroke", t.inkSoft).attr("stroke-width", 2.5).attr("fill", "none");
for (const u of units.values()) {
  const kids = u.children.filter((c) => xSlot.has(c.id) && u.members.every((m) => xSlot.has(m.id)));
  if (!kids.length) continue;
  const yParent = yOf(u.members[0]);
  const parents = u.members.filter((m) => kids[0].parents.includes(m.id));
  const xMid = d3.mean(parents, xOf);
  if (parents.length === 2) lines.append("line").attr("x1", xOf(parents[0])).attr("x2", xOf(parents[1])).attr("y1", yParent).attr("y2", yParent);
  const ySib = (yParent + yOf(kids[0])) / 2;
  const xs = kids.map(xOf);
  lines.append("path").attr("d", `M${xMid},${parents.length === 2 ? yParent : yParent + size / 2}V${ySib}`);
  lines.append("line").attr("x1", Math.min(xMid, ...xs)).attr("x2", Math.max(xMid, ...xs)).attr("y1", ySib).attr("y2", ySib);
  for (const c of kids) lines.append("line").attr("x1", xOf(c)).attr("x2", xOf(c)).attr("y1", ySib).attr("y2", yOf(c) - size / 2);
}

// Symbols: one common size; squares, circles and diamonds; filled when affected
const symbolArea = { male: size * size, female: (Math.PI * size * size) / 4, unknown: (size * size * 1.15 * 1.15) / 2 };
const symbol = (sex) => d3.symbol().type(SHAPES[sex]).size(symbolArea[sex])();
const nodes = svg.append("g").selectAll("g").data(placed).join("g")
  .attr("transform", (p) => `translate(${xOf(p)},${yOf(p)})`);
nodes.append("path").attr("d", (p) => symbol(p.sex))
  .attr("transform", (p) => (p.sex === UNKNOWN_SEX ? "rotate(45)" : null))
  .attr("fill", (p) => (p.affected ? t.palette[0] : t.pageBg))
  .attr("stroke", t.ink).attr("stroke-width", 2.5);
nodes.filter((p) => p.deceased).append("line")
  .attr("x1", -size * 0.8).attr("y1", size * 0.8).attr("x2", size * 0.8).attr("y2", -size * 0.8)
  .attr("stroke", t.ink).attr("stroke-width", 3);
nodes.append("text").attr("y", size / 2 + 24).attr("text-anchor", "middle")
  .attr("fill", t.inkSoft).style("font-size", "16px").text((p) => p.label);

// Proband arrow from the lower left
svg.append("defs").append("marker").attr("id", "arrowhead").attr("viewBox", "0 0 10 10")
  .attr("refX", 8).attr("refY", 5).attr("markerWidth", 5).attr("markerHeight", 5).attr("orient", "auto")
  .append("path").attr("d", "M0,0L10,5L0,10Z").attr("fill", t.ink);
const arrow = (sel, len) => sel.append("line")
  .attr("x1", -size * 0.55 - len).attr("y1", size * 0.55 + len * 0.75).attr("x2", -size * 0.55).attr("y2", size * 0.55)
  .attr("stroke", t.ink).attr("stroke-width", 3).attr("marker-end", "url(#arrowhead)");
nodes.filter((p) => p.proband).call(arrow, size * 0.9);

// Generation labels in Roman numerals at the left of each row
svg.append("g").selectAll("text").data(genRows).join("text")
  .attr("x", 56).attr("y", (g) => y(g)).attr("dy", "0.35em").attr("text-anchor", "middle")
  .attr("fill", t.ink).style("font-size", "22px").style("font-weight", "600")
  .text((g) => placed.find((p) => gen.get(p.id) === g).prefix);

// Legend: every marking in use
const usedSexes = Object.keys(SEX_LABELS).filter((s) => placed.some((p) => p.sex === s));
const legendItems = [
  ...usedSexes.map((s) => ({ label: SEX_LABELS[s], sex: s, fill: t.pageBg })),
  { label: `${AFFECTED} (${TRAIT})`, sex: LEGEND_SEX, fill: t.palette[0] },
  { label: `Not ${AFFECTED.toLowerCase()}`, sex: LEGEND_SEX, fill: t.pageBg },
  ...(placed.some((p) => p.deceased) ? [{ label: DECEASED, sex: LEGEND_SEX, fill: t.pageBg, slash: true }] : []),
  ...(placed.some((p) => p.proband) ? [{ label: PROBAND, sex: LEGEND_SEX, fill: t.palette[0], arrow: true }] : []),
];
const legend = svg.append("g").attr("transform", `translate(${width - margin.right + 70},${margin.top + 20})`);
legend.append("rect").attr("x", -34).attr("y", -44).attr("width", 270).attr("height", legendItems.length * 64 + 70)
  .attr("rx", 8).attr("fill", t.elevatedBg).attr("stroke", t.grid);
legend.append("text").attr("x", -10).attr("y", -12).attr("fill", t.ink)
  .style("font-size", "18px").style("font-weight", "600").text("Key");
const entries = legend.selectAll("g").data(legendItems).join("g")
  .attr("transform", (d, i) => `translate(34,${i * 64 + 34})`);
entries.append("path").attr("d", (d) => symbol(d.sex))
  .attr("transform", (d) => (d.sex === UNKNOWN_SEX ? "rotate(45)" : null))
  .attr("fill", (d) => d.fill).attr("stroke", t.ink).attr("stroke-width", 2.5);
entries.filter((d) => d.slash).append("line")
  .attr("x1", -size * 0.8).attr("y1", size * 0.8).attr("x2", size * 0.8).attr("y2", -size * 0.8)
  .attr("stroke", t.ink).attr("stroke-width", 3);
entries.filter((d) => d.arrow).call(arrow, size * 0.45);
entries.append("text").attr("x", 46).attr("dy", "0.35em").attr("fill", t.ink).style("font-size", "17px").text((d) => d.label);

// Title
const title = "Sled-Dog Breeding Line · pedigree-genetic · javascript · d3 · anyplot.ai";
svg.append("text").attr("x", width / 2).attr("y", 52).attr("text-anchor", "middle")
  .attr("fill", t.ink).style("font-size", `${Math.round(22 * Math.min(1, 67 / title.length))}px`).style("font-weight", "600")
  .text(title);
