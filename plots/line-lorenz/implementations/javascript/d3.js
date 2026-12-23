// anyplot.ai
// line-lorenz: Lorenz Curve with Gini Coefficient
// Library: d3 7.9.2 | JavaScript 22.24.0
// Quality: 86/100 | Created: 2026-12-23
//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Columns: set these to your data's column names
const PROJECT = "Project";  // role: group
const CONTRIBUTOR_SHARE = "Cumulative share of contributors";  // role: population_share
const COMMIT_SHARE = "Cumulative share of commits";  // role: income_share

// Data: replace this block with your own records, one object per row
const data = (() => {
  let seed = 42;
  const rand = () => {
    seed = (seed * 1664525 + 1013904223) % 4294967296;
    return (seed + 0.5) / 4294967296;
  };
  // Commits per contributor drawn from Pareto tails: a smaller alpha means a few maintainers dominate
  const projects = [
    { name: "Tessera DB", contributors: 48, alpha: 2.2 },
    { name: "Lumenkit", contributors: 64, alpha: 1.3 },
    { name: "Brightloop", contributors: 80, alpha: 0.95 },
  ];
  const rows = [];
  for (const p of projects) {
    const commits = Array.from({ length: p.contributors }, () => Math.ceil(3 / Math.pow(rand(), 1 / p.alpha)))
      .sort((a, b) => a - b);
    const total = d3.sum(commits);
    const cumulative = d3.cumsum(commits);
    rows.push({ [PROJECT]: p.name, [CONTRIBUTOR_SHARE]: 0, [COMMIT_SHARE]: 0 });
    commits.forEach((_, i) => rows.push({
      [PROJECT]: p.name,
      [CONTRIBUTOR_SHARE]: (i + 1) / commits.length,
      [COMMIT_SHARE]: cumulative[i] / total,
    }));
  }
  return rows;
})();

// Plot: reads only data and the constants above
const margin = { top: 110, right: 60, bottom: 100, left: 110 };
const side = Math.min(width - margin.left - margin.right, height - margin.top - margin.bottom);
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const left = margin.left + (width - margin.left - margin.right - side) / 2;
const g = svg.append("g").attr("transform", `translate(${left},${margin.top})`);

const x = d3.scaleLinear().domain([0, 1]).range([0, side]);
const y = d3.scaleLinear().domain([0, 1]).range([side, 0]);

// Curves per project, in data order, each with its Gini coefficient (1 − 2 × trapezoidal area)
const groups = Array.from(
  d3.group(data.filter((d) => d[CONTRIBUTOR_SHARE] != null && d[COMMIT_SHARE] != null), (d) => d[PROJECT]),
  ([name, rows]) => {
    const pts = rows.slice().sort((a, b) => a[CONTRIBUTOR_SHARE] - b[CONTRIBUTOR_SHARE]);
    const area = d3.sum(d3.pairs(pts), ([a, b]) =>
      (b[CONTRIBUTOR_SHARE] - a[CONTRIBUTOR_SHARE]) * (a[COMMIT_SHARE] + b[COMMIT_SHARE]) / 2);
    return { name, pts, gini: 1 - 2 * area };
  },
);
const color = d3.scaleOrdinal().domain(groups.map((d) => d.name)).range(t.palette);

// Shaded gap between each curve and the diagonal, largest gap first; an opaque
// page-colored underlay keeps each nested band in its own curve's tint alone
const gap = d3.area()
  .x((d) => x(d[CONTRIBUTOR_SHARE]))
  .y0((d) => y(d[CONTRIBUTOR_SHARE]))
  .y1((d) => y(d[COMMIT_SHARE]));
const band = g.append("g").selectAll("g").data(groups.slice().sort((a, b) => b.gini - a.gini)).join("g");
band.append("path").attr("d", (d) => gap(d.pts)).attr("fill", t.pageBg);
band.append("path").attr("d", (d) => gap(d.pts))
  .attr("fill", (d) => color(d.name)).attr("fill-opacity", 0.16);

// Grid, above the fills so it stays readable inside every band
const ticks = d3.range(0, 1.0001, 0.1);
g.append("g").selectAll("line").data(ticks).join("line")
  .attr("x1", (d) => x(d)).attr("x2", (d) => x(d)).attr("y1", 0).attr("y2", side)
  .attr("stroke", t.grid).attr("stroke-width", 1);
g.append("g").selectAll("line").data(ticks).join("line")
  .attr("y1", (d) => y(d)).attr("y2", (d) => y(d)).attr("x1", 0).attr("x2", side)
  .attr("stroke", t.grid).attr("stroke-width", 1);

// Line of equality
g.append("line")
  .attr("x1", x(0)).attr("y1", y(0)).attr("x2", x(1)).attr("y2", y(1))
  .attr("stroke", t.inkSoft).attr("stroke-width", 2.5).attr("stroke-dasharray", "10 8");
g.append("text")
  .attr("transform", `translate(${x(0.62)},${y(0.62)}) rotate(-45)`)
  .attr("dy", -20).attr("text-anchor", "middle")
  .attr("fill", t.inkSoft).style("font-size", "17px").style("font-style", "italic")
  .text("Line of equality");

// Lorenz curves
const curve = d3.line().x((d) => x(d[CONTRIBUTOR_SHARE])).y((d) => y(d[COMMIT_SHARE]));
g.append("g").selectAll("path").data(groups).join("path")
  .attr("d", (d) => curve(d.pts))
  .attr("fill", "none").attr("stroke", (d) => color(d.name))
  .attr("stroke-width", 4).attr("stroke-linejoin", "round");

// Axes
const pct = d3.format(".0%");
const xAxis = g.append("g").attr("transform", `translate(0,${side})`)
  .call(d3.axisBottom(x).tickValues(ticks).tickFormat(pct).tickSize(0).tickPadding(12));
const yAxis = g.append("g")
  .call(d3.axisLeft(y).tickValues(ticks).tickFormat(pct).tickSize(0).tickPadding(12));
for (const ax of [xAxis, yAxis]) {
  ax.selectAll("text").attr("fill", t.inkSoft).style("font-size", "15px");
  ax.select(".domain").attr("stroke", t.inkSoft).attr("stroke-width", 1.5);
}
g.append("text").attr("x", side / 2).attr("y", side + 66).attr("text-anchor", "middle")
  .attr("fill", t.ink).style("font-size", "18px")
  .text(`${CONTRIBUTOR_SHARE} (fewest commits first)`);
g.append("text").attr("transform", "rotate(-90)").attr("x", -side / 2).attr("y", -76)
  .attr("text-anchor", "middle").attr("fill", t.ink).style("font-size", "18px")
  .text(COMMIT_SHARE);

// Legend with the Gini coefficient, in the empty corner above the diagonal
const legend = g.append("g").attr("transform", `translate(${x(0.04)},${y(0.96)})`);
legend.append("text").attr("x", 0).attr("y", 0).attr("fill", t.ink)
  .style("font-size", "17px").style("font-weight", "600").text(`${PROJECT} · Gini coefficient`);
const item = legend.selectAll("g.item").data(groups).join("g").attr("class", "item")
  .attr("transform", (d, i) => `translate(0,${34 + i * 34})`);
item.append("rect").attr("x", 0).attr("y", -13).attr("width", 34).attr("height", 18)
  .attr("fill", (d) => color(d.name)).attr("fill-opacity", 0.16);
item.append("line").attr("x1", 0).attr("x2", 34).attr("y1", -4).attr("y2", -4)
  .attr("stroke", (d) => color(d.name)).attr("stroke-width", 4);
item.append("text").attr("x", 46).attr("y", 1).attr("fill", t.ink).style("font-size", "16px")
  .text((d) => `${d.name}  ·  G = ${d.gini.toFixed(2)}`);
const eq = legend.append("g").attr("transform", `translate(0,${34 + groups.length * 34})`);
eq.append("line").attr("x1", 0).attr("x2", 34).attr("y1", -4).attr("y2", -4)
  .attr("stroke", t.inkSoft).attr("stroke-width", 2.5).attr("stroke-dasharray", "10 8");
eq.append("text").attr("x", 46).attr("y", 1).attr("fill", t.ink).style("font-size", "16px")
  .text("Line of equality  ·  G = 0.00");

// Title
svg.append("text").attr("x", left + side / 2).attr("y", 58).attr("text-anchor", "middle")
  .attr("fill", t.ink).style("font-size", "22px").style("font-weight", "600")
  .text("Commit Share by Contributor · line-lorenz · javascript · d3 · anyplot.ai");
