// anyplot.ai
// forest-basic: Meta-Analysis Forest Plot
// Library: d3 7.9.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-05

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const theme = window.ANYPLOT_THEME || "light";
const inkMuted = theme === "dark" ? "#A8A79F" : "#6B6A63";

// Constants
const NULL_EFFECT = 1; // a risk ratio of 1 means no effect
const Z95 = 1.96; // normal quantile behind a 95% interval
const POOLED_LABEL = "Pooled Estimate";

// Columns: set these to your data's column names
const STUDY = "Study"; // role: study
const EFFECT = "Risk ratio"; // role: effect_size
const LOWER = "Lower 95% CI"; // role: ci_lower
const UPPER = "Upper 95% CI"; // role: ci_upper
const WEIGHT = "Weight (%)"; // role: weight

// Data: replace this block with your own records, one object per study
// Meta-analysis of 14 RCTs: antihypertensive therapy vs. placebo, risk ratio
// for stroke incidence, in chronological order of publication.
const data = [
  { [STUDY]: "Chen 2005", [EFFECT]: 0.85, [LOWER]: 0.62, [UPPER]: 1.16, [WEIGHT]: 4.8 },
  { [STUDY]: "Patel 2006", [EFFECT]: 0.71, [LOWER]: 0.55, [UPPER]: 0.92, [WEIGHT]: 7.1 },
  { [STUDY]: "Nakamura 2007", [EFFECT]: 0.93, [LOWER]: 0.68, [UPPER]: 1.27, [WEIGHT]: 5.0 },
  { [STUDY]: "Kowalski 2008", [EFFECT]: 0.66, [LOWER]: 0.48, [UPPER]: 0.91, [WEIGHT]: 6.3 },
  { [STUDY]: "Silva 2009", [EFFECT]: 0.79, [LOWER]: 0.61, [UPPER]: 1.02, [WEIGHT]: 8.2 },
  { [STUDY]: "Andersen 2010", [EFFECT]: 0.58, [LOWER]: 0.39, [UPPER]: 0.86, [WEIGHT]: 4.1 },
  { [STUDY]: "Martins 2011", [EFFECT]: 0.88, [LOWER]: 0.7, [UPPER]: 1.11, [WEIGHT]: 9.5 },
  { [STUDY]: "Okafor 2012", [EFFECT]: 0.62, [LOWER]: 0.44, [UPPER]: 0.87, [WEIGHT]: 5.7 },
  { [STUDY]: "Lindqvist 2013", [EFFECT]: 0.95, [LOWER]: 0.73, [UPPER]: 1.24, [WEIGHT]: 6.9 },
  { [STUDY]: "Dubois 2014", [EFFECT]: 0.7, [LOWER]: 0.52, [UPPER]: 0.94, [WEIGHT]: 7.8 },
  { [STUDY]: "Yamamoto 2015", [EFFECT]: 0.81, [LOWER]: 0.64, [UPPER]: 1.03, [WEIGHT]: 10.1 },
  { [STUDY]: "Novak 2016", [EFFECT]: 0.68, [LOWER]: 0.49, [UPPER]: 0.95, [WEIGHT]: 5.4 },
  { [STUDY]: "Reyes 2017", [EFFECT]: 0.9, [LOWER]: 0.71, [UPPER]: 1.14, [WEIGHT]: 8.6 },
  { [STUDY]: "Larsson 2019", [EFFECT]: 0.77, [LOWER]: 0.6, [UPPER]: 0.99, [WEIGHT]: 9.5 },
];

// Plot: reads only data and the constants above
const margin = { top: 110, right: 70, bottom: 110, left: 230 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Rows with a complete interval are drawn and pooled; a missing value is skipped
const drawn = data.filter((d) => d[EFFECT] != null && d[LOWER] != null && d[UPPER] != null);

// Fixed-effect inverse-variance pooling on the log scale
const pool = drawn.map((d) => {
  const se = (Math.log(d[UPPER]) - Math.log(d[LOWER])) / (2 * Z95);
  return { w: 1 / (se * se), y: Math.log(d[EFFECT]) };
});
const poolW = d3.sum(pool, (p) => p.w);
const poolMean = d3.sum(pool, (p) => p.w * p.y) / poolW;
const poolSe = 1 / Math.sqrt(poolW);
const pooled = {
  [EFFECT]: Math.exp(poolMean),
  [LOWER]: Math.exp(poolMean - Z95 * poolSe),
  [UPPER]: Math.exp(poolMean + Z95 * poolSe),
};

const rows = [...drawn.map((d) => d[STUDY]), POOLED_LABEL];
const lows = [...drawn.map((d) => d[LOWER]), pooled[LOWER]];
const highs = [...drawn.map((d) => d[UPPER]), pooled[UPPER]];

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// Scales
const x = d3
  .scaleLog()
  .domain([Math.min(d3.min(lows), NULL_EFFECT) * 0.9, Math.max(d3.max(highs), NULL_EFFECT) * 1.25])
  .range([0, iw]);
const y = d3.scaleBand().domain(rows).range([0, ih]).padding(0.35);
const r = d3
  .scaleSqrt()
  .domain(d3.extent(drawn, (d) => d[WEIGHT]))
  .range([7, 15]);
const rowCenter = (name) => y(name) + y.bandwidth() / 2;

// Null-effect reference line
g.append("line")
  .attr("x1", x(NULL_EFFECT))
  .attr("x2", x(NULL_EFFECT))
  .attr("y1", 0)
  .attr("y2", ih)
  .attr("stroke", t.inkSoft)
  .attr("stroke-width", 1.5)
  .attr("stroke-dasharray", "6,5");

g.append("text")
  .attr("x", x(NULL_EFFECT))
  .attr("y", -16)
  .attr("text-anchor", "middle")
  .attr("fill", inkMuted)
  .style("font-size", "13px")
  .text(`RR = ${NULL_EFFECT} (no effect)`);

// Per-study whiskers, end caps and weight-sized markers
const capH = 7;
const study = g
  .selectAll("g.study")
  .data(drawn)
  .join("g")
  .attr("class", "study")
  .attr("transform", (d) => `translate(0,${rowCenter(d[STUDY])})`);

study
  .append("line")
  .attr("x1", (d) => x(d[LOWER]))
  .attr("x2", (d) => x(d[UPPER]))
  .attr("stroke", t.palette[0])
  .attr("stroke-width", 2.5);

study
  .selectAll("line.cap")
  .data((d) => [d[LOWER], d[UPPER]])
  .join("line")
  .attr("class", "cap")
  .attr("x1", (v) => x(v))
  .attr("x2", (v) => x(v))
  .attr("y1", -capH)
  .attr("y2", capH)
  .attr("stroke", t.palette[0])
  .attr("stroke-width", 2.5);

study
  .append("circle")
  .attr("cx", (d) => x(d[EFFECT]))
  .attr("r", (d) => (d[WEIGHT] == null ? r.range()[0] : r(d[WEIGHT])))
  .attr("fill", t.palette[0])
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 1.5);

// Pooled estimate diamond: width spans the CI, height fixed
const pyc = rowCenter(POOLED_LABEL);
const halfH = (y.bandwidth() / 2) * 0.8;
g.selectAll("polygon.pooled")
  .data([pooled])
  .join("polygon")
  .attr("class", "pooled")
  .attr("points", (p) =>
    [
      [x(p[LOWER]), pyc],
      [x(p[EFFECT]), pyc - halfH],
      [x(p[UPPER]), pyc],
      [x(p[EFFECT]), pyc + halfH],
    ]
      .map((pt) => pt.join(","))
      .join(" "),
  )
  .attr("fill", t.ink);

// Axes
const xTicks = [0.4, 0.5, 0.75, 1, 1.5].filter((v) => v >= x.domain()[0] && v <= x.domain()[1]);
const xAxis = g
  .append("g")
  .attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(x).tickValues(xTicks).tickFormat(d3.format(".2~f")).tickSizeOuter(0));
xAxis.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
xAxis.selectAll("line").attr("stroke", t.grid);
xAxis.select(".domain").attr("stroke", t.inkSoft);

const yAxis = g.append("g").call(d3.axisLeft(y).tickSize(0));
yAxis
  .selectAll("text")
  .attr("fill", (d) => (d === POOLED_LABEL ? t.ink : t.inkSoft))
  .style("font-size", "14px")
  .style("font-weight", (d) => (d === POOLED_LABEL ? "600" : "400"));
yAxis.select(".domain").attr("stroke", t.inkSoft);

// Axis label
svg
  .append("text")
  .attr("x", margin.left + iw / 2)
  .attr("y", height - 34)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text("Risk Ratio (95% CI, log scale)");

// Title
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 50)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text("forest-basic · javascript · d3 · anyplot.ai");
