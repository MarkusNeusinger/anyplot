// anyplot.ai
// line-parametric: Parametric Curve Plot
// Library: d3 7.9.0 | JavaScript 22.22.3
// Quality: pending | Created: 2026-06-20

const tok = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Columns: set these to your data's column names
const CURVE = "Curve";  // which curve a row belongs to
const T = "t";  // role: t
const X = "x(t)";  // role: x
const Y = "y(t)";  // role: y

// Data
const N = 800;
const data = [
  // Lissajous: t in [0, 2π]
  ...Array.from({ length: N + 1 }, (_, i) => {
    const t = (i / N) * 2 * Math.PI;
    return { [CURVE]: "Lissajous Figure", [T]: t, [X]: Math.sin(3 * t), [Y]: Math.sin(2 * t) };
  }),
  // Spiral: t in [0, 4π]
  ...Array.from({ length: N + 1 }, (_, i) => {
    const t = (i / N) * 4 * Math.PI;
    return { [CURVE]: "Archimedean Spiral", [T]: t, [X]: t * Math.cos(t), [Y]: t * Math.sin(t) };
  }),
];

// Plot
// Imprint sequential ramp for marks (lines on the page), positions kept from the stops
const colorU = d3.scaleLinear()
  .domain(tok.seqMarks.map(([p]) => p))
  .range(tok.seqMarks.map(([, c]) => c))
  .clamp(true);

const curves = d3.groups(data.filter((d) => d[T] != null && d[X] != null && d[Y] != null), (d) => d[CURVE]);
const formulas = {
  "Lissajous Figure": "x = sin(3t),  y = sin(2t),  t ∈ [0, 2π]",
  "Archimedean Spiral": "x = t·cos(t),  y = t·sin(t),  t ∈ [0, 4π]",
};

const svg = d3.select("#container").append("svg")
  .attr("width", width).attr("height", height);

// Gradient definition for the legend bar
const gradDef = svg.append("defs").append("linearGradient").attr("id", "tSeq")
  .attr("x1", "0%").attr("x2", "100%");
for (let i = 0; i <= 20; i++) {
  gradDef.append("stop").attr("offset", `${i * 5}%`).attr("stop-color", colorU(i / 20));
}

// Layout: square panels side by side (equal aspect ratio on every axis)
const panelSize = 660;
const panelGap = 80;
const startX = Math.floor((width - (curves.length * panelSize + (curves.length - 1) * panelGap)) / 2);
const startY = 120;

curves.forEach(([name, rows], k) => {
  const ext = d3.max(rows, (d) => Math.max(Math.abs(d[X]), Math.abs(d[Y])));
  const lim = ext * 1.12;
  const xSc = d3.scaleLinear().domain([-lim, lim]).range([0, panelSize]);
  const ySc = d3.scaleLinear().domain([-lim, lim]).range([panelSize, 0]);
  const [t0, t1] = d3.extent(rows, (d) => d[T]);
  const u = (d) => (d[T] - t0) / (t1 - t0);

  const g = svg.append("g").attr("transform", `translate(${startX + k * (panelSize + panelGap)},${startY})`);

  // Subtle gridlines
  for (const v of xSc.ticks(5)) {
    g.append("line").attr("x1", xSc(v)).attr("x2", xSc(v)).attr("y1", 0).attr("y2", panelSize)
      .attr("stroke", tok.grid).attr("stroke-width", 1);
  }
  for (const v of ySc.ticks(5)) {
    g.append("line").attr("x1", 0).attr("x2", panelSize).attr("y1", ySc(v)).attr("y2", ySc(v))
      .attr("stroke", tok.grid).attr("stroke-width", 1);
  }

  // Axes
  const xAx = g.append("g").attr("transform", `translate(0,${panelSize})`)
    .call(d3.axisBottom(xSc).ticks(5).tickSizeOuter(0));
  const yAx = g.append("g").call(d3.axisLeft(ySc).ticks(5).tickSizeOuter(0));
  for (const ax of [xAx, yAx]) {
    ax.selectAll("text").attr("fill", tok.inkSoft).style("font-size", "14px");
    ax.selectAll(".tick line").attr("stroke", tok.grid);
    ax.select(".domain").attr("stroke", tok.inkSoft).attr("stroke-opacity", 0.6);
  }

  // Curve: one colored segment per consecutive pair, color encodes t
  g.append("g").selectAll("path")
    .data(d3.pairs(rows))
    .join("path")
    .attr("d", ([a, b]) => `M${xSc(a[X])},${ySc(a[Y])}L${xSc(b[X])},${ySc(b[Y])}`)
    .attr("stroke", ([a]) => colorU(u(a)))
    .attr("stroke-width", 2.5)
    .attr("stroke-linecap", "round")
    .attr("fill", "none");

  // Direction chevron at ~30% of the traversal
  const ai = Math.floor((rows.length - 1) * 0.3);
  const pa = rows[ai], pb = rows[ai + 1];
  const ang = Math.atan2(ySc(pb[Y]) - ySc(pa[Y]), xSc(pb[X]) - xSc(pa[X])) * 180 / Math.PI;
  g.append("path")
    .attr("d", "M-9,-5 L0,0 L-9,5")
    .attr("transform", `translate(${xSc(pa[X])},${ySc(pa[Y])}) rotate(${ang})`)
    .attr("stroke", colorU(u(pa)))
    .attr("stroke-width", 2.5)
    .attr("fill", "none")
    .attr("stroke-linecap", "round")
    .attr("stroke-linejoin", "round");

  // Start dot and end dot (end dot only when distinct from start, e.g. not on a closed curve)
  const sp = rows[0], ep = rows[rows.length - 1];
  const ends = [[sp, 0]];
  if (Math.hypot(xSc(sp[X]) - xSc(ep[X]), ySc(sp[Y]) - ySc(ep[Y])) > 8) ends.push([ep, 1]);
  for (const [p, pos] of ends) {
    g.append("circle")
      .attr("cx", xSc(p[X])).attr("cy", ySc(p[Y]))
      .attr("r", 6).attr("fill", colorU(pos))
      .attr("stroke", tok.pageBg).attr("stroke-width", 2);
  }

  // Panel title and formula subtitle
  g.append("text")
    .attr("x", panelSize / 2).attr("y", -38)
    .attr("text-anchor", "middle").attr("fill", tok.ink)
    .style("font-size", "20px").style("font-weight", "600")
    .text(name);
  g.append("text")
    .attr("x", panelSize / 2).attr("y", -14)
    .attr("text-anchor", "middle").attr("fill", tok.inkSoft)
    .style("font-size", "15px").style("font-style", "italic")
    .text(formulas[name] ?? "");

  // Axis labels
  g.append("text")
    .attr("x", panelSize / 2).attr("y", panelSize + 46)
    .attr("text-anchor", "middle").attr("fill", tok.ink)
    .style("font-size", "16px").text(X);
  g.append("text")
    .attr("transform", `rotate(-90) translate(${-panelSize / 2},${-54})`)
    .attr("text-anchor", "middle").attr("fill", tok.ink)
    .style("font-size", "16px").text(Y);
});

// Direction legend
const legendW = 240, legendH = 12;
const legendX = (width - legendW) / 2;
const legendY = height - 38;

svg.append("text")
  .attr("x", width / 2).attr("y", legendY - 12)
  .attr("text-anchor", "middle").attr("fill", tok.inkSoft)
  .style("font-size", "15px")
  .text("Color encodes direction of parameter t");
svg.append("rect")
  .attr("x", legendX).attr("y", legendY)
  .attr("width", legendW).attr("height", legendH)
  .attr("rx", 3).attr("fill", "url(#tSeq)");
svg.append("text")
  .attr("x", legendX - 8).attr("y", legendY + 11)
  .attr("text-anchor", "end").attr("fill", tok.inkSoft).style("font-size", "14px")
  .text("t = 0 (start)");
svg.append("text")
  .attr("x", legendX + legendW + 8).attr("y", legendY + 11)
  .attr("text-anchor", "start").attr("fill", tok.inkSoft).style("font-size", "14px")
  .text("t = max (end)");

// Main title
svg.append("text")
  .attr("x", width / 2).attr("y", 52)
  .attr("text-anchor", "middle").attr("fill", tok.ink)
  .style("font-size", "24px").style("font-weight", "600")
  .text("line-parametric · javascript · d3 · anyplot.ai");
