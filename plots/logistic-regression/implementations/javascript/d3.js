// anyplot.ai
// logistic-regression: Logistic Regression Curve Plot
// Library: d3 7.9.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-02

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 140, right: 60, bottom: 100, left: 100 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Columns: set these to your data's column names
const UTILIZATION = "Credit Utilization Rate (%)"; // role: x
const DEFAULTED = "Default (0 = no, 1 = yes)"; // role: y
const PROB = "Fitted probability"; // role: probability
const CI_LO = "95% CI lower"; // role: ci_lower
const CI_HI = "95% CI upper"; // role: ci_upper

// Constants
const THRESHOLD = 0.5;
const Y_LABEL = "Probability of Default";

// Seeded LCG: the browser has no seeded RNG
let seed = 42;
function rand() {
  seed = (seed * 1664525 + 1013904223) % 4294967296;
  return seed / 4294967296;
}

// Data: synthetic credit-risk scenario with a logistic fit, one row per observation
const obs = Array.from({ length: 180 }, () => {
  const utilization = rand() * 100;
  const pTrue = 1 / (1 + Math.exp(-(-4.2 + 0.085 * utilization)));
  return { utilization, defaulted: rand() < pTrue ? 1 : 0 };
});

// Logistic regression by Newton-Raphson (IRLS)
let b0 = 0;
let b1 = 0;
let h00 = 0;
let h01 = 0;
let h11 = 0;
for (let iter = 0; iter < 21; iter++) {
  let g0 = 0;
  let g1 = 0;
  h00 = 0;
  h01 = 0;
  h11 = 0;
  for (const d of obs) {
    const p = 1 / (1 + Math.exp(-(b0 + b1 * d.utilization)));
    const w = p * (1 - p);
    g0 += d.defaulted - p;
    g1 += (d.defaulted - p) * d.utilization;
    h00 += w;
    h01 += w * d.utilization;
    h11 += w * d.utilization * d.utilization;
  }
  if (iter === 20) break; // last pass only refreshes the Fisher information at the MLE
  const det = h00 * h11 - h01 * h01;
  b0 += (h11 * g0 - h01 * g1) / det;
  b1 += (h00 * g1 - h01 * g0) / det;
}
const detF = h00 * h11 - h01 * h01;
const cov00 = h11 / detF;
const cov01 = -h01 / detF;
const cov11 = h00 / detF;

const data = obs
  .map((d) => {
    const eta = b0 + b1 * d.utilization;
    const se = Math.sqrt(cov00 + 2 * d.utilization * cov01 + d.utilization ** 2 * cov11);
    return {
      [UTILIZATION]: d.utilization,
      [DEFAULTED]: d.defaulted,
      [PROB]: 1 / (1 + Math.exp(-eta)),
      [CI_LO]: 1 / (1 + Math.exp(-(eta - 1.96 * se))),
      [CI_HI]: 1 / (1 + Math.exp(-(eta + 1.96 * se))),
    };
  })
  .sort((a, c) => a[UTILIZATION] - c[UTILIZATION]);

// Plot
// The fitted rows lie on one logit line, so its coefficients follow from the first and last row
const complete = data.filter((d) => [UTILIZATION, DEFAULTED, PROB, CI_LO, CI_HI].every((c) => d[c] != null));
const fitRows = complete.slice().sort((a, c) => a[UTILIZATION] - c[UTILIZATION]);
const [rowA, rowB] = [fitRows[0], fitRows[fitRows.length - 1]];
const logit = (p) => Math.log(p / (1 - p));
const slope = (logit(rowB[PROB]) - logit(rowA[PROB])) / (rowB[UTILIZATION] - rowA[UTILIZATION]);
const intercept = logit(rowA[PROB]) - slope * rowA[UTILIZATION];
const accuracy = d3.mean(complete, (d) => ((d[PROB] >= THRESHOLD ? 1 : 0) === d[DEFAULTED] ? 1 : 0));
const classes = [...new Set(data.map((d) => d[DEFAULTED]))].sort();
const classColor = d3.scaleOrdinal().domain(classes).range(t.palette);
// Jitter for display only; the class itself stays binary
const jittered = complete.map((d) => ({ ...d, yJitter: d[DEFAULTED] + (rand() - 0.5) * 0.08 }));

// --- Scales -------------------------------------------------------------------
const x = d3.scaleLinear().domain(d3.extent(data, (d) => d[UTILIZATION])).nice().range([0, iw]);
const y = d3.scaleLinear().domain([-0.08, 1.08]).range([ih, 0]);
const probTicks = [0, 0.25, THRESHOLD, 0.75, 1];

// --- SVG mount ------------------------------------------------------------
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// --- Gridlines (y-axis only) -------------------------------------------------
g.append("g")
  .call(d3.axisLeft(y).tickValues(probTicks).tickSize(-iw).tickFormat(""))
  .call((gr) => gr.select(".domain").remove())
  .call((gr) => gr.selectAll("line").attr("stroke", t.grid));

// --- Confidence band ----------------------------------------------------------
const band = d3
  .area()
  .x((d) => x(d[UTILIZATION]))
  .y0((d) => y(d[CI_LO]))
  .y1((d) => y(d[CI_HI]))
  .curve(d3.curveMonotoneX);
g.append("path").datum(fitRows).attr("d", band).attr("fill", t.palette[2]).attr("opacity", 0.18);

// --- Decision threshold line ---------------------------------------------------
g.append("line")
  .attr("x1", 0)
  .attr("x2", iw)
  .attr("y1", y(THRESHOLD))
  .attr("y2", y(THRESHOLD))
  .attr("stroke", t.ink)
  .attr("stroke-width", 1.5)
  .attr("stroke-dasharray", "6,5")
  .attr("opacity", 0.55);

g.append("text")
  .attr("x", iw)
  .attr("y", y(THRESHOLD) - 12)
  .attr("text-anchor", "end")
  .attr("fill", t.inkSoft)
  .style("font-size", "14px")
  .text(`decision threshold (p = ${THRESHOLD})`);

// --- Fitted logistic curve ------------------------------------------------------
const line = d3
  .line()
  .x((d) => x(d[UTILIZATION]))
  .y((d) => y(d[PROB]))
  .curve(d3.curveMonotoneX);
g.append("path").datum(fitRows).attr("d", line).attr("fill", "none").attr("stroke", t.palette[2]).attr("stroke-width", 3);

// --- Data points (jittered, colored by class) -----------------------------------
g.selectAll("circle")
  .data(jittered)
  .join("circle")
  .attr("cx", (d) => x(d[UTILIZATION]))
  .attr("cy", (d) => y(d.yJitter))
  .attr("r", 7)
  .attr("fill", (d) => classColor(d[DEFAULTED]))
  .attr("fill-opacity", 0.6)
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 0.8);

// --- Axes -----------------------------------------------------------------------
const xAxis = g
  .append("g")
  .attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(x).ticks(8).tickFormat((d) => `${d}%`));
const yAxis = g.append("g").call(d3.axisLeft(y).tickValues(probTicks).tickFormat(d3.format(".2f")));
for (const ax of [xAxis, yAxis]) {
  ax.selectAll("text").attr("fill", t.inkSoft).style("font-size", "16px");
  ax.selectAll("line").attr("stroke", t.grid);
  ax.select(".domain").attr("stroke", t.inkSoft);
}

// --- Axis labels ------------------------------------------------------------
g.append("text")
  .attr("x", iw / 2)
  .attr("y", ih + 70)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "18px")
  .text(UTILIZATION);

g.append("text")
  .attr("transform", "rotate(-90)")
  .attr("x", -ih / 2)
  .attr("y", -66)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "18px")
  .text(Y_LABEL);

// --- Header row: legend + model stats (kept clear of the plot area) -------------
const legendG = svg.append("g").attr("transform", `translate(${margin.left}, 92)`);
classes.forEach((cls, i) => {
  const row = legendG.append("g").attr("transform", `translate(${i * 230}, 0)`);
  row.append("circle").attr("r", 7).attr("cy", -5).attr("fill", classColor(cls)).attr("fill-opacity", 0.6);
  row
    .append("text")
    .attr("x", 16)
    .attr("fill", t.inkSoft)
    .style("font-size", "16px")
    .text(cls === 1 ? "Default (y = 1)" : `No default (y = ${cls})`);
});
const fitRow = legendG.append("g").attr("transform", `translate(${classes.length * 230}, 0)`);
fitRow.append("rect").attr("x", 0).attr("y", -12).attr("width", 28).attr("height", 14).attr("fill", t.palette[2]).attr("opacity", 0.18);
fitRow.append("line").attr("x1", 0).attr("x2", 28).attr("y1", -5).attr("y2", -5).attr("stroke", t.palette[2]).attr("stroke-width", 3);
fitRow.append("text").attr("x", 38).attr("fill", t.inkSoft).style("font-size", "16px").text("Fitted probability (95% CI)");

svg
  .append("text")
  .attr("x", width - margin.right)
  .attr("y", 92)
  .attr("text-anchor", "end")
  .attr("fill", t.inkSoft)
  .style("font-size", "16px")
  .text(`β₀ = ${intercept.toFixed(2)} · β₁ = ${slope.toFixed(3)} · accuracy = ${(accuracy * 100).toFixed(0)}%`);

// --- Title -----------------------------------------------------------------
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 54)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text("logistic-regression · javascript · d3 · anyplot.ai");
