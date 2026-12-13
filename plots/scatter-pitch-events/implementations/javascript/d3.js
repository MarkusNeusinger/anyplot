// anyplot.ai
// scatter-pitch-events: Soccer Pitch Event Map
// Library: d3 7.9.0 | JavaScript 22.22.3
// Quality: pending | Created: 2026-06-21

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Theme: the pitch is a semantic green in both themes (Imprint palette for the events)
const isDark = window.ANYPLOT_THEME === "dark";
const PITCH_BG       = isDark ? "#1e3a28" : "#3a7d44";
const PITCH_LINE_CLR = isDark ? "rgba(255,255,255,0.82)" : "rgba(255,255,255,0.92)";
const GOAL_BG        = isDark ? "#152b1e" : "#2d5e34";

// Constants
const PITCH_L = 105; // FIFA pitch length in metres
const PITCH_W = 68;  // FIFA pitch width in metres
const SUCCESS = "successful"; // outcome drawn filled; any other outcome is drawn hollow

// Marker shapes by event-type position: circle, star, triangle, diamond (path centred on cx, cy)
const SHAPES = [
  { scale: 0.85, path: (cx, cy, r) => `M${cx - r},${cy}a${r},${r} 0 1,0 ${2 * r},0a${r},${r} 0 1,0 ${-2 * r},0Z` },
  { scale: 1.1, path: (cx, cy, r) => {
    let d = "";
    for (let i = 0; i < 10; i++) {
      const a = i * Math.PI / 5 - Math.PI / 2;
      const rad = i % 2 === 0 ? r : r * 0.42;
      d += (i === 0 ? "M" : "L") + (cx + rad * Math.cos(a)) + "," + (cy + rad * Math.sin(a));
    }
    return d + "Z";
  } },
  { scale: 1.05, path: (cx, cy, r) => `M${cx},${cy - r}L${cx + r * 0.866},${cy + r * 0.5}L${cx - r * 0.866},${cy + r * 0.5}Z` },
  { scale: 1.1, path: (cx, cy, r) => `M${cx},${cy - r}L${cx + r * 0.65},${cy}L${cx},${cy + r}L${cx - r * 0.65},${cy}Z` },
];

// Columns: set these to your data's column names
const X = "x (m)";                // role: x
const Y = "y (m)";                // role: y
const EVENT = "event_type";       // role: event_type
const OUTCOME = "outcome";        // role: outcome
const END_X = "end_x (m)";        // role: end_x
const END_Y = "end_y (m)";        // role: end_y

// Data: replace this block with your own records, one object per event
// (end_x / end_y are null for events without a trajectory, such as tackles)
const data = (() => {
  const rows = [];
  // Deterministic LCG for reproducible data
  let seed = 12345;
  const rand = () => { seed = (seed * 1664525 + 1013904223) >>> 0; return seed / 4294967295; };
  const rr = (lo, hi) => lo + rand() * (hi - lo);
  const outcome = (ok) => (ok ? "successful" : "unsuccessful");

  // 60 passes with end positions
  for (let i = 0; i < 60; i++) {
    const x = rr(5, 95), y = rr(3, 65);
    const ang = rr(-0.65, 0.65);
    const dist = rr(8, 26);
    rows.push({
      [X]: x, [Y]: y, [EVENT]: "pass",
      [END_X]: Math.min(103, Math.max(2, x + Math.cos(ang) * dist)),
      [END_Y]: Math.min(66, Math.max(2, y + Math.sin(ang) * dist)),
      [OUTCOME]: outcome(rand() > 0.22),
    });
  }
  // 25 shots toward the right goal (arrows point to the goal mouth)
  for (let i = 0; i < 25; i++) {
    const x = rr(60, 103), y = rr(14, 54);
    rows.push({ [X]: x, [Y]: y, [EVENT]: "shot", [END_X]: 105, [END_Y]: rr(29.5, 38.5), [OUTCOME]: outcome(rand() > 0.72) });
  }
  // 20 tackles and 15 interceptions (no arrows)
  for (let i = 0; i < 20; i++) {
    rows.push({ [X]: rr(5, 100), [Y]: rr(3, 65), [EVENT]: "tackle", [END_X]: null, [END_Y]: null, [OUTCOME]: outcome(rand() > 0.4) });
  }
  for (let i = 0; i < 15; i++) {
    rows.push({ [X]: rr(5, 100), [Y]: rr(3, 65), [EVENT]: "interception", [END_X]: null, [END_Y]: null, [OUTCOME]: outcome(rand() > 0.35) });
  }
  return rows;
})();

// Plot: reads only data and the constants above
const eventTypes = Array.from(new Set(data.map((d) => d[EVENT]).filter((v) => v != null)));
const color = d3.scaleOrdinal().domain(eventTypes).range(t.palette);
const shapeOf = (d) => SHAPES[eventTypes.indexOf(d[EVENT]) % SHAPES.length];
const label = (s) => s.charAt(0).toUpperCase() + s.slice(1);

// Layout — maintain the pitch aspect ratio within the drawing area
const margin = { top: 70, right: 50, bottom: 100, left: 50 };
const drawW = width - margin.left - margin.right;
const drawH = height - margin.top - margin.bottom;

const PITCH_RATIO = PITCH_L / PITCH_W;
let pitchW, pitchH;
if (drawW / drawH > PITCH_RATIO) {
  pitchH = drawH;
  pitchW = pitchH * PITCH_RATIO;
} else {
  pitchW = drawW;
  pitchH = pitchW / PITCH_RATIO;
}
const offX = (drawW - pitchW) / 2;
const offY = (drawH - pitchH) / 2;
const mPx  = pitchW / PITCH_L; // pixels per metre (same in x and y due to aspect ratio lock)

// Scales (pitch metres → SVG px within g)
const px = d3.scaleLinear().domain([0, PITCH_L]).range([0, pitchW]);
const py = d3.scaleLinear().domain([0, PITCH_W]).range([0, pitchH]);

// SVG root
const svg = d3.select("#container").append("svg")
  .attr("width", width).attr("height", height);

const g = svg.append("g")
  .attr("transform", `translate(${margin.left + offX},${margin.top + offY})`);

// D3 line generator for pitch outlines — idiomatic D3 shape generator
const lineGen = d3.line().x(d => px(d[0])).y(d => py(d[1]));

// Pitch drawing helpers
function prect(x, y, w, h, fill) {
  g.append("rect")
    .attr("x", px(x)).attr("y", py(y))
    .attr("width", px(x + w) - px(x)).attr("height", py(y + h) - py(y))
    .attr("fill", fill || "none").attr("stroke", PITCH_LINE_CLR).attr("stroke-width", 1.5);
}
function parc(x1, y1, x2, y2, r, sweep) {
  const rp = r * mPx;
  g.append("path")
    .attr("d", `M${px(x1)},${py(y1)} A${rp},${rp} 0 0,${sweep} ${px(x2)},${py(y2)}`)
    .attr("fill", "none").attr("stroke", PITCH_LINE_CLR).attr("stroke-width", 1.5);
}

// Pitch background
g.append("rect").attr("x", 0).attr("y", 0)
  .attr("width", pitchW).attr("height", pitchH).attr("fill", PITCH_BG);

// Goals — 7.32 m wide, 2.44 m deep; extend beyond pitch boundary
const gy1 = (PITCH_W - 7.32) / 2, gy2 = gy1 + 7.32;
g.append("path")
  .attr("d", `M${px(0)},${py(gy1)} L${px(-2.44)},${py(gy1)} L${px(-2.44)},${py(gy2)} L${px(0)},${py(gy2)}`)
  .attr("fill", GOAL_BG).attr("stroke", PITCH_LINE_CLR).attr("stroke-width", 2);
g.append("path")
  .attr("d", `M${px(PITCH_L)},${py(gy1)} L${px(PITCH_L + 2.44)},${py(gy1)} L${px(PITCH_L + 2.44)},${py(gy2)} L${px(PITCH_L)},${py(gy2)}`)
  .attr("fill", GOAL_BG).attr("stroke", PITCH_LINE_CLR).attr("stroke-width", 2);

// Pitch outline via d3.line() — closed polygon from coordinate array
g.append("path")
  .attr("d", lineGen([[0, 0], [PITCH_L, 0], [PITCH_L, PITCH_W], [0, PITCH_W], [0, 0]]))
  .attr("fill", "none").attr("stroke", PITCH_LINE_CLR).attr("stroke-width", 1.5);

// Halfway line via d3.line()
g.append("path")
  .attr("d", lineGen([[PITCH_L / 2, 0], [PITCH_L / 2, PITCH_W]]))
  .attr("fill", "none").attr("stroke", PITCH_LINE_CLR).attr("stroke-width", 1.5);

// Centre circle and spot
g.append("circle").attr("cx", px(PITCH_L / 2)).attr("cy", py(PITCH_W / 2)).attr("r", 9.15 * mPx)
  .attr("fill", "none").attr("stroke", PITCH_LINE_CLR).attr("stroke-width", 1.5);
g.append("circle").attr("cx", px(PITCH_L / 2)).attr("cy", py(PITCH_W / 2)).attr("r", 3.5)
  .attr("fill", PITCH_LINE_CLR);

// Penalty areas (FIFA: 16.5 m deep, 40.3 m wide; goal area: 5.5 m deep, 18.3 m wide)
prect(0, (PITCH_W - 40.3) / 2, 16.5, 40.3);
prect(0, (PITCH_W - 18.3) / 2, 5.5, 18.3);
prect(PITCH_L - 16.5, (PITCH_W - 40.3) / 2, 16.5, 40.3);
prect(PITCH_L - 5.5, (PITCH_W - 18.3) / 2, 5.5, 18.3);

// Penalty spots (11 m from each goal line)
g.append("circle").attr("cx", px(11)).attr("cy", py(PITCH_W / 2)).attr("r", 3).attr("fill", PITCH_LINE_CLR);
g.append("circle").attr("cx", px(PITCH_L - 11)).attr("cy", py(PITCH_W / 2)).attr("r", 3).attr("fill", PITCH_LINE_CLR);

// Penalty arcs via d3.arc() — shape generator with transform for positioning
// d3.arc() angles are clockwise from north; for point (dx,dy) in SVG: angle = atan2(dx, -dy)
const ady_m = Math.sqrt(9.15 * 9.15 - 5.5 * 5.5); // vertical reach at the penalty area edge
const pArcGen = d3.arc().innerRadius(9.15 * mPx).outerRadius(9.15 * mPx);

// Left arc: CW from upper-right intersection to lower-right (visible right of penalty spot)
g.append("path")
  .attr("d", pArcGen.startAngle(Math.atan2(5.5, ady_m)).endAngle(Math.atan2(5.5, -ady_m))())
  .attr("transform", `translate(${px(11)},${py(PITCH_W / 2)})`)
  .attr("fill", "none").attr("stroke", PITCH_LINE_CLR).attr("stroke-width", 1.5);

// Right arc: CW from lower-left intersection to upper-left (visible left of penalty spot)
const rArcStart = ((Math.atan2(-5.5, -ady_m) % (2 * Math.PI)) + 2 * Math.PI) % (2 * Math.PI);
const rArcEnd   = ((Math.atan2(-5.5,  ady_m) % (2 * Math.PI)) + 2 * Math.PI) % (2 * Math.PI);
g.append("path")
  .attr("d", pArcGen.startAngle(rArcStart).endAngle(rArcEnd)())
  .attr("transform", `translate(${px(PITCH_L - 11)},${py(PITCH_W / 2)})`)
  .attr("fill", "none").attr("stroke", PITCH_LINE_CLR).attr("stroke-width", 1.5);

// Corner arcs (radius 1 m); sweep directions keep the arc inside the pitch
parc(1, 0, 0, 1, 1, 1);
parc(PITCH_L - 1, 0, PITCH_L, 1, 1, 0);
parc(0, PITCH_W - 1, 1, PITCH_W, 1, 1);
parc(PITCH_L, PITCH_W - 1, PITCH_L - 1, PITCH_W, 1, 0);

// Arrow marker definitions, one per event type
const defs = svg.append("defs");
eventTypes.forEach((tp, i) => {
  defs.append("marker").attr("id", `arr-${i}`)
    .attr("viewBox", "0 -4 8 8").attr("refX", 7).attr("refY", 0)
    .attr("markerWidth", 5).attr("markerHeight", 5).attr("orient", "auto")
    .append("path").attr("d", "M0,-4L8,0L0,4Z")
    .attr("fill", color(tp)).attr("opacity", 0.9);
});

// Arrow lines for every event with an end position; lower opacity for unsuccessful ones
g.selectAll(".ev-arr")
  .data(data.filter((d) => d[X] != null && d[Y] != null && d[END_X] != null && d[END_Y] != null))
  .join("line").attr("class", "ev-arr")
  .attr("x1", (d) => px(d[X])).attr("y1", (d) => py(d[Y]))
  .attr("x2", (d) => px(d[END_X])).attr("y2", (d) => py(d[END_Y]))
  .attr("stroke", (d) => color(d[EVENT]))
  .attr("stroke-width", 1.2)
  .attr("opacity", (d) => (d[OUTCOME] === SUCCESS ? 0.7 : 0.18))
  .attr("marker-end", (d) => `url(#arr-${eventTypes.indexOf(d[EVENT])})`);

// Event markers — filled = successful, hollow = unsuccessful
const MR = mPx * 0.9;
g.selectAll(".ev-mark")
  .data(data.filter((d) => d[X] != null && d[Y] != null && d[EVENT] != null))
  .join("path").attr("class", "ev-mark")
  .attr("d", (d) => shapeOf(d).path(px(d[X]), py(d[Y]), MR * shapeOf(d).scale))
  .attr("fill", (d) => (d[OUTCOME] === SUCCESS ? color(d[EVENT]) : "none"))
  .attr("stroke", (d) => color(d[EVENT]))
  .attr("stroke-width", 1.8)
  .attr("opacity", (d) => (d[OUTCOME] === SUCCESS ? 0.9 : 0.55));

// Legend — two rows centred under the pitch
const pitchLeft = margin.left + offX;
const pitchBot  = margin.top + offY + pitchH;
const pcX       = pitchLeft + pitchW / 2;
const lgY1      = pitchBot + 24;
const lgY2      = lgY1 + 30;
const LR        = 9;
const tSp       = 185;
const tX0       = pcX - tSp * (eventTypes.length - 1) / 2;

eventTypes.forEach((tp, i) => {
  const lx = tX0 + i * tSp;
  const lg = svg.append("g");
  lg.append("path").attr("d", SHAPES[i % SHAPES.length].path(lx, lgY1, LR))
    .attr("fill", color(tp)).attr("opacity", 0.9);
  lg.append("text").attr("x", lx + LR + 7).attr("y", lgY1 + 5)
    .attr("fill", t.ink).style("font-size", "14px").text(label(tp));
});

// Outcome row — filled circle uses palette[0] to communicate the encoding clearly
const oSp = 220;
const oX0 = pcX - oSp / 2;
svg.append("circle").attr("cx", oX0).attr("cy", lgY2).attr("r", LR)
  .attr("fill", t.palette[0]).attr("opacity", 0.9);
svg.append("text").attr("x", oX0 + LR + 7).attr("y", lgY2 + 5)
  .attr("fill", t.ink).style("font-size", "14px").text(`${label(SUCCESS)} (filled)`);
svg.append("circle").attr("cx", oX0 + oSp).attr("cy", lgY2).attr("r", LR)
  .attr("fill", "none").attr("stroke", t.inkSoft).attr("stroke-width", 1.8).attr("opacity", 0.9);
svg.append("text").attr("x", oX0 + oSp + LR + 7).attr("y", lgY2 + 5)
  .attr("fill", t.ink).style("font-size", "14px").text("Unsuccessful (hollow)");

// Title
svg.append("text").attr("x", width / 2).attr("y", 46)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink).style("font-size", "22px").style("font-weight", "600")
  .text("scatter-pitch-events · javascript · d3 · anyplot.ai");
