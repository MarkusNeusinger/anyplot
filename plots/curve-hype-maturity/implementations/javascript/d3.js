// anyplot.ai
// curve-hype-maturity: Technology Hype Curve with Maturity Phases
// Library: d3 7.9.2 | JavaScript 22.24.0
// Quality: 87/100 | Created: 2026-12-25
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const MUTED = window.ANYPLOT_THEME === "dark" ? "#A8A79F" : "#6B6A63";
const margin = { top: 84, right: 40, bottom: 118, left: 70 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Constants: the curve's shape, the phases and the ordered year classes hold for any data
const expectation = (x) =>
  0.04 + 0.86 * Math.exp(-0.5 * ((x - 0.2) / 0.055) ** 2) + 0.46 / (1 + Math.exp(-(x - 0.6) / 0.07));
const PHASES = ["Trigger", "Peak", "Trough", "Recovery", "Plateau"];
const PHASE_LIMITS = [0.13, 0.28, 0.46, 0.72];
const SLOPE_STEP = 0.005;  // half-width on the time axis for the flank slope that picks a label's side
const YEAR_CLASSES = ["Under 2 years", "2 to 5 years", "5 to 10 years", "Over 10 years"];
const CLASS_SYMBOLS = [d3.symbolCircle, d3.symbolSquare, d3.symbolTriangle, d3.symbolDiamond];
const rectsHit = (a, b) => a.x0 < b.x1 && b.x0 < a.x1 && a.y0 < b.y1 && b.y0 < a.y1;
const cross = (a, b, c) => (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]);
const segsHit = (p, q, r, s) => cross(p, q, r) * cross(p, q, s) < 0 && cross(r, s, p) * cross(r, s, q) < 0;
const segPointDist = (p, q, c) => {
  const [dx, dy] = [q[0] - p[0], q[1] - p[1]];
  const u = Math.max(0, Math.min(1, ((c[0] - p[0]) * dx + (c[1] - p[1]) * dy) / (dx * dx + dy * dy || 1)));
  return Math.hypot(p[0] + u * dx - c[0], p[1] + u * dy - c[1]);
};
const segRectHit = (p, q, b) =>
  [[b.x0, b.y0], [b.x1, b.y0], [b.x1, b.y1], [b.x0, b.y1]].some((c, i, cs) => segsHit(p, q, c, cs[(i + 1) % 4])) ||
  [p, q].some(([x, y]) => x > b.x0 && x < b.x1 && y > b.y0 && y < b.y1);

// Columns: set these to your data's column names
const TECHNOLOGY = "Technology";  // role: technology
const POSITION = "Position";  // role: position
const YEARS = "Years to plateau";  // role: years_to_plateau

// Data: replace this block with your own records, one object per row
const data = [
  { [TECHNOLOGY]: "Ocean alkalinity enhancement", [POSITION]: 0.05, [YEARS]: "Over 10 years" },
  { [TECHNOLOGY]: "Fusion pilot plants", [POSITION]: 0.105, [YEARS]: "Over 10 years" },
  { [TECHNOLOGY]: "Direct air capture", [POSITION]: 0.155, [YEARS]: "5 to 10 years" },
  { [TECHNOLOGY]: "Green hydrogen electrolysis", [POSITION]: 0.195, [YEARS]: "5 to 10 years" },
  { [TECHNOLOGY]: "Small modular reactors", [POSITION]: 0.228, [YEARS]: "Over 10 years" },
  { [TECHNOLOGY]: "Enhanced rock weathering", [POSITION]: 0.258, [YEARS]: "2 to 5 years" },
  { [TECHNOLOGY]: "Floating offshore wind", [POSITION]: 0.31, [YEARS]: "2 to 5 years" },
  { [TECHNOLOGY]: "Bioenergy with carbon capture", [POSITION]: 0.365, [YEARS]: "5 to 10 years" },
  { [TECHNOLOGY]: "Perovskite tandem solar cells", [POSITION]: 0.42, [YEARS]: "2 to 5 years" },
  { [TECHNOLOGY]: "Agrivoltaic farms", [POSITION]: 0.52, [YEARS]: "2 to 5 years" },
  { [TECHNOLOGY]: "Virtual power plants", [POSITION]: 0.6, [YEARS]: "Under 2 years" },
  { [TECHNOLOGY]: "Industrial heat pumps", [POSITION]: 0.67, [YEARS]: "2 to 5 years" },
  { [TECHNOLOGY]: "Residential heat pumps", [POSITION]: 0.8, [YEARS]: "Under 2 years" },
  { [TECHNOLOGY]: "Onshore wind repowering", [POSITION]: 0.91, [YEARS]: "Under 2 years" },
];

// Plot: reads only data and the constants above
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height)
  .style("font-family", "Inter, 'Helvetica Neue', Arial, sans-serif");
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// Scales: the curve fixes the height, the Imprint marks ramp gives each year class an even step
const curveX = d3.range(0, 1.0005, 0.002);
const x = d3.scaleLinear().domain([0, 1]).range([0, iw]);
const y = d3.scaleLinear().domain([0, d3.max(curveX, expectation) * 1.12]).range([ih, 0]);
const ramp = d3.scaleLinear().domain(t.seqMarks.map(([p]) => p)).range(t.seqMarks.map(([, c]) => c));
const classColor = (c) => ramp(YEAR_CLASSES.indexOf(c) / (YEAR_CLASSES.length - 1));
const classSymbol = (c) => CLASS_SYMBOLS[YEAR_CLASSES.indexOf(c)];

// Axes without numbers or ticks: neither has a scale
const xAxis = g.append("g").attr("transform", `translate(0,${ih})`).call(d3.axisBottom(x).tickValues([]).tickSizeOuter(0));
const yAxis = g.append("g").call(d3.axisLeft(y).tickValues([]).tickSizeOuter(0));
for (const ax of [xAxis, yAxis]) ax.select(".domain").attr("stroke", t.inkSoft).attr("stroke-width", 1.5);
g.append("text").attr("x", iw / 2).attr("y", ih + 86).attr("text-anchor", "middle")
  .attr("fill", t.ink).style("font-size", "18px").text("Time");
g.append("text").attr("transform", "rotate(-90)").attr("x", -ih / 2).attr("y", -26)
  .attr("text-anchor", "middle").attr("fill", t.ink).style("font-size", "18px").text("Expectations");

// Phase limits behind everything, names centered under each phase
const bounds = [0, ...PHASE_LIMITS, 1];
g.append("g").selectAll("line").data(PHASE_LIMITS).join("line")
  .attr("x1", (d) => x(d)).attr("x2", (d) => x(d)).attr("y1", 0).attr("y2", ih)
  .attr("stroke", MUTED).attr("stroke-width", 1.2).attr("stroke-dasharray", "5 5").attr("opacity", 0.8);
g.append("g").selectAll("text").data(PHASES).join("text")
  .attr("x", (d, i) => x((bounds[i] + bounds[i + 1]) / 2)).attr("y", ih + 36).attr("text-anchor", "middle")
  .attr("fill", t.inkSoft).style("font-size", "16px").style("font-weight", "600").text((d) => d);

// The curve
g.append("path").datum(curveX)
  .attr("d", d3.line().x((d) => x(d)).y((d) => y(expectation(d))).curve(d3.curveBasis))
  .attr("fill", "none").attr("stroke", t.ink).attr("stroke-width", 3.5).attr("stroke-linecap", "round");

// Legend in the upper right, above the plateau
const legend = g.append("g").attr("transform", `translate(${iw - 230},12)`);
legend.append("text").attr("x", 0).attr("y", 0).attr("fill", t.ink).style("font-size", "16px")
  .style("font-weight", "600").text(YEARS);
YEAR_CLASSES.forEach((c, i) => {
  const row = legend.append("g").attr("transform", `translate(12,${30 + i * 30})`);
  row.append("path").attr("d", d3.symbol(classSymbol(c), 300)()).attr("fill", classColor(c))
    .attr("stroke", t.pageBg).attr("stroke-width", 1.5);
  row.append("text").attr("x", 24).attr("dy", "0.35em").attr("fill", t.inkSoft).style("font-size", "15px").text(c);
});
const legendBox = legend.node().getBBox();
const obstacles = [{ x0: iw - 240, y0: legendBox.y - 4, x1: iw, y1: 12 + legendBox.y + legendBox.height + 8 }];

// Note in the lower right corner, below the plateau
const note = g.append("text").attr("x", iw - 12).attr("y", ih - 14).attr("text-anchor", "end")
  .attr("fill", t.inkSoft).style("font-size", "14px").style("font-style", "italic")
  .text("Positions are illustrative assessments");
const noteBox = note.node().getBBox();
obstacles.push({ x0: noteBox.x - 6, y0: noteBox.y - 6, x1: iw, y1: ih });

// Markers sit exactly on the curve at their position
const points = data.filter((d) => d[POSITION] != null && d[TECHNOLOGY] != null)
  .map((d) => ({ ...d, px: x(d[POSITION]), py: y(expectation(d[POSITION])) }));
const markerR = 12;
const curvePts = curveX.map((d) => [x(d), y(expectation(d))]);

// Labels: greedy search for the nearest free spot, preferring the open side of a steep flank
const leaderLayer = g.append("g");
const labelLayer = g.append("g");
const placed = [];
const leaders = [];
const order = d3.sort(points, (d) => d.py);
for (const p of order) {
  const label = labelLayer.append("text").attr("fill", t.ink).style("font-size", "15px")
    .attr("dominant-baseline", "central").text(p[TECHNOLOGY]);
  const w = label.node().getComputedTextLength();
  const h = 18;
  const slope = (y(expectation(p[POSITION] - SLOPE_STEP)) - y(expectation(p[POSITION] + SLOPE_STEP))) / (x(2 * SLOPE_STEP) - x(0));
  let best = null;
  for (const dist of [markerR + 6, 40, 70, 105, 145, 190, 240, 300]) {
    for (let a = 0; a < 360; a += 15) {
      const rad = (a * Math.PI) / 180;
      const [cx, cy] = [p.px + Math.cos(rad) * (dist + w / 2), p.py - Math.sin(rad) * (dist + h / 2)];
      const box = { x0: cx - w / 2 - 3, y0: cy - h / 2 - 2, x1: cx + w / 2 + 3, y1: cy + h / 2 + 2 };
      if (box.x0 < 4 || box.x1 > iw - 2 || box.y0 < 0 || box.y1 > ih - 4) continue;
      if (curvePts.some(([qx, qy]) => qx > box.x0 - 4 && qx < box.x1 + 4 && qy > box.y0 - 5 && qy < box.y1 + 5)) continue;
      if (points.some((o) => o.px > box.x0 - markerR - 3 && o.px < box.x1 + markerR + 3
        && o.py > box.y0 - markerR - 3 && o.py < box.y1 + markerR + 3)) continue;
      if ([...placed, ...obstacles].some((b) => rectsHit(b, box))) continue;
      if (leaders.some(([s, e]) => segRectHit(s, e, box))) continue;
      const near = [Math.max(box.x0, Math.min(p.px, box.x1)), Math.max(box.y0, Math.min(p.py, box.y1))];
      const gap = Math.hypot(near[0] - p.px, near[1] - p.py);
      const needsLeader = gap > markerR + 14;
      const start = [p.px + ((near[0] - p.px) / gap) * (markerR + 2), p.py + ((near[1] - p.py) / gap) * (markerR + 2)];
      if (needsLeader) {
        if (leaders.some(([s, e]) => segsHit(s, e, start, near))) continue;
        if (points.some((o) => o !== p && segPointDist(start, near, [o.px, o.py]) < markerR + 3)) continue;
        if (placed.some((b) => segRectHit(start, near, b))) continue;
      }
      const wrongSide = Math.abs(slope) > 2 && Math.sign(Math.cos(rad)) === Math.sign(slope);
      const cost = gap + (wrongSide ? 80 : 0) + (Math.sin(rad) < 0 ? 6 : 0);
      if (!best || cost < best.cost) best = { cost, cx, cy, box, needsLeader, start, near };
    }
    if (best) break;
  }
  if (!best) continue;
  label.attr("x", best.cx).attr("y", best.cy).attr("text-anchor", "middle");
  placed.push(best.box);
  if (best.needsLeader) {
    leaders.push([best.start, best.near]);
    leaderLayer.append("line").attr("x1", best.start[0]).attr("y1", best.start[1])
      .attr("x2", best.near[0]).attr("y2", best.near[1]).attr("stroke", MUTED).attr("stroke-width", 1.2);
  }
}

// Markers drawn above the curve and the leaders
g.append("g").selectAll("path").data(points).join("path")
  .attr("transform", (d) => `translate(${d.px},${d.py})`)
  .attr("d", (d) => d3.symbol(classSymbol(d[YEARS]), 380)())
  .attr("fill", (d) => classColor(d[YEARS])).attr("stroke", t.pageBg).attr("stroke-width", 2);
labelLayer.raise();

// Title
const title = "Hype Curve of Climate Technologies · curve-hype-maturity · javascript · d3 · anyplot.ai";
svg.append("text").attr("x", width / 2).attr("y", 46).attr("text-anchor", "middle")
  .attr("fill", t.ink).style("font-size", `${Math.max(16, Math.round(24 * Math.min(1, 67 / title.length)))}px`)
  .style("font-weight", "600").text(title);
