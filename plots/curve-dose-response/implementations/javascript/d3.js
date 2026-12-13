// anyplot.ai
// curve-dose-response: Pharmacological Dose-Response Curve
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

// Theme tokens and Imprint palette come from the harness
const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

const margin = { top: 80, right: 60, bottom: 90, left: 100 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Constants
const Z95 = 1.96; // two-sided 95 % normal quantile for the confidence band

// 4-parameter logistic model
function fourPL(conc, bottom, top, ec50, hill) {
  return bottom + (top - bottom) / (1 + Math.pow(ec50 / conc, hill));
}

// Columns: set these to your data's column names
const COMPOUND = "Compound"; // role: compound
const CONC = "Concentration"; // role: concentration
const RESPONSE = "% Inhibition"; // role: response
const SEM = "SEM (% inhibition)"; // role: response_sem

// Data: replace this block with your own records, one object per row
const data = (() => {
  const concs = [1e-9, 3e-9, 1e-8, 3e-8, 1e-7, 3e-7, 1e-6, 3e-6, 1e-5];
  const compounds = [
    { name: "AP-1043", bottom: 2, top: 97, ec50: 1e-7, hill: 1.5,
      noise: [0.8, -1.2, 1.5, -2.1, 2.3, -1.8, 0.9, -0.7, 1.1],
      sem: [1.2, 1.5, 1.8, 2.5, 3.1, 2.8, 1.9, 1.3, 1.0] },
    { name: "AP-2210", bottom: 5, top: 92, ec50: 5e-7, hill: 0.9,
      noise: [0.5, -0.9, 1.2, -1.5, 1.8, -2.0, 1.4, -0.8, 0.6],
      sem: [1.0, 1.3, 1.6, 2.2, 2.8, 3.2, 2.4, 1.7, 1.1] },
  ];
  return compounds.flatMap((c) => concs.map((conc, i) => ({
    [COMPOUND]: c.name,
    [CONC]: conc,
    [RESPONSE]: fourPL(conc, c.bottom, c.top, c.ec50, c.hill) + c.noise[i],
    [SEM]: c.sem[i],
  })));
})();

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[CONC] != null && d[CONC] > 0 && d[RESPONSE] != null);
const names = Array.from(new Set(rows.map((d) => d[COMPOUND])));
const groups = names.map((name) => rows.filter((d) => d[COMPOUND] === name).sort((a, b) => a[CONC] - b[CONC]));

// Nelder-Mead simplex minimiser for the 4PL least-squares fit
function nelderMead(f, x0, iterations = 800) {
  let simplex = [x0, ...x0.map((v, i) => x0.map((w, j) => (j === i ? w + (Math.abs(w) || 1) * 0.2 : w)))]
    .map((p) => ({ p, v: f(p) }));
  const mix = (a, b, k) => a.map((v, i) => v + k * (b[i] - v));
  for (let it = 0; it < iterations; it++) {
    simplex.sort((a, b) => a.v - b.v);
    const worst = simplex[simplex.length - 1];
    const centroid = simplex[0].p.map((_, i) => d3.mean(simplex.slice(0, -1), (s) => s.p[i]));
    const refl = mix(centroid, worst.p, -1);
    const fr = f(refl);
    if (fr < simplex[0].v) {
      const exp = mix(centroid, worst.p, -2);
      const fe = f(exp);
      simplex[simplex.length - 1] = fe < fr ? { p: exp, v: fe } : { p: refl, v: fr };
    } else if (fr < simplex[simplex.length - 2].v) {
      simplex[simplex.length - 1] = { p: refl, v: fr };
    } else {
      const con = mix(centroid, worst.p, 0.5);
      const fc = f(con);
      if (fc < worst.v) simplex[simplex.length - 1] = { p: con, v: fc };
      else simplex = simplex.map((s, i) => (i === 0 ? s : { p: mix(simplex[0].p, s.p, 0.5), v: f(mix(simplex[0].p, s.p, 0.5)) }));
    }
  }
  return simplex.sort((a, b) => a.v - b.v)[0].p;
}

// Fit each compound: parameters are bottom, top, log10(EC50), hill slope
const fits = groups.map((pts) => {
  const lo = d3.min(pts, (d) => d[RESPONSE]);
  const hi = d3.max(pts, (d) => d[RESPONSE]);
  const mid = pts.reduce((best, d) => (Math.abs(d[RESPONSE] - (lo + hi) / 2) < Math.abs(best[RESPONSE] - (lo + hi) / 2) ? d : best));
  const sse = ([bottom, top, logEc50, hill]) => hill <= 0.1 || hill > 8
    ? 1e12
    : d3.sum(pts, (d) => (d[RESPONSE] - fourPL(d[CONC], bottom, top, Math.pow(10, logEc50), hill)) ** 2);
  const [bottom, top, logEc50, hill] = nelderMead(sse, [lo, hi, Math.log10(mid[CONC]), 1]);
  // Delta-method covariance of the fit: s^2 (J'J)^-1, J = numeric Jacobian at the data points
  const params = [bottom, top, logEc50, hill];
  const model = (p, c) => fourPL(c, p[0], p[1], Math.pow(10, p[2]), p[3]);
  const grad = (c) => params.map((v, i) => {
    const h = 1e-5 * (Math.abs(v) || 1);
    const up = params.map((w, j) => (j === i ? w + h : w));
    const dn = params.map((w, j) => (j === i ? w - h : w));
    return (model(up, c) - model(dn, c)) / (2 * h);
  });
  const jtj = params.map((_, i) => params.map((_, j) => d3.sum(pts, (d) => grad(d[CONC])[i] * grad(d[CONC])[j])));
  const aug = jtj.map((row, i) => [...row, ...params.map((_, j) => (i === j ? 1 : 0))]);
  params.forEach((_, i) => {
    const piv = d3.range(i, params.length).reduce((a, b) => (Math.abs(aug[b][i]) > Math.abs(aug[a][i]) ? b : a));
    [aug[i], aug[piv]] = [aug[piv], aug[i]];
    aug[i] = aug[i].map((v) => v / aug[i][i]);
    aug.forEach((row, r) => { if (r !== i) aug[r] = row.map((v, c) => v - row[i] * aug[i][c]); });
  });
  const s2 = sse(params) / (pts.length - params.length);
  const cov = aug.map((row) => row.slice(params.length).map((v) => v * s2));
  const se = (c) => {
    const gv = grad(c);
    return Math.sqrt(Math.max(0, d3.sum(gv, (a, i) => d3.sum(gv, (b, j) => a * cov[i][j] * b))));
  };
  return { bottom, top, ec50: Math.pow(10, logEc50), hill, half: (bottom + top) / 2, se };
});

// Scales: domains come from the data
const concExtent = d3.extent(rows, (d) => d[CONC]);
const lows = rows.map((d) => d[RESPONSE] - (d[SEM] ?? 0));
const highs = rows.map((d) => d[RESPONSE] + (d[SEM] ?? 0));
const x = d3.scaleLog().domain([concExtent[0] / 3, concExtent[1] * 2]).range([0, iw]);
const y = d3.scaleLinear()
  .domain([Math.min(0, d3.min(lows)) - 8, Math.max(100, d3.max(highs)) + 12])
  .range([ih, 0]);

// Smooth fitted curves, log-spaced across the x domain
const nCurve = 200;
const [logMin, logMax] = x.domain().map(Math.log10);
const curveConcs = d3.range(nCurve).map((i) => Math.pow(10, logMin + ((logMax - logMin) * i) / (nCurve - 1)));
const curves = fits.map((f) => curveConcs.map((c) => {
  const response = fourPL(c, f.bottom, f.top, f.ec50, f.hill);
  const w = Z95 * f.se(c);
  return { conc: c, response, lower: response - w, upper: response + w };
}));

// Concentration labels in molar units
function concLabel(c) {
  const units = [[1e-12, "pM"], [1e-9, "nM"], [1e-6, "µM"], [1e-3, "mM"], [1, "M"]];
  const [scale, unit] = units.filter(([s]) => c >= s * 0.999).pop() ?? units[0];
  return `${+(c / scale).toPrecision(3)} ${unit}`;
}

// SVG
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);

svg.append("defs").append("clipPath").attr("id", "plot-clip")
  .append("rect").attr("width", iw).attr("height", ih);

const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);
const clip = g.append("g").attr("clip-path", "url(#plot-clip)");

// Gridlines
const yTicks = y.ticks(6).filter((v) => v >= 0 && v <= 100);
yTicks.forEach((yVal) => {
  g.append("line")
    .attr("x1", 0).attr("x2", iw)
    .attr("y1", y(yVal)).attr("y2", y(yVal))
    .attr("stroke", t.grid).attr("stroke-width", 1);
});

// Asymptote dashed lines at each fitted plateau
fits.forEach((f, k) => {
  [f.top, f.bottom].forEach((aVal) => {
    clip.append("line")
      .attr("x1", 0).attr("x2", iw)
      .attr("y1", y(aVal)).attr("y2", y(aVal))
      .attr("stroke", t.palette[k]).attr("stroke-dasharray", "6,9")
      .attr("stroke-width", 1.5).attr("opacity", k === 0 ? 0.4 : 0.3);
  });
});

// 95% CI band around the first compound
const areaGen = d3.area()
  .x((d) => x(d.conc)).y0((d) => y(d.lower)).y1((d) => y(d.upper))
  .curve(d3.curveCatmullRom.alpha(0.5));

clip.append("path").datum(curves[0])
  .attr("fill", t.palette[0]).attr("opacity", 0.20)
  .attr("d", areaGen);

// Fitted curves
const lineGen = d3.line().x((d) => x(d.conc)).y((d) => y(d.response))
  .curve(d3.curveCatmullRom.alpha(0.5));

curves.forEach((curve, k) => {
  clip.append("path").datum(curve)
    .attr("fill", "none").attr("stroke", t.palette[k])
    .attr("stroke-width", 3).attr("d", lineGen);
});

// EC50 reference lines meeting on the curve at the half-maximal response, with labels
fits.forEach((f, k) => {
  const opacity = k === 0 ? 0.7 : 0.6;
  g.append("line")
    .attr("x1", x(f.ec50)).attr("x2", x(f.ec50))
    .attr("y1", y(Math.min(0, f.bottom))).attr("y2", y(f.half))
    .attr("stroke", t.palette[k]).attr("stroke-dasharray", "8,5")
    .attr("stroke-width", 1.5).attr("opacity", opacity);
  g.append("line")
    .attr("x1", 0).attr("x2", x(f.ec50))
    .attr("y1", y(f.half)).attr("y2", y(f.half))
    .attr("stroke", t.palette[k]).attr("stroke-dasharray", "8,5")
    .attr("stroke-width", 1.5).attr("opacity", opacity);
  g.append("text")
    .attr("x", x(f.ec50) + 10).attr("y", y(f.half) + 26)
    .attr("fill", t.palette[k]).style("font-size", "16px").style("font-weight", "600")
    .text(`IC₅₀ = ${concLabel(f.ec50)}`);
});

// Error bars (SEM) and data points, one data join per compound
const capW = 5;
groups.forEach((pts, k) => {
  const color = t.palette[k];
  const withSem = pts.filter((d) => d[SEM] != null);
  const ebG = clip.append("g");
  ebG.selectAll("line.stem").data(withSem).join("line")
    .attr("x1", (d) => x(d[CONC])).attr("x2", (d) => x(d[CONC]))
    .attr("y1", (d) => y(d[RESPONSE] - d[SEM])).attr("y2", (d) => y(d[RESPONSE] + d[SEM]))
    .attr("stroke", color).attr("stroke-width", 1.5);
  ebG.selectAll("line.cap-top").data(withSem).join("line")
    .attr("x1", (d) => x(d[CONC]) - capW).attr("x2", (d) => x(d[CONC]) + capW)
    .attr("y1", (d) => y(d[RESPONSE] + d[SEM])).attr("y2", (d) => y(d[RESPONSE] + d[SEM]))
    .attr("stroke", color).attr("stroke-width", 1.5);
  ebG.selectAll("line.cap-bot").data(withSem).join("line")
    .attr("x1", (d) => x(d[CONC]) - capW).attr("x2", (d) => x(d[CONC]) + capW)
    .attr("y1", (d) => y(d[RESPONSE] - d[SEM])).attr("y2", (d) => y(d[RESPONSE] - d[SEM]))
    .attr("stroke", color).attr("stroke-width", 1.5);
  clip.append("g").selectAll("circle").data(pts).join("circle")
    .attr("cx", (d) => x(d[CONC])).attr("cy", (d) => y(d[RESPONSE])).attr("r", 6)
    .attr("fill", color).attr("stroke", t.pageBg).attr("stroke-width", 2);
});

// Axes: one tick per decade
const decades = d3.range(Math.ceil(logMin), Math.floor(logMax) + 1).map((e) => Math.pow(10, e));
const xAxisG = g.append("g").attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(x).tickValues(decades).tickFormat(concLabel).tickSize(6));
xAxisG.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
xAxisG.selectAll("line").attr("stroke", t.inkSoft);
xAxisG.select(".domain").attr("stroke", t.inkSoft);

const yAxisG = g.append("g")
  .call(d3.axisLeft(y).tickValues(yTicks).tickFormat((d) => `${d}%`).tickSize(6));
yAxisG.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
yAxisG.selectAll("line").attr("stroke", t.inkSoft);
yAxisG.select(".domain").attr("stroke", t.inkSoft);

// Axis labels
svg.append("text")
  .attr("x", margin.left + iw / 2).attr("y", height - 18)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink).style("font-size", "16px")
  .text(CONC);

svg.append("text")
  .attr("transform", `translate(22,${margin.top + ih / 2}) rotate(-90)`)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink).style("font-size", "16px")
  .text(RESPONSE);

// Legend: swatch of the CI band only for the compound that has one
const legendEntries = names.map((name, k) => ({ name: k === 0 ? `${name} (95% CI)` : name, color: t.palette[k], hasCI: k === 0 }));

const lx = iw - 290;
const ly = ih - 100;
const lPad = 12;
const lW = 300;
const rowH = 38;
const lH = legendEntries.length * rowH + 14;

g.append("rect")
  .attr("x", lx - lPad).attr("y", ly - lPad)
  .attr("width", lW).attr("height", lH)
  .attr("fill", t.elevatedBg).attr("rx", 5).attr("opacity", 0.92)
  .attr("stroke", t.grid).attr("stroke-width", 1);

const legendRows = g.selectAll(".legend-row").data(legendEntries).join("g")
  .attr("class", "legend-row")
  .attr("transform", (d, i) => `translate(${lx},${ly + i * rowH + 10})`);

legendRows.filter((d) => d.hasCI).append("rect")
  .attr("x", 0).attr("y", -4).attr("width", 22).attr("height", 8)
  .attr("fill", (d) => d.color).attr("opacity", 0.20);

legendRows.append("line")
  .attr("x1", 0).attr("x2", 28)
  .attr("y1", 0).attr("y2", 0)
  .attr("stroke", (d) => d.color).attr("stroke-width", 2.5);

legendRows.append("circle")
  .attr("cx", 14).attr("cy", 0).attr("r", 5)
  .attr("fill", (d) => d.color).attr("stroke", t.pageBg).attr("stroke-width", 1.5);

legendRows.append("text")
  .attr("x", 36).attr("y", 5)
  .attr("fill", t.ink).style("font-size", "16px")
  .text((d) => d.name);

// Title
svg.append("text")
  .attr("x", width / 2).attr("y", 48)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink).style("font-size", "22px").style("font-weight", "600")
  .text("curve-dose-response · javascript · d3 · anyplot.ai");
