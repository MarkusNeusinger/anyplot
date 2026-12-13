// anyplot.ai
// calibration-beer-lambert: Beer-Lambert Calibration Curve
// Library: d3 7.9.0 | JavaScript 22.22.3
// Quality: pending | Created: 2026-06-03

const t = window.ANYPLOT_TOKENS;
const theme = window.ANYPLOT_THEME;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 80, right: 80, bottom: 90, left: 100 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Constants
// Two-sided 95% Student-t critical values for df = 1..30; beyond that the normal 1.96
const T_CRIT_95 = [
  12.706, 4.303, 3.182, 2.776, 2.571, 2.447, 2.365, 2.306, 2.262, 2.228,
  2.201, 2.179, 2.16, 2.145, 2.131, 2.12, 2.11, 2.101, 2.093, 2.086,
  2.08, 2.074, 2.069, 2.064, 2.06, 2.056, 2.052, 2.048, 2.045, 2.042,
];

// Columns: set these to your data's column names
const CONC = "Concentration (mg/L)"; // role: concentration
const ABS = "Absorbance"; // role: absorbance
const SAMPLE = "Sample"; // role: extra

// Data: UV-Vis calibration standards (blank + 7 levels) and one unknown sample, which has
// a measured absorbance but no known concentration (null)
const data = [
  { [CONC]: 0, [ABS]: 0.002, [SAMPLE]: "Standard" },
  { [CONC]: 2, [ABS]: 0.093, [SAMPLE]: "Standard" },
  { [CONC]: 4, [ABS]: 0.181, [SAMPLE]: "Standard" },
  { [CONC]: 6, [ABS]: 0.278, [SAMPLE]: "Standard" },
  { [CONC]: 8, [ABS]: 0.358, [SAMPLE]: "Standard" },
  { [CONC]: 10, [ABS]: 0.456, [SAMPLE]: "Standard" },
  { [CONC]: 12, [ABS]: 0.541, [SAMPLE]: "Standard" },
  { [CONC]: 15, [ABS]: 0.681, [SAMPLE]: "Standard" },
  { [CONC]: null, [ABS]: 0.32, [SAMPLE]: "Unknown" },
];

// Plot: reads only data and the constants above
const calib = data.filter((d) => d[CONC] != null && d[ABS] != null);
const unknown = data.find((d) => d[CONC] == null && d[ABS] != null);

// --- Linear regression (ordinary least squares) ---
const n = calib.length;
const xMean = d3.mean(calib, (d) => d[CONC]);
const yMean = d3.mean(calib, (d) => d[ABS]);
const Sxx = d3.sum(calib, (d) => (d[CONC] - xMean) ** 2);
const slope = d3.sum(calib, (d) => (d[CONC] - xMean) * (d[ABS] - yMean)) / Sxx;
const intercept = yMean - slope * xMean;
const ssTot = d3.sum(calib, (d) => (d[ABS] - yMean) ** 2);
const ssRes = d3.sum(calib, (d) => (d[ABS] - (slope * d[CONC] + intercept)) ** 2);
const r2 = 1 - ssRes / ssTot;

// 95% prediction interval
const se = n > 2 ? Math.sqrt(ssRes / (n - 2)) : 0;
const tCrit = T_CRIT_95[n - 3] ?? 1.96;
const unknownConc = unknown ? (unknown[ABS] - intercept) / slope : null;

// Band opacity adapts to theme — dark background needs stronger fill for visibility
const bandOpacity = theme === "dark" ? 0.25 : 0.15;

// --- Scales ---
const [xMin, xMax] = d3.extent(calib, (d) => d[CONC]);
const xPad = (xMax - xMin) * 0.035;
const xScale = d3.scaleLinear().domain([xMin - xPad, xMax + xPad + (xMax - xMin) * 0.03]).range([0, iw]);
const yTop = Math.max(d3.max(data, (d) => d[ABS]), slope * xMax + intercept) * 1.1;
const yScale = d3.scaleLinear().domain([-yTop * 0.04, yTop]).range([ih, 0]);
const xTicks = xScale.ticks(8).filter((v) => v >= xMin - xPad && v <= xMax + xPad);
const yTicks = yScale.ticks(8).filter((v) => v >= 0);

// --- Prediction band data (sampled at fine intervals) ---
const [bandLo, bandHi] = xScale.domain().map((v) => Math.max(xMin - xPad, Math.min(v, xMax + xPad)));
const bandPts = d3.range(bandLo, bandHi + 1e-9, (bandHi - bandLo) / 160).map((x) => {
  const yHat = slope * x + intercept;
  const hw = tCrit * se * Math.sqrt(1 + 1 / n + (x - xMean) ** 2 / Sxx);
  return { x, lo: yHat - hw, hi: yHat + hw };
});

// --- SVG ---
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// --- Y-axis gridlines (behind everything) — D3 data join ---
g.selectAll(".ygrid")
  .data(yTicks)
  .join("line")
  .attr("class", "ygrid")
  .attr("x1", 0).attr("x2", iw)
  .attr("y1", (v) => yScale(v)).attr("y2", (v) => yScale(v))
  .attr("stroke", t.grid).attr("stroke-width", 1);

// --- Prediction interval band ---
g.append("path")
  .datum(bandPts)
  .attr("d", d3.area().x((d) => xScale(d.x)).y0((d) => yScale(d.lo)).y1((d) => yScale(d.hi)))
  .attr("fill", t.palette[2])
  .attr("opacity", bandOpacity);

// --- Regression line (d3.line path generator) ---
g.append("path")
  .datum([bandLo, bandHi].map((x) => [x, slope * x + intercept]))
  .attr("d", d3.line().x((d) => xScale(d[0])).y((d) => yScale(d[1])))
  .attr("stroke", t.palette[2])
  .attr("stroke-width", 2.5)
  .attr("fill", "none");

// --- Unknown sample dashed guide lines ---
if (unknown) {
  // Horizontal: y-axis edge → unknown point (shows measured absorbance)
  g.append("line")
    .attr("x1", 0).attr("y1", yScale(unknown[ABS]))
    .attr("x2", xScale(unknownConc)).attr("y2", yScale(unknown[ABS]))
    .attr("stroke", t.palette[4]).attr("stroke-width", 1.5)
    .attr("stroke-dasharray", "8,5");

  // Vertical: unknown point → x-axis (shows determined concentration)
  g.append("line")
    .attr("x1", xScale(unknownConc)).attr("y1", yScale(unknown[ABS]))
    .attr("x2", xScale(unknownConc)).attr("y2", ih)
    .attr("stroke", t.palette[4]).attr("stroke-width", 1.5)
    .attr("stroke-dasharray", "8,5");
}

// --- Calibration data points ---
g.selectAll(".std")
  .data(calib)
  .join("circle")
  .attr("class", "std")
  .attr("cx", (d) => xScale(d[CONC]))
  .attr("cy", (d) => yScale(d[ABS]))
  .attr("r", 8)
  .attr("fill", t.palette[0])
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 2);

// --- Unknown sample point ---
if (unknown) {
  g.append("circle")
    .attr("cx", xScale(unknownConc))
    .attr("cy", yScale(unknown[ABS]))
    .attr("r", 8)
    .attr("fill", t.palette[4])
    .attr("stroke", t.pageBg)
    .attr("stroke-width", 2);
}

// --- Axes ---
const xAx = g.append("g")
  .attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(xScale).tickValues(xTicks));
const yAx = g.append("g").call(d3.axisLeft(yScale).tickValues(yTicks));

for (const ax of [xAx, yAx]) {
  ax.selectAll("text").attr("fill", t.inkSoft).style("font-size", "16px");
  ax.selectAll(".tick line").attr("stroke", t.inkSoft);
  ax.select(".domain").attr("stroke", t.inkSoft);
}

// --- Axis labels ---
g.append("text")
  .attr("x", iw / 2).attr("y", ih + 66)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "18px")
  .text(CONC);

g.append("text")
  .attr("transform", "rotate(-90)")
  .attr("x", -(ih / 2)).attr("y", -75)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "18px")
  .text(ABS);

// --- Equation annotation box (upper-left, above data region) ---
const eqSign = intercept >= 0 ? "+" : "−";
const eqAbsInt = Math.abs(intercept).toFixed(4);
const ax0 = 18, ay0 = 18;
g.append("rect")
  .attr("x", ax0).attr("y", ay0)
  .attr("width", 232).attr("height", 66)
  .attr("fill", t.elevatedBg).attr("rx", 4).attr("opacity", 0.92);
g.append("text")
  .attr("x", ax0 + 10).attr("y", ay0 + 26)
  .attr("fill", t.ink).style("font-size", "16px")
  .text(`y = ${slope.toFixed(4)}x ${eqSign} ${eqAbsInt}`);
g.append("text")
  .attr("x", ax0 + 10).attr("y", ay0 + 50)
  .attr("fill", t.ink).style("font-size", "16px")
  .text(`R² = ${r2.toFixed(4)}`);

// --- Legend (lower-right, clear of data) ---
const lx = iw - 250, ly = ih - 124;
const legendItems = [
  { type: "dot", color: t.palette[0], label: "Calibration standards" },
  { type: "line", color: t.palette[2], label: "Linear fit" },
  { type: "band", color: t.palette[2], label: "95% prediction interval" },
  ...(unknown ? [{ type: "dot", color: t.palette[4], label: "Unknown sample" }] : []),
];

g.append("rect")
  .attr("x", lx - 10).attr("y", ly - 10)
  .attr("width", 264).attr("height", legendItems.length * 28 + 16)
  .attr("fill", t.elevatedBg).attr("rx", 4).attr("opacity", 0.85);

legendItems.forEach((item, i) => {
  const iy = ly + i * 28;
  if (item.type === "dot") {
    g.append("circle")
      .attr("cx", lx + 10).attr("cy", iy + 6).attr("r", 6)
      .attr("fill", item.color).attr("stroke", t.pageBg).attr("stroke-width", 2);
  } else if (item.type === "line") {
    g.append("line")
      .attr("x1", lx).attr("y1", iy + 6)
      .attr("x2", lx + 20).attr("y2", iy + 6)
      .attr("stroke", item.color).attr("stroke-width", 2.5);
  } else {
    // Band swatch: elevated opacity + outline stroke for dark-theme readability
    g.append("rect")
      .attr("x", lx).attr("y", iy)
      .attr("width", 20).attr("height", 12)
      .attr("fill", item.color).attr("opacity", 0.5);
    g.append("rect")
      .attr("x", lx).attr("y", iy)
      .attr("width", 20).attr("height", 12)
      .attr("fill", "none")
      .attr("stroke", item.color).attr("stroke-width", 1).attr("opacity", 0.85);
  }
  g.append("text")
    .attr("x", lx + 28).attr("y", iy + 11)
    .attr("fill", t.inkSoft).style("font-size", "14px")
    .text(item.label);
});

// --- Title ---
svg.append("text")
  .attr("x", width / 2).attr("y", 48)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px").style("font-weight", "600")
  .text("calibration-beer-lambert · javascript · d3 · anyplot.ai");
