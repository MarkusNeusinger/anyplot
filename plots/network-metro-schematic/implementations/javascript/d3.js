// anyplot.ai
// network-metro-schematic: Schematic Metro Map with Lines and Interchanges
// Library: d3 7.9.2 | JavaScript 22.24.0
// Quality: 87/100 | Created: 2026-12-24
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Constants
const STROKE = 9; // line stroke width in CSS px
const TRACK_GAP = 12; // centre-to-centre distance of parallel strokes on shared track
const HUB_RADIUS = 10; // half the width of an interchange symbol
const HUB_OUTLINE = 3.5;
const TICK_REACH = 7; // how far a station tick reaches past the stroke edge
const LABEL_SIZE = 14;

// Columns: set these to your data's column names
const LINE = "Study track"; // role: line
const STOP_ORDER = "Stop order"; // role: stop_order
const STATION = "Course module"; // role: station
const GRID_X = "x"; // role: x
const GRID_Y = "y"; // role: y

// Data: replace this block with your own records, one object per row
// (a row with station null is a bend point between two stops)
const tracks = {
  "Theory": [
    ["Mathematical Methods", 0, 4], ["Classical Mechanics", 2, 4], ["Electrodynamics", 4, 4],
    ["Quantum Mechanics", 6, 4], ["Statistical Physics", 8, 4], ["Quantum Field Theory", 10, 4],
    ["Particle Phenomenology", 12, 4], ["Beyond the Standard Model", 14, 4],
  ],
  "Astrophysics": [
    ["Observational Astronomy", 2, 0], ["Stellar Structure", 3, 1], ["Radiative Processes", 4, 2],
    ["Atomic Physics", 5, 3], ["Quantum Mechanics", 6, 4], ["Solid State Physics", 6, 5],
    ["Nuclear Astrophysics", 7, 6], [null, 8, 7], ["General Relativity", 10, 7], ["Cosmology", 12, 7],
    ["Gravitational Waves", 14, 7],
  ],
  "Experimental": [
    ["Lab Fundamentals", 6, 8], ["Electronics", 6, 7], ["Optics", 6, 6], ["Solid State Physics", 6, 5],
    ["Quantum Mechanics", 6, 4], ["Data Analysis", 6, 3], ["Signal Processing", 6, 2],
    ["Detector Physics", 6, 1], [null, 5, 0], ["Accelerator Lab", 4, 0],
  ],
  "Computational": [
    ["Programming", 0, 7], ["Numerical Methods", 2, 7], [null, 3, 7], ["Scientific Computing", 4, 6],
    ["Monte Carlo Methods", 5, 5], ["Quantum Mechanics", 6, 4], ["Data Analysis", 6, 3],
    ["Signal Processing", 6, 2], [null, 7, 1], ["Machine Learning", 9, 1],
    ["High-Performance Computing", 11, 1], ["Quantum Computing", 13, 1],
  ],
};
const data = Object.entries(tracks).flatMap(([track, stops]) =>
  stops.map(([name, x, y], i) => ({
    [LINE]: track, [STOP_ORDER]: i + 1, [STATION]: name, [GRID_X]: x, [GRID_Y]: y,
  })),
);

// Plot: reads only data and the constants above
const rows = data.filter(
  (d) => d[LINE] != null && d[STOP_ORDER] != null && d[GRID_X] != null && d[GRID_Y] != null,
);
const lineNames = [...new Set(rows.map((d) => d[LINE]))];
const color = d3.scaleOrdinal(lineNames, t.palette);

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height)
  .style("font-family", '-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif');

// Title, scaled down from 22px when longer than the 67-character baseline
const title = "Physics Degree Pathways · network-metro-schematic · javascript · d3 · anyplot.ai";
svg.append("text").attr("x", width / 2).attr("y", 42).attr("text-anchor", "middle")
  .attr("fill", t.ink).style("font-size", `${Math.round(22 * Math.min(1, 67 / title.length))}px`)
  .style("font-weight", "600").text(title);

// Legend: every line named with a stroke sample, one row under the title
const legend = svg.append("g");
const legendTitle = legend.append("text").attr("y", 5).attr("fill", t.inkSoft).style("font-size", "16px")
  .text(`${LINE}:`);
const items = legend.selectAll("g").data(lineNames).join("g");
items.append("line").attr("x2", 40).attr("stroke", color).attr("stroke-width", STROKE)
  .attr("stroke-linecap", "round");
items.append("text").attr("x", 52).attr("y", 5).attr("fill", t.ink).style("font-size", "16px").text((d) => d);
let legendX = legendTitle.node().getComputedTextLength() + 20;
items.attr("transform", function () {
  const x = legendX;
  legendX += 52 + d3.select(this).select("text").node().getComputedTextLength() + 36;
  return `translate(${x},0)`;
});
legend.attr("transform", `translate(${(width - legendX + 36) / 2},82)`);

// Equal x and y scales: one pixels-per-unit factor, the map centred in its area
const area = { left: 70, right: width - 70, top: 130, bottom: height - 55 };
const [x0, x1] = d3.extent(rows, (d) => d[GRID_X]);
const [y0, y1] = d3.extent(rows, (d) => d[GRID_Y]);
const k = Math.min((area.right - area.left) / (x1 - x0 || 1), (area.bottom - area.top) / (y1 - y0 || 1));
const cx = (area.left + area.right) / 2;
const cy = (area.top + area.bottom) / 2;
const sx = d3.scaleLinear([x0, x1], [cx - ((x1 - x0) / 2) * k, cx + ((x1 - x0) / 2) * k]);
const sy = d3.scaleLinear([y0, y1], [cy + ((y1 - y0) / 2) * k, cy - ((y1 - y0) / 2) * k]);

// Each line's stops in order, consecutive duplicates removed
const paths = new Map(lineNames.map((name) => [name, d3.sort(rows.filter((d) => d[LINE] === name), (d) => d[STOP_ORDER])
  .filter((d, i, arr) => i === 0 || d[GRID_X] !== arr[i - 1][GRID_X] || d[GRID_Y] !== arr[i - 1][GRID_Y])]));

// Shared track: every segment knows which lines run along it
const keyOf = (d) => `${d[GRID_X]},${d[GRID_Y]}`;
const segKey = (a, b) => [keyOf(a), keyOf(b)].sort().join("|");
const segUsers = new Map();
for (const [name, stops] of paths) {
  for (let i = 1; i < stops.length; i++) {
    const key = segKey(stops[i - 1], stops[i]);
    if (!segUsers.has(key)) segUsers.set(key, []);
    if (!segUsers.get(key).includes(name)) segUsers.get(key).push(name);
  }
}

// Offset each line at right angles to a shared segment, joining segments at their offset corners
const cross = (a, b) => a[0] * b[1] - a[1] * b[0];
const drawn = new Map(); // line -> { points of the stroke, screen position of every stop }
for (const [name, stops] of paths) {
  const segs = [];
  for (let i = 1; i < stops.length; i++) {
    const a = [sx(stops[i - 1][GRID_X]), sy(stops[i - 1][GRID_Y])];
    const b = [sx(stops[i][GRID_X]), sy(stops[i][GRID_Y])];
    const flip = a[0] > b[0] || (a[0] === b[0] && a[1] > b[1]); // one normal per segment, whatever the travel direction
    const [p, q] = flip ? [b, a] : [a, b];
    const len = Math.hypot(q[0] - p[0], q[1] - p[1]);
    const users = segUsers.get(segKey(stops[i - 1], stops[i]));
    const shift = (users.indexOf(name) - (users.length - 1) / 2) * TRACK_GAP;
    const off = [(-(q[1] - p[1]) / len) * shift, ((q[0] - p[0]) / len) * shift];
    segs.push({ a: [a[0] + off[0], a[1] + off[1]], b: [b[0] + off[0], b[1] + off[1]], dir: [b[0] - a[0], b[1] - a[1]] });
  }
  const points = [];
  const stopPos = [];
  stops.forEach((d, j) => {
    if (segs.length === 0) {
      const p = [sx(d[GRID_X]), sy(d[GRID_Y])];
      points.push(p);
      stopPos.push(p);
    } else if (j === 0 || j === stops.length - 1) {
      const p = j === 0 ? segs[0].a : segs[j - 1].b;
      points.push(p);
      stopPos.push(p);
    } else {
      const s0 = segs[j - 1];
      const s1 = segs[j];
      const denom = cross(s0.dir, s1.dir);
      if (Math.abs(denom) > 1e-6) {
        const u = cross([s1.a[0] - s0.a[0], s1.a[1] - s0.a[1]], s1.dir) / denom;
        const p = [s0.a[0] + u * s0.dir[0], s0.a[1] + u * s0.dir[1]];
        points.push(p);
        stopPos.push(p);
      } else {
        points.push(s0.b, s1.a);
        stopPos.push([(s0.b[0] + s1.a[0]) / 2, (s0.b[1] + s1.a[1]) / 2]);
      }
    }
  });
  drawn.set(name, { points, stopPos });
}

// Stations: one per position, an interchange when more than one line stops there
const stations = new Map();
for (const [name, stops] of paths) {
  stops.forEach((d, j) => {
    if (d[STATION] == null) return;
    const key = keyOf(d);
    if (!stations.has(key)) stations.set(key, { name: d[STATION], lines: new Set(), pos: [], dirs: [] });
    const st = stations.get(key);
    st.lines.add(name);
    st.pos.push(drawn.get(name).stopPos[j]);
    const prev = stops[Math.max(j - 1, 0)];
    const next = stops[Math.min(j + 1, stops.length - 1)];
    st.dirs.push([next[GRID_X] - prev[GRID_X], prev[GRID_Y] - next[GRID_Y]]);
  });
}
for (const st of stations.values()) {
  st.hub = st.lines.size > 1;
  // the interchange symbol spans the two stop positions farthest apart
  let best = [st.pos[0], st.pos[0]];
  for (const p of st.pos) for (const q of st.pos) {
    if (Math.hypot(p[0] - q[0], p[1] - q[1]) > Math.hypot(best[0][0] - best[1][0], best[0][1] - best[1][1])) best = [p, q];
  }
  st.span = best;
  st.centre = [(best[0][0] + best[1][0]) / 2, (best[0][1] + best[1][1]) / 2];
  const [dx, dy] = st.dirs[0];
  const len = Math.hypot(dx, dy) || 1;
  st.normal = [-dy / len, dx / len];
}

// Obstacles for the labels: every stroke and every interchange symbol, as capsules
const obstacles = [];
for (const { points } of drawn.values()) {
  for (let i = 1; i < points.length; i++) obstacles.push({ a: points[i - 1], b: points[i], r: STROKE / 2 + 3 });
}
for (const st of stations.values()) {
  if (st.hub) obstacles.push({ a: st.span[0], b: st.span[1], r: HUB_RADIUS + HUB_OUTLINE + 2, owner: st });
}

// A segment hits a box when it clips into it (Liang–Barsky)
const hitsBox = (a, b, box) => {
  let lo = 0;
  let hi = 1;
  const d = [b[0] - a[0], b[1] - a[1]];
  for (const [p, q] of [[-d[0], a[0] - box.x0], [d[0], box.x1 - a[0]], [-d[1], a[1] - box.y0], [d[1], box.y1 - a[1]]]) {
    if (p === 0) {
      if (q < 0) return false;
    } else if (p < 0) lo = Math.max(lo, q / p);
    else hi = Math.min(hi, q / p);
  }
  return lo <= hi;
};

// Place every name beside its station, on the first side clear of strokes, symbols and other names
const measure = svg.append("text").style("font-size", `${LABEL_SIZE}px`);
const placed = [];
const order = [...stations.values()].sort((a, b) => b.hub - a.hub);
const compass = [[1, 0], [-1, 0], [0, -1], [0, 1], [1, -1], [-1, -1], [1, 1], [-1, 1]];
for (const st of order) {
  measure.style("font-weight", st.hub ? "700" : "400").text(st.name);
  const w = measure.node().getComputedTextLength();
  const h = LABEL_SIZE;
  const n = st.normal.map(Math.round);
  const sides = [n, n.map((v) => -v), ...compass].filter(([a, b]) => a !== 0 || b !== 0);
  let choice = null;
  for (const [dx, dy] of sides) {
    const base = st.hub
      ? [st.centre[0] + dx * (Math.abs(st.span[0][0] - st.span[1][0]) / 2), st.centre[1] + dy * (Math.abs(st.span[0][1] - st.span[1][1]) / 2)]
      : st.pos[0];
    const gap = (st.hub ? HUB_RADIUS + HUB_OUTLINE : STROKE / 2 + TICK_REACH) + 6;
    const ax = base[0] + dx * gap * (dy !== 0 && dx !== 0 ? 0.75 : 1);
    const ay = base[1] + dy * gap * (dy !== 0 && dx !== 0 ? 0.75 : 1);
    const bx = dx > 0 ? ax : dx < 0 ? ax - w : ax - w / 2;
    const by = dy > 0 ? ay : dy < 0 ? ay - h : ay - h / 2;
    const box = { x0: bx - 2, x1: bx + w + 2, y0: by - 2, y1: by + h + 2 };
    let cost = obstacles.filter((o) => o.owner !== st && hitsBox(o.a, o.b, { x0: box.x0 - o.r, x1: box.x1 + o.r, y0: box.y0 - o.r, y1: box.y1 + o.r })).length;
    cost += placed.filter((p) => box.x0 < p.x1 && box.x1 > p.x0 && box.y0 < p.y1 && box.y1 > p.y0).length;
    if (box.x0 < 8 || box.x1 > width - 8 || box.y0 < 100 || box.y1 > height - 8) cost += 10;
    if (!choice || cost < choice.cost) choice = { cost, box, bx, by, side: [dx, dy] };
    if (cost === 0) break;
  }
  placed.push(choice.box);
  st.label = choice;
}
measure.remove();

// Line strokes
const map = svg.append("g");
const stroke = d3.line();
const stationList = [...stations.values()];
const hubs = stationList.filter((st) => st.hub);
map.append("g").selectAll("path").data(drawn).join("path")
  .attr("d", ([, { points }]) => stroke(points)).attr("fill", "none").attr("stroke", ([name]) => color(name))
  .attr("stroke-width", STROKE).attr("stroke-linejoin", "round").attr("stroke-linecap", "round");

// Ordinary stations: a tick in the line's colour, on the side of the name, reaching past the stroke
const reach = STROKE / 2 + TICK_REACH;
const tickSide = (st) => (st.normal[0] * st.label.side[0] + st.normal[1] * st.label.side[1] >= 0 ? reach : -reach);
map.append("g").selectAll("line").data(stationList.filter((st) => !st.hub)).join("line")
  .attr("x1", (st) => st.pos[0][0]).attr("y1", (st) => st.pos[0][1])
  .attr("x2", (st) => st.pos[0][0] + st.normal[0] * tickSide(st))
  .attr("y2", (st) => st.pos[0][1] + st.normal[1] * tickSide(st))
  .attr("stroke", (st) => color([...st.lines][0])).attr("stroke-width", 5).attr("stroke-linecap", "butt");

// Interchanges: one page-coloured symbol outlined in the text colour, spanning every line that meets there
const hubLayer = map.append("g").selectAll("g").data(hubs).join("g")
  .attr("stroke-linecap", "round");
hubLayer.append("path").attr("d", (st) => stroke(st.span)).attr("stroke", t.ink)
  .attr("stroke-width", 2 * (HUB_RADIUS + HUB_OUTLINE));
hubLayer.append("path").attr("d", (st) => stroke(st.span)).attr("stroke", t.pageBg)
  .attr("stroke-width", 2 * HUB_RADIUS);

// Station names
map.append("g").selectAll("text").data(stationList).join("text")
  .attr("x", (st) => st.label.bx).attr("y", (st) => st.label.by + LABEL_SIZE * 0.8)
  .attr("fill", (st) => (st.hub ? t.ink : t.inkSoft)).style("font-size", `${LABEL_SIZE}px`)
  .style("font-weight", (st) => (st.hub ? "700" : "400")).text((st) => st.name);
