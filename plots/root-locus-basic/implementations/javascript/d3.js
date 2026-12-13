// anyplot.ai
// root-locus-basic: Root Locus Plot for Control Systems
// Library: d3 7.9.0 | JavaScript 22.22.3
// Quality: pending | Created: 2026-06-18

//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Columns: set these to your data's column names
const REAL = "Real Axis  σ"; // role: real
const IMAG = "Imaginary Axis  jω"; // role: imaginary
const GAIN = "Gain K"; // role: gain
const BRANCH = "Branch"; // role: branch

// Data: closed-loop poles of G(s) = K / [s(s+2)(s+4)], i.e. the roots of
// s³ + 6s² + 8s + K = 0, for K = 0 → 80. Replace with your own rows, one per pole and gain.
const data = (() => {
  // Newton's method tracks the real root that runs left from the pole at −4.
  const findRealRoot = (K, start) => {
    let s = start;
    for (let i = 0; i < 200; i++) {
      const dps = 3 * s * s + 12 * s + 8;
      if (Math.abs(dps) < 1e-15) break;
      const step = (s * s * s + 6 * s * s + 8 * s + K) / dps;
      s -= step;
      if (Math.abs(step) < 1e-12) break;
    }
    return s;
  };
  const names = ["Branch 1: from s=0", "Branch 2: from s=−2", "Branch 3: from s=−4"];
  const branchRows = [[], [], []];
  let sReal = -4;
  for (let k = 0; k <= 1600; k++) {
    const K = k * 0.05;
    sReal = findRealRoot(K, sReal);
    // Deflate by (s − sReal) and solve the remaining quadratic for the other two roots
    const bq = 6 + sReal;
    const cq = 8 + sReal * (6 + sReal);
    const disc = bq * bq - 4 * cq;
    const roots = disc >= 0
      ? [[(-bq + Math.sqrt(disc)) / 2, 0], [(-bq - Math.sqrt(disc)) / 2, 0]]
      : [[-bq / 2, Math.sqrt(-disc) / 2], [-bq / 2, -Math.sqrt(-disc) / 2]];
    roots.push([sReal, 0]);
    roots.forEach(([re, im], b) =>
      branchRows[b].push({ [REAL]: re, [IMAG]: im, [GAIN]: K, [BRANCH]: names[b] }));
  }
  return branchRows.flat();
})();

// Plot: reads only data and the constants above
const branchNames = Array.from(new Set(data.map((d) => d[BRANCH])));
const byBranch = branchNames.map((name) => data.filter((d) => d[BRANCH] === name));
const branchColors = branchNames.map((_, i) => t.palette[i]);
const poleColor = t.palette[4];

// Equal aspect: both axes span the same number of units
const reExtent = d3.extent(data, (d) => d[REAL]);
const imMax = d3.max(data, (d) => Math.abs(d[IMAG]));
const yHalf = Math.ceil(imMax * 2) / 2 + 0.5;
const span = 2 * yHalf;
const xMax = Math.ceil(reExtent[1] + 1.5);
const xDom = [xMax - span, xMax];
const yDom = [-yHalf, yHalf];

const margin = { top: 95, right: 80, bottom: 95, left: 110 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
svg.append("defs").append("clipPath").attr("id", "inner")
  .append("rect").attr("width", iw).attr("height", ih);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

const xs = d3.scaleLinear().domain(xDom).range([0, iw]);
const ys = d3.scaleLinear().domain(yDom).range([ih, 0]);
const unitPx = iw / span;

// Constant damping-ratio rays and natural-frequency circles
const refG = g.append("g").attr("clip-path", "url(#inner)");

for (const z of [0.3, 0.5, 0.707]) {
  const sinA = Math.sqrt(1 - z * z);
  const tScale = yDom[1] / sinA;
  const ex = Math.max(-z * tScale, xDom[0]);
  const ey = sinA * tScale;
  for (const sign of [1, -1]) {
    refG.append("line")
      .attr("x1", xs(0)).attr("y1", ys(0))
      .attr("x2", xs(ex)).attr("y2", ys(sign * ey))
      .attr("stroke", t.grid).attr("stroke-width", 1.5)
      .attr("stroke-dasharray", "6,4");
  }
  refG.append("text")
    .attr("x", xs(ex) + 4).attr("y", ys(ey) + 16)
    .attr("fill", t.inkSoft).attr("opacity", 0.8).style("font-size", "14px")
    .text(`ζ=${z}`);
}

for (const wn of [1, 2, 3, 4]) {
  refG.append("circle")
    .attr("cx", xs(0)).attr("cy", ys(0)).attr("r", wn * unitPx)
    .attr("fill", "none").attr("stroke", t.grid)
    .attr("stroke-width", 1.2).attr("stroke-dasharray", "4,4");
}
for (const wn of [2, 4]) {
  refG.append("text")
    .attr("x", xs(0) + wn * unitPx + 4).attr("y", ys(0) + 16)
    .attr("fill", t.inkSoft).attr("opacity", 0.8).style("font-size", "14px")
    .text(`ωn=${wn}`);
}

// Imaginary axis: the stability boundary
g.append("line")
  .attr("x1", xs(0)).attr("x2", xs(0)).attr("y1", 0).attr("y2", ih)
  .attr("stroke", t.amber).attr("stroke-width", 2)
  .attr("stroke-dasharray", "8,5").attr("opacity", 0.75);

// Real axis
g.append("line")
  .attr("x1", 0).attr("x2", iw).attr("y1", ys(0)).attr("y2", ys(0))
  .attr("stroke", t.inkSoft).attr("stroke-width", 1).attr("opacity", 0.3);

// Integer grid
const gridG = g.append("g").attr("clip-path", "url(#inner)").attr("opacity", 0.12);
for (let v = Math.ceil(xDom[0]); v <= Math.floor(xDom[1]); v++) {
  gridG.append("line").attr("x1", xs(v)).attr("x2", xs(v)).attr("y1", 0).attr("y2", ih)
    .attr("stroke", t.inkSoft).attr("stroke-width", 1);
}
for (let v = Math.ceil(yDom[0]); v <= Math.floor(yDom[1]); v++) {
  gridG.append("line").attr("x1", 0).attr("x2", iw).attr("y1", ys(v)).attr("y2", ys(v))
    .attr("stroke", t.inkSoft).attr("stroke-width", 1);
}

// Axes
const xAxisG = g.append("g").attr("transform", `translate(0,${ih})`).call(
  d3.axisBottom(xs).ticks(span).tickFormat(d3.format("d"))
);
const yAxisG = g.append("g").call(
  d3.axisLeft(ys).ticks(span).tickFormat(d3.format("d"))
);
for (const ax of [xAxisG, yAxisG]) {
  ax.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
  ax.selectAll("line").attr("stroke", t.inkSoft).attr("opacity", 0.35);
  ax.select(".domain").attr("stroke", t.inkSoft).attr("opacity", 0.35);
}

// Root locus branches
const lineGen = d3.line()
  .x((d) => xs(d[REAL]))
  .y((d) => ys(d[IMAG]))
  .defined((d) => d[REAL] != null && d[IMAG] != null);

const lociG = g.append("g").attr("clip-path", "url(#inner)");
byBranch.forEach((rows, b) => {
  lociG.append("path")
    .datum(rows)
    .attr("d", lineGen)
    .attr("fill", "none")
    .attr("stroke", branchColors[b])
    .attr("stroke-width", 3)
    .attr("opacity", 0.9);
});

// Direction arrows (increasing K): a quarter of the way along branches that
// leave the real axis, further along for the branch that stays on it
const arrowG = g.append("g").attr("clip-path", "url(#inner)");
byBranch.forEach((rows, b) => {
  const complex = rows.some((d) => d[IMAG] !== 0);
  const idx = Math.round((complex ? 0.25 : 0.72) * (rows.length - 1));
  const lo = Math.max(0, idx - 10), hi = Math.min(rows.length - 1, idx + 10);
  const dx = xs(rows[hi][REAL]) - xs(rows[lo][REAL]);
  const dy = ys(rows[hi][IMAG]) - ys(rows[lo][IMAG]);
  const len = Math.hypot(dx, dy);
  const ux = dx / len, uy = dy / len, sz = 14;
  const cx = xs(rows[idx][REAL]), cy = ys(rows[idx][IMAG]);
  const bx = cx - ux * sz, by = cy - uy * sz;
  const nx = -uy * sz * 0.45, ny = ux * sz * 0.45;
  arrowG.append("polygon")
    .attr("points", `${cx},${cy} ${bx + nx},${by + ny} ${bx - nx},${by - ny}`)
    .attr("fill", branchColors[b]).attr("opacity", 0.9);
});

// Open-loop poles (×): every branch at zero gain
const poleG = g.append("g");
for (const p of data.filter((d) => d[GAIN] === 0)) {
  const px = xs(p[REAL]), py = ys(p[IMAG]), s = 12;
  poleG.append("line").attr("x1", px - s).attr("y1", py - s).attr("x2", px + s).attr("y2", py + s)
    .attr("stroke", poleColor).attr("stroke-width", 3.5).attr("stroke-linecap", "round");
  poleG.append("line").attr("x1", px - s).attr("y1", py + s).attr("x2", px + s).attr("y2", py - s)
    .attr("stroke", poleColor).attr("stroke-width", 3.5).attr("stroke-linecap", "round");
}

// Imaginary-axis crossings: where a branch's real part changes sign off the real axis
for (const rows of byBranch) {
  for (let i = 1; i < rows.length; i++) {
    const a = rows[i - 1], c = rows[i];
    if (a[IMAG] === 0 || a[REAL] * c[REAL] > 0 || a[REAL] === c[REAL]) continue;
    const f = a[REAL] / (a[REAL] - c[REAL]);
    const im = a[IMAG] + f * (c[IMAG] - a[IMAG]);
    const K = a[GAIN] + f * (c[GAIN] - a[GAIN]);
    g.append("circle")
      .attr("cx", xs(0)).attr("cy", ys(im)).attr("r", 8)
      .attr("fill", t.amber).attr("stroke", t.ink).attr("stroke-width", 1.5);
    g.append("text")
      .attr("x", xs(0) + 13).attr("y", ys(im) + (im > 0 ? -4 : 14))
      .attr("fill", t.inkSoft).style("font-size", "14px")
      .text(`K=${K.toFixed(0)}`);
  }
}

// Breakaway point: the last real-axis point of the branch that splits into a complex pair
for (const rows of byBranch) {
  const split = rows.findIndex((d) => d[IMAG] !== 0);
  if (split < 1 || rows[0][IMAG] !== 0) continue;
  const p = rows[split - 1];
  if (!byBranch.some((o) => o !== rows && o[split][IMAG] === -rows[split][IMAG])) continue;
  g.append("circle")
    .attr("cx", xs(p[REAL])).attr("cy", ys(p[IMAG])).attr("r", 5.5)
    .attr("fill", t.palette[0]).attr("stroke", t.ink).attr("stroke-width", 1.5);
  g.append("text")
    .attr("x", xs(p[REAL])).attr("y", ys(p[IMAG]) - 12)
    .attr("text-anchor", "middle").attr("fill", t.inkSoft).style("font-size", "14px")
    .text(`K≈${p[GAIN].toFixed(1)}`);
  break;
}

// Legend
const legendItems = [
  { color: poleColor, label: "Open-loop poles (K=0)", type: "x" },
  ...branchNames.map((name, i) => ({ color: branchColors[i], label: name, type: "line" })),
  { color: t.amber, label: "Stability boundary (jω)", type: "dash" },
];
const lx = 24, ly0 = ih - legendItems.length * 26 - 14;
g.append("rect")
  .attr("x", lx - 10).attr("y", ly0 - 14)
  .attr("width", 275).attr("height", legendItems.length * 26 + 22)
  .attr("fill", t.elevatedBg).attr("rx", 5).attr("opacity", 0.92)
  .attr("stroke", t.grid).attr("stroke-width", 1);

legendItems.forEach((item, i) => {
  const liy = ly0 + i * 26;
  if (item.type === "x") {
    const mx = lx + 12, s = 7;
    g.append("line").attr("x1", mx - s).attr("y1", liy - s).attr("x2", mx + s).attr("y2", liy + s)
      .attr("stroke", item.color).attr("stroke-width", 2.5);
    g.append("line").attr("x1", mx - s).attr("y1", liy + s).attr("x2", mx + s).attr("y2", liy - s)
      .attr("stroke", item.color).attr("stroke-width", 2.5);
  } else if (item.type === "dash") {
    g.append("line").attr("x1", lx).attr("y1", liy).attr("x2", lx + 26).attr("y2", liy)
      .attr("stroke", item.color).attr("stroke-width", 2).attr("stroke-dasharray", "6,3").attr("opacity", 0.75);
  } else {
    g.append("line").attr("x1", lx).attr("y1", liy).attr("x2", lx + 26).attr("y2", liy)
      .attr("stroke", item.color).attr("stroke-width", 3);
  }
  g.append("text").attr("x", lx + 34).attr("y", liy + 5)
    .attr("fill", t.inkSoft).style("font-size", "14px").text(item.label);
});

// Axis titles
svg.append("text")
  .attr("x", margin.left + iw / 2).attr("y", height - 22)
  .attr("text-anchor", "middle").attr("fill", t.inkSoft).style("font-size", "16px")
  .text(REAL);

svg.append("text")
  .attr("transform", "rotate(-90)")
  .attr("x", -(margin.top + ih / 2)).attr("y", 28)
  .attr("text-anchor", "middle").attr("fill", t.inkSoft).style("font-size", "16px")
  .text(IMAG);

// Title
svg.append("text")
  .attr("x", width / 2).attr("y", 50)
  .attr("text-anchor", "middle").attr("fill", t.ink)
  .style("font-size", "22px").style("font-weight", "600")
  .text("root-locus-basic · javascript · d3 · anyplot.ai");
