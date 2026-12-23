// anyplot.ai
// box-significance-brackets: Box Plot with Significance Brackets for Pairwise Comparisons
// Library: d3 7.9.2 | JavaScript 22.24.0
// Quality: pending | Created: 2026-12-23
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 84, right: 60, bottom: 130, left: 100 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Constants
const BRACKET_STEP = 42; // vertical px between stacked bracket levels
const BRACKET_GAP = 24; // px between the highest mark of a span and its bracket
const TICK_LEN = 12; // px of the downward ticks at both bracket ends
const LABEL_ROOM = 30; // px above the top bracket for its label
const P_FLOOR = 0.001; // a corrected p below this reads "P < 0.001"
const ALPHA = 0.05; // significance level; significant labels are bold

// Short helpers: log-gamma (Lanczos) and the two-sided p of Student's t by Simpson integration
const lgamma = (z) => {
  const c = [76.18009172947146, -86.50532032941677, 24.01409824083091, -1.231739572450155, 0.1208650973866179e-2, -0.5395239384953e-5];
  const s = c.reduce((acc, ci, k) => acc + ci / (z + 1 + k), 1.000000000190015);
  return (z + 0.5) * Math.log(z + 5.5) - (z + 5.5) + Math.log((2.5066282746310005 * s) / z);
};
const tTwoSided = (tv, df) => {
  const norm = Math.exp(lgamma((df + 1) / 2) - lgamma(df / 2)) / Math.sqrt(df * Math.PI);
  const dens = (x) => norm * Math.pow(1 + (x * x) / df, -(df + 1) / 2);
  const n = 2000, h = Math.abs(tv) / n;
  const area = d3.range(n + 1).reduce((acc, k) => acc + dens(k * h) * (k === 0 || k === n ? 1 : k % 2 ? 4 : 2), 0) * (h / 3);
  return Math.max(0, 1 - 2 * area);
};

// Columns: set these to your data's column names
const EQUIPMENT = "Dock loading equipment"; // role: group
const LOAD_TIME = "Trailer loading time (min)"; // role: value

// Data: replace this block with your own records, one object per row
let seed = 42;
const rand = () => (seed = (seed * 1664525 + 1013904223) % 4294967296) / 4294967296;
const normal = () => Math.sqrt(-2 * Math.log(1 - rand())) * Math.cos(2 * Math.PI * rand());
const equipment = [
  { name: "Manual pallet jack", mean: 47, sd: 6.5, n: 20 },
  { name: "Electric pallet truck", mean: 40, sd: 5.5, n: 20 },
  { name: "Forklift", mean: 37.5, sd: 5, n: 20 },
  { name: "Roller conveyor", mean: 30, sd: 4, n: 20 },
];
const data = equipment.flatMap((e) =>
  d3.range(e.n).map(() => ({ [EQUIPMENT]: e.name, [LOAD_TIME]: Math.round((e.mean + e.sd * normal()) * 10) / 10 })),
);
data.push({ [EQUIPMENT]: "Forklift", [LOAD_TIME]: 58.4 }, { [EQUIPMENT]: "Roller conveyor", [LOAD_TIME]: 46.2 });

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[EQUIPMENT] != null && d[LOAD_TIME] != null);
const groups = [...new Set(rows.map((d) => d[EQUIPMENT]))];
const stats = new Map(
  groups.map((gName) => {
    const v = rows.filter((d) => d[EQUIPMENT] === gName).map((d) => d[LOAD_TIME]).sort(d3.ascending);
    const q1 = d3.quantileSorted(v, 0.25), q3 = d3.quantileSorted(v, 0.75), iqr = q3 - q1;
    const inside = v.filter((x) => x >= q1 - 1.5 * iqr && x <= q3 + 1.5 * iqr);
    return [gName, {
      n: v.length, mean: d3.mean(v), variance: d3.variance(v) ?? 0,
      q1, median: d3.quantileSorted(v, 0.5), q3,
      lo: d3.min(inside), hi: d3.max(inside), top: d3.max(v),
      outliers: v.filter((x) => x < q1 - 1.5 * iqr || x > q3 + 1.5 * iqr),
    }];
  }),
);

// Pairwise t tests with the SD pooled over all groups, Benjamini-Hochberg over every tested pair
const dfPooled = rows.length - groups.length;
const sdPooled = Math.sqrt(d3.sum(groups, (gName) => (stats.get(gName).n - 1) * stats.get(gName).variance) / dfPooled);
const pairs = groups.flatMap((a, i) => groups.slice(i + 1).map((b, k) => {
  const sa = stats.get(a), sb = stats.get(b);
  const tv = (sa.mean - sb.mean) / (sdPooled * Math.sqrt(1 / sa.n + 1 / sb.n));
  return { i, j: i + 1 + k, p: tTwoSided(tv, dfPooled) };
}));
const byP = [...pairs].sort((a, b) => a.p - b.p);
byP.reduceRight((running, pr, r) => (pr.padj = Math.min(running, (pr.p * pairs.length) / (r + 1))), 1);

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

const x = d3.scaleBand().domain(groups).range([0, iw]).paddingInner(0.38).paddingOuter(0.22);
const vMin = d3.min(rows, (d) => d[LOAD_TIME]), vMax = d3.max(rows, (d) => d[LOAD_TIME]);
const y = d3.scaleLinear().domain([vMin - 0.04 * (vMax - vMin), vMax]);
const cx = (k) => x(groups[k]) + x.bandwidth() / 2;

// Bracket layout: narrow pairs first, each one above its span's marks and above every bracket it overlaps;
// the top of the value range shrinks until the highest label fits, so the boxes keep most of the height
// (equal spans: every other pair first, so pairs that share no group can share a level)
const ordered = [...pairs].sort((a, b) => a.j - a.i - (b.j - b.i) || (a.i % 2) - (b.i % 2) || a.i - b.i);
let reserve = 0;
for (let pass = 0; pass < 6; pass++) {
  y.range([ih, reserve]);
  for (const [n, pr] of ordered.entries()) {
    const spanTop = d3.min(groups.slice(pr.i, pr.j + 1), (gName) => y(stats.get(gName).top)) - BRACKET_GAP;
    pr.y = d3.min(ordered.slice(0, n).filter((q) => q.i <= pr.j && pr.i <= q.j), (q) => q.y - BRACKET_STEP) ?? spanTop;
    pr.y = Math.min(pr.y, spanTop);
  }
  reserve += LABEL_ROOM - (d3.min(ordered, (pr) => pr.y) ?? LABEL_ROOM);
}

// Axes and grid
const yAxis = g.append("g").call(d3.axisLeft(y).ticks(8).tickSize(-iw).tickPadding(12));
yAxis.selectAll(".tick line").attr("stroke", t.grid);
yAxis.select(".domain").remove();
const xAxis = g.append("g").attr("transform", `translate(0,${ih})`).call(d3.axisBottom(x).tickSize(0).tickPadding(16));
xAxis.select(".domain").attr("stroke", t.inkSoft);
for (const ax of [xAxis, yAxis]) ax.selectAll("text").attr("fill", t.inkSoft).style("font-size", "16px");
g.append("text").attr("x", iw / 2).attr("y", ih + 66).attr("text-anchor", "middle")
  .attr("fill", t.ink).style("font-size", "18px").text(EQUIPMENT);
g.append("text").attr("transform", "rotate(-90)").attr("x", -(ih + reserve) / 2).attr("y", -66)
  .attr("text-anchor", "middle").attr("fill", t.ink).style("font-size", "18px").text(LOAD_TIME);

// Boxes, whiskers, medians, outliers
const color = d3.scaleOrdinal().domain(groups).range(t.palette);
const box = g.selectAll(".box").data(groups).join("g").attr("transform", (gName) => `translate(${x(gName)},0)`);
const bw = x.bandwidth();
// Whiskers run only outside the box: quartile edge to whisker end
for (const [from, to] of [["q1", "lo"], ["q3", "hi"]]) {
  box.append("line").attr("x1", bw / 2).attr("x2", bw / 2)
    .attr("y1", (gName) => y(stats.get(gName)[from])).attr("y2", (gName) => y(stats.get(gName)[to]))
    .attr("stroke", color).attr("stroke-width", 2.5);
}
for (const key of ["lo", "hi"]) {
  box.append("line").attr("x1", bw * 0.3).attr("x2", bw * 0.7)
    .attr("y1", (gName) => y(stats.get(gName)[key])).attr("y2", (gName) => y(stats.get(gName)[key]))
    .attr("stroke", color).attr("stroke-width", 2.5);
}
box.append("rect").attr("width", bw).attr("rx", 4)
  .attr("y", (gName) => y(stats.get(gName).q3)).attr("height", (gName) => y(stats.get(gName).q1) - y(stats.get(gName).q3))
  .attr("fill", color).attr("fill-opacity", 0.28).attr("stroke", color).attr("stroke-width", 2.5);
box.append("line").attr("x1", 0).attr("x2", bw)
  .attr("y1", (gName) => y(stats.get(gName).median)).attr("y2", (gName) => y(stats.get(gName).median))
  .attr("stroke", t.ink).attr("stroke-width", 3.5);
box.selectAll("circle").data((gName) => stats.get(gName).outliers.map((v) => ({ gName, v }))).join("circle")
  .attr("cx", bw / 2).attr("cy", (d) => y(d.v)).attr("r", 7)
  .attr("fill", (d) => color(d.gName)).attr("stroke", t.pageBg).attr("stroke-width", 1.5);

// Significance brackets
const bracket = g.selectAll(".bracket").data(ordered).join("g");
bracket.append("path")
  .attr("d", (pr) => `M${cx(pr.i)},${pr.y + TICK_LEN}V${pr.y}H${cx(pr.j)}V${pr.y + TICK_LEN}`)
  .attr("fill", "none").attr("stroke", t.inkSoft).attr("stroke-width", 2);
bracket.append("text").attr("x", (pr) => (cx(pr.i) + cx(pr.j)) / 2).attr("y", (pr) => pr.y - 8)
  .attr("text-anchor", "middle").attr("fill", t.ink).style("font-size", "16px")
  .style("font-weight", (pr) => (pr.padj <= ALPHA ?"600" : "400"))
  .text((pr) => (pr.padj < P_FLOOR ? `P < ${P_FLOOR}` : `P = ${pr.padj.toFixed(3)}`));

// Title and caption
svg.append("text").attr("x", width / 2).attr("y", 46).attr("text-anchor", "middle")
  .attr("fill", t.ink).style("font-size", "22px").style("font-weight", "600")
  .text("box-significance-brackets · javascript · d3 · anyplot.ai");
svg.append("text").attr("x", margin.left).attr("y", height - 26).attr("fill", t.inkSoft).style("font-size", "15px")
  .text(`Brackets: two-sided t tests with the SD pooled over all ${groups.length} groups (df = ${dfPooled}), `
    + `P values Benjamini–Hochberg corrected over all ${pairs.length} tested pairs. Bold: P ≤ ${ALPHA}.`);
