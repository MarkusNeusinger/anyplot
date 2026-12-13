// anyplot.ai
// waterfall-basic: Basic Waterfall Chart
// Library: d3 7.9.0 | JavaScript 22.23.1
// Quality: pending | Created: 2026-08-04

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 140, right: 60, bottom: 160, left: 110 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Columns: set these to your data's column names
const STEP = "Step"; // role: category
const AMOUNT = "Amount ($K)"; // role: value

// Data: replace this block with your own records, one object per row. The first row is
// the start total, the last row (null amount) is the end total derived from the changes.
const data = [
  { [STEP]: "Starting Revenue", [AMOUNT]: 850 },
  { [STEP]: "Cost of Goods Sold", [AMOUNT]: -320 },
  { [STEP]: "Operating Expenses", [AMOUNT]: -180 },
  { [STEP]: "R&D Investment", [AMOUNT]: -95 },
  { [STEP]: "Marketing Spend", [AMOUNT]: -60 },
  { [STEP]: "Tax Adjustment", [AMOUNT]: -45 },
  { [STEP]: "Other Income", [AMOUNT]: 25 },
  { [STEP]: "Net Profit", [AMOUNT]: null },
];

// Plot: reads only data and the constants above
let cumulative = 0;
const steps = data.map((d, i) => {
  const isTotal = i === 0 || i === data.length - 1;
  if (i === 0) {
    cumulative = d[AMOUNT];
    return { label: d[STEP], total: true, value: cumulative, start: 0, end: cumulative };
  }
  if (isTotal) return { label: d[STEP], total: true, value: cumulative, start: 0, end: cumulative };
  const start = cumulative;
  cumulative += d[AMOUNT] ?? 0;
  return { label: d[STEP], total: false, value: d[AMOUNT] ?? 0, start, end: cumulative };
});

const fmtTotal = (v) => `$${d3.format(",")(Math.round(v))}K`;
const fmtChange = (v) => `${v >= 0 ? "+" : ""}${d3.format(",")(Math.round(v))}K`;

// --- Scales ------------------------------------------------------------------
const x = d3
  .scaleBand()
  .domain(steps.map((d) => d.label))
  .range([0, iw])
  .padding(0.35);

const maxLevel = d3.max(steps, (d) => Math.max(d.start, d.end));
const y = d3
  .scaleLinear()
  .domain([0, maxLevel * 1.12])
  .nice()
  .range([ih, 0]);

// --- SVG mount ----------------------------------------------------------------
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// --- Y grid (horizontal only) --------------------------------------------------
g.append("g")
  .call(d3.axisLeft(y).ticks(6).tickSize(-iw).tickFormat(""))
  .call((sel) => sel.select(".domain").remove())
  .selectAll("line")
  .attr("stroke", t.grid);

// --- Connecting lines (running-total flow) -------------------------------------
for (let i = 0; i < steps.length - 1; i++) {
  const level = steps[i].end;
  g.append("line")
    .attr("x1", x(steps[i].label) + x.bandwidth())
    .attr("x2", x(steps[i + 1].label))
    .attr("y1", y(level))
    .attr("y2", y(level))
    .attr("stroke", t.inkSoft)
    .attr("stroke-width", 1.5)
    .attr("stroke-dasharray", "4,4")
    .attr("opacity", 0.6);
}

// --- Bars -----------------------------------------------------------------------
const barColor = (d) => {
  if (d.total) return t.ink;
  return d.value >= 0 ? t.palette[0] : t.palette[4];
};

g.selectAll("rect.bar")
  .data(steps)
  .join("rect")
  .attr("class", "bar")
  .attr("x", (d) => x(d.label))
  .attr("y", (d) => y(Math.max(d.start, d.end)))
  .attr("width", x.bandwidth())
  .attr("height", (d) => Math.max(1, y(Math.min(d.start, d.end)) - y(Math.max(d.start, d.end))))
  .attr("fill", barColor)
  .attr("rx", 3);

// --- Value labels: change on top, running total beside the bar ---------------------
const labelX = (d) => x(d.label) + x.bandwidth() / 2;
const labelFill = () => t.ink;
g.selectAll("text.value")
  .data(steps)
  .join("text")
  .attr("class", "value")
  .attr("x", labelX)
  .attr("y", (d) => y(Math.max(d.start, d.end)) - 14)
  .attr("text-anchor", "middle")
  .attr("fill", labelFill)
  .style("font-size", "16px")
  .style("font-weight", "600")
  .text((d) => (d.total ? fmtTotal(d.value) : fmtTotal(d.end)));

g.selectAll("text.delta")
  .data(steps.filter((d) => !d.total))
  .join("text")
  .attr("class", "delta")
  .attr("x", labelX)
  .attr("y", (d) => y(Math.max(d.start, d.end)) - 38)
  .attr("text-anchor", "middle")
  .attr("fill", labelFill)
  .style("font-size", "16px")
  .style("font-weight", "600")
  .text((d) => fmtChange(d.value));

// --- X axis -----------------------------------------------------------------------
const xAxis = g.append("g").attr("transform", `translate(0,${ih})`).call(d3.axisBottom(x));
xAxis.select(".domain").attr("stroke", t.inkSoft);
xAxis.selectAll("line").attr("stroke", t.inkSoft);
xAxis
  .selectAll("text")
  .attr("fill", t.inkSoft)
  .style("font-size", "14px")
  .attr("transform", "rotate(-30)")
  .attr("text-anchor", "end")
  .attr("dx", "-0.6em")
  .attr("dy", "0.3em");

// --- Y axis -----------------------------------------------------------------------
const yAxis = g.append("g").call(d3.axisLeft(y).ticks(6).tickFormat((v) => `$${d3.format(",")(v)}K`));
yAxis.select(".domain").attr("stroke", t.inkSoft);
yAxis.selectAll("line").attr("stroke", t.inkSoft);
yAxis.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");

g.append("text")
  .attr("transform", "rotate(-90)")
  .attr("x", -ih / 2)
  .attr("y", -80)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text(AMOUNT);

// --- Legend ------------------------------------------------------------------------
const legendItems = [
  { label: "Increase", color: t.palette[0] },
  { label: "Decrease", color: t.palette[4] },
  { label: "Total", color: t.ink },
];
const legend = svg.append("g").attr("transform", `translate(${width - margin.right - 340},70)`);
legendItems.forEach((item, i) => {
  const lg = legend.append("g").attr("transform", `translate(${i * 115},0)`);
  lg.append("rect").attr("width", 16).attr("height", 16).attr("rx", 3).attr("fill", item.color);
  lg.append("text")
    .attr("x", 24)
    .attr("y", 13)
    .attr("fill", t.inkSoft)
    .style("font-size", "14px")
    .text(item.label);
});

// --- Title ---------------------------------------------------------------------------
const title = "Quarterly Revenue Bridge · waterfall-basic · javascript · d3 · anyplot.ai";
const titleFontSize = Math.max(15, Math.round(22 * Math.min(1, 67 / title.length)));
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 44)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", `${titleFontSize}px`)
  .style("font-weight", "600")
  .text(title);
