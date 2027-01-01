// anyplot.ai
// line-growth-percentile: Pediatric Growth Chart with Percentile Curves
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 90, right: 112, bottom: 72, left: 82 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Imprint blue (#4467A3, position 3): boys' growth-chart convention for the WHO reference bands
const BAND_COL = "#4467A3";

// Columns: set these to your data's column names
const AGE = "Age (months)";  // role: age_months
const MEASUREMENT = "Weight (kg)";  // role: measurement
const PERCENTILES = ["P3", "P10", "P25", "P50", "P75", "P90", "P97"];  // role: percentile_
const PATIENT_AGE = "Visit age (months)";  // role: patient_age
const PATIENT_VALUE = "Patient weight (kg)";  // role: patient_value

// Data: replace this block with your own records, one object per row.
// WHO weight-for-age reference for boys (approximate) with a patient's well-child visits;
// the patient columns are null at ages without a visit.
const data = (() => {
  const ages = d3.range(0, 37);
  // Standard-normal z of each percentile, in the order of PERCENTILES
  const z = [-1.881, -1.282, -0.674, 0, 0.674, 1.282, 1.881];
  // Median: fast early gain that levels off, then steady growth (kg)
  const median = (m) => 3.3 + 4.0 * (1 - Math.exp(-m / 3)) + 0.195 * m;
  // Relative spread: widest at birth, narrowing in infancy, widening slowly after
  const spread = (m) => 0.108 + 0.036 * Math.exp(-m / 2.5) + 0.0004 * m;
  // A boy tracking a little above the median, with a slight dip at 18 months
  const visits = { 0: 3.6, 6: 8.2, 12: 10.3, 18: 11.4, 24: 12.4, 30: 13.3, 36: 14.2 };
  return ages.map((age) => ({
    [AGE]: age,
    ...Object.fromEntries(PERCENTILES.map((p, j) => [p, +(median(age) * Math.exp(z[j] * spread(age))).toFixed(2)])),
    [PATIENT_AGE]: age in visits ? age : null,
    [PATIENT_VALUE]: age in visits ? visits[age] : null,
  }));
})();

// Plot: reads only data and the constants above
const rows = data.filter((d) => Number.isFinite(d[AGE]));
const patient = rows.filter((d) => Number.isFinite(d[PATIENT_AGE]) && Number.isFinite(d[PATIENT_VALUE]));
const ages = rows.map((d) => d[AGE]);
const x = d3.scaleLinear().domain(d3.extent(ages)).range([0, iw]);
const y = d3.scaleLinear().domain([2, 20]).range([ih, 0]);
// Blue on the dark page needs more opacity for the bands and curves to separate
const boost = window.ANYPLOT_THEME === "dark" ? 0.12 : 0;

// SVG
const svg = d3.select("#container").append("svg")
  .attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// Filled bands between adjacent percentiles: darker at the extremes, lighter near the median
const mid = (PERCENTILES.length - 1) / 2;
const median = PERCENTILES[Math.floor(PERCENTILES.length / 2)];
PERCENTILES.slice(0, -1).forEach((lo, i) => {
  const hi = PERCENTILES[i + 1];
  const opacity = 0.10 + boost + (Math.abs(i + 0.5 - mid) - 0.5) * 0.09;
  const areaFn = d3.area()
    .defined((d) => Number.isFinite(d[lo]) && Number.isFinite(d[hi]))
    .x((d) => x(d[AGE]))
    .y0((d) => y(d[lo]))
    .y1((d) => y(d[hi]))
    .curve(d3.curveCatmullRom.alpha(0.5));
  g.append("path").datum(rows)
    .attr("d", areaFn)
    .attr("fill", BAND_COL)
    .attr("opacity", opacity);
});

// Y gridlines
g.selectAll(".ygrid").data(y.ticks(10)).join("line")
  .attr("class", "ygrid")
  .attr("x1", 0).attr("x2", iw)
  .attr("y1", (d) => y(d)).attr("y2", (d) => y(d))
  .attr("stroke", t.grid).attr("stroke-width", 1);

// Percentile curves; the median is emphasized with a thicker, more opaque stroke
for (const p of PERCENTILES) {
  const isMed = p === median;
  const lineFn = d3.line()
    .defined((d) => Number.isFinite(d[p]))
    .x((d) => x(d[AGE]))
    .y((d) => y(d[p]))
    .curve(d3.curveCatmullRom.alpha(0.5));
  g.append("path").datum(rows)
    .attr("d", lineFn)
    .attr("fill", "none")
    .attr("stroke", BAND_COL)
    .attr("stroke-width", isMed ? 2.5 : 1)
    .attr("opacity", isMed ? 0.9 : 0.55 + boost);
}

// Percentile labels on the right margin, beside the end of each curve
for (const p of PERCENTILES) {
  const lastRef = rows.findLast((d) => Number.isFinite(d[p]));
  const isMed = p === median;
  svg.append("text")
    .attr("x", margin.left + iw + 8)
    .attr("y", margin.top + y(lastRef[p]) + 4)
    .attr("fill", isMed ? t.ink : t.inkSoft)
    .style("font-size", isMed ? "14px" : "13px")
    .style("font-weight", isMed ? "700" : "400")
    .text(p);
}

// Patient data: line + dots (Imprint green #009E73, position 1, contrasts with the blue bands)
const patLineFn = d3.line()
  .x((d) => x(d[PATIENT_AGE]))
  .y((d) => y(d[PATIENT_VALUE]))
  .curve(d3.curveCatmullRom.alpha(0.5));
g.append("path").datum(patient)
  .attr("d", patLineFn)
  .attr("fill", "none")
  .attr("stroke", t.palette[0])
  .attr("stroke-width", 2.5);

g.selectAll(".pdot").data(patient).join("circle")
  .attr("class", "pdot")
  .attr("cx", (d) => x(d[PATIENT_AGE]))
  .attr("cy", (d) => y(d[PATIENT_VALUE]))
  .attr("r", 5.5)
  .attr("fill", t.palette[0])
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 1.5);

// Axes
const xAxisG = g.append("g")
  .attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(x).tickValues(ages.filter((a) => a % 3 === 0)).tickFormat(d3.format("d")));
const yAxisG = g.append("g")
  .call(d3.axisLeft(y).ticks(10));
for (const ax of [xAxisG, yAxisG]) {
  ax.selectAll("text").attr("fill", t.inkSoft).style("font-size", "13px");
  ax.selectAll("line").attr("stroke", t.grid);
  ax.select(".domain").attr("stroke", t.inkSoft);
}

// Axis labels
g.append("text")
  .attr("x", iw / 2).attr("y", ih + 54)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "15px")
  .text(AGE);

g.append("text")
  .attr("transform", "rotate(-90)")
  .attr("x", -ih / 2).attr("y", -64)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "15px")
  .text(MEASUREMENT);

// Legend
// Sits between the 18 kg and 20 kg gridlines, clear of both
const lx = iw - 270;
const ly = y(19.6);

g.append("line")
  .attr("x1", lx).attr("y1", ly + 7)
  .attr("x2", lx + 26).attr("y2", ly + 7)
  .attr("stroke", t.palette[0]).attr("stroke-width", 2.5);
g.append("circle")
  .attr("cx", lx + 13).attr("cy", ly + 7).attr("r", 4.5)
  .attr("fill", t.palette[0]).attr("stroke", t.pageBg).attr("stroke-width", 1.5);
g.append("text")
  .attr("x", lx + 34).attr("y", ly + 12)
  .attr("fill", t.ink).style("font-size", "13px")
  .text("Patient trajectory");

g.append("rect")
  .attr("x", lx).attr("y", ly + 26).attr("width", 26).attr("height", 14)
  .attr("fill", BAND_COL).attr("opacity", 0.22);
g.append("line")
  .attr("x1", lx).attr("y1", ly + 33)
  .attr("x2", lx + 26).attr("y2", ly + 33)
  .attr("stroke", BAND_COL).attr("stroke-width", 2.0).attr("opacity", 0.85);
g.append("text")
  .attr("x", lx + 34).attr("y", ly + 38)
  .attr("fill", t.ink).style("font-size", "13px")
  .text("WHO-style reference bands");

// Title (scaled for length)
const titleStr = "Boys Weight-for-Age · line-growth-percentile · javascript · d3 · anyplot.ai";
const titlePx = Math.max(16, Math.round(22 * 67 / titleStr.length));
svg.append("text")
  .attr("x", width / 2).attr("y", 46)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", `${titlePx}px`)
  .style("font-weight", "600")
  .text(titleStr);

// Subtitle
svg.append("text")
  .attr("x", width / 2).attr("y", 68)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "13px")
  .text("WHO-style growth curves (synthetic) · Boys 0–36 months");

// Tooltip: hovering the plot area reads the nearest month's reference curves and any visit
const tip = d3.select("#container").style("position", "relative").append("div")
  .style("position", "absolute").style("pointer-events", "none").style("display", "none")
  .style("background", t.pageBg).style("color", t.ink).style("border", `1px solid ${t.grid}`)
  .style("padding", "6px 8px").style("font-size", "13px").style("line-height", "1.4");
svg.append("rect")
  .attr("x", margin.left).attr("y", margin.top).attr("width", iw).attr("height", ih)
  .attr("fill", "none").attr("pointer-events", "all")
  .on("pointermove", (event) => {
    const [px] = d3.pointer(event, g.node());
    const row = rows[d3.bisector((d) => d[AGE]).center(rows, x.invert(px))];
    const visit = Number.isFinite(row[PATIENT_VALUE]) ? `<br>Patient: ${row[PATIENT_VALUE].toFixed(1)} kg` : "";
    const [cx, cy] = d3.pointer(event, svg.node());
    tip.style("display", "block").style("left", `${cx + 14}px`).style("top", `${cy + 14}px`)
      .html(`<b>${row[AGE]} months</b><br>${PERCENTILES.map((p) => `${p}: ${row[p].toFixed(1)} kg`).join("<br>")}${visit}`);
  })
  .on("pointerleave", () => tip.style("display", "none"));
