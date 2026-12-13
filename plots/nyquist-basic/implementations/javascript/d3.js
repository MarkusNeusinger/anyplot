// anyplot.ai
// nyquist-basic: Nyquist Plot for Control Systems
// Library: d3 7.9.0 | JavaScript 22.22.3
// Quality: pending | Created: 2026-06-17

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Columns: set these to your data's column names
const OMEGA = "Frequency ω (rad/s)";  // role: frequency
const REAL = "Real Axis";  // role: real
const IMAG = "Imaginary Axis";  // role: imaginary

// Data: G(s) = 48/((s+1)(s+2)(s+3)) evaluated at 600 log-spaced ω in [0.03, 30]
// Re[G(jω)] = 48·rd/d², Im[G(jω)] = −48·id/d², rd = 6−6ω², id = ω(11−ω²), d² = rd²+id²
const N = 600;
const data = Array.from({ length: N }, (_, i) => {
  const w = 0.03 * Math.pow(30 / 0.03, i / (N - 1));
  const rd = 6 - 6 * w * w, id = w * (11 - w * w), d2 = rd * rd + id * id;
  return { [OMEGA]: w, [REAL]: (48 * rd) / d2, [IMAG]: (-48 * id) / d2 };
});

// Plot: reads only data and the constants above
const pos = data.filter((d) => d[REAL] != null && d[IMAG] != null);
// Negative-frequency mirror: reflect Im across the real axis, reversed so it joins at ω→−∞
const neg = [...pos].reverse().map((d) => ({ ...d, [IMAG]: -d[IMAG] }));

// Layout — square inner plot centred in landscape canvas
const margin = { top: 72, right: 50, bottom: 80, left: 80 };
const iw = width  - margin.left - margin.right;
const ih = height - margin.top  - margin.bottom;
const ps = Math.min(iw, ih); // square side (height-limited: 748 px at 1600×900)
const ox = margin.left + (iw - ps) / 2; // left edge of square plot
const oy = margin.top;                   // top  edge of square plot

// Equal-range scales for 1:1 aspect ratio — unit circle stays circular
const xLo = Math.min(-1, d3.min(pos, (d) => d[REAL])) - 2; // keeps the critical point in view
const xHi = d3.max(pos, (d) => d[REAL]) * 1.19;
const domRange = xHi - xLo;
const xDom = [xLo, xHi];
const yDom = [-domRange / 2, domRange / 2];
const xSc  = d3.scaleLinear().domain(xDom).range([0, ps]);
const ySc  = d3.scaleLinear().domain(yDom).range([ps, 0]);

// SVG root
const svg = d3.select("#container").append("svg")
  .attr("width", width).attr("height", height);

// Defs: clip path + arrow marker
const defs = svg.append("defs");
defs.append("clipPath").attr("id", "nyq-clip")
  .append("rect").attr("width", ps).attr("height", ps);
defs.append("marker")
  .attr("id", "arr")
  .attr("viewBox", "0 -5 10 10")
  .attr("refX", 8).attr("refY", 0)
  .attr("markerWidth", 7).attr("markerHeight", 7)
  .attr("orient", "auto")
  .append("path").attr("d", "M0,-5L10,0L0,5Z")
  .attr("fill", t.palette[0]);

const root = svg.append("g").attr("transform", `translate(${ox},${oy})`);

// Plot area background must come BEFORE the clipped group so it stays behind the data
root.append("rect").attr("width", ps).attr("height", ps)
  .attr("fill", t.pageBg);

const clipped = root.append("g").attr("clip-path", "url(#nyq-clip)");

// Grid lines
xSc.ticks(13).forEach((v) => {
  clipped.append("line")
    .attr("x1", xSc(v)).attr("x2", xSc(v)).attr("y1", 0).attr("y2", ps)
    .attr("stroke", t.grid).attr("stroke-width", 1);
});
ySc.ticks(7).forEach((v) => {
  clipped.append("line")
    .attr("x1", 0).attr("x2", ps).attr("y1", ySc(v)).attr("y2", ySc(v))
    .attr("stroke", t.grid).attr("stroke-width", 1);
});

// Zero-axes (real and imaginary)
clipped.append("line")
  .attr("x1", 0).attr("x2", ps).attr("y1", ySc(0)).attr("y2", ySc(0))
  .attr("stroke", t.inkSoft).attr("stroke-width", 1.5).attr("opacity", 0.45);
clipped.append("line")
  .attr("x1", xSc(0)).attr("x2", xSc(0)).attr("y1", 0).attr("y2", ps)
  .attr("stroke", t.inkSoft).attr("stroke-width", 1.5).attr("opacity", 0.45);

// Unit circle (dashed reference)
clipped.append("circle")
  .attr("cx", xSc(0)).attr("cy", ySc(0))
  .attr("r", xSc(1) - xSc(0))
  .attr("fill", "none")
  .attr("stroke", t.inkSoft).attr("stroke-width", 2.5)
  .attr("stroke-dasharray", "7,5").attr("opacity", 0.65);

// Line generator
const lineGen = d3.line().x((d) => xSc(d[REAL])).y((d) => ySc(d[IMAG]));

// Mirror curve — ω < 0 (dashed, semi-transparent)
clipped.append("path")
  .datum(neg)
  .attr("fill", "none")
  .attr("stroke", t.palette[0])
  .attr("stroke-width", 2)
  .attr("stroke-dasharray", "9,6")
  .attr("opacity", 0.38)
  .attr("d", lineGen);

// Main curve — ω > 0 (solid)
clipped.append("path")
  .datum(pos)
  .attr("fill", "none")
  .attr("stroke", t.palette[0])
  .attr("stroke-width", 3.5)
  .attr("d", lineGen);

// Direction arrows showing increasing frequency
[70, 105, 185, 305, 435].forEach((i) => {
  if (i + 4 >= pos.length) return;
  const p1 = pos[i], p2 = pos[i + 4];
  clipped.append("line")
    .attr("x1", xSc(p1[REAL])).attr("y1", ySc(p1[IMAG]))
    .attr("x2", xSc(p2[REAL])).attr("y2", ySc(p2[IMAG]))
    .attr("stroke", t.palette[0]).attr("stroke-width", 4.5)
    .attr("marker-end", "url(#arr)");
});

// Frequency-annotation dots and labels
// Key ω values: 0.3, 1.0, 2.0 and the phase crossover, where Im[G] changes sign
const nearest = (w) => pos.reduce((best, d) => (Math.abs(d[OMEGA] - w) < Math.abs(best[OMEGA] - w) ? d : best));
const leftHalf = pos.filter((d) => d[REAL] < 0);
const phaseXover = leftHalf.length
  ? leftHalf.reduce((best, d) => (Math.abs(d[IMAG]) < Math.abs(best[IMAG]) ? d : best))
  : null;
const annotPts = [
  { row: nearest(0.3), label: "ω = 0.3", dx: 14, dy: -10, anchor: "start" },
  { row: nearest(1.0), label: "ω = 1.0", dx: -14, dy: 20, anchor: "end" },
  { row: nearest(2.0), label: "ω = 2.0", dx: -14, dy: 20, anchor: "end" },
  ...(phaseXover
    ? [{ row: phaseXover, label: `ω = ${phaseXover[OMEGA].toFixed(2)} (phase crossover)`, dx: 12, dy: 38, anchor: "start" }]
    : []),
];
annotPts.forEach(({ row, label, dx, dy, anchor }) => {
  const p = { re: row[REAL], im: row[IMAG] };
  clipped.append("circle")
    .attr("cx", xSc(p.re)).attr("cy", ySc(p.im)).attr("r", 7)
    .attr("fill", t.palette[2]).attr("stroke", t.pageBg).attr("stroke-width", 2.5);
  clipped.append("text")
    .attr("x", xSc(p.re) + dx).attr("y", ySc(p.im) + dy)
    .attr("fill", t.ink).style("font-size", "14px").style("font-weight", "500")
    .attr("text-anchor", anchor)
    .text(label);
});

// Critical point (−1, 0) — red × marker
const cpx = xSc(-1), cpy = ySc(0), cs = 12;
[[-cs,-cs,cs,cs],[cs,-cs,-cs,cs]].forEach(([x1,y1,x2,y2]) => {
  clipped.append("line")
    .attr("x1", cpx + x1).attr("y1", cpy + y1)
    .attr("x2", cpx + x2).attr("y2", cpy + y2)
    .attr("stroke", "#AE3030").attr("stroke-width", 4)
    .attr("stroke-linecap", "round");
});
clipped.append("text")
  .attr("x", cpx + 18).attr("y", cpy - 14)
  .attr("fill", "#AE3030").style("font-size", "14px").style("font-weight", "600")
  .attr("text-anchor", "start")
  .text("(−1, 0)");

// Starting-point dot (DC gain: ω → 0⁺)
clipped.append("circle")
  .attr("cx", xSc(pos[0][REAL])).attr("cy", ySc(pos[0][IMAG])).attr("r", 8)
  .attr("fill", t.palette[0]).attr("stroke", t.pageBg).attr("stroke-width", 2.5);

// Axes
const xAxisG = root.append("g").attr("transform", `translate(0,${ps})`).call(
  d3.axisBottom(xSc).ticks(8).tickSizeOuter(0)
);
const yAxisG = root.append("g").call(
  d3.axisLeft(ySc).ticks(7).tickSizeOuter(0)
);
for (const ax of [xAxisG, yAxisG]) {
  ax.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
  ax.selectAll("line").attr("stroke", t.inkSoft).attr("opacity", 0.6);
  ax.select(".domain").attr("stroke", t.inkSoft).attr("opacity", 0.6);
}

// Axis labels
root.append("text")
  .attr("x", ps / 2).attr("y", ps + 58)
  .attr("text-anchor", "middle").attr("fill", t.ink)
  .style("font-size", "16px").style("font-weight", "500")
  .text(REAL);

root.append("text")
  .attr("transform", `translate(-56,${ps / 2}) rotate(-90)`)
  .attr("text-anchor", "middle").attr("fill", t.ink)
  .style("font-size", "16px").style("font-weight", "500")
  .text(IMAG);

// Legend (right of square plot)
const lx  = ox + ps + 28;
const ly0 = oy + 30;
const legendItems = [
  { color: t.palette[0], label: "G(jω), ω > 0", solid: true,  opacity: 1    },
  { color: t.palette[0], label: "G(jω), ω < 0", solid: false, opacity: 0.5  },
  { color: t.inkSoft,    label: "Unit circle",             solid: false, opacity: 0.65 },
  { color: "#AE3030",    label: "Critical (−1, 0)",   type: "x"                   },
  { color: t.palette[2], label: "Annotated ω",        type: "dot"                 },
];
legendItems.forEach(({ color, label, solid, opacity, type }, i) => {
  const ly = ly0 + i * 32;
  if (type === "x") {
    const cx2 = lx + 11, cy2 = ly;
    [[-7,-7,7,7],[7,-7,-7,7]].forEach(([x1,y1,x2,y2]) => {
      svg.append("line")
        .attr("x1", cx2+x1).attr("y1", cy2+y1)
        .attr("x2", cx2+x2).attr("y2", cy2+y2)
        .attr("stroke", color).attr("stroke-width", 3).attr("stroke-linecap", "round");
    });
  } else if (type === "dot") {
    svg.append("circle").attr("cx", lx + 11).attr("cy", ly).attr("r", 6)
      .attr("fill", color).attr("stroke", t.pageBg).attr("stroke-width", 2);
  } else {
    const leg = svg.append("line")
      .attr("x1", lx).attr("y1", ly).attr("x2", lx + 22).attr("y2", ly)
      .attr("stroke", color).attr("stroke-width", solid ? 3.5 : 2)
      .attr("opacity", opacity);
    if (!solid) leg.attr("stroke-dasharray", "6,4");
  }
  svg.append("text").attr("x", lx + 30).attr("y", ly + 5)
    .attr("fill", t.inkSoft).style("font-size", "14px")
    .text(label);
});

// Transfer function note below legend
svg.append("text")
  .attr("x", lx).attr("y", ly0 + legendItems.length * 32 + 24)
  .attr("fill", t.inkSoft).style("font-size", "12px").style("font-style", "italic")
  .text("G(s) = 48 /");
svg.append("text")
  .attr("x", lx).attr("y", ly0 + legendItems.length * 32 + 40)
  .attr("fill", t.inkSoft).style("font-size", "12px").style("font-style", "italic")
  .text("[(s+1)(s+2)(s+3)]");

// Title
svg.append("text")
  .attr("x", width / 2).attr("y", 44)
  .attr("text-anchor", "middle").attr("fill", t.ink)
  .style("font-size", "22px").style("font-weight", "600")
  .text("nyquist-basic · javascript · d3 · anyplot.ai");
