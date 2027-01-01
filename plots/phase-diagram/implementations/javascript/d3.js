// anyplot.ai
// phase-diagram: Phase Diagram (State Space Plot)
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 120, right: 100, bottom: 80, left: 100 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Columns: set these to your data's column names
const RUN = "Initial condition"; // role: extra
const TIME = "Time, t"; // role: t
const POSITION = "Position, x"; // role: x
const VELOCITY = "Velocity, dx/dt"; // role: dx_dt

// Data: replace this block with your own records, one object per row
// Damped harmonic oscillator, dx/dt = v and dv/dt = -2*zeta*omega*v - omega^2*x,
// integrated with RK4 from three initial conditions (deterministic, no randomness).
const data = (() => {
  const OMEGA = 1.3;
  const ZETA = 0.12;
  const DT = 0.05;
  const STEPS = 440; // t = 22: exp(-zeta*omega*t) leaves about 3 % of each amplitude
  const derivative = ([x, v]) => [v, -2 * ZETA * OMEGA * v - OMEGA * OMEGA * x];
  const rk4Step = (s, dt) => {
    const k1 = derivative(s);
    const k2 = derivative([s[0] + (dt / 2) * k1[0], s[1] + (dt / 2) * k1[1]]);
    const k3 = derivative([s[0] + (dt / 2) * k2[0], s[1] + (dt / 2) * k2[1]]);
    const k4 = derivative([s[0] + dt * k3[0], s[1] + dt * k3[1]]);
    return [
      s[0] + (dt / 6) * (k1[0] + 2 * k2[0] + 2 * k3[0] + k4[0]),
      s[1] + (dt / 6) * (k1[1] + 2 * k2[1] + 2 * k3[1] + k4[1]),
    ];
  };
  const starts = [
    { x0: 2.2, v0: 0.0, label: "x₀ = 2.2, v₀ = 0.0" },
    { x0: -1.8, v0: 1.4, label: "x₀ = −1.8, v₀ = 1.4" },
    { x0: 0.6, v0: -2.0, label: "x₀ = 0.6, v₀ = −2.0" },
  ];
  const rows = [];
  for (const ic of starts) {
    let state = [ic.x0, ic.v0];
    for (let i = 0; i <= STEPS; i++) {
      rows.push({ [RUN]: ic.label, [TIME]: i * DT, [POSITION]: state[0], [VELOCITY]: state[1] });
      state = rk4Step(state, DT);
    }
  }
  return rows;
})();

// Plot: reads only data and the constants above
const runs = d3.group(data, (d) => d[RUN]);
const color = d3.scaleOrdinal().domain(Array.from(runs.keys())).range(t.palette);

// Equal span on both axes keeps the spirals geometrically true, not stretched
const maxAbs =
  d3.max(data, (d) => Math.max(Math.abs(d[POSITION]), Math.abs(d[VELOCITY]))) * 1.15;

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

const x = d3.scaleLinear().domain([-maxAbs, maxAbs]).range([0, iw]);
const v = d3.scaleLinear().domain([-maxAbs, maxAbs]).range([ih, 0]);

// Axes cross at the origin (the fixed point); the zero tick is left to the
// fixed-point ring so the marker does not cover its label
const xAxisG = g
  .append("g")
  .attr("transform", `translate(0,${v(0)})`)
  .call(d3.axisBottom(x).tickValues(x.ticks(8).filter((d) => d !== 0)));
const yAxisG = g
  .append("g")
  .attr("transform", `translate(${x(0)},0)`)
  .call(d3.axisLeft(v).tickValues(v.ticks(8).filter((d) => d !== 0)));
for (const ax of [xAxisG, yAxisG]) {
  // Page-colored halo keeps tick labels legible over the dense spiral strokes
  ax.selectAll("text")
    .attr("fill", t.inkSoft)
    .style("font-size", "14px")
    .style("paint-order", "stroke")
    .style("stroke", t.pageBg)
    .style("stroke-width", "5px")
    .style("stroke-linejoin", "round");
  ax.selectAll("line").attr("stroke", t.grid);
  ax.select(".domain").attr("stroke", t.inkSoft);
}

// Trajectories: each step is its own butt-capped segment whose opacity ramps
// with elapsed time; triangular arrowheads show the direction of flow
const arrowTriangle = d3.symbol().type(d3.symbolTriangle).size(240)();
for (const [name, rows] of runs) {
  const n = rows.length;
  for (let i = 0; i < n - 1; i++) {
    g.append("line")
      .attr("x1", x(rows[i][POSITION]))
      .attr("y1", v(rows[i][VELOCITY]))
      .attr("x2", x(rows[i + 1][POSITION]))
      .attr("y2", v(rows[i + 1][VELOCITY]))
      .attr("stroke", color(name))
      .attr("stroke-width", 4)
      .attr("stroke-linecap", "butt")
      .attr("opacity", 0.45 + 0.55 * (i / Math.max(1, n - 2)))
      .append("title")
      .text(
        `${name}\nt = ${d3.format(".2f")(rows[i][TIME])}\nx = ${d3.format(".2f")(rows[i][POSITION])}, dx/dt = ${d3.format(".2f")(rows[i][VELOCITY])}`,
      );
  }

  // Arrows stay on the first two turns (period about 4.9), at fixed times
  for (const tArrow of [3.1, 6.6, 9.6]) {
    const found = rows.findIndex((r) => r[TIME] >= tArrow - 1e-9);
    const i = Math.min(n - 2, Math.max(1, found < 0 ? n - 2 : found));
    const dx = x(rows[i + 1][POSITION]) - x(rows[i - 1][POSITION]);
    const dy = v(rows[i + 1][VELOCITY]) - v(rows[i - 1][VELOCITY]);
    const angle = (Math.atan2(dy, dx) * 180) / Math.PI + 90;
    g.append("path")
      .attr("d", arrowTriangle)
      .attr("transform", `translate(${x(rows[i][POSITION])},${v(rows[i][VELOCITY])}) rotate(${angle})`)
      .attr("fill", color(name));
  }
}

// Axes above the trajectories so the page-colored halo keeps tick labels clear
xAxisG.raise();
yAxisG.raise();

// Fixed point marker (stable equilibrium at the origin)
g.append("circle")
  .attr("cx", x(0))
  .attr("cy", v(0))
  .attr("r", 16)
  .attr("fill", t.pageBg)
  .attr("stroke", t.ink)
  .attr("stroke-width", 3);

// Legend (initial conditions)
const legendX = iw - 260;
Array.from(runs.keys()).forEach((name, i) => {
  const ly = 10 + i * 34;
  g.append("line")
    .attr("x1", legendX)
    .attr("x2", legendX + 36)
    .attr("y1", ly)
    .attr("y2", ly)
    .attr("stroke", color(name))
    .attr("stroke-width", 5)
    .attr("stroke-linecap", "round");
  g.append("text")
    .attr("x", legendX + 46)
    .attr("y", ly + 5)
    .attr("fill", t.inkSoft)
    .style("font-size", "14px")
    .text(name);
});

// Legend note: the opacity ramp encodes elapsed time
const timeGradient = svg
  .append("defs")
  .append("linearGradient")
  .attr("id", "time-ramp")
  .attr("x1", "0%")
  .attr("x2", "100%");
timeGradient.append("stop").attr("offset", "0%").attr("stop-color", t.inkSoft).attr("stop-opacity", 0.45);
timeGradient.append("stop").attr("offset", "100%").attr("stop-color", t.inkSoft).attr("stop-opacity", 1);
const noteY = 10 + runs.size * 34;
g.append("rect")
  .attr("x", legendX)
  .attr("y", noteY - 5)
  .attr("width", 36)
  .attr("height", 10)
  .attr("fill", "url(#time-ramp)");
g.append("text")
  .attr("x", legendX + 46)
  .attr("y", noteY + 5)
  .attr("fill", t.inkSoft)
  .style("font-size", "14px")
  .text("faded → solid: time");

// Legend row: the equilibrium ring, same style as the marker at the origin
const eqY = noteY + 34;
g.append("circle")
  .attr("cx", legendX + 18)
  .attr("cy", eqY)
  .attr("r", 7)
  .attr("fill", t.pageBg)
  .attr("stroke", t.ink)
  .attr("stroke-width", 3);
g.append("text")
  .attr("x", legendX + 46)
  .attr("y", eqY + 5)
  .attr("fill", t.inkSoft)
  .style("font-size", "14px")
  .text("Equilibrium");

// Axis labels
svg
  .append("text")
  .attr("x", margin.left + iw / 2)
  .attr("y", height - 24)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text(POSITION);

svg
  .append("text")
  .attr("transform", `translate(28,${margin.top + ih / 2}) rotate(-90)`)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text(VELOCITY);

// Title
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 44)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text("phase-diagram · javascript · d3 · anyplot.ai");
