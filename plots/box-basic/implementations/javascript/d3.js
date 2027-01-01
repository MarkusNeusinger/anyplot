// anyplot.ai
// box-basic: Basic Box Plot
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Columns: set these to your data's column names
const CLASS = "Class section"; // role: category
const SCORE = "Exam Score (%)"; // role: value

// Data: replace this block with your own records, one object per row
const data = (() => {
  // Deterministic LCG + Box-Muller normal sampler
  let state = 42;
  const rng = () => {
    state = (state * 1664525 + 1013904223) % 4294967296;
    return state / 4294967296;
  };
  const randNormal = (mean, std) => {
    const u1 = Math.max(rng(), 1e-9);
    const u2 = rng();
    return mean + Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2) * std;
  };
  const classes = [
    { label: "9A Biology", n: 62, mean: 78, std: 9 },
    { label: "9B Biology", n: 71, mean: 71, std: 12 },
    { label: "9C Biology", n: 55, mean: 84, std: 6 },
    { label: "9D Biology", n: 68, mean: 68, std: 14 },
    { label: "9E Biology", n: 60, mean: 74, std: 10 },
  ];
  const rows = classes.flatMap((c) =>
    Array.from({ length: c.n }, () => ({
      [CLASS]: c.label,
      [SCORE]: Math.min(100, Math.max(20, randNormal(c.mean, c.std))),
    }))
  );
  // Two deterministic low-score outliers so the individual-point feature shows in more classes
  rows.push({ [CLASS]: "9B Biology", [SCORE]: 25 }, { [CLASS]: "9D Biology", [SCORE]: 20 });
  return rows;
})();

// Plot: reads only data and the constants above
const valid = data.filter((d) => d[SCORE] != null);
const boxStats = Array.from(d3.group(valid, (d) => d[CLASS]), ([label, rows]) => {
  const sorted = rows.map((d) => d[SCORE]).sort((a, b) => a - b);
  const q1 = d3.quantile(sorted, 0.25);
  const median = d3.quantile(sorted, 0.5);
  const q3 = d3.quantile(sorted, 0.75);
  const iqr = q3 - q1;
  const inliers = sorted.filter((v) => v >= q1 - 1.5 * iqr && v <= q3 + 1.5 * iqr);
  return {
    label,
    q1,
    median,
    q3,
    whiskerMin: d3.min(inliers),
    whiskerMax: d3.max(inliers),
    outliers: sorted.filter((v) => v < q1 - 1.5 * iqr || v > q3 + 1.5 * iqr),
  };
});

// Layout
const margin = { top: 140, right: 60, bottom: 90, left: 110 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// Scales
const x = d3
  .scaleBand()
  .domain(boxStats.map((d) => d.label))
  .range([0, iw])
  .padding(0.35);

const allValues = boxStats.flatMap((d) => [d.whiskerMin, d.whiskerMax, ...d.outliers]);
const y = d3
  .scaleLinear()
  .domain([d3.min(allValues) - 5, d3.max(allValues) + 5])
  .nice()
  .range([ih, 0]);

const color = d3.scaleOrdinal().domain(boxStats.map((d) => d.label)).range(t.palette);
const boxWidth = Math.min(x.bandwidth(), 140);

// Y-axis gridlines (subtle, y-only)
g.append("g")
  .call(d3.axisLeft(y).ticks(6).tickSize(-iw).tickFormat(""))
  .call((sel) => sel.select(".domain").remove())
  .selectAll("line")
  .attr("stroke", t.grid);

// Box groups
const groups = g
  .selectAll(".box-group")
  .data(boxStats)
  .join("g")
  .attr("transform", (d) => `translate(${x(d.label) + x.bandwidth() / 2 - boxWidth / 2},0)`);

// Whisker stems: from each box edge outward to the extreme value within the fence
for (const [from, to] of [
  ["q1", "whiskerMin"],
  ["q3", "whiskerMax"],
]) {
  groups
    .append("line")
    .attr("x1", boxWidth / 2)
    .attr("x2", boxWidth / 2)
    .attr("y1", (d) => y(d[from]))
    .attr("y2", (d) => y(d[to]))
    .attr("stroke", (d) => color(d.label))
    .attr("stroke-width", 2.5);
}

// Whisker caps
for (const key of ["whiskerMin", "whiskerMax"]) {
  groups
    .append("line")
    .attr("x1", boxWidth * 0.25)
    .attr("x2", boxWidth * 0.75)
    .attr("y1", (d) => y(d[key]))
    .attr("y2", (d) => y(d[key]))
    .attr("stroke", (d) => color(d.label))
    .attr("stroke-width", 2.5);
}

// Box (IQR)
groups
  .append("rect")
  .attr("x", 0)
  .attr("width", boxWidth)
  .attr("y", (d) => y(d.q3))
  .attr("height", (d) => y(d.q1) - y(d.q3))
  .attr("fill", (d) => color(d.label))
  .attr("fill-opacity", 0.35)
  .attr("stroke", (d) => color(d.label))
  .attr("stroke-width", 2.5)
  .append("title")
  .text((d) => {
    const f = d3.format(".1f");
    return `${d.label}\nMedian: ${f(d.median)}%\nQ1–Q3: ${f(d.q1)}–${f(d.q3)}%\nWhiskers: ${f(d.whiskerMin)}–${f(d.whiskerMax)}%`;
  });

// Median line
groups
  .append("line")
  .attr("x1", 0)
  .attr("x2", boxWidth)
  .attr("y1", (d) => y(d.median))
  .attr("y2", (d) => y(d.median))
  .attr("stroke", (d) => color(d.label))
  .attr("stroke-width", 3.5);

// Outliers
groups.each(function (d) {
  d3.select(this)
    .selectAll(".outlier")
    .data(d.outliers)
    .join("circle")
    .attr("class", "outlier")
    .attr("cx", boxWidth / 2)
    .attr("cy", (v) => y(v))
    .attr("r", 5)
    .attr("fill", t.pageBg)
    .attr("stroke", color(d.label))
    .attr("stroke-width", 2)
    .append("title")
    .text((v) => `${d.label}\nOutlier: ${d3.format(".1f")(v)}%`);
});

// Axes
const xAxis = g.append("g").attr("transform", `translate(0,${ih})`).call(d3.axisBottom(x));
const yAxis = g.append("g").call(d3.axisLeft(y).ticks(6));
for (const ax of [xAxis, yAxis]) {
  ax.selectAll("text").attr("fill", t.inkSoft).style("font-size", "16px");
  ax.selectAll("line").remove();
  ax.select(".domain").attr("stroke", t.inkSoft);
}

g.append("text")
  .attr("transform", "rotate(-90)")
  .attr("x", -ih / 2)
  .attr("y", -78)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "18px")
  .text(SCORE);

// Title
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 60)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text("box-basic · javascript · d3 · anyplot.ai");
