// anyplot.ai
// coefficient-confidence: Coefficient Plot with Confidence Intervals
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;
const isLight = window.ANYPLOT_THEME !== "dark";
const muted = isLight ? "#6B6A63" : "#A8A79F"; // theme-adaptive "other/rest" anchor
const { width, height } = window.ANYPLOT_SIZE;

// Columns: set these to your data's column names
const VARIABLE = "variable"; // role: variable
const COEFFICIENT = "coefficient"; // role: coefficient
const CI_LOWER = "ci_lower"; // role: ci_lower
const CI_UPPER = "ci_upper"; // role: ci_upper
const SIGNIFICANT = "significant"; // role: significant

// Data: standardized coefficients from a linear regression predicting house sale price
const data = [
  { [VARIABLE]: "Square footage", [COEFFICIENT]: 0.42, [CI_LOWER]: 0.35, [CI_UPPER]: 0.49, [SIGNIFICANT]: true },
  { [VARIABLE]: "Bathrooms", [COEFFICIENT]: 0.31, [CI_LOWER]: 0.18, [CI_UPPER]: 0.44, [SIGNIFICANT]: true },
  { [VARIABLE]: "Crime rate index", [COEFFICIENT]: -0.27, [CI_LOWER]: -0.4, [CI_UPPER]: -0.14, [SIGNIFICANT]: true },
  { [VARIABLE]: "Garage spaces", [COEFFICIENT]: 0.24, [CI_LOWER]: 0.11, [CI_UPPER]: 0.37, [SIGNIFICANT]: true },
  { [VARIABLE]: "Walkability score", [COEFFICIENT]: 0.19, [CI_LOWER]: 0.06, [CI_UPPER]: 0.32, [SIGNIFICANT]: true },
  { [VARIABLE]: "Age (years)", [COEFFICIENT]: -0.18, [CI_LOWER]: -0.31, [CI_UPPER]: -0.05, [SIGNIFICANT]: true },
  { [VARIABLE]: "Lot size (acres)", [COEFFICIENT]: 0.15, [CI_LOWER]: 0.02, [CI_UPPER]: 0.28, [SIGNIFICANT]: true },
  { [VARIABLE]: "Renovated", [COEFFICIENT]: 0.12, [CI_LOWER]: -0.02, [CI_UPPER]: 0.26, [SIGNIFICANT]: false },
  { [VARIABLE]: "Bedrooms", [COEFFICIENT]: 0.09, [CI_LOWER]: -0.05, [CI_UPPER]: 0.23, [SIGNIFICANT]: false },
  { [VARIABLE]: "Distance to school", [COEFFICIENT]: -0.08, [CI_LOWER]: -0.22, [CI_UPPER]: 0.06, [SIGNIFICANT]: false },
  { [VARIABLE]: "Number of floors", [COEFFICIENT]: 0.06, [CI_LOWER]: -0.08, [CI_UPPER]: 0.2, [SIGNIFICANT]: false },
  { [VARIABLE]: "Has pool", [COEFFICIENT]: 0.04, [CI_LOWER]: -0.1, [CI_UPPER]: 0.18, [SIGNIFICANT]: false },
];

// Plot: reads only data and the constants above
const rowsData = data
  .filter((d) => d[COEFFICIENT] != null && d[CI_LOWER] != null && d[CI_UPPER] != null)
  .sort((a, b) => Math.abs(b[COEFFICIENT]) - Math.abs(a[COEFFICIENT]));
// The data's flag where given, otherwise whether the interval clears zero
const isSig = (d) => d[SIGNIFICANT] ?? (d[CI_LOWER] > 0 || d[CI_UPPER] < 0);
const colorOf = (d) => (isSig(d) ? t.palette[0] : muted);

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);

const margin = { top: 150, right: 90, bottom: 90, left: 250 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// Scales
const xMin = d3.min(rowsData, (d) => d[CI_LOWER]);
const xMax = d3.max(rowsData, (d) => d[CI_UPPER]);
const xPad = (xMax - xMin) * 0.1;
const x = d3.scaleLinear().domain([xMin - xPad, xMax + xPad]).nice().range([0, iw]);
const y = d3.scaleBand().domain(rowsData.map((d) => d[VARIABLE])).range([0, ih]).padding(0.45);
// Marker radius scales with |coefficient|, giving the strongest effects visual weight.
const r = d3.scaleLinear().domain(d3.extent(rowsData, (d) => Math.abs(d[COEFFICIENT]))).range([6.5, 11]);

// "Practically negligible" zone band around zero
const negligible = (xMax - xMin) * 0.03;
g.append("rect")
  .attr("x", x(-negligible)).attr("width", x(negligible) - x(-negligible))
  .attr("y", 0).attr("height", ih)
  .attr("fill", muted).attr("opacity", isLight ? 0.1 : 0.14);

// Zero reference line
g.append("line")
  .attr("x1", x(0)).attr("x2", x(0))
  .attr("y1", 0).attr("y2", ih)
  .attr("stroke", t.inkSoft)
  .attr("stroke-width", 1.5)
  .attr("stroke-dasharray", "6,5");

// Error bars (CI) + point estimates
const rows = g.selectAll(".coef-row").data(rowsData).join("g").attr("class", "coef-row");
const capHalf = 8;

rows.append("line")
  .attr("x1", (d) => x(d[CI_LOWER])).attr("x2", (d) => x(d[CI_UPPER]))
  .attr("y1", (d) => y(d[VARIABLE]) + y.bandwidth() / 2)
  .attr("y2", (d) => y(d[VARIABLE]) + y.bandwidth() / 2)
  .attr("stroke", colorOf)
  .attr("stroke-width", 2.5)
  .attr("stroke-linecap", "round")
  .attr("opacity", 0.6);

for (const bound of [CI_LOWER, CI_UPPER]) {
  rows.append("line")
    .attr("x1", (d) => x(d[bound])).attr("x2", (d) => x(d[bound]))
    .attr("y1", (d) => y(d[VARIABLE]) + y.bandwidth() / 2 - capHalf)
    .attr("y2", (d) => y(d[VARIABLE]) + y.bandwidth() / 2 + capHalf)
    .attr("stroke", colorOf)
    .attr("stroke-width", 2.5)
    .attr("stroke-linecap", "round");
}

rows.append("circle")
  .attr("cx", (d) => x(d[COEFFICIENT]))
  .attr("cy", (d) => y(d[VARIABLE]) + y.bandwidth() / 2)
  .attr("r", (d) => r(Math.abs(d[COEFFICIENT])))
  .attr("fill", colorOf)
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 1.5);

// Axes
const xAxis = g.append("g")
  .attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(x).ticks(7).tickFormat(d3.format("+.2f")).tickSize(0).tickPadding(12));
xAxis.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
xAxis.select(".domain").attr("stroke", t.inkSoft);

const yAxis = g.append("g").call(d3.axisLeft(y).tickSize(0).tickPadding(14));
yAxis.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
yAxis.select(".domain").attr("stroke", t.inkSoft);

// Axis label
svg.append("text")
  .attr("x", margin.left + iw / 2).attr("y", height - 30)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink).style("font-size", "16px")
  .text("Standardized Coefficient (β) with 95% Confidence Interval");

// Title
svg.append("text")
  .attr("x", width / 2).attr("y", 50)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink).style("font-size", "24px").style("font-weight", "600")
  .text("coefficient-confidence · javascript · d3 · anyplot.ai");

// Legend (significant vs. not significant)
const legend = svg.append("g").attr("transform", `translate(${width - 800},100)`);
const legendItems = [
  { label: "Significant (95% CI excludes 0)", color: t.palette[0] },
  { label: "Not significant", color: muted },
  { label: `Near-zero band (±${d3.format(".2f")(negligible)})`, color: muted, band: true },
];
const legendX = [0, 290, 480];
legendItems.forEach((item, i) => {
  const row = legend.append("g").attr("transform", `translate(${legendX[i]},0)`);
  if (item.band) {
    row.append("rect").attr("x", -7).attr("y", -12).attr("width", 14).attr("height", 14)
      .attr("fill", item.color).attr("opacity", isLight ? 0.25 : 0.35);
  } else {
    row.append("circle").attr("r", 7).attr("cy", -5).attr("fill", item.color);
  }
  row.append("text")
    .attr("x", 16).attr("y", 0)
    .attr("fill", t.inkSoft).style("font-size", "14px")
    .text(item.label);
});

// Callout: highlight the single largest driver
const top = rowsData[0];
const topCy = y(top[VARIABLE]) + y.bandwidth() / 2;
g.append("text")
  .attr("x", x(top[COEFFICIENT])).attr("y", topCy - r(Math.abs(top[COEFFICIENT])) - 12)
  .attr("text-anchor", "middle")
  .attr("fill", t.palette[0]).style("font-size", "13px").style("font-weight", "600")
  .text(`Largest driver: ${top[VARIABLE]} (${d3.format("+.2f")(top[COEFFICIENT])})`);
