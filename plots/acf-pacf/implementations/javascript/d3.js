// anyplot.ai
// acf-pacf: Autocorrelation and Partial Autocorrelation (ACF/PACF) Plot
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Constants
const MAX_LAG = 30; // number of lags shown
const CI_Z = 1.96; // two-sided 95% confidence bound: CI_Z / sqrt(N)

// Columns: set these to your data's column names
const VALUE = "Retail sales growth, deseasonalized (%)"; // role: value

// Data: replace this block with your own records, one object per row
// AR(2) series: x_t = 0.7·x_{t-1} − 0.3·x_{t-2} + ε_t (stationary; PACF cuts off after lag 2)
const data = (() => {
  // Deterministic LCG (no seeded RNG in the browser)
  let seed = 42;
  const lcg = () => {
    seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0;
    return seed / 4294967296;
  };
  const randn = () => Math.sqrt(-2 * Math.log(Math.max(lcg(), 1e-12))) * Math.cos(2 * Math.PI * lcg());
  const series = [randn(), 0.7 * randn() + randn()];
  for (let i = 2; i < 200; i++) {
    series.push(0.7 * series[i - 1] - 0.3 * series[i - 2] + randn());
  }
  return series.map((v) => ({ [VALUE]: v }));
})();

// Plot: reads only data and the constants above
// ACF: r(k) = Cov(x_t, x_{t-k}) / Var(x)
function computeACF(x, maxLag) {
  const n = x.length;
  const mean = x.reduce((s, v) => s + v, 0) / n;
  const variance = x.reduce((s, v) => s + (v - mean) ** 2, 0) / n;
  return Array.from({ length: maxLag + 1 }, (_, k) => {
    if (k === 0) return 1.0;
    let cov = 0;
    for (let i = k; i < n; i++) cov += (x[i] - mean) * (x[i - k] - mean);
    return cov / (n * variance);
  });
}

// PACF via Durbin-Levinson: phi_{k,k} is the partial autocorrelation at lag k
function computePACF(acf, maxLag) {
  const phi = Array.from({ length: maxLag + 1 }, () => new Array(maxLag + 1).fill(0));
  const pacf = new Array(maxLag + 1).fill(0);
  pacf[0] = 1.0;
  for (let k = 1; k <= maxLag; k++) {
    let num = acf[k], den = 1.0;
    for (let j = 1; j < k; j++) {
      num -= phi[k - 1][j] * acf[k - j];
      den -= phi[k - 1][j] * acf[j];
    }
    phi[k][k] = Math.abs(den) > 1e-10 ? num / den : 0;
    for (let j = 1; j < k; j++) {
      phi[k][j] = phi[k - 1][j] - phi[k][k] * phi[k - 1][k - j];
    }
    pacf[k] = phi[k][k];
  }
  return pacf;
}

const series = data.map((d) => d[VALUE]).filter((v) => v != null);
const maxLag = Math.min(MAX_LAG, series.length - 1);
const acfVals = computeACF(series, maxLag);
const pacfVals = computePACF(acfVals, maxLag);
const confBand = CI_Z / Math.sqrt(series.length);

// ACF keeps lag 0 (= 1.0); PACF starts at lag 1
const panels = [
  { label: "ACF", color: t.palette[0], points: acfVals.map((v, k) => ({ lag: k, val: v })) },
  { label: "PACF", color: t.palette[2], points: pacfVals.slice(1).map((v, i) => ({ lag: i + 1, val: v })) },
];

// Layout
const margin = { top: 70, right: 60, bottom: 70, left: 80 };
const iw = width - margin.left - margin.right;
const panelGap = 40;
const panelH = (height - margin.top - margin.bottom - panelGap) / 2;
const xScale = d3.scaleLinear().domain([-0.5, maxLag + 0.5]).range([0, iw]);

const svg = d3
  .select("#container")
  .append("svg")
  .attr("width", width)
  .attr("height", height);

const root = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

panels.forEach((panel, idx) => {
  const vals = panel.points.map((d) => d.val);
  const vMin = Math.min(d3.min(vals), -confBand) - 0.08;
  const vMax = Math.max(d3.max(vals), confBand) + 0.08;
  const yScale = d3.scaleLinear().domain([vMin, vMax]).nice().range([panelH, 0]);

  const pg = root.append("g").attr("transform", `translate(0,${idx * (panelH + panelGap)})`);

  // Horizontal gridlines
  for (const tick of yScale.ticks(5)) {
    pg.append("line")
      .attr("x1", 0)
      .attr("x2", iw)
      .attr("y1", yScale(tick))
      .attr("y2", yScale(tick))
      .attr("stroke", t.grid)
      .attr("stroke-width", 1);
  }

  // Zero baseline
  pg.append("line")
    .attr("x1", 0)
    .attr("x2", iw)
    .attr("y1", yScale(0))
    .attr("y2", yScale(0))
    .attr("stroke", t.inkSoft)
    .attr("stroke-width", 1.5)
    .attr("opacity", 0.5);

  // Confidence band fill (amber, very subtle)
  pg.append("rect")
    .attr("x", 0)
    .attr("width", iw)
    .attr("y", yScale(confBand))
    .attr("height", yScale(-confBand) - yScale(confBand))
    .attr("fill", t.amber)
    .attr("opacity", 0.08);

  // Confidence band dashed boundary lines
  for (const cb of [confBand, -confBand]) {
    pg.append("line")
      .attr("x1", 0)
      .attr("x2", iw)
      .attr("y1", yScale(cb))
      .attr("y2", yScale(cb))
      .attr("stroke", t.amber)
      .attr("stroke-width", 1.5)
      .attr("stroke-dasharray", "8,5");
  }

  // Stem lines
  pg.selectAll(".stem")
    .data(panel.points)
    .join("line")
    .attr("class", "stem")
    .attr("x1", (d) => xScale(d.lag))
    .attr("x2", (d) => xScale(d.lag))
    .attr("y1", yScale(0))
    .attr("y2", (d) => yScale(d.val))
    .attr("stroke", panel.color)
    .attr("stroke-width", 2.5);

  // Tip markers
  pg.selectAll(".dot")
    .data(panel.points)
    .join("circle")
    .attr("class", "dot")
    .attr("cx", (d) => xScale(d.lag))
    .attr("cy", (d) => yScale(d.val))
    .attr("r", 4.5)
    .attr("fill", panel.color)
    .attr("stroke", t.pageBg)
    .attr("stroke-width", 1);

  // Y axis
  const yAx = pg.append("g").call(d3.axisLeft(yScale).ticks(5).tickSize(5));
  yAx.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
  yAx.selectAll(".tick line").attr("stroke", t.inkSoft);
  yAx.select(".domain").attr("stroke", t.inkSoft);

  // X axis: tick labels only on the bottom panel (shared lag axis)
  const xAx = pg
    .append("g")
    .attr("transform", `translate(0,${panelH})`)
    .call(d3.axisBottom(xScale).ticks(10).tickSize(5));
  if (idx === panels.length - 1) {
    xAx.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
  } else {
    xAx.selectAll("text").remove();
  }
  xAx.selectAll(".tick line").attr("stroke", t.inkSoft);
  xAx.select(".domain").attr("stroke", t.inkSoft);

  // Y-axis label (rotated)
  pg.append("text")
    .attr("transform", `translate(${-60},${panelH / 2}) rotate(-90)`)
    .attr("text-anchor", "middle")
    .attr("fill", t.ink)
    .style("font-size", "16px")
    .style("font-weight", "600")
    .text(panel.label);
});

// X-axis label
svg
  .append("text")
  .attr("x", margin.left + iw / 2)
  .attr("y", height - 22)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text("Lag");

// Title
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 44)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text("Deseasonalized Retail Sales Growth · acf-pacf · javascript · d3 · anyplot.ai");
