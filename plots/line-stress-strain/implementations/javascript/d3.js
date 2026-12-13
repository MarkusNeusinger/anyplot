// anyplot.ai
// line-stress-strain: Engineering Stress-Strain Curve
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 110, right: 70, bottom: 100, left: 110 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Constants
const OFFSET_STRAIN = 0.002; // the 0.2% offset of the yield definition (spec)
const ELASTIC_STRESS_SHARE = 0.15; // rows below this share of the peak stress are linear-elastic

// Columns: set these to your data's column names
const STRAIN = "Engineering strain (mm/mm)"; // role: strain
const STRESS = "Engineering stress (MPa)"; // role: stress_mpa

// Cubic Hermite basis on frac in [0, 1].
const hermite = (frac, p0, p1, m0, m1) => {
  const f2 = frac * frac;
  const f3 = f2 * frac;
  return (2 * f3 - 3 * f2 + 1) * p0 + (f3 - 2 * f2 + frac) * m0 + (-2 * f3 + 3 * f2) * p1 + (f3 - f2) * m1;
};

// Fritsch-Carlson monotone tangents: interpolates through every control
// point smoothly without overshooting past neighboring values, including at
// the UTS peak where the secant sign flips (tangent naturally goes to 0).
const monotoneTangents = (xs, ys) => {
  const n = xs.length;
  const secants = [];
  for (let i = 0; i < n - 1; i++) secants.push((ys[i + 1] - ys[i]) / (xs[i + 1] - xs[i]));
  const m = new Array(n);
  m[0] = secants[0];
  m[n - 1] = secants[n - 2];
  for (let i = 1; i < n - 1; i++) {
    m[i] = secants[i - 1] * secants[i] <= 0 ? 0 : (secants[i - 1] + secants[i]) / 2;
  }
  for (let i = 0; i < n - 1; i++) {
    if (secants[i] === 0) {
      m[i] = 0;
      m[i + 1] = 0;
      continue;
    }
    const a = m[i] / secants[i];
    const b = m[i + 1] / secants[i];
    const s = a * a + b * b;
    if (s > 9) {
      const tau = 3 / Math.sqrt(s);
      m[i] = tau * a * secants[i];
      m[i + 1] = tau * b * secants[i];
    }
  }
  return m;
};

// Data: Al 6061-T6 tensile coupon, idealized. Control points trace the classic
// shape (linear-elastic rise, knee, strain hardening to UTS, necking to
// fracture); a monotone Hermite spline through them gives the sampled test record.
const controlStrains = [0, 0.0025, 0.004, 0.006, 0.01, 0.02, 0.04, 0.07, 0.09, 0.105, 0.12, 0.13, 0.14];
const controlStresses = [0, 172.25, 232, 271, 289, 299, 305, 308.5, 310, 304, 291, 277, 262];
const controlTangents = monotoneTangents(controlStrains, controlStresses);
const stressAt = (strain) => {
  let i = 0;
  while (i < controlStrains.length - 2 && strain > controlStrains[i + 1]) i++;
  const span = controlStrains[i + 1] - controlStrains[i];
  const frac = (strain - controlStrains[i]) / span;
  return hermite(frac, controlStresses[i], controlStresses[i + 1], controlTangents[i] * span, controlTangents[i + 1] * span);
};
const sampleCount = 260;
const sampleStrains = d3
  .range(sampleCount)
  .map((i) => controlStrains[controlStrains.length - 1] * Math.pow(i / (sampleCount - 1), 2.2));
const data = Array.from(new Set([...sampleStrains, ...controlStrains]))
  .sort((a, b) => a - b)
  .map((strain) => ({ [STRAIN]: strain, [STRESS]: stressAt(strain) }));

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[STRAIN] != null && d[STRESS] != null).sort((a, b) => a[STRAIN] - b[STRAIN]);
const strainMax = d3.max(rows, (d) => d[STRAIN]);
const utsRow = rows.reduce((best, d) => (d[STRESS] > best[STRESS] ? d : best), rows[0]);
const fractureRow = rows[rows.length - 1];

// Elastic modulus: least-squares slope through the origin over the linear-elastic rows
const elasticRows = rows.filter((d) => d[STRESS] > 0 && d[STRESS] <= ELASTIC_STRESS_SHARE * utsRow[STRESS]);
const fitRows = elasticRows.length ? elasticRows : rows.slice(1, 2);
const modulus = d3.sum(fitRows, (d) => d[STRAIN] * d[STRESS]) / d3.sum(fitRows, (d) => d[STRAIN] * d[STRAIN]);

// 0.2% offset method: first row after the peak-free elastic part where the curve falls to the offset line
const offsetStress = (strain) => modulus * (strain - OFFSET_STRAIN);
const crossIndex = rows.findIndex((d, i) => i > 0 && d[STRESS] - offsetStress(d[STRAIN]) <= 0 && d[STRAIN] > OFFSET_STRAIN);
const crossRows = crossIndex > 0 ? [rows[crossIndex - 1], rows[crossIndex]] : [rows[0], utsRow];
const gap = crossRows.map((d) => d[STRESS] - offsetStress(d[STRAIN]));
const crossFrac = gap[0] === gap[1] ? 0 : gap[0] / (gap[0] - gap[1]);
const yieldStrain = crossRows[0][STRAIN] + crossFrac * (crossRows[1][STRAIN] - crossRows[0][STRAIN]);
const yieldStress = crossRows[0][STRESS] + crossFrac * (crossRows[1][STRESS] - crossRows[0][STRESS]);

const x = d3.scaleLinear().domain([0, strainMax * 1.08]).range([0, iw]);
const y = d3.scaleLinear().domain([0, utsRow[STRESS] * 1.18]).range([ih, 0]);

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// Axes
const xAxis = g
  .append("g")
  .attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(x).ticks(7).tickFormat(d3.format(".2f")).tickSize(0).tickPadding(12));
const yAxis = g.append("g").call(d3.axisLeft(y).ticks(6).tickFormat(d3.format("d")).tickSize(0).tickPadding(12));
for (const axis of [xAxis, yAxis]) {
  axis.selectAll("text").attr("fill", t.inkSoft).style("font-size", "15px");
  axis.select(".domain").attr("stroke", t.inkSoft);
}

// y-axis gridlines, subtle
g.append("g")
  .selectAll("line")
  .data(y.ticks(6))
  .join("line")
  .attr("x1", 0)
  .attr("x2", iw)
  .attr("y1", (d) => y(d))
  .attr("y2", (d) => y(d))
  .attr("stroke", t.grid)
  .attr("stroke-width", 1);

// Region boundaries (elastic / strain hardening / necking)
g.selectAll(".region-divider")
  .data([yieldStrain, utsRow[STRAIN]])
  .join("line")
  .attr("x1", (d) => x(d))
  .attr("x2", (d) => x(d))
  .attr("y1", y(350))
  .attr("y2", ih)
  .attr("stroke", t.grid)
  .attr("stroke-width", 1.5)
  .attr("stroke-dasharray", "3,4");

const regionLabelY = y(350) - 18; // baseline in the band above the top gridline
const regionLabels = [
  { text: "ELASTIC", at: 8, anchor: "start" },
  { text: "STRAIN HARDENING", at: x((yieldStrain + utsRow[STRAIN]) / 2), anchor: "middle" },
  { text: "NECKING", at: x((utsRow[STRAIN] + fractureRow[STRAIN]) / 2), anchor: "middle" },
];
g.selectAll(".region-label")
  .data(regionLabels)
  .join("text")
  .attr("x", (d) => d.at)
  .attr("y", regionLabelY)
  .attr("text-anchor", (d) => d.anchor)
  .attr("fill", t.inkSoft)
  .style("font-size", "15px")
  .style("letter-spacing", "0.02em")
  .text((d) => d.text);

// Elastic modulus: dotted ink tangent from the origin up to the yield stress
const modulusEnd = yieldStress / modulus;
g.append("line")
  .attr("x1", x(0))
  .attr("y1", y(0))
  .attr("x2", x(modulusEnd))
  .attr("y2", y(modulus * modulusEnd))
  .attr("stroke", t.ink)
  .attr("stroke-width", 2.5)
  .attr("stroke-linecap", "round")
  .attr("stroke-dasharray", "1,7")
  .attr("opacity", 0.8);
g.append("text")
  .attr("x", x(strainMax * 0.14))
  .attr("y", y(utsRow[STRESS] * 0.18))
  .attr("text-anchor", "start")
  .attr("fill", t.inkSoft)
  .style("font-size", "14px")
  .text(`E ≈ ${(modulus / 1000).toFixed(0)} GPa (elastic slope, dotted)`);

// 0.2% offset construction line: long dashes in a second Imprint color, parallel to the tangent
const offsetColor = t.palette[2];
g.append("line")
  .attr("x1", x(OFFSET_STRAIN))
  .attr("y1", y(0))
  .attr("x2", x(yieldStrain))
  .attr("y2", y(yieldStress))
  .attr("stroke", offsetColor)
  .attr("stroke-width", 2)
  .attr("stroke-dasharray", "12,5");
g.append("text")
  .attr("x", x(OFFSET_STRAIN) + 10)
  .attr("y", y(0) - 12)
  .attr("text-anchor", "start")
  .attr("fill", offsetColor)
  .style("font-size", "14px")
  .text("0.2% offset (dashed)");

// Stress-strain curve
const line = d3
  .line()
  .x((d) => x(d[STRAIN]))
  .y((d) => y(d[STRESS]))
  .curve(d3.curveMonotoneX);
g.append("path").datum(rows).attr("d", line).attr("fill", "none").attr("stroke", t.palette[0]).attr("stroke-width", 4);

// Critical points
const markerStyle = (selection) => selection.attr("r", 9).attr("stroke", t.pageBg).attr("stroke-width", 2.5);

g.append("circle").attr("cx", x(yieldStrain)).attr("cy", y(yieldStress)).attr("fill", t.palette[0]).call(markerStyle);
g.append("text")
  .attr("x", x(yieldStrain) - 10)
  .attr("y", y(yieldStress) - 66)
  .attr("text-anchor", "start")
  .attr("fill", t.ink)
  .style("font-size", "15px")
  .style("font-weight", "600")
  .text("Yield (0.2% offset)");
g.append("text")
  .attr("x", x(yieldStrain) - 10)
  .attr("y", y(yieldStress) - 48)
  .attr("text-anchor", "start")
  .attr("fill", t.inkSoft)
  .style("font-size", "14px")
  .text(`${Math.round(yieldStress)} MPa`);

g.append("circle").attr("cx", x(utsRow[STRAIN])).attr("cy", y(utsRow[STRESS])).attr("fill", t.palette[0]).call(markerStyle);
g.append("text")
  .attr("x", x(utsRow[STRAIN]))
  .attr("y", y(utsRow[STRESS]) - 40)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "15px")
  .style("font-weight", "600")
  .text("UTS");
g.append("text")
  .attr("x", x(utsRow[STRAIN]))
  .attr("y", y(utsRow[STRESS]) - 22)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "14px")
  .text(`${Math.round(utsRow[STRESS])} MPa`);

const fractureColor = t.palette[4]; // matte red — semantic anchor for failure
const fx = x(fractureRow[STRAIN]);
const fy = y(fractureRow[STRESS]);
const crossSize = 9;
for (const [dx, dy] of [
  [1, 1],
  [1, -1],
]) {
  g.append("line")
    .attr("x1", fx - crossSize * dx)
    .attr("y1", fy - crossSize * dy)
    .attr("x2", fx + crossSize * dx)
    .attr("y2", fy + crossSize * dy)
    .attr("stroke", fractureColor)
    .attr("stroke-width", 3);
}
g.append("text")
  .attr("x", fx - 16)
  .attr("y", fy + 28)
  .attr("text-anchor", "end")
  .attr("fill", t.ink)
  .style("font-size", "15px")
  .style("font-weight", "600")
  .text("Fracture");
g.append("text")
  .attr("x", fx - 16)
  .attr("y", fy + 46)
  .attr("text-anchor", "end")
  .attr("fill", t.inkSoft)
  .style("font-size", "14px")
  .text(`${Math.round(fractureRow[STRESS])} MPa`);

// Axis labels
g.append("text")
  .attr("x", iw / 2)
  .attr("y", ih + 60)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "17px")
  .text(STRAIN);
g.append("text")
  .attr("transform", "rotate(-90)")
  .attr("x", -ih / 2)
  .attr("y", -80)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "17px")
  .text(STRESS);

// Title
const title = "Al 6061-T6 Tensile Test · line-stress-strain · javascript · d3 · anyplot.ai";
const titleFontSize = Math.max(14, Math.round(22 * Math.min(1, 67 / title.length)));
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 52)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", `${titleFontSize}px`)
  .style("font-weight", "600")
  .text(title);
