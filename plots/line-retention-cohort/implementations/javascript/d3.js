// anyplot.ai
// line-retention-cohort: User Retention Curve by Cohort
// Library: d3 7.9.0 | JavaScript 22.22.3
// Quality: pending | Created: 2026-06-20

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 80, right: 310, bottom: 80, left: 90 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Columns: set these to your data's column names
const WEEK = "Weeks Since Signup"; // role: time_period
const RETENTION = "Retention Rate (%)"; // role: retention_rate
const COHORT = "Cohort"; // role: cohort
const COHORT_SIZE = "Cohort Size"; // role: cohort_size

// Constants
const THRESHOLD = 20; // retention target in percent, drawn as a dashed reference line

// Data: monthly signup cohorts tracked weekly for 12 weeks, newest cohort first
// Retention model: r(t) = plateau + (100 - plateau) * exp(-k * t); newer cohorts retain better
const cohortDefs = [
  { name: "May 2025", size: 2940, plateau: 22, k: 0.18 },
  { name: "Apr 2025", size: 2680, plateau: 18, k: 0.195 },
  { name: "Mar 2025", size: 2350, plateau: 15, k: 0.205 },
  { name: "Feb 2025", size: 2100, plateau: 12, k: 0.215 },
  { name: "Jan 2025", size: 1850, plateau: 10, k: 0.22 },
];
const data = cohortDefs.flatMap((c) =>
  Array.from({ length: 13 }, (_, w) => ({
    [WEEK]: w,
    [RETENTION]: w === 0 ? 100 : Math.round((c.plateau + (100 - c.plateau) * Math.exp(-c.k * w)) * 10) / 10,
    [COHORT]: c.name,
    [COHORT_SIZE]: c.size,
  })),
);

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[WEEK] != null && d[RETENTION] != null);
const cohorts = Array.from(d3.group(rows, (d) => d[COHORT]), ([name, values], ci) => ({
  name,
  values: values.slice().sort((a, b) => a[WEEK] - b[WEEK]),
  size: values[0][COHORT_SIZE],
  color: t.palette[ci % t.palette.length],
  opacity: Math.max(1.0 - ci * 0.1, 0.4),
  strokeWidth: Math.max(3.5 - ci * 0.45, 1.5),
}));
const maxWeek = d3.max(rows, (d) => d[WEEK]);

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// Scales
const x = d3.scaleLinear().domain([0, maxWeek]).range([0, iw]);
const y = d3.scaleLinear().domain([0, 100]).range([ih, 0]);

// Gridlines (the threshold is left to the dashed reference line)
g.selectAll(".grid")
  .data(y.ticks(5).filter((v) => v > 0 && v !== THRESHOLD))
  .join("line")
  .attr("x1", 0).attr("x2", iw)
  .attr("y1", (v) => y(v)).attr("y2", (v) => y(v))
  .attr("stroke", t.grid)
  .attr("stroke-width", 1);

// Dashed reference line at the retention threshold, behind the curves
g.append("line")
  .attr("x1", 0).attr("x2", iw)
  .attr("y1", y(THRESHOLD)).attr("y2", y(THRESHOLD))
  .attr("stroke", t.inkSoft)
  .attr("stroke-width", 1.5)
  .attr("stroke-dasharray", "8,6")
  .attr("opacity", 0.65);

g.append("text")
  .attr("x", 6)
  .attr("y", y(THRESHOLD) - 10)
  .attr("fill", t.inkSoft)
  .style("font-size", "13px")
  .text(`${THRESHOLD}% target`);

// Curves: one group per cohort, drawn oldest-first so the newest paints on top
const lineGen = d3.line()
  .x((d) => x(d[WEEK]))
  .y((d) => y(d[RETENTION]))
  .curve(d3.curveMonotoneX);

const series = g.selectAll(".cohort")
  .data(cohorts.slice().reverse())
  .join("g")
  .attr("class", "cohort");

series.append("path")
  .attr("fill", "none")
  .attr("stroke", (c) => c.color)
  .attr("stroke-width", (c) => c.strokeWidth)
  .attr("stroke-linejoin", "round")
  .attr("stroke-linecap", "round")
  .attr("opacity", (c) => c.opacity)
  .attr("d", (c) => lineGen(c.values));

series.selectAll("circle")
  .data((c) => c.values.map((d) => ({ d, c })))
  .join("circle")
  .attr("cx", (p) => x(p.d[WEEK]))
  .attr("cy", (p) => y(p.d[RETENTION]))
  .attr("r", 4)
  .attr("fill", (p) => p.c.color)
  .attr("opacity", (p) => p.c.opacity);

// Inline end-of-line labels
g.selectAll(".end-label")
  .data(cohorts)
  .join("text")
  .attr("x", x(maxWeek) + 11)
  .attr("y", (c) => y(c.values[c.values.length - 1][RETENTION]))
  .attr("dominant-baseline", "middle")
  .attr("fill", (c) => c.color)
  .attr("opacity", (c) => Math.min(c.opacity + 0.2, 1.0))
  .style("font-size", "13px")
  .style("font-weight", "700")
  .text((c) => c.name.replace(/ (\d\d)(\d\d)$/, " '$2"));

// Axes
const xAxis = g.append("g")
  .attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(x).tickValues(d3.range(0, maxWeek + 1, 2)).tickFormat((d) => `Wk ${d}`));
const yAxis = g.append("g")
  .call(d3.axisLeft(y).tickValues(d3.range(0, 101, 20)).tickFormat((d) => `${d}%`));
for (const ax of [xAxis, yAxis]) {
  ax.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
  ax.selectAll(".tick line").remove();
  ax.select(".domain").remove();
}

g.append("text")
  .attr("x", iw / 2).attr("y", ih + 52)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "16px")
  .text(WEEK);

g.append("text")
  .attr("transform", "rotate(-90)")
  .attr("x", -(ih / 2)).attr("y", -68)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "16px")
  .text(RETENTION);

// Legend centered vertically beside the plot
const legendX = iw + 80;
const legendStartY = Math.round((ih - cohorts.length * 46) / 2);
const legend = g.selectAll(".legend-item")
  .data(cohorts)
  .join("g")
  .attr("transform", (c, i) => `translate(${legendX},${legendStartY + i * 46})`);
legend.append("line")
  .attr("x1", 0).attr("x2", 28)
  .attr("y1", 10).attr("y2", 10)
  .attr("stroke", (c) => c.color)
  .attr("stroke-width", (c) => c.strokeWidth)
  .attr("opacity", (c) => c.opacity);
legend.append("text")
  .attr("x", 36).attr("y", 15)
  .attr("fill", t.inkSoft)
  .style("font-size", "13px")
  .text((c) => `${c.name} (n=${d3.format(",")(c.size)})`);

// Title
svg.append("text")
  .attr("x", width / 2).attr("y", 48)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text("line-retention-cohort · javascript · d3 · anyplot.ai");
