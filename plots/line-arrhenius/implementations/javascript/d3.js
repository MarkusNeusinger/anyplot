// anyplot.ai
// line-arrhenius: Arrhenius Plot for Reaction Kinetics
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

const margin = { top: 120, right: 60, bottom: 80, left: 88 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Constants
const GAS_CONSTANT = 8.314; // J mol⁻¹ K⁻¹

// Columns: set these to your data's column names
const TEMPERATURE = "Temperature (K)"; // role: temperature_K
const RATE = "Rate constant k (s⁻¹)"; // role: rate_constant_k

// Data: replace this block with your own records, one object per row
// N2O decomposition kinetics, 10 measurements (Ea ≈ 80 kJ/mol) with experimental scatter
const data = [
  { [TEMPERATURE]: 300, [RATE]: 0.1345 },
  { [TEMPERATURE]: 320, [RATE]: 0.6935 },
  { [TEMPERATURE]: 340, [RATE]: 6.259 },
  { [TEMPERATURE]: 370, [RATE]: 44.88 },
  { [TEMPERATURE]: 400, [RATE]: 452.1 },
  { [TEMPERATURE]: 430, [RATE]: 1744 },
  { [TEMPERATURE]: 470, [RATE]: 15275 },
  { [TEMPERATURE]: 510, [RATE]: 54394 },
  { [TEMPERATURE]: 550, [RATE]: 283226 },
  { [TEMPERATURE]: 600, [RATE]: 930986 },
];

// Plot: reads only data and the constants above
// Arrhenius transform: x = 1000/T (10⁻³ K⁻¹), y = ln(k)
const points = data
  .filter((d) => d[TEMPERATURE] != null && d[RATE] != null && d[RATE] > 0)
  .map((d) => ({ temp: d[TEMPERATURE], x: 1000 / d[TEMPERATURE], y: Math.log(d[RATE]) }));

// Least-squares fit ln(k) = slope·x + intercept, and R²
const xMean = d3.mean(points, (d) => d.x);
const yMean = d3.mean(points, (d) => d.y);
const sxy = d3.sum(points, (d) => (d.x - xMean) * (d.y - yMean));
const sxx = d3.sum(points, (d) => (d.x - xMean) ** 2);
const syy = d3.sum(points, (d) => (d.y - yMean) ** 2);
const regSlope = sxy / sxx;
const regIntercept = yMean - regSlope * xMean;
const r2 = (sxy * sxy) / (sxx * syy);
const eaOverR = -regSlope * 1000; // K
const eaKJmol = (eaOverR * GAS_CONSTANT) / 1000;

const [xLo, xHi] = d3.extent(points, (d) => d.x);
const [yLo, yHi] = d3.extent(points, (d) => d.y);
const xDomain = [xLo - 0.12, xHi + 0.12];
const yDomain = [yLo - 2, yHi + 2];

// SVG
const svg = d3.select("#container")
  .append("svg")
  .attr("width", width)
  .attr("height", height);

const g = svg.append("g")
  .attr("transform", `translate(${margin.left},${margin.top})`);

// Scales
const xScale = d3.scaleLinear().domain(xDomain).range([0, iw]);
const yScale = d3.scaleLinear().domain(yDomain).range([ih, 0]);

// Y-axis grid lines (horizontal, subtle)
yScale.ticks(10).forEach((tick) => {
  g.append("line")
    .attr("x1", 0).attr("x2", iw)
    .attr("y1", yScale(tick)).attr("y2", yScale(tick))
    .attr("stroke", t.grid)
    .attr("stroke-width", 1);
});

// Regression line: Imprint palette position 2, dashed
g.append("path")
  .datum(xDomain.map((x) => [x, regSlope * x + regIntercept]))
  .attr("d", d3.line().x((d) => xScale(d[0])).y((d) => yScale(d[1])))
  .attr("fill", "none")
  .attr("stroke", t.palette[1])
  .attr("stroke-width", 2.5)
  .attr("stroke-dasharray", "10,5");

// Data points: Imprint brand green (palette[0]), drawn on top of the regression line
g.selectAll(".dot")
  .data(points)
  .join("circle")
  .attr("cx", (d) => xScale(d.x))
  .attr("cy", (d) => yScale(d.y))
  .attr("r", 9)
  .attr("fill", t.palette[0])
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 2.5);

// Primary X axis (bottom)
const xAxisEl = g.append("g")
  .attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(xScale).ticks(8).tickFormat(d3.format(".2f")));
xAxisEl.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
xAxisEl.selectAll("line").attr("stroke", t.inkSoft);
xAxisEl.select(".domain").attr("stroke", t.inkSoft);

// Y axis (left)
const yAxisEl = g.append("g")
  .call(d3.axisLeft(yScale).ticks(10));
yAxisEl.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
yAxisEl.selectAll("line").attr("stroke", t.inkSoft);
yAxisEl.select(".domain").attr("stroke", t.inkSoft);

// Secondary x-axis at top of plot area: temperature (K) reference ticks
const tempTicks = d3.ticks(d3.min(points, (d) => d.temp), d3.max(points, (d) => d.temp), 6);
const secG = g.append("g");

secG.append("line")
  .attr("x1", 0).attr("x2", iw)
  .attr("y1", 0).attr("y2", 0)
  .attr("stroke", t.inkSoft)
  .attr("stroke-width", 1);

tempTicks.forEach((temp) => {
  const xp = xScale(1000 / temp);
  secG.append("line")
    .attr("x1", xp).attr("x2", xp)
    .attr("y1", 0).attr("y2", -8)
    .attr("stroke", t.inkSoft)
    .attr("stroke-width", 1);
  secG.append("text")
    .attr("x", xp).attr("y", -16)
    .attr("text-anchor", "middle")
    .attr("fill", t.inkSoft)
    .style("font-size", "14px")
    .text(`${temp} K`);
});

// Secondary axis header label
svg.append("text")
  .attr("x", margin.left + iw / 2)
  .attr("y", margin.top - 40)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "14px")
  .text(TEMPERATURE);

// X axis label
svg.append("text")
  .attr("x", margin.left + iw / 2)
  .attr("y", height - 22)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text("1/T × 10³  (K⁻¹)");

// Y axis label (rotated)
svg.append("text")
  .attr("transform", "rotate(-90)")
  .attr("x", -(margin.top + ih / 2))
  .attr("y", 22)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text("ln(k / s⁻¹)");

// Annotation box: just above the fit line at its midpoint, tied to the line by a leader
const boxW = 255;
const boxH = 90;
const anchorX = xScale((xDomain[0] + xDomain[1]) / 2);
const anchorY = yScale(regSlope * ((xDomain[0] + xDomain[1]) / 2) + regIntercept);
const boxX = anchorX + 40;
const boxY = anchorY - boxH - 40;

g.append("line")
  .attr("x1", anchorX).attr("y1", anchorY)
  .attr("x2", boxX).attr("y2", boxY + boxH)
  .attr("stroke", t.palette[1])
  .attr("stroke-width", 1.5);
g.append("circle")
  .attr("cx", anchorX).attr("cy", anchorY)
  .attr("r", 4)
  .attr("fill", t.palette[1]);

g.append("rect")
  .attr("x", boxX).attr("y", boxY)
  .attr("width", boxW).attr("height", boxH)
  .attr("fill", t.elevatedBg)
  .attr("stroke", t.grid)
  .attr("stroke-width", 1)
  .attr("rx", 6);

g.append("text")
  .attr("x", boxX + 14).attr("y", boxY + 27)
  .attr("fill", t.ink)
  .style("font-size", "15px")
  .style("font-weight", "600")
  .text(`R² = ${r2.toFixed(3)}`);

g.append("text")
  .attr("x", boxX + 14).attr("y", boxY + 52)
  .attr("fill", t.ink)
  .style("font-size", "15px")
  .text(`slope = −Ea/R = −${Math.round(eaOverR).toLocaleString("en-US")} K`);

g.append("text")
  .attr("x", boxX + 14).attr("y", boxY + 74)
  .attr("fill", t.inkSoft)
  .style("font-size", "14px")
  .text(`Ea ≈ ${Math.round(eaKJmol)} kJ mol⁻¹`);

// Legend in the bottom-left, where neither data nor line reach
const legX = iw * 0.079;
const legY = ih * 0.85;

g.append("circle")
  .attr("cx", legX + 10).attr("cy", legY)
  .attr("r", 7)
  .attr("fill", t.palette[0])
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 2);
g.append("text")
  .attr("x", legX + 24).attr("y", legY + 5)
  .attr("fill", t.inkSoft)
  .style("font-size", "14px")
  .text("Experimental data");

g.append("line")
  .attr("x1", legX + 2).attr("x2", legX + 18)
  .attr("y1", legY + 22).attr("y2", legY + 22)
  .attr("stroke", t.palette[1])
  .attr("stroke-width", 2.5)
  .attr("stroke-dasharray", "6,3");
g.append("text")
  .attr("x", legX + 24).attr("y", legY + 27)
  .attr("fill", t.inkSoft)
  .style("font-size", "14px")
  .text("Arrhenius fit");

// Title
svg.append("text")
  .attr("x", width / 2)
  .attr("y", 44)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text("line-arrhenius · javascript · d3 · anyplot.ai");
