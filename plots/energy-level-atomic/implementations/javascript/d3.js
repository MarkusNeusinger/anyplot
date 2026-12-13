// anyplot.ai
// energy-level-atomic: Atomic Energy Level Diagram
// Library: d3 7.9.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-08-24

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 120, right: 130, bottom: 90, left: 120 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Columns: set these to your data's column names
const LEVEL = "Level"; // role: level
const ENERGY = "Energy (eV)"; // role: energy
const TRANSITION_TO = "Transition to"; // role: transition_to
const WAVELENGTH = "Wavelength (nm)"; // role: wavelength

// Data: hydrogen atom, one row per level and transition that starts at it
// E(n) = -13.606 / n^2 eV (Rydberg formula); wavelength from E = hc / lambda
const RYDBERG_EV = 13.606;
const HC_EV_NM = 1239.84;
const energyOfN = (n) => -RYDBERG_EV / (n * n);
const transitionPairs = [[1, 3], [2, 1], [3, 1], [4, 1], [3, 2], [4, 2]]; // [from n, to n]
const data = d3.range(1, 7).flatMap((n) => {
  const starts = transitionPairs.filter(([from]) => from === n);
  if (starts.length === 0) {
    return [{ [LEVEL]: `n = ${n}`, [ENERGY]: energyOfN(n), [TRANSITION_TO]: null, [WAVELENGTH]: null }];
  }
  return starts.map(([, to]) => ({
    [LEVEL]: `n = ${n}`,
    [ENERGY]: energyOfN(n),
    [TRANSITION_TO]: `n = ${to}`,
    [WAVELENGTH]: HC_EV_NM / Math.abs(energyOfN(to) - energyOfN(n)),
  }));
});

// Plot: reads only data and the constants above
// Levels: one entry per distinct level, lowest energy first
const levels = Array.from(
  d3.rollup(
    data.filter((d) => d[ENERGY] != null),
    (v) => v[0][ENERGY],
    (d) => d[LEVEL]
  ),
  ([name, energy]) => ({ name, energy })
).sort((a, b) => a.energy - b.energy);
const energyOf = new Map(levels.map((l) => [l.name, l.energy]));

// Emission runs down (to a lower level), absorption up; series name groups the arrows
const SERIES_BY_LOWER_LEVEL = { "n = 1": "Lyman series", "n = 2": "Balmer series" };
const transitions = data
  .filter((d) => d[TRANSITION_TO] != null && d[WAVELENGTH] != null)
  .filter((d) => energyOf.has(d[LEVEL]) && energyOf.has(d[TRANSITION_TO]))
  .map((d) => {
    const up = energyOf.get(d[TRANSITION_TO]) > energyOf.get(d[LEVEL]);
    const lower = up ? d[LEVEL] : d[TRANSITION_TO];
    return {
      from: d[LEVEL],
      to: d[TRANSITION_TO],
      wavelength: d[WAVELENGTH],
      series: up ? "Absorption" : SERIES_BY_LOWER_LEVEL[lower] ?? `Emission to ${lower}`,
    };
  });

const svg = d3
  .select("#container")
  .append("svg")
  .attr("width", width)
  .attr("height", height)
  .style("font-family", "system-ui, -apple-system, sans-serif");

const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// Scales: a square-root transform on the (negative) energy axis spreads out the
// levels that converge near the ionization limit (the spec's nonlinear-scale note)
const minEnergy = d3.min(levels, (d) => d.energy);
const IONIZATION_EV = 0;
const y = d3.scalePow().exponent(0.5).domain([minEnergy, IONIZATION_EV]).range([ih, 0]);

const levelLineWidth = iw * 0.78;
const arrowX = d3
  .scalePoint()
  .domain(transitions.map((_, i) => i))
  .range([50, levelLineWidth - 50])
  .padding(1);

// Arrow color: Imprint sequential marks ramp, stops placed at their positions
const [minWl, maxWl] = d3.extent(transitions, (d) => d.wavelength);
const color = d3
  .scaleLinear()
  .domain(t.seqMarks.map(([p]) => minWl + p * (maxWl - minWl)))
  .range(t.seqMarks.map(([, c]) => c))
  .clamp(true);

// Y axis (energy)
const yAxis = g.append("g").call(
  d3
    .axisLeft(y)
    .tickValues([...levels.map((d) => d.energy), IONIZATION_EV])
    .tickFormat((d) => (d === 0 ? "0" : d.toFixed(2)))
    .tickSize(6)
);
yAxis.selectAll("text").attr("fill", t.inkSoft).style("font-size", "15px");
yAxis.selectAll("line").attr("stroke", t.grid);
yAxis.select(".domain").attr("stroke", t.inkSoft);

g.append("text")
  .attr("transform", "rotate(-90)")
  .attr("x", -ih / 2)
  .attr("y", -78)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "17px")
  .text(ENERGY);

// Ionization limit reference line
g.append("line")
  .attr("x1", 0)
  .attr("x2", levelLineWidth)
  .attr("y1", y(IONIZATION_EV))
  .attr("y2", y(IONIZATION_EV))
  .attr("stroke", t.inkSoft)
  .attr("stroke-width", 2)
  .attr("stroke-dasharray", "8,6");

g.append("text")
  .attr("x", levelLineWidth + 14)
  .attr("y", y(IONIZATION_EV) + 5)
  .attr("fill", t.inkSoft)
  .style("font-size", "15px")
  .style("font-style", "italic")
  .text("Ionization limit");

// Energy level lines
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

// Transition arrows, colored by wavelength
const headLen = 14;
transitions.forEach((tr, i) => {
  const x = arrowX(i);
  const yFrom = y(energyOf.get(tr.from));
  const yTo = y(energyOf.get(tr.to));
  const dir = yTo > yFrom ? 1 : -1; // +1 = pointing down (emission), -1 = up (absorption)
  const c = color(tr.wavelength);

  g.append("line")
    .attr("x1", x)
    .attr("y1", yFrom)
    .attr("x2", x)
    .attr("y2", yTo - dir * headLen)
    .attr("stroke", c)
    .attr("stroke-width", 3.5);

  g.append("path")
    .attr("d", `M ${x - 7} ${yTo - dir * headLen} L ${x + 7} ${yTo - dir * headLen} L ${x} ${yTo} Z`)
    .attr("fill", c);

  g.append("text")
    .attr("x", x + 10)
    .attr("y", (yFrom + yTo) / 2)
    .attr("fill", t.inkSoft)
    .style("font-size", "13px")
    .text(`${tr.wavelength.toFixed(1)} nm`);
});

// Series group labels beneath the plot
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

// Direction legend
g.append("text")
  .attr("x", 0)
  .attr("y", 22)
  .attr("fill", t.inkSoft)
  .style("font-size", "13px")
  .text("↓ emission   ↑ absorption");

// Wavelength colorbar legend (vertical, right of the level labels)
const barWidth = 22;
const barHeight = 300;
const barX = levelLineWidth + 170;
const barY = (ih - barHeight) / 2;

const gradient = svg
  .append("defs")
  .append("linearGradient")
  .attr("id", "wavelength-gradient")
  .attr("x1", "0")
  .attr("x2", "0")
  .attr("y1", "0")
  .attr("y2", "1");
t.seqMarks.forEach(([p, c]) => {
  gradient.append("stop").attr("offset", `${p * 100}%`).attr("stop-color", c);
});

g.append("rect")
  .attr("x", barX)
  .attr("y", barY)
  .attr("width", barWidth)
  .attr("height", barHeight)
  .attr("fill", "url(#wavelength-gradient)")
  .attr("stroke", t.inkSoft)
  .attr("stroke-width", 1);

const wlScale = d3.scaleLinear().domain([minWl, maxWl]).range([0, barHeight]);
[minWl, (minWl + maxWl) / 2, maxWl].forEach((wl) => {
  g.append("text")
    .attr("x", barX + barWidth + 8)
    .attr("y", barY + wlScale(wl) + 5)
    .attr("fill", t.inkSoft)
    .style("font-size", "13px")
    .text(`${Math.round(wl)} nm`);
});

g.append("text")
  .attr("x", barX + barWidth / 2)
  .attr("y", barY - 14)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "14px")
  .text("Wavelength");

// Title
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 48)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text("energy-level-atomic · javascript · d3 · anyplot.ai");
