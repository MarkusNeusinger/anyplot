// anyplot.ai
// frontier-efficient: Efficient Frontier for Portfolio Optimization
// Library: d3 7.9.2 | JavaScript 22.24.0
// Quality: pending | Updated: 2027-01-02

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 110, right: 170, bottom: 90, left: 110 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Constants
const RISK_FREE = 0.02; // annual return of the risk-free asset the capital market line starts from
const ASSETS = [
  { name: "Bonds", ret: 0.035, vol: 0.06, loading: 0.05 },
  { name: "REIT", ret: 0.07, vol: 0.18, loading: 0.65 },
  { name: "Intl Equity", ret: 0.08, vol: 0.19, loading: 0.75 },
  { name: "US Equity", ret: 0.1, vol: 0.16, loading: 0.85 },
  { name: "Commodities", ret: 0.05, vol: 0.22, loading: 0.55 },
];
// One-factor market model: corr_ij = loading_i * loading_j (i != j), always positive semidefinite
const COV = ASSETS.map((a, i) => ASSETS.map((b, j) => (i === j ? 1 : a.loading * b.loading) * a.vol * b.vol));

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
  return Array.from({ length: 500 }, () => {
    // raising the exponential draws to 1.5 thins the weights, so the cloud reaches closer to the frontier
    const raw = ASSETS.map(() => (-Math.log(1 - rand())) ** 1.5);
    const sum = d3.sum(raw);
    const w = raw.map((v) => v / sum);
    const variance = d3.sum(w, (wi, i) => d3.sum(w, (wj, j) => wi * wj * COV[i][j]));
    return { [RISK]: Math.sqrt(variance), [RETURN]: d3.sum(w, (wi, i) => wi * ASSETS[i].ret) };
  });
})();

// Plot: reads only data and the constants above
const random = data.filter((d) => d[RISK] != null && d[RETURN] != null);
const sharpe = (d) => (d[RETURN] - RISK_FREE) / d[RISK];
const tipText = (d) =>
  `Risk ${d3.format(".1%")(d[RISK])}, return ${d3.format(".1%")(d[RETURN])}, Sharpe ${d3.format(".2f")(sharpe(d))}`;
// Efficient frontier from the assets themselves: for each target return, the long-only, fully invested
// portfolio of least variance. Every subset of assets that can be held is solved as an equality-constrained
// problem (Lagrange conditions), and the best feasible subset wins, so the curve is exact, not sampled.
const solveLinear = (A, b) => {
  const n = b.length;
  const M = A.map((row, i) => [...row, b[i]]);
  for (let c = 0; c < n; c++) {
    const p = d3.greatest(d3.range(c, n), (r) => Math.abs(M[r][c]));
    if (Math.abs(M[p][c]) < 1e-12) return null;
    [M[c], M[p]] = [M[p], M[c]];
    for (let r = 0; r < n; r++) {
      if (r === c) continue;
      const f = M[r][c] / M[c][c];
      for (let k = c; k <= n; k++) M[r][k] -= f * M[c][k];
    }
  }
  return M.map((row, i) => row[n] / row[i]);
};
const leastVariance = (target) => {
  let best = null;
  for (let mask = 1; mask < 1 << ASSETS.length; mask++) {
    const idx = d3.range(ASSETS.length).filter((i) => mask & (1 << i));
    const m = idx.length;
    const size = m + (target == null ? 1 : 2);
    const A = d3.range(size).map((r) =>
      d3.range(size).map((c) => {
        if (r < m && c < m) return COV[idx[r]][idx[c]];
        if (r < m) return c === m ? 1 : ASSETS[idx[r]].ret;
        if (c < m) return r === m ? 1 : ASSETS[idx[c]].ret;
        return 0;
      })
    );
    const sol = solveLinear(A, [...Array(m).fill(0), 1, ...(target == null ? [] : [target])]);
    if (!sol || sol.slice(0, m).some((v) => v < -1e-9)) continue;
    const w = Array(ASSETS.length).fill(0);
    idx.forEach((i, k) => (w[i] = Math.max(sol[k], 0)));
    const variance = d3.sum(w, (wi, i) => d3.sum(w, (wj, j) => wi * wj * COV[i][j]));
    if (!best || variance < best.variance) best = { w, variance };
  }
  return { [RISK]: Math.sqrt(best.variance), [RETURN]: d3.sum(best.w, (wi, i) => wi * ASSETS[i].ret) };
};
const minVariance = leastVariance(null);
const frontier = d3
  .range(601)
  .map((k) => leastVariance(minVariance[RETURN] + ((d3.max(ASSETS, (a) => a.ret) - minVariance[RETURN]) * k) / 600));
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
  .attr("r", 4.5)
  .attr("fill", (d) => color(sharpe(d)))
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 0.8)
  .append("title")
  .text(tipText);

// Efficient frontier: one clean line, with a page-colored casing so it separates from the cloud
const frontierPath = d3
  .line()
  .curve(d3.curveMonotoneX)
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
  .attr("stroke-width", 2.5)
  .append("title")
  .text(`Min variance: ${tipText(minVariance)}`);
g.append("text")
  .call(labelStyle)
  .attr("x", x(minVariance[RISK]) - 20)
  .attr("y", y(minVariance[RETURN]) + 40)
  .attr("text-anchor", "end")
  .text("Min variance");

g.append("path")
  .attr("d", d3.symbol().type(d3.symbolStar).size(420)())
  .attr("transform", `translate(${x(maxSharpe[RISK])},${y(maxSharpe[RETURN])})`)
  .attr("fill", t.palette[2])
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 2)
  .append("title")
  .text(`Max Sharpe: ${tipText(maxSharpe)}`);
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
