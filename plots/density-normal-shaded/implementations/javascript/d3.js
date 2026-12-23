// anyplot.ai
// density-normal-shaded: Normal Distribution Curve with Shaded Probability Region
// Library: d3 7.9.2 | JavaScript 22.24.0
// Quality: 88/100 | Created: 2026-12-23
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 96, right: 70, bottom: 96, left: 100 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;
const BRAND = t.palette[0]; // Imprint palette position 1 — the shaded tail

// Constants
const CUTOFF = 23; // airline free checked-baggage limit (kg); the upper tail beyond it is shaded

// Standard normal CDF via the Abramowitz–Stegun erf approximation (error < 1.5e-7)
const normCdf = (z) => {
  const s = Math.abs(z) / Math.SQRT2;
  const k = 1 / (1 + 0.3275911 * s);
  const erf = 1 - k * (0.254829592 + k * (-0.284496736 + k * (1.421413741 + k * (-1.453152027 + k * 1.061405429)))) * Math.exp(-s * s);
  return z >= 0 ? 0.5 * (1 + erf) : 0.5 * (1 - erf);
};

// Columns: set these to your data's column names
const WEIGHT = "Checked bag weight (kg)"; // role: x
const DENSITY = "Probability density (per kg)"; // role: density

// Data: replace this block with your own records, one object per row
const data = (() => {
  const mean = 18.5;
  const sd = 3.2;
  const n = 400;
  const xs = d3.range(n).map((i) => mean - 4 * sd + (8 * sd * i) / (n - 1));
  if (!xs.includes(CUTOFF)) xs.push(CUTOFF);
  xs.sort((a, b) => a - b);
  return xs.map((x) => ({
    [WEIGHT]: +x.toFixed(4),
    [DENSITY]: Math.exp(-0.5 * ((x - mean) / sd) ** 2) / (sd * Math.sqrt(2 * Math.PI)),
  }));
})();

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[WEIGHT] != null && d[DENSITY] != null).sort((a, b) => a[WEIGHT] - b[WEIGHT]);

// Mean and standard deviation of the drawn curve, from its moments (trapezoid rule, so uneven spacing is fine)
const integrate = (f) => d3.sum(d3.pairs(rows), ([a, b]) => ((b[WEIGHT] - a[WEIGHT]) * (f(a) + f(b))) / 2);
const mass = integrate((d) => d[DENSITY]);
const mu = integrate((d) => d[WEIGHT] * d[DENSITY]) / mass;
const sigma = Math.sqrt(integrate((d) => (d[WEIGHT] - mu) ** 2 * d[DENSITY]) / mass);
const tailShare = 1 - normCdf((CUTOFF - mu) / sigma);

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// Scales
const x = d3.scaleLinear().domain(d3.extent(rows, (d) => d[WEIGHT])).range([0, iw]);
const yMax = d3.max(rows, (d) => d[DENSITY]);
const y = d3.scaleLinear().domain([0, yMax * 1.12]).nice().range([ih, 0]);

// Gridlines
g.append("g").selectAll("line").data(y.ticks(6).slice(1)).join("line")
  .attr("x1", 0).attr("x2", iw).attr("y1", (v) => y(v)).attr("y2", (v) => y(v))
  .attr("stroke", t.grid).attr("stroke-width", 1);

// Unshaded area under the curve, kept quiet so the tail stands out
const area = d3.area().x((d) => x(d[WEIGHT])).y0(ih).y1((d) => y(d[DENSITY])).curve(d3.curveMonotoneX);
g.append("path").datum(rows).attr("d", area).attr("fill", t.inkSoft).attr("fill-opacity", 0.1);

// Shaded upper tail: starts exactly at the cut-off, interpolated onto the curve there
const xLo = x.domain()[0];
const xHi = x.domain()[1];
const cut = Math.min(Math.max(CUTOFF, xLo), xHi);
const tail = rows.filter((d) => d[WEIGHT] > cut);
const iRight = rows.findIndex((d) => d[WEIGHT] >= cut);
const left = rows[Math.max(iRight - 1, 0)];
const right = rows[iRight] ?? rows[rows.length - 1];
const frac = right[WEIGHT] === left[WEIGHT] ? 0 : (cut - left[WEIGHT]) / (right[WEIGHT] - left[WEIGHT]);
const cutDensity = left[DENSITY] + frac * (right[DENSITY] - left[DENSITY]);
const tailRows = [{ [WEIGHT]: cut, [DENSITY]: cutDensity }, ...tail];
if (CUTOFF < xHi) {
  g.append("path").datum(tailRows).attr("d", area).attr("fill", BRAND).attr("fill-opacity", 0.85);
}

// Bell curve
const line = d3.line().x((d) => x(d[WEIGHT])).y((d) => y(d[DENSITY])).curve(d3.curveMonotoneX);
g.append("path").datum(rows).attr("d", line).attr("fill", "none").attr("stroke", t.ink).attr("stroke-width", 3);

// Mean and cut-off markers
// The mean line breaks around the in-allowance label that sits on it
for (const [lo, hi] of [[0, 0.36], [0.53, 1]]) {
  g.append("line").attr("x1", x(mu)).attr("x2", x(mu)).attr("y1", y(yMax * lo)).attr("y2", y(yMax * hi))
    .attr("stroke", t.inkSoft).attr("stroke-width", 1.5).attr("stroke-dasharray", "6 6");
}
if (CUTOFF >= xLo && CUTOFF <= xHi) {
  g.append("line").attr("x1", x(CUTOFF)).attr("x2", x(CUTOFF)).attr("y1", ih + 10).attr("y2", y(yMax * 0.62))
    .attr("stroke", t.ink).attr("stroke-width", 2.5);
  // Label starts right of the line, where the curve has already dropped below it
  g.append("text").attr("x", x(CUTOFF) + 10).attr("y", y(yMax * 0.62) + 6).attr("text-anchor", "start")
    .attr("fill", t.ink).style("font-size", "16px").style("font-weight", "600")
    .text(`Free allowance ${CUTOFF} kg`);
}

// X axis: one tick per standard deviation step, labelled with its weight and its σ step
const tol = 0.01 * sigma;
const sdSteps = d3.range(-4, 5).map((k) => mu + k * sigma).filter((v) => v >= xLo - tol && v <= xHi + tol);
const cutTicks = CUTOFF >= xLo && CUTOFF <= xHi ? [CUTOFF] : [];
const fmt = d3.format(".1f");
const xAxis = g.append("g").attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(x).tickValues([...sdSteps, ...cutTicks]).tickFormat(fmt).tickSizeOuter(0).tickPadding(10));
xAxis.selectAll(".tick").filter((v) => !cutTicks.includes(v)).append("text").attr("y", 50)
  .attr("fill", t.inkSoft).style("font-size", "15px")
  .text((v) => {
    const k = Math.round((v - mu) / sigma);
    return k === 0 ? "μ" : `${k > 0 ? "+" : "−"}${Math.abs(k)}σ`;
  });
xAxis.selectAll(".tick").filter((v) => cutTicks.includes(v)).select("text")
  .attr("fill", t.ink).style("font-size", "15px").style("font-weight", "700").text((v) => `${v} kg`);
const yAxis = g.append("g").call(d3.axisLeft(y).ticks(6).tickFormat(d3.format(".2f")).tickSizeOuter(0).tickPadding(8));
for (const ax of [xAxis, yAxis]) {
  ax.selectAll("text").filter(function () { return !this.getAttribute("fill") || this.getAttribute("fill") === "currentColor"; })
    .attr("fill", t.inkSoft).style("font-size", "15px");
  ax.selectAll("line").attr("stroke", t.inkSoft);
  ax.select(".domain").attr("stroke", t.inkSoft);
}

// Axis titles
g.append("text").attr("x", iw / 2).attr("y", ih + 84).attr("text-anchor", "middle")
  .attr("fill", t.ink).style("font-size", "17px").text(WEIGHT);
g.append("text").attr("transform", "rotate(-90)").attr("x", -ih / 2).attr("y", -72)
  .attr("text-anchor", "middle").attr("fill", t.ink).style("font-size", "17px").text(DENSITY);

// Probability callout beside the shaded tail
const pctFmt = d3.format(".1%");
const calloutX = x(Math.min(mu + 2.2 * sigma, xHi - 0.25 * sigma));
const calloutY = y(yMax * 0.36);
const callout = g.append("g").attr("transform", `translate(${calloutX},${calloutY})`);
callout.append("text").attr("fill", BRAND).style("font-size", "34px").style("font-weight", "700")
  .text(`P(weight > ${CUTOFF} kg) = ${pctFmt(tailShare)}`);
callout.append("text").attr("y", 32).attr("fill", t.inkSoft).style("font-size", "16px")
  .text(`upper tail only, from the normal CDF (μ = ${fmt(mu)} kg, σ = ${fmt(sigma)} kg)`);
const bbox = callout.node().getBBox();
if (calloutX + bbox.width > iw) callout.attr("transform", `translate(${iw - bbox.width},${calloutY})`);
const share = g.append("text").attr("x", x(mu)).attr("y", y(yMax * 0.45)).attr("text-anchor", "middle")
  .attr("fill", t.inkSoft).style("font-size", "18px");
share.append("tspan").attr("x", x(mu)).text(`${pctFmt(1 - tailShare)}`).style("font-weight", "600").style("font-size", "24px");
share.append("tspan").attr("x", x(mu)).attr("dy", 26).text("within the allowance");

// Title
const title = "Checked Baggage Weight · density-normal-shaded · javascript · d3 · anyplot.ai";
svg.append("text").attr("x", width / 2).attr("y", 52).attr("text-anchor", "middle")
  .attr("fill", t.ink).style("font-size", `${Math.round(22 * Math.min(1, 67 / title.length))}px`).style("font-weight", "600")
  .text(title);
