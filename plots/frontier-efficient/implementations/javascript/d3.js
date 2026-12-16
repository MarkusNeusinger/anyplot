// anyplot.ai
// frontier-efficient: Efficient Frontier for Portfolio Optimization
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-16

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 110, right: 170, bottom: 90, left: 110 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Constants
const RISK_FREE = 0.02; // annual return of the risk-free asset the capital market line starts from

// Columns: set these to your data's column names
const RISK = "Risk (annualized standard deviation)"; // role: risk
const RETURN = "Expected return (annualized)"; // role: return

// Data: Monte Carlo portfolios (long-only, fully invested) over a 5-asset universe
const data = (() => {
  let state = 42;
  const rand = () => {
    state = (state * 1103515245 + 12345) % 2147483648;
    return state / 2147483648;
  };
  const assets = [
    { name: "Bonds", ret: 0.035, vol: 0.06, loading: 0.05 },
    { name: "REIT", ret: 0.07, vol: 0.18, loading: 0.65 },
    { name: "Intl Equity", ret: 0.08, vol: 0.19, loading: 0.75 },
    { name: "US Equity", ret: 0.1, vol: 0.16, loading: 0.85 },
    { name: "Commodities", ret: 0.05, vol: 0.22, loading: 0.55 },
  ];
  // One-factor market model: corr_ij = loading_i * loading_j (i != j), always positive semidefinite
  const cov = assets.map((a, i) =>
    assets.map((b, j) => (i === j ? 1 : a.loading * b.loading) * a.vol * b.vol)
  );
  return Array.from({ length: 500 }, () => {
    // raising the exponential draws to 1.5 thins the weights, so the cloud reaches closer to the frontier
    const raw = assets.map(() => (-Math.log(1 - rand())) ** 1.5);
    const sum = d3.sum(raw);
    const w = raw.map((v) => v / sum);
    const variance = d3.sum(w, (wi, i) => d3.sum(w, (wj, j) => wi * wj * cov[i][j]));
    return { [RISK]: Math.sqrt(variance), [RETURN]: d3.sum(w, (wi, i) => wi * assets[i].ret) };
  });
})();

// Plot: reads only data and the constants above
const random = data.filter((d) => d[RISK] != null && d[RETURN] != null);
const sharpe = (d) => (d[RETURN] - RISK_FREE) / d[RISK];
// Efficient frontier of the sample: upper-left convex hull, from the lowest-risk portfolio to the highest-return one
const hullPoints = d3.polygonHull(random.map((d) => [d[RISK], d[RETURN], d]));
const start = hullPoints.findIndex((p) => p[0] === d3.min(hullPoints, (q) => q[0]));
let hull = [...hullPoints.slice(start), ...hullPoints.slice(0, start)].map((p) => p[2]);
// the hull winds one way or the other: make the walk leave the lowest-risk vertex upward
if (hull[1][RETURN] < hull[hull.length - 1][RETURN]) hull = [hull[0], ...hull.slice(1).reverse()];
const frontier = hull.slice(0, hull.indexOf(d3.greatest(hull, (d) => d[RETURN])) + 1);
const minVariance = frontier[0];
const maxSharpe = d3.greatest(frontier, sharpe);

const maxRisk = d3.max(random, (d) => d[RISK]);
const cmlEnd = { risk: maxRisk * 1.05, ret: RISK_FREE + sharpe(maxSharpe) * maxRisk * 1.05 };

// Scales
const x = d3
  .scaleLinear()
  .domain([0, maxRisk * 1.08])
  .nice()
  .range([0, iw]);
const y = d3
  .scaleLinear()
  .domain([Math.min(RISK_FREE, d3.min(random, (d) => d[RETURN])) * 0.8, d3.max(random, (d) => d[RETURN]) * 1.08])
  .nice()
  .range([ih, 0]);
const sharpeExtent = d3.extent(random, sharpe);
const color = d3
  .scaleLinear()
  .domain(t.seqMarks.map(([p]) => sharpeExtent[0] + p * (sharpeExtent[1] - sharpeExtent[0])))
  .range(t.seqMarks.map(([, c]) => c))
  .clamp(true);

// SVG mount
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);
svg.append("clipPath").attr("id", "plot-area-clip").append("rect").attr("width", iw).attr("height", ih);

// Gridlines (both axes, subtle)
g.append("g")
  .call(d3.axisLeft(y).ticks(6).tickSize(-iw).tickFormat(""))
  .call((s) => s.select(".domain").remove())
  .selectAll("line")
  .attr("stroke", t.grid);
g.append("g")
  .attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(x).ticks(8).tickSize(-ih).tickFormat(""))
  .call((s) => s.select(".domain").remove())
  .selectAll("line")
  .attr("stroke", t.grid);

// Axes
const pctFormat = d3.format(".0%");
const xAxis = g.append("g").attr("transform", `translate(0,${ih})`).call(d3.axisBottom(x).ticks(8).tickFormat(pctFormat));
const yAxis = g.append("g").call(d3.axisLeft(y).ticks(6).tickFormat(pctFormat));
for (const ax of [xAxis, yAxis]) {
  ax.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
  ax.selectAll("line").attr("stroke", t.inkSoft);
  ax.select(".domain").attr("stroke", t.inkSoft);
}
g.append("text")
  .attr("x", iw / 2)
  .attr("y", ih + 60)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text(RISK);
g.append("text")
  .attr("transform", "rotate(-90)")
  .attr("x", -ih / 2)
  .attr("y", -80)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text(RETURN);

// Capital market line: from the risk-free rate through the max-Sharpe portfolio
g.append("path")
  .datum([{ risk: 0, ret: RISK_FREE }, cmlEnd])
  .attr("clip-path", "url(#plot-area-clip)")
  .attr("fill", "none")
  .attr("stroke", t.inkSoft)
  .attr("stroke-width", 2)
  .attr("stroke-dasharray", "8,6")
  .attr(
    "d",
    d3
      .line()
      .x((d) => x(d.risk))
      .y((d) => y(d.ret))
  );

// Random portfolio cloud, colored by Sharpe ratio
g.selectAll("circle.portfolio")
  .data(random)
  .join("circle")
  .attr("class", "portfolio")
  .attr("cx", (d) => x(d[RISK]))
  .attr("cy", (d) => y(d[RETURN]))
  .attr("r", 6)
  .attr("fill", (d) => color(sharpe(d)))
  .attr("fill-opacity", 0.55);

// Efficient frontier: one clean line, with a page-colored casing so it separates from the cloud
const frontierPath = d3
  .line()
  .x((d) => x(d[RISK]))
  .y((d) => y(d[RETURN]))
  (frontier);
g.append("path")
  .attr("d", frontierPath)
  .attr("fill", "none")
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 9)
  .attr("stroke-linecap", "round")
  .attr("stroke-linejoin", "round");
g.append("path")
  .attr("d", frontierPath)
  .attr("fill", "none")
  .attr("stroke", t.palette[0])
  .attr("stroke-width", 4.5)
  .attr("stroke-linecap", "round")
  .attr("stroke-linejoin", "round");

// Key portfolios: minimum variance + maximum Sharpe (tangency)
const labelStyle = (sel) =>
  sel
    .attr("fill", t.ink)
    .attr("stroke", t.pageBg)
    .attr("stroke-width", 6)
    .attr("stroke-linejoin", "round")
    .attr("paint-order", "stroke")
    .style("font-size", "15px");
g.append("circle")
  .attr("cx", x(minVariance[RISK]))
  .attr("cy", y(minVariance[RETURN]))
  .attr("r", 11)
  .attr("fill", t.palette[1])
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 2.5);
g.append("text")
  .call(labelStyle)
  .attr("x", x(minVariance[RISK]) - 12)
  .attr("y", y(minVariance[RETURN]) + 104)
  .text("Min variance");

g.append("path")
  .attr("d", d3.symbol().type(d3.symbolStar).size(420)())
  .attr("transform", `translate(${x(maxSharpe[RISK])},${y(maxSharpe[RETURN])})`)
  .attr("fill", t.palette[2])
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 2);
g.append("text")
  .call(labelStyle)
  .attr("x", x(maxSharpe[RISK]) - 22)
  .attr("y", y(maxSharpe[RETURN]) - 26)
  .attr("text-anchor", "end")
  .text("Max Sharpe (tangency)");

// Legend: frontier / CML swatches
const legend = g.append("g").attr("transform", `translate(${iw - 300}, -70)`);
const legendRows = [
  { label: "Efficient frontier", stroke: t.palette[0], dash: null, width: 4.5 },
  { label: "Capital market line", stroke: t.inkSoft, dash: "8,6", width: 2 },
];
legendRows.forEach((row, i) => {
  legend
    .append("line")
    .attr("x1", 0)
    .attr("x2", 34)
    .attr("y1", i * 26)
    .attr("y2", i * 26)
    .attr("stroke", row.stroke)
    .attr("stroke-width", row.width)
    .attr("stroke-dasharray", row.dash);
  legend
    .append("text")
    .attr("x", 44)
    .attr("y", i * 26 + 5)
    .attr("fill", t.inkSoft)
    .style("font-size", "14px")
    .text(row.label);
});

// Sharpe ratio color bar: gradient plus an axis with round ticks
const barX = margin.left + iw + 50;
const barY = margin.top + 40;
const barH = 220;
const barScale = d3.scaleLinear().domain(sharpeExtent).range([barH, 0]);
const legendGrad = svg
  .append("defs")
  .append("linearGradient")
  .attr("id", "sharpe-gradient")
  .attr("x1", "0%")
  .attr("y1", "100%")
  .attr("x2", "0%")
  .attr("y2", "0%");
t.seqMarks.forEach(([p]) => {
  legendGrad
    .append("stop")
    .attr("offset", `${p * 100}%`)
    .attr("stop-color", color(sharpeExtent[0] + p * (sharpeExtent[1] - sharpeExtent[0])));
});
svg
  .append("rect")
  .attr("x", barX)
  .attr("y", barY)
  .attr("width", 20)
  .attr("height", barH)
  .attr("fill", "url(#sharpe-gradient)");
const barAxis = svg
  .append("g")
  .attr("transform", `translate(${barX + 20},${barY})`)
  .call(d3.axisRight(barScale).ticks(4).tickFormat(d3.format(".1f")).tickSize(6));
barAxis.select(".domain").remove();
barAxis.selectAll("line").attr("stroke", t.inkSoft);
barAxis.selectAll("text").attr("fill", t.inkSoft).style("font-size", "13px");
svg
  .append("text")
  .attr("x", barX - 6)
  .attr("y", barY - 16)
  .attr("fill", t.ink)
  .style("font-size", "13px")
  .text("Sharpe ratio");

// Title
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 48)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text("frontier-efficient · javascript · d3 · anyplot.ai");
