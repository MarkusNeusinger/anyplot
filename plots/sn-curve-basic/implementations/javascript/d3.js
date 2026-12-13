// anyplot.ai
// sn-curve-basic: S-N Curve (Wöhler Curve)
// Library: d3 7.9.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-02

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 110, right: 90, bottom: 90, left: 100 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Constants
const REFERENCES = [
  { label: "Ultimate strength", value: 950 }, // MPa, AISI 4140 quenched and tempered
  { label: "Yield strength", value: 770 },
  { label: "Endurance limit", value: 430 },
];
const LOW_CYCLE_END = 1e4; // below this life the fatigue is plastic (low-cycle)

// Columns: set these to your data's column names
const CYCLES = "Cycles to Failure, N"; // role: cycles
const STRESS = "Stress Amplitude, σ (MPa)"; // role: stress

// Data: replace this block with your own records, one object per row
// Fully-reversed axial fatigue coupons, three specimens per stress level.
const data = (() => {
  let seed = 42;
  const rand = () => {
    seed = (seed * 1664525 + 1013904223) % 4294967296;
    return seed / 4294967296;
  };
  const endurance = 430;
  const transitionCycles = 2e6; // where the Basquin curve meets the endurance limit
  const exponent = Math.log(endurance / 700) / Math.log(transitionCycles / 1e3);
  const coefficient = 700 / Math.pow(1e3, exponent);
  const rows = [];
  for (const stress of [700, 650, 600, 550, 500, 470, 450, 440]) {
    const baseCycles = Math.pow(stress / coefficient, 1 / exponent);
    for (let i = 0; i < 3; i++) {
      const jitterDecades = (rand() - 0.5) * 0.3; // coupon-to-coupon scatter
      rows.push({ [CYCLES]: baseCycles * Math.pow(10, jitterDecades), [STRESS]: stress });
    }
  }
  return rows;
})();

// Plot: reads only data and the constants above
// Basquin fit: log N regressed on log S (the scatter is in N), then inverted.
// It is a straight line in log-log space down to the endurance limit, flat beyond.
const rows = data.filter((d) => d[CYCLES] != null && d[STRESS] != null);
const refMin = d3.min(REFERENCES, (r) => r.value);
const refMax = d3.max(REFERENCES, (r) => r.value);
const logN = rows.map((d) => Math.log10(d[CYCLES]));
const logS = rows.map((d) => Math.log10(d[STRESS]));
const meanLogN = d3.mean(logN);
const meanLogS = d3.mean(logS);
const spreadS = d3.sum(logS, (v) => (v - meanLogS) ** 2);
const slope = spreadS > 0 ? d3.sum(logS, (v, i) => (v - meanLogS) * (logN[i] - meanLogN)) / spreadS : NaN;
const intercept = meanLogN - slope * meanLogS;
const hasFit = Number.isFinite(slope) && slope !== 0;
const cyclesAtStress = (stress) => Math.pow(10, slope * Math.log10(stress) + intercept);

const minCycles = d3.min(rows, (d) => d[CYCLES]);
const maxCycles = d3.max(rows, (d) => d[CYCLES]);
const transitionCycles = hasFit ? cyclesAtStress(refMin) : maxCycles;
const fitEndCycles = Math.pow(10, Math.ceil(Math.log10(Math.max(maxCycles, transitionCycles))));
const fitPoints = hasFit
  ? [
      { cycles: minCycles, stress: refMin * Math.pow(minCycles / transitionCycles, 1 / slope) },
      { cycles: transitionCycles, stress: refMin },
      { cycles: fitEndCycles, stress: refMin },
    ]
  : [];

// --- Scales -------------------------------------------------------------------
const domainPad = 1.08; // headroom so edge markers never clip against the axes
const x = d3
  .scaleLog()
  .domain([minCycles / domainPad, fitEndCycles * domainPad])
  .range([0, iw]);
const y = d3
  .scaleLog()
  .domain([Math.min(refMin, d3.min(rows, (d) => d[STRESS])) / 1.13, refMax * 1.05])
  .range([ih, 0]);
const xTickValues = d3
  .range(Math.ceil(Math.log10(x.domain()[0])), Math.floor(Math.log10(x.domain()[1])) + 1)
  .map((e) => Math.pow(10, e));

// --- SVG mount ------------------------------------------------------------
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// --- Grid (y-axis only, subtle) --------------------------------------------
g.append("g")
  .selectAll("line")
  .data(y.ticks(7))
  .join("line")
  .attr("x1", 0)
  .attr("x2", iw)
  .attr("y1", (d) => y(d))
  .attr("y2", (d) => y(d))
  .attr("stroke", t.grid)
  .attr("stroke-width", 1);

// --- Axes -----------------------------------------------------------------
const superscriptMap = { "-": "⁻", 0: "⁰", 1: "¹", 2: "²", 3: "³", 4: "⁴", 5: "⁵", 6: "⁶", 7: "⁷", 8: "⁸", 9: "⁹" };
const toSuperscript = (n) =>
  String(n)
    .split("")
    .map((c) => superscriptMap[c] ?? c)
    .join("");

const xAxis = g
  .append("g")
  .attr("transform", `translate(0,${ih})`)
  .call(
    d3
      .axisBottom(x)
      .tickValues(xTickValues)
      .tickFormat((d) => `10${toSuperscript(Math.round(Math.log10(d)))}`)
      .tickSize(0)
      .tickPadding(12),
  );
xAxis.selectAll("text").attr("fill", t.inkSoft).style("font-size", "15px");
xAxis.select(".domain").attr("stroke", t.inkSoft);

const yAxis = g.append("g").call(
  d3
    .axisLeft(y)
    .ticks(7)
    .tickFormat((d) => d3.format(",")(d))
    .tickSize(0)
    .tickPadding(10),
);
yAxis.selectAll("text").attr("fill", t.inkSoft).style("font-size", "15px");
yAxis.select(".domain").attr("stroke", t.inkSoft);

// --- Reference lines: Ultimate Strength, Yield Strength, Endurance Limit ---
const refLayer = g.append("g");
for (const ref of REFERENCES) {
  const refY = y(ref.value);
  refLayer
    .append("line")
    .attr("x1", 0)
    .attr("x2", iw)
    .attr("y1", refY)
    .attr("y2", refY)
    .attr("stroke", t.inkSoft)
    .attr("stroke-width", 1.5)
    .attr("stroke-dasharray", "6 5")
    .attr("opacity", 0.55);
  refLayer
    .append("text")
    .attr("x", 6)
    .attr("y", refY - 8)
    .attr("fill", t.inkSoft)
    .style("font-size", "14px")
    .text(`${ref.label} — ${ref.value} MPa`);
}

// --- Basquin fit line --------------------------------------------------------
const line = d3
  .line()
  .x((d) => x(d.cycles))
  .y((d) => y(d.stress));
g.append("path")
  .datum(fitPoints)
  .attr("fill", "none")
  .attr("stroke", t.palette[1])
  .attr("stroke-width", 3)
  .attr("d", line);

// --- Data points ---------------------------------------------------------
g.selectAll("circle")
  .data(rows)
  .join("circle")
  .attr("cx", (d) => x(d[CYCLES]))
  .attr("cy", (d) => y(d[STRESS]))
  .attr("r", 8)
  .attr("fill", t.palette[0])
  .attr("fill-opacity", 0.8)
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 1.5);

// --- Fatigue regions (plain labels under the ultimate-strength line) -------------
const regionY = y(refMax) + 26;
const regions = [
  { label: "Low-cycle (plastic)", from: x.domain()[0], to: LOW_CYCLE_END },
  { label: "High-cycle (elastic)", from: LOW_CYCLE_END, to: transitionCycles },
  { label: "Infinite life", from: transitionCycles, to: x.domain()[1] },
];
g.append("g")
  .selectAll("text")
  .data(regions)
  .join("text")
  .attr("x", (d) => (x(d.from) + x(d.to)) / 2)
  .attr("y", regionY)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "15px")
  .style("font-style", "italic")
  .text((d) => d.label);

// --- Legend ----------------------------------------------------------------
// Anchored below the endurance-limit line, which is always the lowest reference
// line and stays clear of the data cloud (no stress level plots below it) —
// unlike a fixed y, this never collides with a reference line or the scatter.
const legendY = y(refMin) + 25;
const legend = g.append("g").attr("transform", `translate(${iw - 300},${legendY})`);
legend
  .append("circle")
  .attr("cx", 8)
  .attr("cy", 0)
  .attr("r", 8)
  .attr("fill", t.palette[0])
  .attr("fill-opacity", 0.8)
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 1.5);
legend.append("text").attr("x", 24).attr("y", 5).attr("fill", t.ink).style("font-size", "15px").text("Coupon test result");
legend
  .append("line")
  .attr("x1", 0)
  .attr("x2", 16)
  .attr("y1", 34)
  .attr("y2", 34)
  .attr("stroke", t.palette[1])
  .attr("stroke-width", 3);
legend
  .append("text")
  .attr("x", 24)
  .attr("y", 39)
  .attr("fill", t.ink)
  .style("font-size", "15px")
  .text("Basquin fit: σ = A·N ᵇ");

// --- Axis labels -------------------------------------------------------------
g.append("text")
  .attr("x", iw / 2)
  .attr("y", ih + 60)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "17px")
  .text(CYCLES);

g.append("text")
  .attr("transform", "rotate(-90)")
  .attr("x", -ih / 2)
  .attr("y", -70)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "17px")
  .text(STRESS);

// --- Title -------------------------------------------------------------------
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 48)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text("sn-curve-basic · javascript · d3 · anyplot.ai");
