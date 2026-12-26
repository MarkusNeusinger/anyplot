// anyplot.ai
// network-force-directed: Force-Directed Graph
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-26

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 72, right: 185, bottom: 70, left: 60 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Columns: set these to your data's column names
const GIRAFFE_A = "Giraffe A";  // role: source
const GIRAFFE_B = "Giraffe B";  // role: target
const HERD_A = "Herd A";  // role: source_group
const HERD_B = "Herd B";  // role: target_group

// Data: invented giraffes of an invented reserve, one row per pair often seen together (50 pairs, 34 giraffes, 5 herds)
const data = [
  { [GIRAFFE_A]: "Nuru", [HERD_A]: "River", [GIRAFFE_B]: "Imani", [HERD_B]: "River" },
  { [GIRAFFE_A]: "Nuru", [HERD_A]: "River", [GIRAFFE_B]: "Zuri", [HERD_B]: "River" },
  { [GIRAFFE_A]: "Nuru", [HERD_A]: "River", [GIRAFFE_B]: "Amara", [HERD_B]: "River" },
  { [GIRAFFE_A]: "Nuru", [HERD_A]: "River", [GIRAFFE_B]: "Baraka", [HERD_B]: "River" },
  { [GIRAFFE_A]: "Nuru", [HERD_A]: "River", [GIRAFFE_B]: "Tumaini", [HERD_B]: "River" },
  { [GIRAFFE_A]: "Imani", [HERD_A]: "River", [GIRAFFE_B]: "Zuri", [HERD_B]: "River" },
  { [GIRAFFE_A]: "Amara", [HERD_A]: "River", [GIRAFFE_B]: "Baraka", [HERD_B]: "River" },
  { [GIRAFFE_A]: "Tumaini", [HERD_A]: "River", [GIRAFFE_B]: "Subira", [HERD_B]: "River" },
  { [GIRAFFE_A]: "Subira", [HERD_A]: "River", [GIRAFFE_B]: "Kesi", [HERD_B]: "River" },
  { [GIRAFFE_A]: "Kesi", [HERD_A]: "River", [GIRAFFE_B]: "Tumaini", [HERD_B]: "River" },
  { [GIRAFFE_A]: "Jabari", [HERD_A]: "Hill", [GIRAFFE_B]: "Rafiki", [HERD_B]: "Hill" },
  { [GIRAFFE_A]: "Jabari", [HERD_A]: "Hill", [GIRAFFE_B]: "Sanaa", [HERD_B]: "Hill" },
  { [GIRAFFE_A]: "Jabari", [HERD_A]: "Hill", [GIRAFFE_B]: "Dalila", [HERD_B]: "Hill" },
  { [GIRAFFE_A]: "Jabari", [HERD_A]: "Hill", [GIRAFFE_B]: "Faraja", [HERD_B]: "Hill" },
  { [GIRAFFE_A]: "Jabari", [HERD_A]: "Hill", [GIRAFFE_B]: "Mosi", [HERD_B]: "Hill" },
  { [GIRAFFE_A]: "Rafiki", [HERD_A]: "Hill", [GIRAFFE_B]: "Sanaa", [HERD_B]: "Hill" },
  { [GIRAFFE_A]: "Dalila", [HERD_A]: "Hill", [GIRAFFE_B]: "Faraja", [HERD_B]: "Hill" },
  { [GIRAFFE_A]: "Mosi", [HERD_A]: "Hill", [GIRAFFE_B]: "Neema", [HERD_B]: "Hill" },
  { [GIRAFFE_A]: "Neema", [HERD_A]: "Hill", [GIRAFFE_B]: "Faraja", [HERD_B]: "Hill" },
  { [GIRAFFE_A]: "Kito", [HERD_A]: "Acacia", [GIRAFFE_B]: "Lulu", [HERD_B]: "Acacia" },
  { [GIRAFFE_A]: "Kito", [HERD_A]: "Acacia", [GIRAFFE_B]: "Makena", [HERD_B]: "Acacia" },
  { [GIRAFFE_A]: "Kito", [HERD_A]: "Acacia", [GIRAFFE_B]: "Oko", [HERD_B]: "Acacia" },
  { [GIRAFFE_A]: "Kito", [HERD_A]: "Acacia", [GIRAFFE_B]: "Pendo", [HERD_B]: "Acacia" },
  { [GIRAFFE_A]: "Kito", [HERD_A]: "Acacia", [GIRAFFE_B]: "Ruda", [HERD_B]: "Acacia" },
  { [GIRAFFE_A]: "Lulu", [HERD_A]: "Acacia", [GIRAFFE_B]: "Makena", [HERD_B]: "Acacia" },
  { [GIRAFFE_A]: "Oko", [HERD_A]: "Acacia", [GIRAFFE_B]: "Pendo", [HERD_B]: "Acacia" },
  { [GIRAFFE_A]: "Ruda", [HERD_A]: "Acacia", [GIRAFFE_B]: "Safi", [HERD_B]: "Acacia" },
  { [GIRAFFE_A]: "Safi", [HERD_A]: "Acacia", [GIRAFFE_B]: "Pendo", [HERD_B]: "Acacia" },
  { [GIRAFFE_A]: "Wanjiru", [HERD_A]: "Marsh", [GIRAFFE_B]: "Zola", [HERD_B]: "Marsh" },
  { [GIRAFFE_A]: "Wanjiru", [HERD_A]: "Marsh", [GIRAFFE_B]: "Ayana", [HERD_B]: "Marsh" },
  { [GIRAFFE_A]: "Wanjiru", [HERD_A]: "Marsh", [GIRAFFE_B]: "Bahati", [HERD_B]: "Marsh" },
  { [GIRAFFE_A]: "Wanjiru", [HERD_A]: "Marsh", [GIRAFFE_B]: "Chiku", [HERD_B]: "Marsh" },
  { [GIRAFFE_A]: "Wanjiru", [HERD_A]: "Marsh", [GIRAFFE_B]: "Eshe", [HERD_B]: "Marsh" },
  { [GIRAFFE_A]: "Zola", [HERD_A]: "Marsh", [GIRAFFE_B]: "Ayana", [HERD_B]: "Marsh" },
  { [GIRAFFE_A]: "Bahati", [HERD_A]: "Marsh", [GIRAFFE_B]: "Chiku", [HERD_B]: "Marsh" },
  { [GIRAFFE_A]: "Chiku", [HERD_A]: "Marsh", [GIRAFFE_B]: "Eshe", [HERD_B]: "Marsh" },
  { [GIRAFFE_A]: "Tau", [HERD_A]: "Salt Pan", [GIRAFFE_B]: "Yara", [HERD_B]: "Salt Pan" },
  { [GIRAFFE_A]: "Tau", [HERD_A]: "Salt Pan", [GIRAFFE_B]: "Uzo", [HERD_B]: "Salt Pan" },
  { [GIRAFFE_A]: "Tau", [HERD_A]: "Salt Pan", [GIRAFFE_B]: "Habiba", [HERD_B]: "Salt Pan" },
  { [GIRAFFE_A]: "Tau", [HERD_A]: "Salt Pan", [GIRAFFE_B]: "Idris", [HERD_B]: "Salt Pan" },
  { [GIRAFFE_A]: "Tau", [HERD_A]: "Salt Pan", [GIRAFFE_B]: "Kofi", [HERD_B]: "Salt Pan" },
  { [GIRAFFE_A]: "Yara", [HERD_A]: "Salt Pan", [GIRAFFE_B]: "Uzo", [HERD_B]: "Salt Pan" },
  { [GIRAFFE_A]: "Habiba", [HERD_A]: "Salt Pan", [GIRAFFE_B]: "Idris", [HERD_B]: "Salt Pan" },
  { [GIRAFFE_A]: "Imani", [HERD_A]: "River", [GIRAFFE_B]: "Rafiki", [HERD_B]: "Hill" },
  { [GIRAFFE_A]: "Sanaa", [HERD_A]: "Hill", [GIRAFFE_B]: "Lulu", [HERD_B]: "Acacia" },
  { [GIRAFFE_A]: "Oko", [HERD_A]: "Acacia", [GIRAFFE_B]: "Zola", [HERD_B]: "Marsh" },
  { [GIRAFFE_A]: "Bahati", [HERD_A]: "Marsh", [GIRAFFE_B]: "Yara", [HERD_B]: "Salt Pan" },
  { [GIRAFFE_A]: "Kofi", [HERD_A]: "Salt Pan", [GIRAFFE_B]: "Subira", [HERD_B]: "River" },
  { [GIRAFFE_A]: "Nuru", [HERD_A]: "River", [GIRAFFE_B]: "Jabari", [HERD_B]: "Hill" },
  { [GIRAFFE_A]: "Safi", [HERD_A]: "Acacia", [GIRAFFE_B]: "Eshe", [HERD_B]: "Marsh" },
];

// Plot: reads only data and the constants above
// Giraffes and herds come from the pair rows, in order of appearance
const pairs = data.filter((d) => d[GIRAFFE_A] != null && d[GIRAFFE_B] != null);
const herdOf = new Map();
pairs.forEach((d) => {
  herdOf.set(d[GIRAFFE_A], d[HERD_A]);
  herdOf.set(d[GIRAFFE_B], d[HERD_B]);
});
const herds = [...new Set(herdOf.values())];
const linkCount = d3.rollup(pairs.flatMap((d) => [d[GIRAFFE_A], d[GIRAFFE_B]]), (v) => v.length, (id) => id);
const nodes = [...herdOf].map(([id, herd]) => ({ id, herd, links: linkCount.get(id) }));
const links = pairs.map((d) => ({ source: d[GIRAFFE_A], target: d[GIRAFFE_B] }));

const maxLinks = d3.max(nodes, (d) => d.links);
const nodeRadius = (d) => 6 + (d.links / maxLinks) * 12;
const FONT = 14;
const textWidth = (s) => s.length * FONT * 0.58;
const lcg = (seed) => () => (seed = (seed * 1664525 + 1013904223) >>> 0) / 2 ** 32;

// Distance from a point to a segment
const distToSegment = (px, py, a, b) => {
  const dx = b.x - a.x, dy = b.y - a.y;
  const s = Math.max(0, Math.min(1, ((px - a.x) * dx + (py - a.y) * dy) / (dx * dx + dy * dy || 1)));
  return Math.hypot(px - (a.x + s * dx), py - (a.y + s * dy));
};

// Force layout for one seed, run synchronously, then uniformly scaled and centered in the plot box
const layoutFor = (seed) => {
  const rand = lcg(seed);
  const ns = nodes.map((n) => ({ ...n, x: rand() * iw, y: rand() * ih }));
  const ls = links.map((l) => ({ ...l }));
  const sameHerd = (l) => l.source.herd === l.target.herd;
  const sim = d3.forceSimulation(ns)
    .force("link", d3.forceLink(ls).id((d) => d.id).distance((l) => (sameHerd(l) ? 70 : 170)).strength((l) => (sameHerd(l) ? 0.9 : 0.12)))
    .force("charge", d3.forceManyBody().strength(-420))
    .force("x", d3.forceX(iw / 2).strength(0.03))
    .force("y", d3.forceY(ih / 2).strength(0.07))
    .force("collide", d3.forceCollide().radius((d) => nodeRadius(d) + 14).iterations(2))
    .stop();
  for (let i = 0; i < 400; i++) sim.tick();
  const pad = 70;
  const [x0, x1] = d3.extent(ns, (d) => d.x);
  const [y0, y1] = d3.extent(ns, (d) => d.y);
  const k = Math.min((iw - 2 * pad) / (x1 - x0 || 1), (ih - 2 * pad) / (y1 - y0 || 1));
  ns.forEach((n) => {
    n.x = iw / 2 + (n.x - (x0 + x1) / 2) * k;
    n.y = ih / 2 + (n.y - (y0 + y1) / 2) * k;
  });
  return { ns, ls, k };
};

// Place each name beside its node: the free spot of eight, judged against lines, nodes, names and the plot box
const labelsFor = ({ ns, ls }) => {
  const placed = [];
  let cost = 0;
  const h = FONT + 2;
  [...ns].sort((a, b) => b.links - a.links).forEach((n) => {
    const w = textWidth(n.id) + 4;
    const r = nodeRadius(n) + 4;
    const d = r * 0.72;
    const spots = [
      { x: n.x + r, y: n.y - h / 2, anchor: "start" }, { x: n.x - r - w, y: n.y - h / 2, anchor: "end" },
      { x: n.x - w / 2, y: n.y - r - h, anchor: "middle" }, { x: n.x - w / 2, y: n.y + r, anchor: "middle" },
      { x: n.x + d, y: n.y - d - h, anchor: "start" }, { x: n.x - d - w, y: n.y - d - h, anchor: "end" },
      { x: n.x + d, y: n.y + d, anchor: "start" }, { x: n.x - d - w, y: n.y + d, anchor: "end" },
    ].map((s, i) => ({ ...s, w, h, i }));
    const score = (s) => {
      let c = s.i * 0.01;
      if (s.x < -margin.left + 10 || s.x + w > iw + 40 || s.y < -margin.top + 60 || s.y + h > ih + 40) c += 100;
      const cx = s.x + w / 2, cy = s.y + h / 2;
      const nearest = (p) => Math.hypot(Math.max(Math.abs(p.x - cx) - w / 2, 0), Math.max(Math.abs(p.y - cy) - h / 2, 0));
      ns.forEach((m) => { if (nearest(m) < nodeRadius(m) + 2) c += 10; });
      ls.forEach((l) => {
        const len = Math.hypot(l.target.x - l.source.x, l.target.y - l.source.y);
        for (let u = 0; u <= len; u += 3) {
          const px = l.source.x + ((l.target.x - l.source.x) * u) / len, py = l.source.y + ((l.target.y - l.source.y) * u) / len;
          if (px > s.x - 2 && px < s.x + w + 2 && py > s.y - 1 && py < s.y + h + 1) { c += 3; break; }
        }
      });
      placed.forEach((p) => { if (s.x < p.x + p.w + 4 && p.x < s.x + w + 4 && s.y < p.y + h && p.y < s.y + h) c += 10; });
      return c;
    };
    const best = d3.least(spots, score);
    cost += score(best);
    placed.push({ ...best, id: n.id });
  });
  return { placed, cost };
};

// Seed search: the first layout where no line runs behind another giraffe and every name is clear
const edgeBehindNode = ({ ns, ls }) => {
  let count = 0;
  ls.forEach((l) => ns.forEach((n) => {
    if (n !== l.source && n !== l.target && distToSegment(n.x, n.y, l.source, l.target) < nodeRadius(n) + 5) count += 1;
  }));
  return count;
};
let best = null;
const maxSeeds = Math.max(1, Math.min(60, Math.floor(60 * (34 / nodes.length) ** 2)));
for (let seed = 1; seed <= maxSeeds; seed++) {
  const lay = layoutFor(seed);
  const labels = labelsFor(lay);
  const score = labels.cost + 20 * edgeBehindNode(lay);
  if (!best || score < best.score) best = { ...lay, ...labels, score };
  if (score < 1) break;
}
const { ns: placedNodes, ls: placedLinks, placed } = best;

const color = d3.scaleOrdinal().domain(herds).range(t.palette);

const svg = d3.select("#container").append("svg")
  .attr("width", width).attr("height", height);

const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// Lines
g.append("g")
  .selectAll("line")
  .data(placedLinks)
  .join("line")
  .attr("x1", (d) => d.source.x).attr("y1", (d) => d.source.y)
  .attr("x2", (d) => d.target.x).attr("y2", (d) => d.target.y)
  .attr("stroke", t.inkSoft)
  .attr("stroke-width", 1.2)
  .attr("stroke-opacity", 0.5);

// Nodes, sized by number of links, with a hover text
g.append("g")
  .selectAll("circle")
  .data(placedNodes)
  .join("circle")
  .attr("cx", (d) => d.x)
  .attr("cy", (d) => d.y)
  .attr("r", (d) => nodeRadius(d))
  .attr("fill", (d) => color(d.herd))
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 1.5)
  .append("title")
  .text((d) => `${d.id} · ${d.herd} · ${d.links} ${d.links === 1 ? "link" : "links"}`);

// Names, one beside each node
g.append("g")
  .selectAll("text")
  .data(placed)
  .join("text")
  .attr("x", (d) => (d.anchor === "start" ? d.x + 2 : d.anchor === "end" ? d.x + d.w - 2 : d.x + d.w / 2))
  .attr("y", (d) => d.y + d.h / 2 + 5)
  .attr("text-anchor", (d) => d.anchor)
  .attr("fill", t.ink)
  .style("font-size", `${FONT}px`)
  .style("font-weight", "500")
  .style("pointer-events", "none")
  .text((d) => d.id);

// Legend
const lgG = svg.append("g").attr("transform", `translate(${margin.left + iw + 24},${margin.top + 20})`);

lgG.append("text")
  .attr("x", 0).attr("y", 0)
  .attr("fill", t.ink)
  .style("font-size", "14px")
  .style("font-weight", "600")
  .text("Herd");

herds.forEach((name, i) => {
  const row = lgG.append("g").attr("transform", `translate(0,${24 + i * 28})`);
  row.append("circle")
    .attr("cx", 8).attr("cy", 0).attr("r", 7)
    .attr("fill", color(name))
    .attr("stroke", t.pageBg).attr("stroke-width", 1.5);
  row.append("text")
    .attr("x", 22).attr("y", 5)
    .attr("fill", t.inkSoft)
    .style("font-size", "14px")
    .text(name);
});

// Caption
svg.append("text")
  .attr("x", margin.left + iw / 2).attr("y", height - 24)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "14px")
  .text("Line = two giraffes often seen together · node size = number of links");

// Title
svg.append("text")
  .attr("x", width / 2).attr("y", 46)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text("network-force-directed · javascript · d3 · anyplot.ai");
