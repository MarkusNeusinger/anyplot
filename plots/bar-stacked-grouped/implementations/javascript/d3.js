// anyplot.ai
// bar-stacked-grouped: Grouped Stacked Bar Chart (Clustered Stacked Bars)
// Library: d3 7.9.2 | JavaScript 22.24.0
// Quality: 87/100 | Created: 2026-12-23
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 96, right: 230, bottom: 140, left: 110 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Columns: set these to your data's column names
const YEAR = "Year"; // role: category
const DISTRICT = "District"; // role: group
const STREAM = "Waste stream"; // role: component
const TONNES = "Collected (thousand tonnes)"; // role: value

// Data: replace this block with your own records, one object per row
const years = ["2021", "2022", "2023", "2024"];
// Invented city districts with their 2021 tonnage per stream, and each stream's yearly change
const districts = [
  { name: "Northgate", base: { Organic: 9.6, Paper: 7.4, Plastics: 4.1, Glass: 3.2, Residual: 21.5 } },
  { name: "Old Town", base: { Organic: 6.2, Paper: 9.8, Plastics: 3.6, Glass: 4.4, Residual: 16.8 } },
  { name: "Riverside", base: { Organic: 0, Paper: 5.9, Plastics: 3.3, Glass: 2.6, Residual: 26.4 } },
];
const trend = { Organic: 1.18, Paper: 1.03, Plastics: 1.06, Glass: 1.02, Residual: 0.9 };
const data = years.flatMap((year, step) =>
  districts.flatMap(({ name, base }) =>
    Object.keys(base).map((stream) => {
      // Riverside starts kerbside organic collection in 2022
      const start = name === "Riverside" && stream === "Organic" && step > 0 ? 4.8 : base[stream];
      return { [YEAR]: year, [DISTRICT]: name, [STREAM]: stream, [TONNES]: Math.round(start * trend[stream] ** step * 10) / 10 };
    }),
  ),
);

// Plot: reads only data and the constants above
const categories = Array.from(new Set(data.map((d) => d[YEAR])));
const groups = Array.from(new Set(data.map((d) => d[DISTRICT])));
const components = Array.from(new Set(data.map((d) => d[STREAM])));
const color = d3.scaleOrdinal().domain(components).range(t.palette);

// One row per stack, its segments stacked from the shared zero baseline
const lookup = d3.rollup(data, (v) => d3.sum(v, (d) => d[TONNES]), (d) => d[YEAR], (d) => d[DISTRICT], (d) => d[STREAM]);
const present = d3.rollup(data, (v) => v.some((d) => d[TONNES] != null && d[TONNES] > 0), (d) => d[YEAR], (d) => d[DISTRICT], (d) => d[STREAM]);
const rows = categories.flatMap((c) => groups.filter((gr) => lookup.get(c)?.has(gr)).map((gr) => ({ cat: c, grp: gr })));
const series = d3.stack()
  .keys(components)
  .value((r, k) => lookup.get(r.cat)?.get(r.grp)?.get(k) ?? 0)(rows);
const totals = rows.map((r) => ({ ...r, total: d3.sum(components, (k) => lookup.get(r.cat)?.get(r.grp)?.get(k) ?? 0) }));

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height)
  .style("font-family", "system-ui, -apple-system, 'Segoe UI', sans-serif");
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// Scales: wide gaps between clusters, narrow gaps between the stacks of one cluster
const x = d3.scaleBand().domain(categories).range([0, iw]).paddingInner(0.26).paddingOuter(0.12);
const xGroup = d3.scaleBand().domain(groups).range([0, x.bandwidth()]).padding(0.06);
const yMax = d3.max(totals, (d) => d.total) * 1.08;
const y = d3.scaleLinear().domain([0, yMax]).nice().range([ih, 0]);

// Grid and value axis
g.append("g").call(d3.axisLeft(y).ticks(8).tickSize(-iw).tickFormat(""))
  .call((a) => a.select(".domain").remove())
  .selectAll("line").attr("stroke", t.grid);
const yAxis = g.append("g").call(d3.axisLeft(y).ticks(8).tickSizeOuter(0));
yAxis.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
yAxis.selectAll("line").attr("stroke", t.inkSoft);
yAxis.select(".domain").attr("stroke", t.inkSoft);
g.append("line").attr("x1", 0).attr("x2", iw).attr("y1", ih).attr("y2", ih).attr("stroke", t.inkSoft);

g.append("text").attr("transform", "rotate(-90)").attr("x", -ih / 2).attr("y", -70)
  .attr("text-anchor", "middle").attr("fill", t.ink).style("font-size", "16px").text(TONNES);

// Segments
g.append("g").selectAll("g").data(series).join("g")
  .attr("fill", (s) => color(s.key))
  .selectAll("rect")
  .data((s) => s.map((p) => ({ ...p, key: s.key })).filter((p) => present.get(p.data.cat)?.get(p.data.grp)?.get(p.key)))
  .join("rect")
  .attr("x", (p) => x(p.data.cat) + xGroup(p.data.grp))
  .attr("y", (p) => y(p[1]))
  .attr("width", xGroup.bandwidth())
  .attr("height", (p) => y(p[0]) - y(p[1]))
  .attr("stroke", t.pageBg).attr("stroke-width", 1.2)
  .append("title")
  .text((p) => `${p.data.cat} · ${p.data.grp}\n${p.key}: ${d3.format(",.1f")(p[1] - p[0])}`);

// Stack totals, computed from the segments
g.append("g").selectAll("text").data(totals).join("text")
  .attr("x", (d) => x(d.cat) + xGroup(d.grp) + xGroup.bandwidth() / 2)
  .attr("y", (d) => y(d.total) - 8)
  .attr("text-anchor", "middle").attr("fill", t.ink).style("font-size", "13px").style("font-weight", "600")
  .text((d) => d3.format(",.1f")(d.total));

// Two-tier category axis: group label under each stack, category centered under its cluster
g.append("g").selectAll("text").data(rows).join("text")
  .attr("x", (d) => x(d.cat) + xGroup(d.grp) + xGroup.bandwidth() / 2)
  .attr("y", ih + 24)
  .attr("text-anchor", "middle").attr("fill", t.inkSoft).style("font-size", "14px")
  .text((d) => d.grp);
const clusterAxis = g.append("g").selectAll("g").data(categories).join("g");
clusterAxis.append("line")
  .attr("x1", (c) => x(c)).attr("x2", (c) => x(c) + x.bandwidth())
  .attr("y1", ih + 40).attr("y2", ih + 40).attr("stroke", t.grid).attr("stroke-width", 1.5);
clusterAxis.append("text")
  .attr("x", (c) => x(c) + x.bandwidth() / 2).attr("y", ih + 68)
  .attr("text-anchor", "middle").attr("fill", t.ink).style("font-size", "18px").style("font-weight", "600")
  .text((c) => c);
g.append("text").attr("x", iw / 2).attr("y", ih + 112).attr("text-anchor", "middle")
  .attr("fill", t.ink).style("font-size", "16px").text(`${DISTRICT} within ${YEAR}`);

// Legend: listed top to bottom in the order the segments are stacked from the top
const legend = svg.append("g").attr("transform", `translate(${margin.left + iw + 36},${margin.top + 10})`);
legend.append("text").attr("fill", t.ink).style("font-size", "16px").style("font-weight", "600").text(STREAM);
const items = legend.selectAll("g.item").data(components.slice().reverse()).join("g")
  .attr("class", "item").attr("transform", (_, i) => `translate(0,${24 + i * 32})`);
items.append("rect").attr("width", 20).attr("height", 20).attr("rx", 3)
  .attr("fill", (k) => color(k)).attr("stroke", t.pageBg).attr("stroke-width", 1.2);
items.append("text").attr("x", 30).attr("y", 15).attr("fill", t.inkSoft).style("font-size", "15px").text((k) => k);

// Title
const title = "City Waste Collection · bar-stacked-grouped · javascript · d3 · anyplot.ai";
svg.append("text").attr("x", width / 2).attr("y", 48).attr("text-anchor", "middle")
  .attr("fill", t.ink).style("font-size", `${Math.round(22 * Math.min(1, 67 / title.length))}px`)
  .style("font-weight", "600").text(title);
