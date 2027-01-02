// anyplot.ai
// scatter-shot-chart: Basketball Shot Chart
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;
const THEME = window.ANYPLOT_THEME;
const { width, height } = window.ANYPLOT_SIZE;

// Imprint palette: made = brand green (pos 1), missed = matte red (semantic anchor for loss/error)
const COLOR_MADE = t.palette[0];
const COLOR_MISSED = t.palette[4];

// Deterministic LCG — the browser has no seeded Math.random
function makeLcg(seed) {
  let s = seed >>> 0;
  return () => {
    s = (Math.imul(s, 1664525) + 1013904223) >>> 0;
    return s / 4294967296;
  };
}

// Columns: set these to your data's column names
const X = "x (ft)"; // role: x
const Y = "y (ft)"; // role: y
const MADE = "made"; // role: made
const SHOT_TYPE = "shot_type"; // role: shot_type

// Court constants (feet, origin = basket center on the baseline axis)
const BASKET_Y = 5.25; // basket center, measured from the baseline
const ARC_R = 23.75; // three-point radius at the top
const CORNER_X = 22; // three-point line in the corners
const CORNER_END_Y = BASKET_Y + Math.sqrt(ARC_R ** 2 - CORNER_X ** 2); // where the corner lines meet the arc
const RIM_R = 4; // restricted-area radius
const BOARD_Y = 4; // backboard, measured from the baseline
const LANE_HALF_W = 8; // half the width of the paint

// Data: replace this block with your own records, one object per row
// Clusters: [cx, cy, spreadX, spreadY, madeRate, weight]
const CLUSTERS = [
  [0, 5.5, 1.8, 1.5, 0.62, 0.12], // at-rim
  [0, 16.0, 2.0, 1.5, 0.38, 0.07], // mid-range top
  [-7, 13.0, 2.5, 2.0, 0.37, 0.07], // left mid
  [7, 13.0, 2.5, 2.0, 0.37, 0.07], // right mid
  [-21, 6.5, 1.5, 2.5, 0.38, 0.09], // left corner 3
  [21, 6.5, 1.5, 2.5, 0.38, 0.09], // right corner 3
  [-18, 18.0, 2.5, 2.5, 0.34, 0.1], // left wing 3
  [18, 18.0, 2.5, 2.5, 0.34, 0.1], // right wing 3
  [0, 28.0, 2.5, 1.5, 0.35, 0.1], // top of 3-point arc
  [-12, 23.0, 2.5, 2.0, 0.33, 0.1], // left 3
  [12, 23.0, 2.5, 2.0, 0.33, 0.1], // right 3
  [0, 9.5, 3.5, 2.5, 0.4, 0.09], // paint
];
const rng = makeLcg(42);
const clusterWeight = d3.sum(CLUSTERS, (c) => c[5]);
const data = d3.range(420).map(() => {
  const pick = rng() * clusterWeight;
  let acc = 0;
  let cl = CLUSTERS[CLUSTERS.length - 1];
  for (const c of CLUSTERS) {
    acc += c[5];
    if (pick <= acc) { cl = c; break; }
  }
  // Box-Muller normal pair
  const u1 = Math.max(rng(), 1e-9), u2 = rng();
  const mag = Math.sqrt(-2 * Math.log(u1));
  const sx = cl[0] + cl[2] * mag * Math.cos(2 * Math.PI * u2);
  let sy = cl[1] + cl[3] * mag * Math.sin(2 * Math.PI * u2);
  if (sx < -25 || sx > 25 || sy < 0 || sy > 47) return null; // off the court: no attempt recorded
  // Nobody shoots from behind the backboard: in the lane a shot lies at least half a foot in front of the board
  if (Math.abs(sx) <= LANE_HALF_W && sy < BOARD_Y + 0.5) sy = 2 * (BOARD_Y + 0.5) - sy;
  const dist = Math.hypot(sx, sy - BASKET_Y);
  const isThree = dist > ARC_R || (Math.abs(sx) > CORNER_X && sy < CORNER_END_Y);
  return {
    [X]: sx,
    [Y]: sy,
    [MADE]: rng() < cl[4],
    [SHOT_TYPE]: isThree ? "3-pointer" : "2-pointer",
  };
}).filter((d) => d !== null);

// Plot: reads only data and the constants above
const shots = data.filter((d) => d[X] != null && d[Y] != null && d[MADE] != null);

const margin = { top: 80, right: 50, bottom: 30, left: 50 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// One uniform scale (px per foot) so the arcs stay circular; court is 50 ft x 47 ft
const FT = Math.min(iw / 50, ih / 47);
const courtW = 50 * FT, courtH = 47 * FT;
const xSc = d3.scaleLinear().domain([-25, 25]).range([0, courtW]);
const ySc = d3.scaleLinear().domain([0, 47]).range([courtH, 0]);

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g")
  .attr("transform", `translate(${margin.left + (iw - courtW) / 2},${margin.top + (ih - courtH) / 2})`);

// Court floor tint
g.append("rect")
  .attr("width", courtW).attr("height", courtH)
  .attr("fill", THEME === "dark" ? "#3A2B12" : "#D4B483").attr("fill-opacity", 0.18);

const LC = t.inkSoft;
const LW = 2;
const line = d3.line().x((p) => xSc(p[0])).y((p) => ySc(p[1]));

// Court outline, half-court line, paint and three-point corner lines as polylines
const COURT_LINES = [
  [[-25, 47], [-25, 0], [25, 0], [25, 47], [-25, 47]], // boundary + half-court line
  [[-8, 0], [-8, 19], [8, 19], [8, 0]], // paint / key (16 ft wide, free-throw line at 19 ft)
  [[-3, BOARD_Y], [3, BOARD_Y]], // backboard (6 ft wide)
  [[-CORNER_X, 0], [-CORNER_X, CORNER_END_Y]], // left corner three
  [[CORNER_X, 0], [CORNER_X, CORNER_END_Y]], // right corner three
];
g.selectAll(".court").data(COURT_LINES).join("path")
  .attr("d", (pts) => line(pts))
  .attr("fill", "none").attr("stroke", LC).attr("stroke-width", LW);

// Arcs via d3.path: canvas angles run clockwise from +x, so "up" (toward midcourt) is 3π/2
function arcAt(cx, cy, r, a0, a1, dash) {
  const p = d3.path();
  p.arc(xSc(cx), ySc(cy), r * FT, a0, a1);
  g.append("path").attr("d", p.toString())
    .attr("fill", "none").attr("stroke", LC).attr("stroke-width", LW)
    .attr("stroke-dasharray", dash || null);
}
const UP = 1.5 * Math.PI;
// Three-point arc between the corner lines
const cornerAngle = Math.atan2(CORNER_X, CORNER_END_Y - BASKET_Y);
arcAt(0, BASKET_Y, ARC_R, UP - cornerAngle, UP + cornerAngle);
// Restricted area (half circle toward midcourt)
arcAt(0, BASKET_Y, RIM_R, Math.PI, 2 * Math.PI);
// Free-throw circle: solid half toward midcourt, dashed half inside the key
arcAt(0, 19, 6, Math.PI, 2 * Math.PI);
arcAt(0, 19, 6, 0, Math.PI, "7,5");

// Zone FG% annotations, computed from the shots; drawn before markers so shots sit on top.
// Only 2-pointers and 3-pointers count; free throws belong to no zone.
const zoneOf = (d) => {
  if (d[SHOT_TYPE] === "3-pointer") return "Three";
  if (d[SHOT_TYPE] !== "2-pointer") return null;
  return Math.hypot(d[X], d[Y] - BASKET_Y) <= RIM_R ? "Rim" : "Mid";
};
const pct = (zone) => {
  const rows = shots.filter((d) => zoneOf(d) === zone);
  return rows.length ? Math.round((100 * rows.filter((d) => d[MADE]).length) / rows.length) : null;
};
const ZONE_LABELS = [["Three", "Three-pointers"], ["Mid", "Mid-range"], ["Rim", "At the rim"]]
  .map(([zone, name]) => ({ name, value: pct(zone) }))
  .filter((z) => z.value !== null) // a zone without shots gets no percentage
  .map((z, i) => ({ x: 0, y: 43 - 3 * i, text: `${z.name} · ${z.value}%`, anchor: "middle" }));
ZONE_LABELS.forEach(({ x, y, text, anchor }) => {
  const label = g.append("text")
    .attr("x", xSc(x)).attr("y", ySc(y)).attr("text-anchor", anchor)
    .attr("fill", t.inkSoft).style("font-size", "15px").style("font-weight", "600")
    .text(text);
  const b = label.node().getBBox();
  g.insert("rect", "text")
    .attr("x", b.x - 6).attr("y", b.y - 3).attr("width", b.width + 12).attr("height", b.height + 6)
    .attr("fill", t.elevatedBg).attr("fill-opacity", 0.72).attr("rx", 3);
});

// Missed = X (rotated cross), made = circle: shape and colour both carry the outcome
const MARKER_AREA = 180;
const crossPath = d3.symbol().type(d3.symbolCross).size(MARKER_AREA)();
const madeRows = shots.filter((d) => d[MADE]);
const missedRows = shots.filter((d) => !d[MADE]);

g.selectAll(".miss").data(missedRows).join("path")
  .attr("d", crossPath)
  .attr("transform", (d) => `translate(${xSc(d[X])},${ySc(d[Y])}) rotate(45)`)
  .attr("fill", COLOR_MISSED).attr("fill-opacity", 0.65)
  .attr("stroke", t.pageBg).attr("stroke-width", 0.8)
  .append("title").text((d) => `Missed ${d[SHOT_TYPE]} at (${d[X].toFixed(1)}, ${d[Y].toFixed(1)}) ft`);

g.selectAll(".make").data(madeRows).join("circle")
  .attr("cx", (d) => xSc(d[X])).attr("cy", (d) => ySc(d[Y]))
  .attr("r", 7)
  .attr("fill", COLOR_MADE).attr("fill-opacity", 0.85)
  .attr("stroke", t.pageBg).attr("stroke-width", 0.8)
  .append("title").text((d) => `Made ${d[SHOT_TYPE]} at (${d[X].toFixed(1)}, ${d[Y].toFixed(1)}) ft`);

// Rim (18 in diameter → 0.75 ft radius), drawn over the shots so the basket stays visible
g.append("circle")
  .attr("cx", xSc(0)).attr("cy", ySc(BASKET_Y)).attr("r", 0.75 * FT)
  .attr("fill", "none").attr("stroke", t.ink).attr("stroke-width", 3.5);

// Legend, top-left of the court
const lgX = margin.left + (iw - courtW) / 2 + 16, lgY = margin.top + (ih - courtH) / 2 + 16;
svg.append("rect")
  .attr("x", lgX).attr("y", lgY).attr("width", 200).attr("height", 76)
  .attr("fill", t.elevatedBg).attr("rx", 6).attr("fill-opacity", 0.92)
  .attr("stroke", t.grid).attr("stroke-width", 1);
[
  { label: `Made (${madeRows.length})`, color: COLOR_MADE, circle: true },
  { label: `Missed (${missedRows.length})`, color: COLOR_MISSED, circle: false },
].forEach((d, i) => {
  const cx = lgX + 24, cy = lgY + 22 + i * 32;
  if (d.circle) {
    svg.append("circle").attr("cx", cx).attr("cy", cy).attr("r", 7)
      .attr("fill", d.color).attr("stroke", t.pageBg).attr("stroke-width", 1);
  } else {
    svg.append("path").attr("d", crossPath)
      .attr("transform", `translate(${cx},${cy}) rotate(45)`)
      .attr("fill", d.color).attr("stroke", t.pageBg).attr("stroke-width", 1);
  }
  svg.append("text").attr("x", cx + 22).attr("y", cy + 5)
    .attr("fill", t.inkSoft).style("font-size", "16px").text(d.label);
});

// Title
svg.append("text")
  .attr("x", width / 2).attr("y", 48).attr("text-anchor", "middle")
  .attr("fill", t.ink).style("font-size", "22px").style("font-weight", "600")
  .text("scatter-shot-chart · javascript · d3 · anyplot.ai");
