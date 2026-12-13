// anyplot.ai
// bar-permutation-importance: Permutation Feature Importance Plot
// Library: d3 7.9.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-08-26

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 150, right: 110, bottom: 100, left: 270 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Columns: set these to your data's column names
const FEATURE = "feature"; // role: feature
const MEAN = "importance_mean"; // role: importance_mean
const STD = "importance_std"; // role: importance_std

// Data: permutation importance for a churn-prediction model (mean decrease in
// ROC-AUC across n_repeats=10 shuffles and its std dev), sorted by mean, descending
const data = [
  { [FEATURE]: "monthly_charges", [MEAN]: 0.182, [STD]: 0.014 },
  { [FEATURE]: "tenure_months", [MEAN]: 0.156, [STD]: 0.012 },
  { [FEATURE]: "contract_type", [MEAN]: 0.124, [STD]: 0.011 },
  { [FEATURE]: "tech_support_calls", [MEAN]: 0.089, [STD]: 0.009 },
  { [FEATURE]: "internet_service_fiber", [MEAN]: 0.071, [STD]: 0.008 },
  { [FEATURE]: "total_charges", [MEAN]: 0.058, [STD]: 0.01 },
  { [FEATURE]: "payment_method_echeck", [MEAN]: 0.041, [STD]: 0.007 },
  { [FEATURE]: "paperless_billing", [MEAN]: 0.026, [STD]: 0.006 },
  { [FEATURE]: "num_dependents", [MEAN]: 0.018, [STD]: 0.005 },
  { [FEATURE]: "multiple_lines", [MEAN]: 0.012, [STD]: 0.005 },
  { [FEATURE]: "streaming_tv", [MEAN]: 0.007, [STD]: 0.004 },
  { [FEATURE]: "senior_citizen", [MEAN]: 0.004, [STD]: 0.004 },
  { [FEATURE]: "phone_service", [MEAN]: 0.001, [STD]: 0.003 },
  { [FEATURE]: "gender", [MEAN]: -0.003, [STD]: 0.003 },
];

// Plot: reads only data and the constants above
const labelize = (s) =>
  s
    .split("_")
    .map((w) => w[0].toUpperCase() + w.slice(1))
    .join(" ");

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// Scales
const rows = data.filter((d) => d[MEAN] != null);
const y = d3
  .scaleBand()
  .domain(rows.map((d) => d[FEATURE]))
  .range([0, ih])
  .padding(0.3);

const x = d3
  .scaleLinear()
  .domain([d3.min(rows, (d) => d[MEAN] - (d[STD] ?? 0)), d3.max(rows, (d) => d[MEAN] + (d[STD] ?? 0))])
  .nice()
  .range([0, iw]);

// Imprint sequential ramp (marks stops: bars sit on the page), positions kept
const [lo, hi] = d3.extent(rows, (d) => d[MEAN]);
const color = d3
  .scaleLinear()
  .domain(t.seqMarks.map(([p]) => lo + p * (hi - lo)))
  .range(t.seqMarks.map(([, c]) => c))
  .clamp(true);

// Reference line at x = 0
g.append("line")
  .attr("x1", x(0))
  .attr("x2", x(0))
  .attr("y1", 0)
  .attr("y2", ih)
  .attr("stroke", t.inkSoft)
  .attr("stroke-width", 1.5)
  .attr("stroke-dasharray", "5,4");

// Bars
const bars = g.selectAll(".bar").data(rows).join("g").attr("class", "bar");

bars
  .append("rect")
  .attr("x", (d) => Math.min(x(0), x(d[MEAN])))
  .attr("y", (d) => y(d[FEATURE]))
  .attr("width", (d) => Math.abs(x(d[MEAN]) - x(0)))
  .attr("height", y.bandwidth())
  .attr("fill", (d) => color(d[MEAN]))
  .attr("stroke", (d, i) => (i === 0 ? t.ink : "none"))
  .attr("stroke-width", (d, i) => (i === 0 ? 2 : 0));

// Error bars (horizontal, showing shuffle variability)
const capHalf = Math.min(10, y.bandwidth() * 0.35);
bars.each(function (d) {
  const cy = y(d[FEATURE]) + y.bandwidth() / 2;
  const errG = d3.select(this);
  errG
    .append("line")
    .attr("x1", x(d[MEAN] - d[STD]))
    .attr("x2", x(d[MEAN] + d[STD]))
    .attr("y1", cy)
    .attr("y2", cy)
    .attr("stroke", t.ink)
    .attr("stroke-width", 2);
  for (const xv of [d[MEAN] - d[STD], d[MEAN] + d[STD]]) {
    errG
      .append("line")
      .attr("x1", x(xv))
      .attr("x2", x(xv))
      .attr("y1", cy - capHalf)
      .attr("y2", cy + capHalf)
      .attr("stroke", t.ink)
      .attr("stroke-width", 2);
  }
});

// Axes
const xAxis = g.append("g").attr("transform", `translate(0,${ih})`).call(d3.axisBottom(x).ticks(6).tickFormat(d3.format(".2f")));
const yAxis = g.append("g").call(d3.axisLeft(y).tickFormat(labelize).tickSize(0));

xAxis.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
xAxis.selectAll("line").attr("stroke", t.grid);
xAxis.select(".domain").attr("stroke", t.inkSoft);

yAxis.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px").attr("dx", "-4px");
yAxis.select(".domain").remove();

// Emphasize the top-ranked feature (the story: which feature matters most)
yAxis
  .selectAll("text")
  .filter((d, i) => i === 0)
  .attr("fill", t.ink)
  .style("font-weight", "700");

g.append("text")
  .attr("x", iw / 2)
  .attr("y", ih + 60)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text("Mean Decrease in ROC-AUC (Permutation Importance)");

// Title
const title = "Customer Churn Model · bar-permutation-importance · javascript · d3 · anyplot.ai";
const titleSize = title.length > 67 ? Math.max(20, Math.round((22 * 67) / title.length)) : 22;
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 44)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", `${titleSize}px`)
  .style("font-weight", "600")
  .text(title);

// Color legend (sequential gradient encoding importance magnitude)
const legendW = 300;
const legendX = width - margin.right - legendW;
const legendY = 88;
const gradient = svg
  .append("defs")
  .append("linearGradient")
  .attr("id", "importance-gradient")
  .attr("x1", "0%")
  .attr("x2", "100%");
gradient
  .selectAll("stop")
  .data(t.seqMarks)
  .join("stop")
  .attr("offset", ([p]) => `${p * 100}%`)
  .attr("stop-color", ([, c]) => c);

svg
  .append("rect")
  .attr("x", legendX)
  .attr("y", legendY)
  .attr("width", legendW)
  .attr("height", 12)
  .attr("fill", "url(#importance-gradient)");

svg
  .append("text")
  .attr("x", legendX)
  .attr("y", legendY - 8)
  .attr("text-anchor", "start")
  .attr("fill", t.inkSoft)
  .style("font-size", "13px")
  .text("Lower importance");

svg
  .append("text")
  .attr("x", legendX + legendW)
  .attr("y", legendY - 8)
  .attr("text-anchor", "end")
  .attr("fill", t.inkSoft)
  .style("font-size", "13px")
  .text("Higher importance");
