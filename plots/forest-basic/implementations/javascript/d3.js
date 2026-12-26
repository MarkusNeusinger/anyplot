// anyplot.ai
// forest-basic: Meta-Analysis Forest Plot
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-26

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const theme = window.ANYPLOT_THEME || "light";
const inkMuted = theme === "dark" ? "#A8A79F" : "#6B6A63";

// Constants
const NULL_EFFECT = 1; // a risk ratio of 1 means no effect
const Z95 = 1.96; // normal quantile behind a 95% interval
const POOLED_LABEL = "Pooled estimate";
const MAX_RADIUS = 17; // radius of the heaviest trial; area follows weight

// Columns: set these to your data's column names
const STUDY = "Trial"; // role: study
const EFFECT = "Risk ratio"; // role: effect_size
const LOWER = "Lower 95% CI"; // role: ci_lower
const UPPER = "Upper 95% CI"; // role: ci_upper

// Data: replace this block with your own records, one object per trial
// Fourteen invented garden trials: risk ratio of slug damage to lettuces with
// a copper barrier versus none, ordered from the lowest ratio to the highest.
const data = [
  { [STUDY]: "Hartley 2019", [EFFECT]: 0.3, [LOWER]: 0.14, [UPPER]: 0.66 },
  { [STUDY]: "Brandt 2018", [EFFECT]: 0.37, [LOWER]: 0.18, [UPPER]: 0.78 },
  { [STUDY]: "Tilley 2021", [EFFECT]: 0.44, [LOWER]: 0.29, [UPPER]: 0.66 },
  { [STUDY]: "Moreau 2017", [EFFECT]: 0.49, [LOWER]: 0.27, [UPPER]: 0.88 },
  { [STUDY]: "Ferreira 2020", [EFFECT]: 0.51, [LOWER]: 0.36, [UPPER]: 0.73 },
  { [STUDY]: "Lindgren 2016", [EFFECT]: 0.58, [LOWER]: 0.36, [UPPER]: 0.95 },
  { [STUDY]: "Whitcombe 2022", [EFFECT]: 0.6, [LOWER]: 0.45, [UPPER]: 0.81 },
  { [STUDY]: "Kovacs 2015", [EFFECT]: 0.66, [LOWER]: 0.35, [UPPER]: 1.26 },
  { [STUDY]: "Aldridge 2020", [EFFECT]: 0.68, [LOWER]: 0.46, [UPPER]: 1.01 },
  { [STUDY]: "Santos 2018", [EFFECT]: 0.74, [LOWER]: 0.43, [UPPER]: 1.28 },
  { [STUDY]: "Ndlovu 2022", [EFFECT]: 0.77, [LOWER]: 0.55, [UPPER]: 1.07 },
  { [STUDY]: "Peretti 2016", [EFFECT]: 0.88, [LOWER]: 0.44, [UPPER]: 1.75 },
  { [STUDY]: "Gallagher 2019", [EFFECT]: 0.97, [LOWER]: 0.61, [UPPER]: 1.55 },
  { [STUDY]: "Osei 2017", [EFFECT]: 1.1, [LOWER]: 0.5, [UPPER]: 2.41 },
];

// Plot: reads only data and the constants above
const margin = { top: 100, right: 60, bottom: 110, left: 200 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Rows with a complete interval are drawn and pooled; a missing value is skipped
const complete = data.filter((d) => d[EFFECT] != null && d[LOWER] != null && d[UPPER] != null);

// Fixed-effect inverse-variance weights from the intervals, on the log scale
const drawn = complete.map((d) => {
  const se = (Math.log(d[UPPER]) - Math.log(d[LOWER])) / (2 * Z95);
  return { ...d, w: 1 / (se * se), y: Math.log(d[EFFECT]) };
});
const poolW = d3.sum(drawn, (d) => d.w);
const poolMean = d3.sum(drawn, (d) => d.w * d.y) / poolW;
const poolSe = 1 / Math.sqrt(poolW);
const pooled = {
  [STUDY]: POOLED_LABEL,
  [EFFECT]: Math.exp(poolMean),
  [LOWER]: Math.exp(poolMean - Z95 * poolSe),
  [UPPER]: Math.exp(poolMean + Z95 * poolSe),
};
const fmt = d3.format(".2f");
const figures = (d) => `${fmt(d[EFFECT])} (${fmt(d[LOWER])} to ${fmt(d[UPPER])})`;

const rows = [...drawn.map((d) => d[STUDY]), POOLED_LABEL];
const lows = [...drawn.map((d) => d[LOWER]), pooled[LOWER]];
const highs = [...drawn.map((d) => d[UPPER]), pooled[UPPER]];

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// Scales
const x = d3
  .scaleLog()
  .domain([Math.min(d3.min(lows), NULL_EFFECT) * 0.9, Math.max(d3.max(highs), NULL_EFFECT) * 1.1])
  .range([0, iw]);
const y = d3.scaleBand().domain(rows).range([0, ih]).padding(0.2);
// Area proportional to weight: radius grows with the square root, from zero
const r = d3.scaleSqrt().domain([0, d3.max(drawn, (d) => d.w)]).range([0, MAX_RADIUS]);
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
  .attr("y", -14)
  .attr("text-anchor", "middle")
  .attr("fill", inkMuted)
  .style("font-size", "16px")
  .text("No effect");

// Per-trial whiskers, end caps and weight-sized markers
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
  .attr("r", (d) => r(d.w))
  .attr("fill", t.palette[0])
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 1.5);

// Pooled estimate diamond: width spans the CI, height fixed
const pyc = rowCenter(POOLED_LABEL);
const halfH = (y.bandwidth() / 2) * 0.85;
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

// Hover: a transparent band over each row, including the diamond's, with name and figures
g.selectAll("rect.hover")
  .data([...drawn, pooled])
  .join("rect")
  .attr("class", "hover")
  .attr("x", 0)
  .attr("y", (d) => y(d[STUDY]))
  .attr("width", iw)
  .attr("height", y.bandwidth())
  .attr("fill", "transparent")
  .append("title")
  .text((d) => `${d[STUDY]}: ${figures(d)}`);

// Axes
const xTicks = [0.2, 0.5, 1, 2].filter((v) => v >= x.domain()[0] && v <= x.domain()[1]);
const xAxis = g
  .append("g")
  .attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(x).tickValues(xTicks).tickFormat(d3.format("~g")).tickSizeOuter(0));
xAxis.selectAll("text").attr("fill", t.inkSoft).style("font-size", "16px");
xAxis.selectAll("line").attr("stroke", t.grid);
xAxis.select(".domain").attr("stroke", t.inkSoft);

const yAxis = g.append("g").call(d3.axisLeft(y).tickSize(0));
yAxis
  .selectAll("text")
  .attr("fill", (d) => (d === POOLED_LABEL ? t.ink : t.inkSoft))
  .style("font-size", "16px")
  .style("font-weight", (d) => (d === POOLED_LABEL ? "600" : "400"));
yAxis.select(".domain").attr("stroke", t.inkSoft);

// Axis label
svg
  .append("text")
  .attr("x", margin.left + iw / 2)
  .attr("y", height - 30)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "18px")
  .text("Risk ratio of slug damage, copper barrier to no barrier (95% CI, log scale)");

// Title
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 46)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "20px")
  .style("font-weight", "600")
  .text("Copper Barriers Against Slugs · forest-basic · javascript · d3 · anyplot.ai");
