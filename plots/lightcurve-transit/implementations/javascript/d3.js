// anyplot.ai
// lightcurve-transit: Astronomical Light Curve
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 80, right: 80, bottom: 100, left: 120 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;
// Deterministic LCG (seed 42) — browser has no seeded RNG
let _seed = 42;
function lcg() {
  _seed = ((_seed * 1664525) + 1013904223) >>> 0;
  return _seed / 0x100000000;
}
function randn() {
  return Math.sqrt(-2 * Math.log(lcg() + 1e-10)) * Math.cos(2 * Math.PI * lcg());
}

// Transit model: trapezoidal with limb-darkening curvature
function transitFlux(phase) {
  const phi = Math.abs(phase - 0.5);
  const halfDur = 0.065;
  if (phi > halfDur) return 1.0;
  const u = phi / halfDur;
  const depthHere = 0.011 * (1 - 0.15 * u * u);
  const ingressZone = 0.25;
  if (u > 1 - ingressZone) {
    const s = (1 - u) / ingressZone;
    return 1.0 - depthHere * s * s * (3 - 2 * s);
  }
  return 1.0 - depthHere;
}

// Columns: set these to your data's column names
const TIME = "Time (days)";  // role: time
const PERIOD = "Orbital period (days)";  // role: period
const FLUX = "Relative flux";  // role: flux
const FLUX_ERR = "Flux error";  // role: flux_err
const MODEL_FLUX = "Model flux";  // role: model_flux

// Data: replace this block with your own records, one object per row
const data = Array.from({ length: 450 }, (_, i) => {
  const period = 3.5;
  const phase = i / 450;
  const model = transitFlux(phase);
  const fluxErr = 0.0025 + lcg() * 0.0010;
  return {
    [TIME]: phase * period,
    [PERIOD]: period,
    [FLUX]: model + randn() * 0.0030,
    [FLUX_ERR]: fluxErr,
    [MODEL_FLUX]: model,
  };
});

// Plot: reads only data and the constants above
// Phase-fold each observation onto 0–1 (the model curve is the data's own model column)
const obs = data
  .filter((d) => d[TIME] != null && d[PERIOD] != null && d[FLUX] != null && d[MODEL_FLUX] != null)
  .map((d) => ({
    phase: ((d[TIME] % d[PERIOD]) + d[PERIOD]) % d[PERIOD] / d[PERIOD],
    flux: d[FLUX],
    fluxErr: d[FLUX_ERR],
    model: d[MODEL_FLUX],
  }))
  .sort((a, b) => a.phase - b.phase);

// Transit window read off the model column
const baseline = d3.max(obs, (d) => d.model) ?? d3.median(obs, (d) => d.flux) ?? 1;
const inTransit = obs.filter((d) => d.model < baseline);
const [phaseIn, phaseOut] = inTransit.length ? d3.extent(inTransit, (d) => d.phase) : [0.5, 0.5];
const tc = (phaseIn + phaseOut) / 2;
const halfDur = (phaseOut - phaseIn) / 2;

// ±1σ band from the typical photometric error
const sigma1 = d3.mean(obs, (d) => d.fluxErr);
const modelCurve = obs.map((d) => ({ phase: d.phase, flux: d.model, lo: d.model - sigma1, hi: d.model + sigma1 }));

// SVG
const svg = d3.select("#container").append("svg")
  .attr("width", width).attr("height", height);

// Clip-path: keep data elements inside axes bounds — idiomatic D3 pattern
svg.append("defs").append("clipPath")
  .attr("id", "plot-area")
  .append("rect")
  .attr("x", 0).attr("y", 0).attr("width", iw).attr("height", ih);

const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// Scales — y domain spans every error bar (flux ± error), so nothing is clipped
const yLo = d3.min(obs, (d) => d.flux - d.fluxErr);
const yHi = d3.max(obs, (d) => d.flux + d.fluxErr);
const xScale = d3.scaleLinear().domain([0, 1]).range([0, iw]);
const yScale = d3.scaleLinear().domain([yLo, yHi]).nice().range([ih, 0]);

// Transit window background — visual storytelling: highlight the ingress/egress window
g.append("rect")
  .attr("x", xScale(tc - halfDur))
  .attr("y", 0)
  .attr("width", xScale(tc + halfDur) - xScale(tc - halfDur))
  .attr("height", ih)
  .attr("fill", t.palette[1])
  .attr("opacity", 0.07);

// Dashed vertical at transit midpoint — marks the deepest-flux moment
g.append("line")
  .attr("x1", xScale(tc)).attr("x2", xScale(tc))
  .attr("y1", 0).attr("y2", ih)
  .attr("stroke", t.palette[1])
  .attr("stroke-width", 1.2)
  .attr("stroke-dasharray", "5,4")
  .attr("opacity", 0.6);

// Horizontal grid lines (y-axis only, subtle)
yScale.ticks(6).forEach((tick) => {
  g.append("line")
    .attr("x1", 0).attr("x2", iw)
    .attr("y1", yScale(tick)).attr("y2", yScale(tick))
    .attr("stroke", t.grid).attr("stroke-width", 1);
});

// Clipped group: all data elements stay inside the axes frame
const clipG = g.append("g").attr("clip-path", "url(#plot-area)");

// ±1σ confidence band around model — d3.area() showcases D3's area generator
const bandGen = d3.area()
  .x((d) => xScale(d.phase))
  .y0((d) => yScale(d.lo))
  .y1((d) => yScale(d.hi))
  .curve(d3.curveMonotoneX);

clipG.append("path")
  .datum(modelCurve)
  .attr("fill", t.palette[1])
  .attr("opacity", 0.18)
  .attr("d", bandGen);

// Error bars — drawn below points; stroke-width 1.3 for legibility in transit region
clipG.append("g")
  .selectAll("line")
  .data(obs)
  .join("line")
  .attr("x1", (d) => xScale(d.phase))
  .attr("x2", (d) => xScale(d.phase))
  .attr("y1", (d) => yScale(d.flux - d.fluxErr))
  .attr("y2", (d) => yScale(d.flux + d.fluxErr))
  .attr("stroke", t.palette[0])
  .attr("stroke-width", 1.3)
  .attr("opacity", 0.45);

// Data points — Imprint palette[0] (#009E73) as first series
clipG.append("g")
  .selectAll("circle")
  .data(obs)
  .join("circle")
  .attr("cx", (d) => xScale(d.phase))
  .attr("cy", (d) => yScale(d.flux))
  .attr("r", 2.5)
  .attr("fill", t.palette[0])
  .attr("opacity", 0.80);

// Transit model line — Imprint palette[1] (#C475FD)
const lineGen = d3.line()
  .x((d) => xScale(d.phase))
  .y((d) => yScale(d.flux))
  .curve(d3.curveMonotoneX);
clipG.append("path")
  .datum(modelCurve)
  .attr("fill", "none")
  .attr("stroke", t.palette[1])
  .attr("stroke-width", 2.5)
  .attr("d", lineGen);

// Axes
const xAxis = d3.axisBottom(xScale).ticks(5).tickFormat(d3.format(".1f"));
const yAxis = d3.axisLeft(yScale).ticks(6).tickFormat(d3.format(".3f"));

const gx = g.append("g").attr("transform", `translate(0,${ih})`).call(xAxis);
const gy = g.append("g").call(yAxis);

for (const ax of [gx, gy]) {
  ax.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
  ax.selectAll("line").attr("stroke", t.grid);
  ax.select(".domain").attr("stroke", t.inkSoft);
}

// Axis labels
g.append("text")
  .attr("x", iw / 2).attr("y", ih + 68)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink).style("font-size", "16px")
  .text("Orbital Phase");

g.append("text")
  .attr("transform", "rotate(-90)")
  .attr("x", -(ih / 2)).attr("y", -88)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink).style("font-size", "16px")
  .text(FLUX);

// Legend
const lx = iw - 220, ly = 30;

// Backing panel keeps legend text clear of the error bars behind it
g.append("rect")
  .attr("x", lx - 24).attr("y", ly - 22)
  .attr("width", 220).attr("height", 74)
  .attr("rx", 6)
  .attr("fill", t.elevatedBg).attr("stroke", t.grid).attr("stroke-width", 1);

// Transit model: confidence band swatch + line
g.append("rect")
  .attr("x", lx - 10).attr("y", ly - 5)
  .attr("width", 20).attr("height", 10)
  .attr("fill", t.palette[1]).attr("opacity", 0.18);
g.append("line")
  .attr("x1", lx - 10).attr("x2", lx + 10)
  .attr("y1", ly).attr("y2", ly)
  .attr("stroke", t.palette[1]).attr("stroke-width", 2.5);
g.append("text")
  .attr("x", lx + 16).attr("y", ly + 5)
  .attr("fill", t.inkSoft).style("font-size", "14px")
  .text("Transit Model (±1σ)");

// Observations
g.append("circle")
  .attr("cx", lx).attr("cy", ly + 30)
  .attr("r", 5)
  .attr("fill", t.palette[0]).attr("opacity", 0.80);
g.append("text")
  .attr("x", lx + 16).attr("y", ly + 35)
  .attr("fill", t.inkSoft).style("font-size", "14px")
  .text("Observations");

// Title
svg.append("text")
  .attr("x", width / 2).attr("y", 50)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px").style("font-weight", "600")
  .text("lightcurve-transit · javascript · d3 · anyplot.ai");
