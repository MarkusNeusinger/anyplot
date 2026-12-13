// anyplot.ai
// bar-feature-importance: Feature Importance Bar Chart
// Library: d3 7.9.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-02

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 110, right: 150, bottom: 80, left: 250 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Columns: set these to your data's column names
const FEATURE = "Feature"; // role: feature
const IMPORTANCE = "Feature Importance (Gini)"; // role: importance
const STD = "Std across CV folds"; // role: std

// Data: replace this block with your own records, one object per row
// (churn model: feature importances with per-feature std across CV folds)
const data = [
  { [FEATURE]: "Monthly Charges", [IMPORTANCE]: 0.243, [STD]: 0.021 },
  { [FEATURE]: "Tenure (Months)", [IMPORTANCE]: 0.198, [STD]: 0.019 },
  { [FEATURE]: "Contract Type", [IMPORTANCE]: 0.156, [STD]: 0.017 },
  { [FEATURE]: "Total Charges", [IMPORTANCE]: 0.121, [STD]: 0.015 },
  { [FEATURE]: "Support Tickets", [IMPORTANCE]: 0.089, [STD]: 0.012 },
  { [FEATURE]: "Internet Service", [IMPORTANCE]: 0.067, [STD]: 0.011 },
  { [FEATURE]: "Payment Method", [IMPORTANCE]: 0.048, [STD]: 0.009 },
  { [FEATURE]: "Dependents", [IMPORTANCE]: 0.032, [STD]: 0.007 },
  { [FEATURE]: "Paperless Billing", [IMPORTANCE]: 0.028, [STD]: 0.006 },
  { [FEATURE]: "Senior Citizen", [IMPORTANCE]: 0.018, [STD]: 0.005 },
];

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[IMPORTANCE] != null).sort((a, b) => b[IMPORTANCE] - a[IMPORTANCE]);
const err = (d) => d[STD] ?? 0;

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// Scales
const y = d3
  .scaleBand()
  .domain(rows.map((d) => d[FEATURE]))
  .range([0, ih])
  .padding(0.28);

const maxExtent = d3.max(rows, (d) => d[IMPORTANCE] + err(d));
const x = d3.scaleLinear().domain([0, maxExtent]).nice().range([0, iw]);

// Imprint sequential ramp (marks stops), one domain value per stop
const [lo, hi] = d3.extent(rows, (d) => d[IMPORTANCE]);
const color = d3
  .scaleLinear()
  .domain(t.seqMarks.map(([p]) => lo + p * (hi - lo)))
  .range(t.seqMarks.map(([, c]) => c))
  .clamp(true);

// Gridlines (value axis only)
g.append("g")
  .attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(x).ticks(6).tickSize(-ih).tickFormat(""))
  .call((sel) => sel.select(".domain").remove())
  .selectAll("line")
  .attr("stroke", t.grid)
  .attr("stroke-opacity", 0.5);

// Bars
g.selectAll(".bar")
  .data(rows)
  .join("rect")
  .attr("class", "bar")
  .attr("x", 0)
  .attr("y", (d) => y(d[FEATURE]))
  .attr("width", (d) => x(d[IMPORTANCE]))
  .attr("height", y.bandwidth())
  .attr("fill", (d) => color(d[IMPORTANCE]))
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 1);

// Error bars (std), centered on the end of each bar
const errorGroups = g
  .selectAll(".error-bar")
  .data(rows)
  .join("g")
  .attr("class", "error-bar")
  .attr("transform", (d) => `translate(0,${y(d[FEATURE]) + y.bandwidth() / 2})`);

// A page-colored under-stroke keeps the whisker visible on the darkest bars
for (const [stroke, w] of [[t.pageBg, 6], [t.inkSoft, 2]]) {
  errorGroups
    .append("line")
    .attr("x1", (d) => x(Math.max(0, d[IMPORTANCE] - err(d))))
    .attr("x2", (d) => x(d[IMPORTANCE] + err(d)))
    .attr("stroke", stroke)
    .attr("stroke-width", w);

  for (const sign of [-1, 1]) {
    errorGroups
      .append("line")
      .attr("x1", (d) => x(Math.max(0, d[IMPORTANCE] + sign * err(d))))
      .attr("x2", (d) => x(Math.max(0, d[IMPORTANCE] + sign * err(d))))
      .attr("y1", -7)
      .attr("y2", 7)
      .attr("stroke", stroke)
      .attr("stroke-width", w);
  }
}

// Value labels (importance score, right of the error cap)
g.selectAll(".value-label")
  .data(rows)
  .join("text")
  .attr("class", "value-label")
  .attr("x", (d) => x(d[IMPORTANCE] + err(d)) + 14)
  .attr("y", (d) => y(d[FEATURE]) + y.bandwidth() / 2)
  .attr("dy", "0.35em")
  .attr("fill", t.ink)
  .style("font-size", "15px")
  .style("font-variant-numeric", "tabular-nums")
  .text((d) => d[IMPORTANCE].toFixed(3));

// Axes (no domain lines: gridlines carry the scale)
const xAxis = g.append("g").attr("transform", `translate(0,${ih})`).call(d3.axisBottom(x).ticks(6));
const yAxis = g.append("g").call(d3.axisLeft(y).tickSize(0));

for (const ax of [xAxis, yAxis]) {
  ax.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
  ax.selectAll("line").attr("stroke", t.grid);
  ax.select(".domain").remove();
}
yAxis.selectAll("text").attr("dx", "-0.4em");

// Axis label
svg
  .append("text")
  .attr("x", margin.left + iw / 2)
  .attr("y", height - 24)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "16px")
  .text(IMPORTANCE);

// Title
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 48)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text("bar-feature-importance · javascript · d3 · anyplot.ai");
