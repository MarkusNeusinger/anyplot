// anyplot.ai
// spectrum-nmr: NMR Spectrum (Nuclear Magnetic Resonance)
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

const margin = { top: 100, right: 80, bottom: 95, left: 90 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Ethanol ¹H NMR at 300 MHz — Lorentzian line shapes
// J-coupling ~7 Hz → Δppm = 7/300 ≈ 0.0233 ppm
const J = 7 / 300;
const gamma = 0.005; // Lorentzian HWHM in ppm

function lorentzian(x, x0, amp) {
  const d = x - x0;
  return (amp * gamma * gamma) / (d * d + gamma * gamma);
}

// Columns: set these to your data's column names
const CHEMICAL_SHIFT = "Chemical Shift (ppm)"; // role: chemical_shift
const INTENSITY = "Intensity (a.u.)"; // role: intensity

// Data: replace this block with your own records, one object per row
// [ppm_position, amplitude] for each multiplet line
const peakLines = [
  [0.0, 0.15], // TMS singlet
  [1.2 - J, 0.5], [1.2, 1.0], [1.2 + J, 0.5], // CH₃ triplet 1:2:1
  [2.6, 0.4], // OH singlet
  [3.7 - 1.5 * J, 0.22], [3.7 - 0.5 * J, 0.66], // CH₂ quartet 1:3:3:1
  [3.7 + 0.5 * J, 0.66], [3.7 + 1.5 * J, 0.22],
];
const data = Array.from({ length: 4000 }, (_, i) => {
  const ppm = -0.5 + (5.7 * i) / 3999;
  // Deterministic micro-noise for realism; amplitude << peak heights
  let intensity = 0.002 * Math.sin(ppm * 127.3) * Math.sin(ppm * 43.7 + 0.5);
  for (const [pos, amp] of peakLines) intensity += lorentzian(ppm, pos, amp);
  return { [CHEMICAL_SHIFT]: ppm, [INTENSITY]: intensity };
});

// Plot: reads only data and the constants above
const svg = d3.select("#container")
  .append("svg").attr("width", width).attr("height", height);

const g = svg.append("g")
  .attr("transform", `translate(${margin.left},${margin.top})`);

// Scales — x reversed per NMR convention (high ppm on the left)
const [ppmMin, ppmMax] = d3.extent(data, (d) => d[CHEMICAL_SHIFT]);
const maxInt = d3.max(data, (d) => d[INTENSITY]);
const x = d3.scaleLinear().domain([ppmMax, ppmMin]).range([0, iw]);
const y = d3.scaleLinear().domain([-0.04 * maxInt, maxInt * 1.18]).range([ih, 0]);
const yTicks = d3.ticks(0, maxInt, 5); // round values, so each printed label is exactly where its tick sits

// Horizontal gridlines
g.selectAll("line.grid").data(yTicks.filter((v) => v > 0)).join("line")
  .attr("class", "grid")
  .attr("x1", 0).attr("x2", iw)
  .attr("y1", (v) => y(v)).attr("y2", (v) => y(v))
  .attr("stroke", t.grid).attr("stroke-width", 0.8);

// Baseline reference (dashed)
g.append("line")
  .attr("x1", 0).attr("x2", iw)
  .attr("y1", y(0)).attr("y2", y(0))
  .attr("stroke", t.inkSoft)
  .attr("stroke-width", 1)
  .attr("stroke-dasharray", "5,4")
  .attr("opacity", 0.35);

// Spectrum line
const line = d3.line()
  .x((d) => x(d[CHEMICAL_SHIFT]))
  .y((d) => y(d[INTENSITY]))
  .defined((d) => d[CHEMICAL_SHIFT] != null && d[INTENSITY] != null);

g.append("path")
  .datum(data)
  .attr("fill", "none")
  .attr("stroke", t.palette[0])
  .attr("stroke-width", 1.8)
  .attr("d", line);

// Axes
const xAxis = g.append("g")
  .attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(x).ticks(11).tickSize(6));

const yAxis = g.append("g")
  .call(d3.axisLeft(y).tickValues(yTicks).tickFormat(d3.format(".1f")).tickSize(6));

for (const ax of [xAxis, yAxis]) {
  ax.selectAll("text").attr("fill", t.inkSoft).style("font-size", "15px");
  ax.selectAll("line").attr("stroke", t.inkSoft);
  ax.select(".domain").attr("stroke", t.inkSoft);
}

// Axis labels
g.append("text")
  .attr("x", iw / 2).attr("y", ih + 68)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft).style("font-size", "18px")
  .text(CHEMICAL_SHIFT);

g.append("text")
  .attr("transform", "rotate(-90)")
  .attr("x", -ih / 2).attr("y", -68)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft).style("font-size", "18px")
  .text(INTENSITY);

// Peak labels: name + chemical shift value. Local maxima above 10 % of the tallest peak are
// grouped into multiplets; each label sits at the group's centre over its tallest line.
const valid = data.filter((d) => d[CHEMICAL_SHIFT] != null && d[INTENSITY] != null)
  .sort((a, b) => a[CHEMICAL_SHIFT] - b[CHEMICAL_SHIFT]);
const maxima = valid.filter((d, i) => i > 0 && i < valid.length - 1
  && d[INTENSITY] > 0.1 * maxInt
  && d[INTENSITY] > valid[i - 1][INTENSITY] && d[INTENSITY] >= valid[i + 1][INTENSITY]);
const groups = [];
for (const m of maxima) {
  const last = groups[groups.length - 1];
  if (last && m[CHEMICAL_SHIFT] - last[last.length - 1][CHEMICAL_SHIFT] < 0.04 * (ppmMax - ppmMin)) last.push(m);
  else groups.push([m]);
}
const peakNames = ["TMS", "CH₃", "OH", "CH₂"]; // functional groups of the ethanol sample, by ascending ppm
const peakLabels = groups.map((grp, i) => ({
  ppm: d3.mean(grp, (d) => d[CHEMICAL_SHIFT]),
  name: peakNames[i] ?? "",
  peakY: y(d3.max(grp, (d) => d[INTENSITY])),
}));

const labels = g.selectAll("g.peak-label").data(peakLabels).join("g").attr("class", "peak-label");

// Short tick from peak top up to label
labels.append("line")
  .attr("x1", (d) => x(d.ppm)).attr("x2", (d) => x(d.ppm))
  .attr("y1", (d) => d.peakY - 8).attr("y2", (d) => d.peakY - 22)
  .attr("stroke", t.inkSoft).attr("stroke-width", 0.8).attr("opacity", 0.5);

labels.append("text")
  .attr("x", (d) => x(d.ppm)).attr("y", (d) => d.peakY - 46)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink).style("font-size", "14px").style("font-weight", "600")
  .text((d) => d.name);

labels.append("text")
  .attr("x", (d) => x(d.ppm)).attr("y", (d) => d.peakY - 28)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft).style("font-size", "13px")
  .text((d) => d.ppm.toFixed(2) + " ppm");

// Title
svg.append("text")
  .attr("x", width / 2).attr("y", 58)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px").style("font-weight", "600")
  .text("Ethanol ¹H NMR · spectrum-nmr · javascript · d3 · anyplot.ai");
