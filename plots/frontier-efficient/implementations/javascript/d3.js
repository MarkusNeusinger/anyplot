// anyplot.ai
// frontier-efficient: Efficient Frontier for Portfolio Optimization
// Library: d3 7.9.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-02

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 110, right: 150, bottom: 90, left: 110 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Seeded generator: the browser has no seedable RNG
function lcg(seed) {
  let state = seed;
  return function () {
    state = (state * 1103515245 + 12345) % 2147483648;
    return state / 2147483648;
  };
}

// Constants
const RISK_FREE = 0.02;

// Columns: set these to your data's column names
const RISK = "Portfolio risk (annualized standard deviation)"; // role: risk
const RETURN = "Expected return (annualized)"; // role: return

// Data: 500 random portfolios from a 5-asset universe (one-factor covariance model)
const rand = lcg(42);
const assets = [
  { name: "Bonds", ret: 0.035, vol: 0.06, loading: 0.05 },
  { name: "REIT", ret: 0.07, vol: 0.18, loading: 0.65 },
  { name: "Intl Equity", ret: 0.08, vol: 0.19, loading: 0.75 },
  { name: "US Equity", ret: 0.1, vol: 0.16, loading: 0.85 },
  { name: "Commodities", ret: 0.05, vol: 0.22, loading: 0.55 },
];
const data = Array.from({ length: 500 }, () => {
  const raw = assets.map(() => -Math.log(1 - rand()));
  const total = d3.sum(raw);
  const w = raw.map((v) => v / total);
  let ret = 0;
  let variance = 0;
  assets.forEach((a, i) => {
    ret += w[i] * a.ret;
    assets.forEach((b, j) => {
      const corr = i === j ? 1 : a.loading * b.loading;
      variance += w[i] * w[j] * corr * a.vol * b.vol;
    });
  });
  return { [RISK]: Math.sqrt(variance), [RETURN]: ret };
});

// Plot: reads only data and the constants above
const portfolios = data
  .filter((d) => d[RISK] != null && d[RETURN] != null && d[RISK] > 0)
  .map((d) => ({ risk: d[RISK], ret: d[RETURN], sharpe: (d[RETURN] - RISK_FREE) / d[RISK] }));

// Efficient frontier: Pareto upper-left boundary of the cloud — sort by risk,
// keep only portfolios that beat every lower-risk portfolio's return so far.
const byRisk = [...portfolios].sort((a, b) => a.risk - b.risk);
const frontier = [];
let bestRetSoFar = -Infinity;
for (const p of byRisk) {
  if (p.ret > bestRetSoFar) {
    frontier.push(p);
    bestRetSoFar = p.ret;
  }
}
const minVariance = frontier[0];
const maxSharpe = frontier.reduce((best, p) => (p.sharpe > best.sharpe ? p : best));

const maxRisk = d3.max(portfolios, (d) => d.risk);
const cmlEnd = { risk: maxRisk * 1.05, ret: RISK_FREE + maxSharpe.sharpe * maxRisk * 1.05 };

// Scales
const x = d3
  .scaleLinear()
  .domain([0, maxRisk * 1.08])
  .nice()
  .range([0, iw]);
const y = d3
  .scaleLinear()
  .domain([Math.min(RISK_FREE, d3.min(portfolios, (d) => d.ret)) * 0.5, d3.max(portfolios, (d) => d.ret) * 1.08])
  .nice()
  .range([ih, 0]);
const sharpeExtent = d3.extent(portfolios, (d) => d.sharpe);
const sharpeSpan = sharpeExtent[1] - sharpeExtent[0];
// Imprint sequential ramp, marks stops (points sit on the page)
const color = d3
  .scaleLinear()
  .domain(t.seqMarks.map(([p]) => sharpeExtent[0] + p * sharpeSpan))
  .range(t.seqMarks.map(([, c]) => c))
  .clamp(true);

// SVG mount
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);
svg.append("clipPath").attr("id", "plot-area-clip").append("rect").attr("width", iw).attr("height", ih);

// Axes
const pctFormat = d3.format(".0%");
const xAxis = g.append("g").attr("transform", `translate(0,${ih})`).call(d3.axisBottom(x).ticks(8).tickFormat(pctFormat));
const yAxis = g.append("g").call(d3.axisLeft(y).ticks(6).tickFormat(pctFormat));
for (const ax of [xAxis, yAxis]) {
  ax.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
  ax.selectAll("line").attr("stroke", t.grid);
  ax.select(".domain").attr("stroke", t.inkSoft);
}

// Gridlines on both axes, subtle
g.append("g")
  .attr("class", "grid")
  .call(d3.axisLeft(y).ticks(6).tickSize(-iw).tickFormat(""))
  .selectAll("line")
  .attr("stroke", t.grid);
g.append("g")
  .attr("class", "grid")
  .attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(x).ticks(8).tickSize(-ih).tickFormat(""))
  .selectAll("line")
  .attr("stroke", t.grid);
g.selectAll(".grid .domain").remove();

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

// Capital market line (risk-free tangent through the max-Sharpe portfolio)
const cmlLine = d3
  .line()
  .x((d) => x(d.risk))
  .y((d) => y(d.ret));
g.append("path")
  .datum([{ risk: 0, ret: RISK_FREE }, cmlEnd])
  .attr("clip-path", "url(#plot-area-clip)")
  .attr("fill", "none")
  .attr("stroke", t.inkSoft)
  .attr("stroke-width", 2)
  .attr("stroke-dasharray", "8,6")
  .attr("d", cmlLine);

// Random portfolio cloud, colored by Sharpe ratio
g.selectAll("circle.portfolio")
  .data(portfolios)
  .join("circle")
  .attr("class", "portfolio")
  .attr("cx", (d) => x(d.risk))
  .attr("cy", (d) => y(d.ret))
  .attr("r", 6)
  .attr("fill", (d) => color(d.sharpe))
  .attr("fill-opacity", 0.55)
  .attr("stroke", "none");

// Efficient frontier curve (hero series, brand green)
const frontierLine = d3
  .line()
  .x((d) => x(d.risk))
  .y((d) => y(d.ret))
  .curve(d3.curveMonotoneX);
g.append("path")
  .datum(frontier)
  .attr("fill", "none")
  .attr("stroke", t.palette[0])
  .attr("stroke-width", 4.5)
  .attr("d", frontierLine);

// Key portfolios: minimum variance + maximum Sharpe (tangency)
g.append("circle")
  .attr("cx", x(minVariance.risk))
  .attr("cy", y(minVariance.ret))
  .attr("r", 11)
  .attr("fill", t.palette[1])
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 2.5);
g.append("text")
  .attr("x", x(minVariance.risk) + 18)
  .attr("y", y(minVariance.ret) + 5)
  .attr("fill", t.ink)
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 6)
  .attr("stroke-linejoin", "round")
  .attr("paint-order", "stroke")
  .style("font-size", "15px")
  .text("Min variance");

g.append("path")
  .attr("d", d3.symbol().type(d3.symbolStar).size(420)())
  .attr("transform", `translate(${x(maxSharpe.risk)},${y(maxSharpe.ret)})`)
  .attr("fill", t.palette[2])
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 2);
// Label sits up-left of the star, in the empty region above the frontier
g.append("text")
  .attr("x", x(maxSharpe.risk) - 20)
  .attr("y", y(maxSharpe.ret) - 20)
  .attr("text-anchor", "end")
  .attr("fill", t.ink)
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 6)
  .attr("stroke-linejoin", "round")
  .attr("paint-order", "stroke")
  .style("font-size", "15px")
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

// Sharpe ratio color legend (vertical gradient bar)
const legendGrad = svg
  .append("defs")
  .append("linearGradient")
  .attr("id", "sharpe-gradient")
  .attr("x1", "0%")
  .attr("y1", "100%")
  .attr("x2", "0%")
  .attr("y2", "0%");
t.seqMarks.forEach(([p, c]) => {
  legendGrad.append("stop").attr("offset", `${p * 100}%`).attr("stop-color", c);
});
const barX = margin.left + iw + 50;
const barY = margin.top + 40;
const barH = 220;
svg
  .append("rect")
  .attr("x", barX)
  .attr("y", barY)
  .attr("width", 20)
  .attr("height", barH)
  .attr("fill", "url(#sharpe-gradient)");
svg
  .append("text")
  .attr("x", barX + 30)
  .attr("y", barY + 5)
  .attr("fill", t.inkSoft)
  .style("font-size", "13px")
  .text(sharpeExtent[1].toFixed(2));
svg
  .append("text")
  .attr("x", barX + 30)
  .attr("y", barY + barH)
  .attr("fill", t.inkSoft)
  .style("font-size", "13px")
  .text(sharpeExtent[0].toFixed(2));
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
