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
  const ages = [0, 3, 6, 9, 12, 15, 18, 21, 24, 27, 30, 33, 36];
  const ref = [
    [2.5, 2.9, 3.2, 3.5, 3.8, 4.1, 4.5],
    [4.4, 5.0, 5.5, 6.0, 6.5, 6.9, 7.4],
    [6.1, 6.8, 7.4, 8.0, 8.6, 9.1, 9.7],
    [7.1, 7.8, 8.5, 9.2, 9.9, 10.5, 11.2],
    [7.8, 8.6, 9.3, 10.0, 10.8, 11.5, 12.2],
    [8.2, 9.1, 9.9, 10.6, 11.5, 12.2, 13.0],
    [8.6, 9.5, 10.3, 11.1, 12.0, 12.8, 13.6],
    [9.0, 9.9, 10.8, 11.6, 12.5, 13.3, 14.2],
    [9.4, 10.3, 11.2, 12.1, 13.1, 14.0, 14.9],
    [9.7, 10.7, 11.6, 12.6, 13.6, 14.5, 15.5],
    [10.1, 11.1, 12.0, 13.1, 14.1, 15.0, 16.1],
    [10.4, 11.5, 12.4, 13.5, 14.6, 15.5, 16.6],
    [10.8, 11.9, 12.9, 14.0, 15.1, 16.1, 17.2],
  ];
  // A boy tracking about the 65th percentile, with a slight dip at 18 months
  const visits = { 0: 3.6, 6: 8.2, 12: 10.3, 18: 11.4, 24: 12.4, 30: 13.3, 36: 14.2 };
  return ages.map((age, i) => ({
    [AGE]: age,
    ...Object.fromEntries(PERCENTILES.map((p, j) => [p, ref[i][j]])),
    [PATIENT_AGE]: age in visits ? age : null,
    [PATIENT_VALUE]: age in visits ? visits[age] : null,
  }));
})();

// Plot: reads only data and the constants above
const rows = data.filter((d) => Number.isFinite(d[AGE]));
const patient = rows.filter((d) => Number.isFinite(d[PATIENT_AGE]) && Number.isFinite(d[PATIENT_VALUE]));
const ages = rows.map((d) => d[AGE]);
const x = d3.scaleLinear().domain(d3.extent(ages)).range([0, iw]);
const yTop = d3.max(rows, (d) => d3.max(PERCENTILES, (p) => d[p])) * 1.163;
const yBottom = d3.min(rows, (d) => d[PERCENTILES[0]]) * 0.8;
const y = d3.scaleLinear().domain([yBottom, yTop]).range([ih, 0]);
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
  .call(d3.axisBottom(x).tickValues(ages).tickFormat(d3.format("d")));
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
const lx = iw - 244;
const ly = 12;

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
  .text("WHO reference bands");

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
  .text("WHO Growth Standards · Boys 0–36 months");
