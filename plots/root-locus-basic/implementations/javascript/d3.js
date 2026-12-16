// anyplot.ai
// root-locus-basic: Root Locus Plot for Control Systems
// Library: d3 7.9.0 | JavaScript 22.22.3
// Quality: pending | Created: 2026-06-18

//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Root locus of G(s) = K / [s(s+2)(s+4)]: roots of s³ + 6s² + 8s + K = 0.
// Newton's method tracks the real root that starts at the pole s = −4; dividing the
// cubic by (s − root) leaves a quadratic for the other two roots.
function findRealRoot(K, start) {
  let s = start;
  for (let i = 0; i < 200; i++) {
    const dps = 3 * s * s + 12 * s + 8;
    if (Math.abs(dps) < 1e-15) break;
    const step = (s * s * s + 6 * s * s + 8 * s + K) / dps;
    s -= step;
    if (Math.abs(step) < 1e-12) break;
  }
  return s;
}

function quadraticRoots(sReal) {
  const bq = 6 + sReal;
  const cq = 8 + sReal * (6 + sReal);
  const disc = bq * bq - 4 * cq;
  if (disc >= 0) {
    const sq = Math.sqrt(disc);
    return [{ re: (-bq + sq) / 2, im: 0 }, { re: (-bq - sq) / 2, im: 0 }];
  }
  return [{ re: -bq / 2, im: Math.sqrt(-disc) / 2 }, { re: -bq / 2, im: -Math.sqrt(-disc) / 2 }];
}

// Columns: set these to your data's column names
const REAL = "Real axis σ";  // role: real
const IMAG = "Imaginary axis jω";  // role: imaginary
const GAIN = "Gain K";  // role: gain
const BRANCH = "Branch";  // role: branch

// Data: replace this block with your own records, one object per row
// The gain grid contains the exact breakaway gain, where two real roots meet.
const breakawayS = -2 + 2 / Math.sqrt(3);
const breakawayK = -(breakawayS ** 3 + 6 * breakawayS ** 2 + 8 * breakawayS);
const gains = [...d3.range(0, 6, 0.02), breakawayK, ...d3.range(6, 80.2, 0.2)].sort((a, b) => a - b);
let realRoot = -4;
const data = gains.flatMap((K) => {
  realRoot = findRealRoot(K, realRoot);
  const [upper, lower] = quadraticRoots(realRoot);
  return [upper, lower, { re: realRoot, im: 0 }].map((r, i) => ({
    [REAL]: r.re, [IMAG]: r.im, [GAIN]: K, [BRANCH]: `Branch ${i + 1}`,
  }));
});

// Plot: reads only data and the constants above
const branchRows = d3.group(data.filter((d) => d[REAL] != null && d[IMAG] != null), (d) => d[BRANCH]);
const branchNames = [...branchRows.keys()];
const color = d3.scaleOrdinal().domain(branchNames).range(t.palette);
const poleColor = t.palette[4];
const poles = data.filter((d) => d[GAIN] === d3.min(data, (r) => r[GAIN]));

// Layout: square canvas, equal units on both axes (9 units each)
const margin = { top: 95, right: 80, bottom: 95, left: 110 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;
const xDom = [-7, 2], yDom = [-4.5, 4.5];

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
svg.append("defs").append("clipPath").attr("id", "inner")
  .append("rect").attr("width", iw).attr("height", ih);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

const xs = d3.scaleLinear().domain(xDom).range([0, iw]);
const ys = d3.scaleLinear().domain(yDom).range([ih, 0]);
const unitPx = iw / (xDom[1] - xDom[0]);

// Constant damping ratio rays and natural frequency circles
const refG = g.append("g").attr("clip-path", "url(#inner)");
for (const z of [0.3, 0.5, 0.707]) {
  const sinA = Math.sqrt(1 - z * z);
  const reach = yDom[1] / sinA;
  for (const sign of [1, -1]) {
    refG.append("line")
      .attr("x1", xs(0)).attr("y1", ys(0))
      .attr("x2", xs(-z * reach)).attr("y2", ys(sign * sinA * reach))
      .attr("stroke", t.grid).attr("stroke-width", 1.5)
      .attr("stroke-dasharray", "6,4");
  }
}
for (const wn of [1, 2, 3, 4]) {
  refG.append("circle")
    .attr("cx", xs(0)).attr("cy", ys(0)).attr("r", wn * unitPx)
    .attr("fill", "none").attr("stroke", t.grid)
    .attr("stroke-width", 1.2).attr("stroke-dasharray", "4,4");
}

// Imaginary axis (stability boundary) and real axis
g.append("line")
  .attr("x1", xs(0)).attr("x2", xs(0)).attr("y1", 0).attr("y2", ih)
  .attr("stroke", t.amber).attr("stroke-width", 2)
  .attr("stroke-dasharray", "8,5").attr("opacity", 0.75);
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
  d3.axisBottom(xs).ticks(9).tickFormat(d3.format("d"))
);
const yAxisG = g.append("g").call(d3.axisLeft(ys).ticks(9).tickFormat(d3.format("d")));
for (const ax of [xAxisG, yAxisG]) {
  ax.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
  ax.selectAll("line").attr("stroke", t.inkSoft).attr("opacity", 0.35);
  ax.select(".domain").attr("stroke", t.inkSoft).attr("opacity", 0.35);
}

// Root locus branches
const lineGen = d3.line()
  .x((d) => xs(d[REAL]))
  .y((d) => ys(d[IMAG]))
  .defined((d) => isFinite(d[REAL]) && isFinite(d[IMAG]));
const lociG = g.append("g").attr("clip-path", "url(#inner)");
for (const [name, rows] of branchRows) {
  lociG.append("path")
    .datum([...rows].sort((a, b) => a[GAIN] - b[GAIN]))
    .attr("d", lineGen)
    .attr("fill", "none")
    .attr("stroke", color(name))
    .attr("stroke-width", 3)
    .attr("opacity", 0.9);
}

// Direction arrows (increasing gain), a quarter of the way along each branch
const arrowG = g.append("g").attr("clip-path", "url(#inner)");
for (const [name, rows] of branchRows) {
  const sorted = [...rows].sort((a, b) => a[GAIN] - b[GAIN]);
  const idx = Math.floor(sorted.length * 0.25);
  const from = sorted[Math.max(0, idx - 10)], to = sorted[Math.min(sorted.length - 1, idx + 10)];
  const cx = xs(sorted[idx][REAL]), cy = ys(sorted[idx][IMAG]);
  const dx = xs(to[REAL]) - xs(from[REAL]), dy = ys(to[IMAG]) - ys(from[IMAG]);
  const len = Math.hypot(dx, dy);
  if (!(len > 1)) continue;
  const ux = dx / len, uy = dy / len, sz = 14;
  const bx = cx - ux * sz, by = cy - uy * sz;
  const nx = -uy * sz * 0.45, ny = ux * sz * 0.45;
  arrowG.append("polygon")
    .attr("points", `${cx},${cy} ${bx + nx},${by + ny} ${bx - nx},${by - ny}`)
    .attr("fill", color(name)).attr("opacity", 0.9);
}

// Open-loop pole markers (×)
const poleG = g.append("g");
for (const p of poles) {
  const px = xs(p[REAL]), py = ys(p[IMAG]), s = 12;
  poleG.append("line").attr("x1", px - s).attr("y1", py - s).attr("x2", px + s).attr("y2", py + s)
    .attr("stroke", poleColor).attr("stroke-width", 3.5).attr("stroke-linecap", "round");
  poleG.append("line").attr("x1", px - s).attr("y1", py + s).attr("x2", px + s).attr("y2", py - s)
    .attr("stroke", poleColor).attr("stroke-width", 3.5).attr("stroke-linecap", "round");
}

// Imaginary-axis crossings: where a branch's real part changes sign, interpolated
const crossings = [];
for (const rows of branchRows.values()) {
  const sorted = [...rows].sort((a, b) => a[GAIN] - b[GAIN]);
  for (let i = 1; i < sorted.length; i++) {
    const a = sorted[i - 1], b = sorted[i];
    if (a[REAL] < 0 && b[REAL] >= 0 && a[IMAG] !== 0) {
      const f = -a[REAL] / (b[REAL] - a[REAL]);
      crossings.push({ im: a[IMAG] + f * (b[IMAG] - a[IMAG]), K: a[GAIN] + f * (b[GAIN] - a[GAIN]) });
    }
  }
}
for (const c of crossings) {
  g.append("circle")
    .attr("cx", xs(0)).attr("cy", ys(c.im)).attr("r", 8)
    .attr("fill", t.amber).attr("stroke", t.ink).attr("stroke-width", 1.5);
  g.append("text")
    .attr("x", xs(0) + 14).attr("y", ys(c.im) + (c.im > 0 ? -5 : 15))
    .attr("fill", t.inkSoft).style("font-size", "14px")
    .text(`K=${Math.round(c.K)}`);
}

// Legend (lower left, clear of the locus)
const legendItems = [
  { color: poleColor, label: "Open-loop poles (K=0)", type: "x" },
  ...branchNames.map((name) => {
    const start = poles.find((p) => p[BRANCH] === name);
    return { color: color(name), label: `${name}: from s=${start ? start[REAL] : ""}`.replace("-", "−"), type: "line" };
  }),
  { color: t.amber, label: "Stability boundary (jω)", type: "dash" },
];
const lw = 290, rowH = 26;
const lx = 24, ly0 = ih - legendItems.length * rowH - 6;
g.append("rect")
  .attr("x", lx - 12).attr("y", ly0 - 18)
  .attr("width", lw).attr("height", legendItems.length * rowH + 16)
  .attr("fill", t.elevatedBg).attr("rx", 5).attr("opacity", 0.92)
  .attr("stroke", t.grid).attr("stroke-width", 1);
legendItems.forEach((item, i) => {
  const liy = ly0 + i * rowH;
  if (item.type === "x") {
    const mx = lx + 13, s = 7;
    g.append("line").attr("x1", mx - s).attr("y1", liy - s).attr("x2", mx + s).attr("y2", liy + s)
      .attr("stroke", item.color).attr("stroke-width", 2.5);
    g.append("line").attr("x1", mx - s).attr("y1", liy + s).attr("x2", mx + s).attr("y2", liy - s)
      .attr("stroke", item.color).attr("stroke-width", 2.5);
  } else {
    g.append("line").attr("x1", lx).attr("y1", liy).attr("x2", lx + 26).attr("y2", liy)
      .attr("stroke", item.color).attr("stroke-width", item.type === "dash" ? 2 : 3)
      .attr("stroke-dasharray", item.type === "dash" ? "6,3" : null)
      .attr("opacity", item.type === "dash" ? 0.75 : 1);
  }
  g.append("text").attr("x", lx + 36).attr("y", liy + 5)
    .attr("fill", t.inkSoft).style("font-size", "14px").text(item.label);
});

// Axis titles and title
svg.append("text")
  .attr("x", margin.left + iw / 2).attr("y", height - 22)
  .attr("text-anchor", "middle").attr("fill", t.inkSoft).style("font-size", "16px")
  .text(REAL);
svg.append("text")
  .attr("transform", "rotate(-90)")
  .attr("x", -(margin.top + ih / 2)).attr("y", 28)
  .attr("text-anchor", "middle").attr("fill", t.inkSoft).style("font-size", "16px")
  .text(IMAG);
svg.append("text")
  .attr("x", width / 2).attr("y", 50)
  .attr("text-anchor", "middle").attr("fill", t.ink)
  .style("font-size", "22px").style("font-weight", "600")
  .text("root-locus-basic · javascript · d3 · anyplot.ai");
