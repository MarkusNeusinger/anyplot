// anyplot.ai
// frontier-efficient: Efficient Frontier for Portfolio Optimization
// Library: d3 7.9.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-02

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 110, right: 150, bottom: 90, left: 110 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Constants
const RISK_FREE = 0.02;

// Columns: set these to your data's column names
const RISK = "Portfolio risk (annualized standard deviation)"; // role: risk
const RETURN = "Expected return (annualized)"; // role: return

// Short helper: seeded generator, the browser has none
function lcg(seed) {
  let state = seed;
  return function () {
    state = (state * 1103515245 + 12345) % 2147483648;
    return state / 2147483648;
  };
}

// Data: Monte Carlo portfolios over a 5-asset universe plus 40 long-only
// minimum-variance portfolios that fill in the upper-left edge, one row per portfolio
const data = (() => {
  const rand = lcg(42);
  const assets = [
    { mu: 0.035, vol: 0.06, load: 0.05 }, // Bonds
    { mu: 0.07, vol: 0.18, load: 0.65 }, // REIT
    { mu: 0.08, vol: 0.19, load: 0.75 }, // Intl Equity
    { mu: 0.1, vol: 0.16, load: 0.85 }, // US Equity
    { mu: 0.05, vol: 0.22, load: 0.55 }, // Commodities
  ];
  // One-factor market model: corr_ij = load_i * load_j keeps the matrix valid
  const cov = assets.map((a, i) =>
    assets.map((b, j) => (i === j ? 1 : a.load * b.load) * a.vol * b.vol)
  );
  const stats = (w) => ({
    ret: d3.sum(w, (wi, i) => wi * assets[i].mu),
    risk: Math.sqrt(d3.sum(w, (wi, i) => wi * d3.sum(w, (wj, j) => wj * cov[i][j]))),
  });
  const row = (w) => {
    const s = stats(w);
    return { [RISK]: s.risk, [RETURN]: s.ret };
  };

  // Random portfolios: uniform weights on the simplex (Dirichlet(1))
  const cloud = Array.from({ length: 350 }, () => {
    const raw = assets.map(() => -Math.log(1 - rand()));
    const sum = d3.sum(raw);
    return row(raw.map((v) => v / sum));
  });

  // Frontier: for each risk aversion lambda maximise mu.w - lambda/2 w'Sw over
  // the long-only simplex with exponentiated-gradient steps
  const frontier = d3.range(40).map((k) => {
    const lambda = 500 * Math.pow(2.8 / 500, k / 39);
    const eta = 0.8 / (lambda * 0.05 + 0.05);
    let w = assets.map(() => 1 / assets.length);
    for (let it = 0; it < 4000; it++) {
      const g = w.map((_, i) => assets[i].mu - lambda * d3.sum(w, (wj, j) => cov[i][j] * wj));
      const gMax = d3.max(g);
      const next = w.map((wi, i) => wi * Math.exp(eta * (g[i] - gMax)));
      const sum = d3.sum(next);
      w = next.map((v) => v / sum);
    }
    return row(w);
  });
  return cloud.concat(frontier);
})();

// Plot
const sharpe = (d) => (d[RETURN] - RISK_FREE) / d[RISK];
const cloud = data.filter((d) => d[RISK] > 0 && d[RETURN] != null);
// Efficient frontier: the upper-left chain of the convex hull of all portfolios,
// from the minimum-risk portfolio to the maximum-return one
const hull = d3.polygonHull(cloud.map((d) => [d[RISK], d[RETURN]])) || [];
const hullPoints = hull.map(([r, v]) => cloud.find((d) => d[RISK] === r && d[RETURN] === v));
const left = d3.least(hullPoints, (d) => d[RISK]);
const top = d3.greatest(hullPoints, (d) => d[RETURN]);
const chordRet = (d) =>
  left[RETURN] + ((d[RISK] - left[RISK]) / (top[RISK] - left[RISK] || 1)) * (top[RETURN] - left[RETURN]);
const frontier = hullPoints
  .filter((d) => d[RISK] <= top[RISK] && d[RETURN] >= chordRet(d))
  .sort((a, b) => a[RISK] - b[RISK]);
const minVariance = frontier[0];
const maxSharpe = frontier.reduce((best, d) => (sharpe(d) > sharpe(best) ? d : best));
const maxRisk = d3.max(data, (d) => d[RISK]);
const cmlEnd = { risk: maxRisk * 1.05, ret: RISK_FREE + sharpe(maxSharpe) * maxRisk * 1.05 };

// --- Scales -------------------------------------------------------------
const x = d3
  .scaleLinear()
  .domain([0, maxRisk * 1.06])
  .nice()
  .range([0, iw]);
const y = d3
  .scaleLinear()
  .domain([RISK_FREE * 0.5, d3.max(data, (d) => d[RETURN]) * 1.08])
  .nice()
  .range([ih, 0]);
const sharpeExtent = d3.extent(cloud, sharpe);
const color = d3
  .scaleLinear()
  .domain(t.seqMarks.map(([p]) => sharpeExtent[0] + p * (sharpeExtent[1] - sharpeExtent[0])))
  .range(t.seqMarks.map(([, c]) => c))
  .clamp(true);

// --- SVG mount ------------------------------------------------------------
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);
svg
  .append("clipPath")
  .attr("id", "plot-area-clip")
  .append("rect")
  .attr("width", iw)
  .attr("height", ih);

// --- Gridlines (both axes, subtle) --------------------------------------
const pctFormat = d3.format(".0%");
g.append("g")
  .attr("class", "grid")
  .call(d3.axisLeft(y).ticks(6).tickSize(-iw).tickFormat(""))
  .call((s) => s.select(".domain").remove())
  .selectAll("line")
  .attr("stroke", t.grid);
g.append("g")
  .attr("class", "grid")
  .attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(x).ticks(8).tickSize(-ih).tickFormat(""))
  .call((s) => s.select(".domain").remove())
  .selectAll("line")
  .attr("stroke", t.grid);

// --- Axes -------------------------------------------------------------
const xAxis = g
  .append("g")
  .attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(x).ticks(8).tickFormat(pctFormat));
const yAxis = g.append("g").call(d3.axisLeft(y).ticks(6).tickFormat(pctFormat));
for (const ax of [xAxis, yAxis]) {
  ax.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
  ax.selectAll("line").attr("stroke", t.grid);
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

// --- Capital market line (risk-free tangent through the max-Sharpe portfolio)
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

// --- Random portfolio cloud, colored by Sharpe ratio -----------------------
g.selectAll("circle.portfolio")
  .data(cloud)
  .join("circle")
  .attr("class", "portfolio")
  .attr("cx", (d) => x(d[RISK]))
  .attr("cy", (d) => y(d[RETURN]))
  .attr("r", 6)
  .attr("fill", (d) => color(sharpe(d)))
  .attr("fill-opacity", 0.55)
  .attr("stroke", "none");

// --- Efficient frontier curve (hero series, always brand green) ----------
const frontierLine = d3
  .line()
  .x((d) => x(d[RISK]))
  .y((d) => y(d[RETURN]))
  .curve(d3.curveMonotoneX);
g.append("path")
  .datum(frontier)
  .attr("fill", "none")
  .attr("stroke", t.palette[0])
  .attr("stroke-width", 4.5)
  .attr("d", frontierLine);

// --- Key portfolios: minimum variance + maximum Sharpe (tangency) ---------
g.append("circle")
  .attr("cx", x(minVariance[RISK]))
  .attr("cy", y(minVariance[RETURN]))
  .attr("r", 11)
  .attr("fill", t.palette[1])
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 2.5);
g.append("text")
  .attr("x", x(minVariance[RISK]))
  .attr("y", y(minVariance[RETURN]) + 36)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 6)
  .attr("stroke-linejoin", "round")
  .attr("paint-order", "stroke")
  .style("font-size", "15px")
  .text("Min variance");

g.append("path")
  .attr("d", d3.symbol().type(d3.symbolStar).size(420)())
  .attr("transform", `translate(${x(maxSharpe[RISK])},${y(maxSharpe[RETURN])})`)
  .attr("fill", t.palette[2])
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 2);
g.append("text")
  .attr("x", x(maxSharpe[RISK]) - 18)
  .attr("y", y(maxSharpe[RETURN]) - 22)
  .attr("text-anchor", "end")
  .attr("fill", t.ink)
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 6)
  .attr("stroke-linejoin", "round")
  .attr("paint-order", "stroke")
  .style("font-size", "15px")
  .text("Max Sharpe (tangency)");

// --- Legend: frontier / CML swatches ---------------------------------------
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

// --- Sharpe ratio color legend (vertical gradient bar with round ticks) -----
const legendGrad = svg
  .append("defs")
  .append("linearGradient")
  .attr("id", "sharpe-gradient")
  .attr("x1", "0%")
  .attr("y1", "100%")
  .attr("x2", "0%")
  .attr("y2", "0%");
d3.range(0, 1.001, 0.1).forEach((stop) => {
  legendGrad
    .append("stop")
    .attr("offset", `${stop * 100}%`)
    .attr("stop-color", color(sharpeExtent[0] + stop * (sharpeExtent[1] - sharpeExtent[0])));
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
const barScale = d3.scaleLinear().domain(sharpeExtent).range([barH, 0]);
const barAxis = svg
  .append("g")
  .attr("transform", `translate(${barX + 20},${barY})`)
  .call(d3.axisRight(barScale).ticks(4).tickFormat(d3.format(".1f")).tickSize(6));
barAxis.selectAll("text").attr("fill", t.inkSoft).style("font-size", "13px");
barAxis.selectAll("line").attr("stroke", t.inkSoft);
barAxis.select(".domain").remove();
svg
  .append("text")
  .attr("x", barX - 6)
  .attr("y", barY - 16)
  .attr("fill", t.ink)
  .style("font-size", "13px")
  .text("Sharpe ratio");

// --- Title ------------------------------------------------------------
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 48)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text("frontier-efficient · javascript · d3 · anyplot.ai");
