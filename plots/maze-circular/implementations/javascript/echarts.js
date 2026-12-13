// anyplot.ai
// maze-circular: Circular Maze Puzzle
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13
//# anyplot-orientation: square
//
// ECharts has no native maze primitive, so the maze is built by hand: a graph
// of one center hub plus ring x sector cells, carved into a spanning tree via
// randomized DFS (recursive backtracker). A spanning tree connects every cell
// through exactly one path, which is what guarantees the maze has exactly one
// solution from the outer entry to the center goal -- no loops, no shortcuts.
// The walls are drawn as polylines (arcs approximated by sampled points) and
// straight radial segments inside a single hidden-axis custom series so the
// geometry maps 1:1 onto the mount's actual pixel scale via api.coord().

const t = window.ANYPLOT_TOKENS;

// --- Maze parameters (one concrete scenario: 7 rings, medium difficulty) ---
const RINGS = 7;
const SECTORS = 12;
const DIFFICULTY = "medium";
const SEED = 42;
const HUB_RADIUS = 0.12; // fraction of the outer radius reserved for the goal hub
const OUTER_RADIUS = 1.0;
const RING_WIDTH = (OUTER_RADIUS - HUB_RADIUS) / RINGS;
const ANGLE_STEP = (2 * Math.PI) / SECTORS;
const ANGLE_OFFSET = Math.PI / 2; // sector 0 starts at 12 o'clock

// Data: the maze is generated from the parameters above; replace this block
// with your own { passages, entrySector } to draw another maze
// --- Deterministic RNG (mulberry32) -----------------------------------------
let seedState = SEED >>> 0;
function rand() {
  seedState = (seedState + 0x6d2b79f5) >>> 0;
  let z = seedState;
  z = Math.imul(z ^ (z >>> 15), z | 1);
  z ^= z + Math.imul(z ^ (z >>> 7), z | 61);
  return ((z ^ (z >>> 14)) >>> 0) / 4294967296;
}

// --- Graph: "C" (center hub) plus one node per (ring, sector) cell ----------
function cellId(ring, sector) {
  return `${ring}_${sector}`;
}
function ringOf(node) {
  return node === "C" ? -1 : Number(node.split("_")[0]);
}
function neighborsOf(node) {
  if (node === "C") {
    const out = [];
    for (let s = 0; s < SECTORS; s++) out.push(cellId(0, s));
    return out;
  }
  const [ringStr, sectorStr] = node.split("_");
  const ring = Number(ringStr);
  const sector = Number(sectorStr);
  const out = [
    cellId(ring, (sector + 1) % SECTORS),
    cellId(ring, (sector - 1 + SECTORS) % SECTORS),
  ];
  out.push(ring === 0 ? "C" : cellId(ring - 1, sector));
  if (ring < RINGS - 1) out.push(cellId(ring + 1, sector));
  return out;
}
function edgeKey(a, b) {
  return a < b ? `${a}|${b}` : `${b}|${a}`;
}

// DIFFICULTY biases *which* spanning tree the carve picks -- it never adds
// loops, so the exactly-one-solution guarantee always holds. "easy" favors
// moves toward the center (short, direct solution path); "hard" favors
// lateral/outward moves (long, winding solution path with more dead ends).
const RING_MOVE_WEIGHT = {
  easy: { inward: 4, lateral: 1, outward: 0.5 },
  medium: { inward: 1, lateral: 1, outward: 1 },
  hard: { inward: 0.4, lateral: 1, outward: 2 },
}[DIFFICULTY];

function pickWeighted(current, options) {
  const currentRing = ringOf(current);
  const weights = options.map((node) => {
    const nodeRing = ringOf(node);
    if (nodeRing < currentRing) return RING_MOVE_WEIGHT.inward;
    if (nodeRing > currentRing) return RING_MOVE_WEIGHT.outward;
    return RING_MOVE_WEIGHT.lateral;
  });
  let roll = rand() * weights.reduce((sum, w) => sum + w, 0);
  for (let i = 0; i < options.length; i++) {
    roll -= weights[i];
    if (roll <= 0) return options[i];
  }
  return options[options.length - 1];
}

// Randomized DFS (recursive backtracker) -> spanning tree = exactly one path
// between any two cells, which is what guarantees a single maze solution.
const visited = new Set(["C"]);
const passages = new Set();
const stack = ["C"];
while (stack.length > 0) {
  const current = stack[stack.length - 1];
  const options = neighborsOf(current).filter((n) => !visited.has(n));
  if (options.length === 0) {
    stack.pop();
    continue;
  }
  const next = pickWeighted(current, options);
  passages.add(edgeKey(current, next));
  visited.add(next);
  stack.push(next);
}
const data = { passages, entrySector: Math.floor(rand() * SECTORS) };

// Plot: reads only data and the parameters above
const entrySector = data.entrySector;

// --- Geometry helpers --------------------------------------------------------
function angleOf(sector) {
  return ANGLE_OFFSET + sector * ANGLE_STEP;
}
function ringRadius(ringBoundary) {
  return HUB_RADIUS + ringBoundary * RING_WIDTH;
}
function arcPoints(radius, angleStart, angleEnd, steps) {
  const pts = [];
  for (let k = 0; k <= steps; k++) {
    const angle = angleStart + ((angleEnd - angleStart) * k) / steps;
    pts.push([radius * Math.cos(angle), radius * Math.sin(angle)]);
  }
  return pts;
}

// --- One item per drawn element: [x, y, kind, p, q, r, s] --------------------
// kind 0 = hub, 1 = arc wall (p radius, q/r start/end angle),
// 2 = radial wall (p, q = end point), 3 = entry marker (p, q = arrow tail;
// r, s = label anchor). x, y is the item's anchor in data space.
const items = [[0, 0, 0, 0, 0, 0, 0]]; // the hub goes first so walls draw over its rim

for (let ringBoundary = 0; ringBoundary <= RINGS; ringBoundary++) {
  const radius = ringRadius(ringBoundary);
  for (let sector = 0; sector < SECTORS; sector++) {
    let present;
    if (ringBoundary === 0) {
      present = !data.passages.has(edgeKey("C", cellId(0, sector)));
    } else if (ringBoundary === RINGS) {
      present = sector !== entrySector; // outer boundary, minus the entry gap
    } else {
      present = !data.passages.has(
        edgeKey(cellId(ringBoundary - 1, sector), cellId(ringBoundary, sector)),
      );
    }
    if (present) {
      const a0 = angleOf(sector);
      items.push([radius * Math.cos(a0), radius * Math.sin(a0), 1, radius, a0, angleOf(sector + 1), 0]);
    }
  }
}
for (let ring = 0; ring < RINGS; ring++) {
  const innerRadius = ringRadius(ring);
  const outerRadius = ringRadius(ring + 1);
  for (let sector = 0; sector < SECTORS; sector++) {
    const prevSector = (sector - 1 + SECTORS) % SECTORS;
    const present = !data.passages.has(edgeKey(cellId(ring, prevSector), cellId(ring, sector)));
    if (present) {
      const angle = angleOf(sector);
      items.push([
        innerRadius * Math.cos(angle),
        innerRadius * Math.sin(angle),
        2,
        outerRadius * Math.cos(angle),
        outerRadius * Math.sin(angle),
        0,
        0,
      ]);
    }
  }
}

// --- Entry marker: an inward-pointing arrow at the outer gap ---------------
const entryAngle = angleOf(entrySector) + ANGLE_STEP / 2;
const entryCos = Math.cos(entryAngle);
const entrySin = Math.sin(entryAngle);
items.push([
  (OUTER_RADIUS + 0.015) * entryCos,
  (OUTER_RADIUS + 0.015) * entrySin,
  3,
  (OUTER_RADIUS + 0.09) * entryCos,
  (OUTER_RADIUS + 0.09) * entrySin,
  (OUTER_RADIUS + 0.125) * entryCos,
  (OUTER_RADIUS + 0.125) * entrySin,
]);

// --- Init & render ------------------------------------------------------------
const chart = echarts.init(document.getElementById("container"));

const AX = { type: "value", min: -1.2, max: 1.2, show: false };

const option = {
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: "maze-circular · javascript · echarts · anyplot.ai",
    subtext: `${RINGS} rings · ${SECTORS} sectors · ${DIFFICULTY} difficulty · seed ${SEED}`,
    left: "center",
    top: 26,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: "bold" },
    subtextStyle: { color: t.inkSoft, fontSize: 15 },
  },
  // top+bottom sums to the same 140px as left+right so the plotting box
  // stays square (no elliptical distortion)
  grid: { left: 70, right: 70, top: 105, bottom: 35 },
  xAxis: AX,
  yAxis: AX,
  series: [
    {
      type: "custom",
      coordinateSystem: "cartesian2d",
      silent: true,
      encode: { x: 0, y: 1 },
      data: items,
      // called once per item: one wall, the hub or the entry marker
      renderItem: (params, api) => {
        const kind = api.value(2);
        const [px, py] = api.coord([api.value(0), api.value(1)]);
        const wallStyle = { stroke: t.ink, lineWidth: 5, fill: "none", lineCap: "round" };

        if (kind === 1) {
          const radius = api.value(3);
          const a0 = api.value(4);
          const a1 = api.value(5);
          const pts = arcPoints(radius, a0, a1, 6).map((p) => api.coord(p));
          return { type: "polyline", shape: { points: pts }, style: wallStyle, silent: true };
        }
        if (kind === 2) {
          const [qx, qy] = api.coord([api.value(3), api.value(4)]);
          return { type: "line", shape: { x1: px, y1: py, x2: qx, y2: qy }, style: wallStyle, silent: true };
        }
        if (kind === 0) {
          const hubRadiusPx = api.coord([HUB_RADIUS, 0])[0] - px;
          return {
            type: "group",
            silent: true,
            children: [
              { type: "circle", shape: { cx: px, cy: py, r: hubRadiusPx }, style: { fill: t.palette[0] } },
              {
                type: "text",
                style: {
                  text: "GOAL",
                  x: px,
                  y: py,
                  fill: t.pageBg,
                  fontSize: 15,
                  fontWeight: "bold",
                  align: "center",
                  verticalAlign: "middle",
                },
              },
            ],
          };
        }

        // kind 3: arrow pointing inward through the gap, plus its label
        const [ox, oy] = api.coord([api.value(3), api.value(4)]);
        const [lx, ly] = api.coord([api.value(5), api.value(6)]);
        const len = Math.hypot(px - ox, py - oy) || 1;
        const perpX = (-(py - oy) / len) * 10;
        const perpY = ((px - ox) / len) * 10;
        // anchor the text on the side facing away from the arrow so it never runs into it
        const labelCos = api.value(5) / (OUTER_RADIUS + 0.125);
        return {
          type: "group",
          silent: true,
          children: [
            {
              type: "polygon",
              shape: { points: [[px, py], [ox + perpX, oy + perpY], [ox - perpX, oy - perpY]] },
              style: { fill: t.palette[0] },
            },
            {
              type: "text",
              style: {
                text: "START",
                x: lx,
                y: ly,
                fill: t.palette[0],
                fontSize: 15,
                fontWeight: "bold",
                align: labelCos < -0.3 ? "right" : labelCos > 0.3 ? "left" : "center",
                verticalAlign: "middle",
              },
            },
          ],
        };
      },
    },
  ],
};

chart.setOption(option);
