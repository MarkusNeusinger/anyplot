// anyplot.ai
// ks-test-comparison: Kolmogorov-Smirnov Plot for Distribution Comparison
// Library: d3 7.9.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-08-26

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 120, right: 70, bottom: 90, left: 100 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Columns: set these to your data's column names
const GOOD = "Good customers"; // role: sample1
const BAD = "Bad customers"; // role: sample2
const SCORE_LABEL = "Credit Score"; // role: extra

// Constants
const P_FLOOR = 0.001; // p-values below this are reported as "p < floor"

// Data: replace this block with your own records, one object per row (an absent value is null)
const data = (() => {
  // Deterministic PRNG (LCG) + Box-Muller normal sampler
  let seed = 42;
  const nextUniform = () => {
    seed = (seed * 1103515245 + 12345) % 2147483648;
    return seed / 2147483648;
  };
  const nextNormal = (mean, std) => {
    const u1 = Math.max(nextUniform(), 1e-9);
    const u2 = nextUniform();
    return mean + Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2) * std;
  };
  const good = Array.from({ length: 260 }, () => nextNormal(680, 55));
  const bad = Array.from({ length: 220 }, () => nextNormal(590, 65));
  return good.map((value, idx) => ({ [GOOD]: value, [BAD]: idx < bad.length ? bad[idx] : null }));
})();

// Plot: reads only data and the constants above
const sorted1 = data.map((d) => d[GOOD]).filter((v) => v != null).sort((a, b) => a - b);
const sorted2 = data.map((d) => d[BAD]).filter((v) => v != null).sort((a, b) => a - b);
const n1 = sorted1.length;
const n2 = sorted2.length;

// Two-sample K-S statistic (merge sweep over both sorted samples)
let i = 0;
let j = 0;
let ksD = 0;
let ksX = sorted1[0];
let ksD1 = 0;
let ksD2 = 0;
while (i < n1 && j < n2) {
  const xv = sorted1[i] <= sorted2[j] ? sorted1[i] : sorted2[j];
  if (sorted1[i] <= sorted2[j]) i += 1;
  else j += 1;
  const d1 = i / n1;
  const d2 = j / n2;
  const diff = Math.abs(d1 - d2);
  if (diff > ksD) {
    ksD = diff;
    ksX = xv;
    ksD1 = d1;
    ksD2 = d2;
  }
}

// Asymptotic two-sample K-S p-value (Kolmogorov distribution series)
const nEff = (n1 * n2) / (n1 + n2);
const lambda = (Math.sqrt(nEff) + 0.12 + 0.11 / Math.sqrt(nEff)) * ksD;
let pValue = 0;
for (let k = 1; k <= 100; k += 1) {
  pValue += 2 * (-1) ** (k - 1) * Math.exp(-2 * k * k * lambda * lambda);
}
pValue = Math.min(Math.max(pValue, 0), 1);
const pLabel = pValue < P_FLOOR ? `p < ${P_FLOOR}` : `p = ${pValue.toFixed(3)}`;

// Scales
const scoreMin = Math.min(sorted1[0], sorted2[0]);
const scoreMax = Math.max(sorted1[n1 - 1], sorted2[n2 - 1]);
const scorePad = (scoreMax - scoreMin) * 0.05;
const xDomain = [scoreMin - scorePad, scoreMax + scorePad];

const x = d3.scaleLinear().domain(xDomain).range([0, iw]);
const y = d3.scaleLinear().domain([0, 1]).range([ih, 0]);

// ECDF step-function point series
function ecdfPoints(sorted, n) {
  const pts = [[xDomain[0], 0]];
  sorted.forEach((value, idx) => pts.push([value, (idx + 1) / n]));
  pts.push([xDomain[1], 1]);
  return pts;
}
const goodEcdf = ecdfPoints(sorted1, n1);
const badEcdf = ecdfPoints(sorted2, n2);
const goodColor = t.palette[0];
const badColor = t.palette[4]; // semantic exception: "bad" reads as the red anchor
const stepLine = d3
  .line()
  .x((d) => x(d[0]))
  .y((d) => y(d[1]))
  .curve(d3.curveStepAfter);

// --- SVG mount ----------------------------------------------------------------
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// --- Gridlines (y-axis only) ---------------------------------------------------
g.append("g")
  .selectAll("line")
  .data(y.ticks(5))
  .join("line")
  .attr("x1", 0)
  .attr("x2", iw)
  .attr("y1", (d) => y(d))
  .attr("y2", (d) => y(d))
  .attr("stroke", t.grid)
  .attr("stroke-width", 1);

// --- Axes -----------------------------------------------------------------------
const xAxis = g
  .append("g")
  .attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(x).ticks(8).tickFormat(x.tickFormat(8)));
const yAxis = g.append("g").call(d3.axisLeft(y).ticks(5).tickFormat(d3.format(".1f")));
for (const axisGroup of [xAxis, yAxis]) {
  axisGroup.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
  axisGroup.selectAll("line").attr("stroke", t.inkSoft);
  axisGroup.select(".domain").attr("stroke", t.inkSoft);
}
xAxis.selectAll("line").attr("stroke", t.inkSoft);
yAxis.selectAll("line").remove();

g.append("text")
  .attr("x", iw / 2)
  .attr("y", ih + 60)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "17px")
  .text(SCORE_LABEL);

g.append("text")
  .attr("transform", "rotate(-90)")
  .attr("x", -ih / 2)
  .attr("y", -70)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "17px")
  .text("Cumulative Proportion");

// --- ECDF step curves -----------------------------------------------------------
g.append("path").datum(badEcdf).attr("fill", "none").attr("stroke", badColor).attr("stroke-width", 3).attr("d", stepLine);
g.append("path").datum(goodEcdf).attr("fill", "none").attr("stroke", goodColor).attr("stroke-width", 3).attr("d", stepLine);

// --- Maximum divergence marker ---------------------------------------------------
g.append("line")
  .attr("x1", x(ksX))
  .attr("x2", x(ksX))
  .attr("y1", y(ksD1))
  .attr("y2", y(ksD2))
  .attr("stroke", t.ink)
  .attr("stroke-width", 2.5)
  .attr("stroke-dasharray", "7,5");
g.append("circle").attr("cx", x(ksX)).attr("cy", y(ksD1)).attr("r", 5.5).attr("fill", t.ink);
g.append("circle").attr("cx", x(ksX)).attr("cy", y(ksD2)).attr("r", 5.5).attr("fill", t.ink);

// --- Info panel: legend + K-S statistic -----------------------------------------
const panelWidth = 340;
const panelHeight = 138;
const panelX = iw - panelWidth - 16;
const panelY = ih - panelHeight - 16;
const panel = g.append("g").attr("transform", `translate(${panelX},${panelY})`);
panel
  .append("rect")
  .attr("width", panelWidth)
  .attr("height", panelHeight)
  .attr("rx", 8)
  .attr("fill", t.elevatedBg)
  .attr("stroke", t.grid)
  .attr("stroke-width", 1);

const legendRows = [
  { label: `${GOOD} (n=${n1})`, color: goodColor },
  { label: `${BAD} (n=${n2})`, color: badColor },
];
const legendRow = panel
  .selectAll("g.legend-row")
  .data(legendRows)
  .join("g")
  .attr("class", "legend-row")
  .attr("transform", (d, idx) => `translate(0,${32 + idx * 32})`);
legendRow.append("line").attr("x1", 20).attr("x2", 50).attr("stroke", (d) => d.color).attr("stroke-width", 4);
legendRow
  .append("text")
  .attr("x", 60)
  .attr("y", 5)
  .attr("fill", t.inkSoft)
  .style("font-size", "14px")
  .text((d) => d.label);

panel
  .append("text")
  .attr("x", 20)
  .attr("y", panelHeight - 24)
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .style("font-weight", "600")
  .text(`D = ${ksD.toFixed(3)}, ${pLabel}`);

// --- Title -----------------------------------------------------------------------
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 54)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "26px")
  .style("font-weight", "600")
  .text("ks-test-comparison · javascript · d3 · anyplot.ai");
