// anyplot.ai
// energy-level-atomic: Atomic Energy Level Diagram
// Library: d3 7.9.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-08-24

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 120, right: 110, bottom: 90, left: 120 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Columns: set these to your data's column names
const LEVEL = "level"; // role: level
const ENERGY = "energy"; // role: energy
const TRANSITION_TO = "transition_to"; // role: transition_to
const WAVELENGTH = "wavelength"; // role: wavelength

// Data: hydrogen atom, E(n) = -13.606 / n^2 eV, wavelength = hc / dE (hc = 1239.84 eV*nm).
// One row per level, repeated per transition that starts at it.
const RYDBERG_EV = 13.606;
const energyOfN = (n) => -RYDBERG_EV / (n * n);
const data = [
  [1, 3],
  [2, 1],
  [3, 1],
  [4, 1],
  [3, 2],
  [4, 2],
  [5, null],
  [6, null],
].map(([n, to]) => ({
  [LEVEL]: `n = ${n}`,
  [ENERGY]: energyOfN(n),
  [TRANSITION_TO]: to == null ? null : `n = ${to}`,
  [WAVELENGTH]: to == null ? null : 1239.84 / Math.abs(energyOfN(to) - energyOfN(n)),
}));

// Plot: reads only data and the constants above
const levels = [];
for (const d of data) {
  if (d[ENERGY] != null && !levels.some((l) => l.name === d[LEVEL])) {
    levels.push({ name: d[LEVEL], energy: d[ENERGY] });
  }
}
const energyOf = new Map(levels.map((l) => [l.name, l.energy]));
const transitions = data
  .filter((d) => d[TRANSITION_TO] != null && energyOf.has(d[LEVEL]) && energyOf.has(d[TRANSITION_TO]))
  .map((d) => {
    const up = energyOf.get(d[TRANSITION_TO]) > energyOf.get(d[LEVEL]);
    return {
      from: d[LEVEL],
      to: d[TRANSITION_TO],
      // Arrows sharing a lower level (emission) or all absorptions form one group
      series: up ? "Absorption" : `Emission to ${d[TRANSITION_TO]}`,
      wavelengthNm: d[WAVELENGTH],
    };
  });

// --- SVG mount ---------------------------------------------------------------
const svg = d3
  .select("#container")
  .append("svg")
  .attr("width", width)
  .attr("height", height)
  .style("font-family", "system-ui, -apple-system, sans-serif");

const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// --- Scales -------------------------------------------------------------------
// Square-root transform on the (negative) energy axis spreads out the levels
// that converge near the ionization limit, per the spec's nonlinear-scale note.
const minEnergy = d3.min(levels, (d) => d.energy);
const y = d3.scalePow().exponent(0.5).domain([minEnergy, 0]).range([ih, 0]);

const levelLineWidth = iw * 0.75;
const arrowX = d3
  .scalePoint()
  .domain(transitions.map((_, i) => i))
  .range([50, levelLineWidth - 50])
  .padding(1);

const wavelengths = transitions.map((tr) => tr.wavelengthNm);
const [minWl, maxWl] = d3.extent(wavelengths);
// Imprint marks ramp: one domain value per stop keeps the stop positions
const color = d3
  .scaleLinear()
  .domain(t.seqMarks.map(([p]) => minWl + p * (maxWl - minWl)))
  .range(t.seqMarks.map(([, c]) => c))
  .clamp(true);

// --- Y axis (energy) -----------------------------------------------------------
const tickValues = [...levels.map((d) => d.energy), 0];
const yAxis = g
  .append("g")
  .call(
    d3
      .axisLeft(y)
      .tickValues(tickValues)
      .tickFormat((d) => (d === 0 ? "0 eV" : `${d.toFixed(2)} eV`))
      .tickSize(6)
  );
yAxis.selectAll("text").attr("fill", t.inkSoft).style("font-size", "15px");
yAxis.selectAll("line").attr("stroke", t.grid);
yAxis.select(".domain").attr("stroke", t.inkSoft);

g.append("text")
  .attr("transform", "rotate(-90)")
  .attr("x", -ih / 2)
  .attr("y", -88)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "17px")
  .text("Energy (eV)");

// --- Ionization limit reference line -------------------------------------------
g.append("line")
  .attr("x1", 0)
  .attr("x2", levelLineWidth)
  .attr("y1", y(0))
  .attr("y2", y(0))
  .attr("stroke", t.inkSoft)
  .attr("stroke-width", 2)
  .attr("stroke-dasharray", "8,6");

g.append("text")
  .attr("x", levelLineWidth + 14)
  .attr("y", y(0) + 5)
  .attr("fill", t.inkSoft)
  .style("font-size", "15px")
  .style("font-style", "italic")
  .text("Ionization limit");

// --- Energy level lines ----------------------------------------------------
g.selectAll(".level-line")
  .data(levels)
  .join("line")
  .attr("class", "level-line")
  .attr("x1", 0)
  .attr("x2", levelLineWidth)
  .attr("y1", (d) => y(d.energy))
  .attr("y2", (d) => y(d.energy))
  .attr("stroke", t.ink)
  .attr("stroke-width", 4)
  .attr("stroke-linecap", "round");

g.selectAll(".level-label")
  .data(levels)
  .join("text")
  .attr("class", "level-label")
  .attr("x", levelLineWidth + 14)
  .attr("y", (d) => y(d.energy) + 5)
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .style("font-weight", "500")
  .text((d) => d.name);

// --- Transition arrows, colored by transition wavelength -----------------------
const headLen = 14;
transitions.forEach((tr, i) => {
  const x = arrowX(i);
  const yFrom = y(energyOf.get(tr.from));
  const yTo = y(energyOf.get(tr.to));
  const dir = yTo > yFrom ? 1 : -1; // +1 = pointing down (emission), -1 = up (absorption)
  const c = tr.wavelengthNm == null ? t.inkSoft : color(tr.wavelengthNm);

  g.append("line")
    .attr("x1", x)
    .attr("y1", yFrom)
    .attr("x2", x)
    .attr("y2", yTo - dir * headLen)
    .attr("stroke", c)
    .attr("stroke-width", 3.5);

  g.append("path")
    .attr(
      "d",
      `M ${x - 7} ${yTo - dir * headLen} L ${x + 7} ${yTo - dir * headLen} L ${x} ${yTo} Z`
    )
    .attr("fill", c);

  g.append("text")
    .attr("x", x + 10)
    .attr("y", (yFrom + yTo) / 2)
    .attr("fill", t.inkSoft)
    .style("font-size", "14px")
    .text(tr.wavelengthNm == null ? "" : `${tr.wavelengthNm.toFixed(1)} nm`);
});

// --- Series group labels beneath the plot ---------------------------------------
const seriesGroups = d3.rollup(
  transitions.map((tr, i) => ({ ...tr, x: arrowX(i) })),
  (v) => d3.mean(v, (d) => d.x),
  (d) => d.series
);
for (const [series, cx] of seriesGroups) {
  g.append("text")
    .attr("x", cx)
    .attr("y", ih + 40)
    .attr("text-anchor", "middle")
    .attr("fill", t.inkSoft)
    .style("font-size", "14px")
    .style("font-style", "italic")
    .text(series);
}

// --- Direction legend ------------------------------------------------------
g.append("text")
  .attr("x", 0)
  .attr("y", 22)
  .attr("fill", t.inkSoft)
  .style("font-size", "14px")
  .text("↓ emission   ↑ absorption");

// --- Wavelength colorbar legend (vertical, in the right margin) ----------------
const barX = levelLineWidth + 150;
const barWidth = 22;
const barHeight = 300;
const barY = (ih - barHeight) / 2;

const gradientId = "wavelength-gradient";
const defs = svg.append("defs");
const gradient = defs
  .append("linearGradient")
  .attr("id", gradientId)
  .attr("x1", "0")
  .attr("x2", "0")
  .attr("y1", "0")
  .attr("y2", "1");
for (const [p, c] of t.seqMarks) {
  gradient.append("stop").attr("offset", `${p * 100}%`).attr("stop-color", c);
}

g.append("rect")
  .attr("x", barX)
  .attr("y", barY)
  .attr("width", barWidth)
  .attr("height", barHeight)
  .attr("fill", `url(#${gradientId})`)
  .attr("stroke", t.inkSoft)
  .attr("stroke-width", 1);

const wlScale = d3.scaleLinear().domain([minWl, maxWl]).range([0, barHeight]);
[minWl, (minWl + maxWl) / 2, maxWl].forEach((wl) => {
  g.append("text")
    .attr("x", barX + barWidth + 8)
    .attr("y", barY + wlScale(wl) + 5)
    .attr("fill", t.inkSoft)
    .style("font-size", "14px")
    .text(`${Math.round(wl)} nm`);
});

g.append("text")
  .attr("x", barX + barWidth / 2)
  .attr("y", barY - 14)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "14px")
  .text("Wavelength");

// --- Title ------------------------------------------------------------------
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 48)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text("energy-level-atomic · javascript · d3 · anyplot.ai");
