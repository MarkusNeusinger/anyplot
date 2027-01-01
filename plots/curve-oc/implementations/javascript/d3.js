// anyplot.ai
// curve-oc: Operating Characteristic (OC) Curve
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 90, right: 190, bottom: 88, left: 110 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// --- Helpers ------------------------------------------------------------------
function logFact(k) {
  let s = 0;
  for (let i = 2; i <= k; i++) s += Math.log(i);
  return s;
}

function binomialCDF(n, c, p) {
  if (p <= 0) return 1;
  if (p >= 1) return c >= n ? 1 : 0;
  const lp = Math.log(p);
  const l1p = Math.log(1 - p);
  const lfn = logFact(n);
  let sum = 0;
  for (let k = 0; k <= c; k++) {
    sum += Math.exp(lfn - logFact(k) - logFact(n - k) + k * lp + (n - k) * l1p);
  }
  return Math.min(1, sum);
}

// Columns: set these to your data's column names
const FRACTION = "Fraction defective (p)";  // role: fraction_defective
const PROB_ACCEPT = "Probability of acceptance Pa(p)";  // role: probability_acceptance
const PLAN = "Sample plan";  // role: sample_plan

// Constants: quality levels the plan is judged against
const AQL = 0.02;
const LTPD = 0.08;
const PRODUCER_RISK = 0.05;
const CONSUMER_RISK = 0.10;

// Data: replace this block with your own records, one object per row
const data = [[50, 1], [50, 2], [100, 2], [100, 3]].flatMap(([n, c]) =>
  d3.range(201).map((i) => ({
    [FRACTION]: (i * 0.15) / 200,
    [PROB_ACCEPT]: binomialCDF(n, c, (i * 0.15) / 200),
    [PLAN]: `n=${n}, c=${c}`,
  })));

// Plot: reads only data and the constants above
const valid = data.filter((d) => d[FRACTION] != null && d[PROB_ACCEPT] != null);
const plans = Array.from(new Set(data.map((d) => d[PLAN])));
const color = d3.scaleOrdinal().domain(plans).range(t.palette);
const X_MAX = d3.max(valid, (d) => d[FRACTION]);

// --- SVG mount ----------------------------------------------------------------
const svg = d3.select("#container")
  .append("svg")
  .attr("width", width)
  .attr("height", height);

const g = svg.append("g")
  .attr("transform", `translate(${margin.left},${margin.top})`);

// --- Scales -------------------------------------------------------------------
const x = d3.scaleLinear().domain([0, X_MAX]).range([0, iw]);
const y = d3.scaleLinear().domain([0, 1]).range([ih, 0]);

// --- Gridlines ----------------------------------------------------------------
g.append("g")
  .selectAll("line")
  .data(y.ticks(5))
  .join("line")
  .attr("x1", 0).attr("x2", iw)
  .attr("y1", d => y(d)).attr("y2", d => y(d))
  .attr("stroke", t.grid)
  .attr("stroke-width", 1);

// --- Vertical reference lines: AQL and LTPD -----------------------------------
const vRefs = [
  { px: AQL, label: `AQL = ${d3.format(".0%")(AQL)}` },
  { px: LTPD, label: `LTPD = ${d3.format(".0%")(LTPD)}` },
];
for (const { px, label } of vRefs) {
  g.append("line")
    .attr("x1", x(px)).attr("x2", x(px))
    .attr("y1", 0).attr("y2", ih)
    .attr("stroke", t.inkSoft)
    .attr("stroke-width", 1.5)
    .attr("stroke-dasharray", "8,5");
  g.append("text")
    .attr("x", x(px)).attr("y", -18)
    .attr("text-anchor", "middle")
    .attr("fill", t.inkSoft)
    .style("font-size", "13px")
    .text(label);
}

// --- Horizontal reference lines: producer / consumer risk ---------------------
const hRefs = [
  { pa: 1 - PRODUCER_RISK, label: `Target: ${d3.format(".0%")(1 - PRODUCER_RISK)} acceptance` },
  { pa: CONSUMER_RISK, label: `Target: ${d3.format(".0%")(CONSUMER_RISK)} acceptance` },
];
for (const { pa, label } of hRefs) {
  g.append("line")
    .attr("x1", 0).attr("x2", iw)
    .attr("y1", y(pa)).attr("y2", y(pa))
    .attr("stroke", t.inkSoft)
    .attr("stroke-width", 1)
    .attr("stroke-dasharray", "5,4");
  g.append("text")
    .attr("x", iw - 8).attr("y", y(pa) - 7)
    .attr("text-anchor", "end")
    .attr("fill", t.inkSoft)
    .style("font-size", "13px")
    .text(label);
}

// --- OC curves ----------------------------------------------------------------
const lineGen = d3.line()
  .x(d => x(d[FRACTION]))
  .y(d => y(d[PROB_ACCEPT]))
  .curve(d3.curveMonotoneX);

for (const plan of plans) {
  g.append("path")
    .datum(valid.filter((d) => d[PLAN] === plan))
    .attr("fill", "none")
    .attr("stroke", color(plan))
    .attr("stroke-width", 3)
    .attr("d", lineGen);
}

// --- Tooltip: wide invisible hit paths over each curve -------------------------
const tip = d3.select("#container").append("div")
  .style("position", "absolute").style("pointer-events", "none").style("display", "none")
  .style("background", t.elevatedBg).style("color", t.ink).style("border", `1px solid ${t.grid}`)
  .style("border-radius", "4px").style("padding", "6px 10px").style("font-size", "14px");
const nearest = d3.bisector((d) => d[FRACTION]).center;
for (const plan of plans) {
  const rows = valid.filter((d) => d[PLAN] === plan);
  g.append("path")
    .datum(rows)
    .attr("fill", "none").attr("stroke", "transparent").attr("stroke-width", 24)
    .attr("pointer-events", "stroke")
    .attr("d", lineGen)
    .on("mousemove", (event) => {
      const [mx] = d3.pointer(event, g.node());
      const d = rows[nearest(rows, x.invert(mx))];
      const box = document.querySelector("#container").getBoundingClientRect();
      tip.style("display", "block")
        .style("left", `${event.clientX - box.left + 14}px`).style("top", `${event.clientY - box.top + 14}px`)
        .text(`${plan}: p = ${d3.format(".1%")(d[FRACTION])}, Pa = ${d3.format(".1%")(d[PROB_ACCEPT])}`);
    })
    .on("mouseleave", () => tip.style("display", "none"));
}

// --- Risks read off the first plan's curve ------------------------------------
const riskRows = valid.filter((d) => d[PLAN] === plans[0]);
const riskAt = (px) => {
  const i = Math.min(Math.max(d3.bisector((d) => d[FRACTION]).left(riskRows, px), 1), riskRows.length - 1);
  const [a, b] = [riskRows[i - 1], riskRows[i]];
  return a[PROB_ACCEPT] + ((px - a[FRACTION]) / (b[FRACTION] - a[FRACTION])) * (b[PROB_ACCEPT] - a[PROB_ACCEPT]);
};
const paAql = riskAt(AQL);
const paLtpd = riskAt(LTPD);
const riskColor = color(plans[0]);
const halo = (sel) => sel.attr("stroke", t.pageBg).attr("stroke-width", 5).attr("paint-order", "stroke");

// Producer's risk: the gap between certain acceptance and the curve at AQL
g.append("line")
  .attr("x1", x(AQL)).attr("x2", x(AQL))
  .attr("y1", y(1)).attr("y2", y(paAql))
  .attr("stroke", riskColor).attr("stroke-width", 6).attr("stroke-linecap", "round").attr("opacity", 0.55);
g.append("circle").attr("cx", x(AQL)).attr("cy", y(paAql)).attr("r", 8)
  .attr("fill", riskColor).attr("stroke", t.pageBg).attr("stroke-width", 2.5);
const planRisk = plans[0];
// Label sits in the free space below all curves at low p, joined by a leader line
const alphaLabel = { x: x(AQL) - 24, y: y(0.52) };
g.append("line")
  .attr("x1", x(AQL)).attr("y1", y(paAql)).attr("x2", alphaLabel.x - 30).attr("y2", alphaLabel.y - 20)
  .attr("stroke", t.ink).attr("stroke-width", 1.5);
halo(g.append("text")
  .attr("x", alphaLabel.x).attr("y", alphaLabel.y)
  .attr("text-anchor", "end")
  .attr("fill", t.ink)
  .style("font-size", "15px").style("font-weight", "600")
  .text(`α = ${d3.format(".0%")(1 - paAql)} (${planRisk})`));

// Consumer's risk: the curve's height at LTPD
g.append("circle").attr("cx", x(LTPD)).attr("cy", y(paLtpd)).attr("r", 8)
  .attr("fill", riskColor).attr("stroke", t.pageBg).attr("stroke-width", 2.5);
// Label sits in the free space above the tail of the curves, joined by a leader line
const betaLabel = { x: x(LTPD) + 40, y: y(0.34) };
g.append("line")
  .attr("x1", x(LTPD)).attr("y1", y(paLtpd)).attr("x2", betaLabel.x - 6).attr("y2", betaLabel.y + 8)
  .attr("stroke", t.ink).attr("stroke-width", 1.5);
halo(g.append("text")
  .attr("x", betaLabel.x).attr("y", betaLabel.y)
  .attr("text-anchor", "start")
  .attr("fill", t.ink)
  .style("font-size", "15px").style("font-weight", "600")
  .text(`β = ${d3.format(".0%")(paLtpd)} (${planRisk})`));

// --- Axes ---------------------------------------------------------------------
const xAxis = g.append("g")
  .attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(x).ticks(5).tickFormat(d3.format(".0%")));

const yAxis = g.append("g")
  .call(d3.axisLeft(y).ticks(5).tickFormat(d3.format(".0%")));

for (const ax of [xAxis, yAxis]) {
  ax.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
  ax.selectAll("line").attr("stroke", t.inkSoft);
  ax.select(".domain").attr("stroke", t.inkSoft);
}

// --- Axis labels --------------------------------------------------------------
svg.append("text")
  .attr("x", margin.left + iw / 2)
  .attr("y", height - 24)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "16px")
  .text(FRACTION);

svg.append("text")
  .attr("transform", "rotate(-90)")
  .attr("x", -(margin.top + ih / 2))
  .attr("y", 24)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "16px")
  .text(PROB_ACCEPT);

// --- Legend (right margin) ---------------------------------------------------
const lgX = iw + 18;
const lgSpacing = 32;
const lgTotal = plans.length * lgSpacing + 20;
const lgY = (ih - lgTotal) / 2;

g.append("rect")
  .attr("x", lgX - 8).attr("y", lgY - 12)
  .attr("width", 155).attr("height", lgTotal + 12)
  .attr("fill", t.elevatedBg)
  .attr("rx", 5)
  .attr("stroke", t.grid)
  .attr("stroke-width", 1);

for (let i = 0; i < plans.length; i++) {
  const ly = lgY + i * lgSpacing;
  g.append("line")
    .attr("x1", lgX).attr("x2", lgX + 28)
    .attr("y1", ly + 7).attr("y2", ly + 7)
    .attr("stroke", color(plans[i]))
    .attr("stroke-width", 3);
  g.append("text")
    .attr("x", lgX + 36).attr("y", ly + 12)
    .attr("fill", t.ink)
    .style("font-size", "14px")
    .style("font-family", "monospace")
    .text(plans[i]);
}

// --- Title --------------------------------------------------------------------
svg.append("text")
  .attr("x", width / 2)
  .attr("y", 52)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text("curve-oc · javascript · d3 · anyplot.ai");
