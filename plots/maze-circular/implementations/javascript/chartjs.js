// anyplot.ai
// maze-circular: Circular Maze Puzzle
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Columns: a generated puzzle has no table, so the roles are named parameters
// (see the Data block).

// Data: circular-maze generation (in-memory, deterministic). Replace the
// parameters to get another maze: rings=7, difficulty="medium" (sector density
// below), seed=20260902. Ring 0 is a single central cell; the sector count
// doubles every other ring so corridor width stays roughly constant as the
// circumference grows.
const data = (() => {
  const RINGS = 7;
  const sectorsPerRing = [1];
  let sectorCount = 6;
  for (let r = 1; r < RINGS; r++) {
    sectorsPerRing.push(sectorCount);
    if (r % 2 === 0) sectorCount *= 2;
  }

  // Tiny fixed-seed LCG — the browser has no seeded RNG, and Math.random() is
  // not reproducible across runs.
  const makeRng = (seed) => {
    let state = seed >>> 0;
    return () => {
      state = (state * 1664525 + 1013904223) >>> 0;
      return state / 4294967296;
    };
  };
  const rng = makeRng(20260902);

  // Neighbor edges of cell (r, s), each tagged with the wall key it would carve.
  // A radial edge is keyed by the lower-index sector on its clockwise side; an
  // edge to the ring below is keyed by the outer cell's own inner wall — both
  // keys are reached identically from either direction, so no edge is double-
  // counted.
  const neighborsOf = (r, s) => {
    const n = sectorsPerRing[r];
    const list = [];
    if (n > 1) {
      const next = (s + 1) % n;
      const prev = (s - 1 + n) % n;
      list.push({ cell: [r, next], key: `radial:${r}:${s}` });
      list.push({ cell: [r, prev], key: `radial:${r}:${prev}` });
    }
    if (r > 0) {
      const ratioIn = n / sectorsPerRing[r - 1];
      list.push({ cell: [r - 1, Math.floor(s / ratioIn)], key: `inner:${r}:${s}` });
    }
    if (r < RINGS - 1) {
      const ratioOut = sectorsPerRing[r + 1] / n;
      for (let k = 0; k < ratioOut; k++) {
        const outerSector = s * ratioOut + k;
        list.push({ cell: [r + 1, outerSector], key: `inner:${r + 1}:${outerSector}` });
      }
    }
    return list;
  };

  // Iterative recursive-backtracker: carves a spanning tree over every cell, so
  // exactly one path connects any two cells — the puzzle has exactly one
  // solution, as required.
  const visited = sectorsPerRing.map((n) => new Array(n).fill(false));
  visited[0][0] = true;
  const removedWalls = new Set();
  const stack = [[0, 0]];
  while (stack.length > 0) {
    const [r, s] = stack[stack.length - 1];
    const options = neighborsOf(r, s).filter(({ cell }) => !visited[cell[0]][cell[1]]);
    if (options.length === 0) {
      stack.pop();
      continue;
    }
    const pick = options[Math.floor(rng() * options.length)];
    removedWalls.add(pick.key);
    visited[pick.cell[0]][pick.cell[1]] = true;
    stack.push(pick.cell);
  }

  const entrySector = Math.floor(rng() * sectorsPerRing[RINGS - 1]);

  // Solution path (entry -> center) through the spanning tree, reconstructed
  // from removedWalls via BFS. Used to power a hover-reveal interaction below.
  const cellKey = (r, s) => `${r}:${s}`;
  const adjacency = new Map();
  for (let r = 0; r < RINGS; r++) {
    for (let s = 0; s < sectorsPerRing[r]; s++) {
      const key = cellKey(r, s);
      const carved = neighborsOf(r, s)
        .filter(({ key: edgeKey }) => removedWalls.has(edgeKey))
        .map(({ cell }) => cell);
      adjacency.set(key, carved);
    }
  }
  const startCell = [RINGS - 1, entrySector];
  const cameFrom = new Map([[cellKey(...startCell), null]]);
  const queue = [startCell];
  while (queue.length > 0) {
    const cur = queue.shift();
    if (cur[0] === 0 && cur[1] === 0) break;
    for (const next of adjacency.get(cellKey(...cur))) {
      const nk = cellKey(...next);
      if (!cameFrom.has(nk)) {
        cameFrom.set(nk, cur);
        queue.push(next);
      }
    }
  }
  const solutionPath = [[0, 0]];
  while (cellKey(...solutionPath[solutionPath.length - 1]) !== cellKey(...startCell)) {
    solutionPath.push(cameFrom.get(cellKey(...solutionPath[solutionPath.length - 1])));
  }
  solutionPath.reverse();

  return { rings: RINGS, sectorsPerRing, removedWalls, entrySector, solutionPath };
})();

// Plot: everything below derives from data
const { rings: RINGS, sectorsPerRing, removedWalls, entrySector, solutionPath } = data;

// Maze units: ring r spans radius r..r+1, the outer edge sits at RINGS. The
// scatter chart's linear x/y scales are in these units (y up), and every wall
// is a polyline dataset point list, so Chart.js draws the maze itself.
const LIMIT = RINGS * 1.2;
const angleAt = (frac) => -Math.PI / 2 + frac * 2 * Math.PI;
const polar = (radius, angle) => ({ x: radius * Math.cos(angle), y: -radius * Math.sin(angle) });
const arcPoints = (radius, frac0, frac1) =>
  Array.from({ length: 13 }, (_, k) => polar(radius, angleAt(frac0 + ((frac1 - frac0) * k) / 12)));
const GAP = { x: null, y: null }; // a null y breaks the line between wall pieces

// Wall segments: ring boundaries, the perimeter (minus the entry gap) and radial walls.
const walls = [];
for (let r = 1; r < RINGS; r++) {
  const n = sectorsPerRing[r];
  for (let s = 0; s < n; s++) {
    if (!removedWalls.has(`inner:${r}:${s}`)) walls.push(...arcPoints(r, s / n, (s + 1) / n), GAP);
    if (n > 1 && !removedWalls.has(`radial:${r}:${s}`)) {
      const theta = angleAt((s + 1) / n);
      walls.push(polar(r, theta), polar(r + 1, theta), GAP);
    }
  }
}
for (let s = 0; s < sectorsPerRing[RINGS - 1]; s++) {
  if (s !== entrySector) walls.push(...arcPoints(RINGS, s / sectorsPerRing[RINGS - 1], (s + 1) / sectorsPerRing[RINGS - 1]), GAP);
}

const entryAngle = angleAt((entrySector + 0.5) / sectorsPerRing[RINGS - 1]);
const entryPoints = [polar(RINGS * 1.16, entryAngle), polar(RINGS * 0.97, entryAngle)];
// Solution path drawn through the corridors only: inside a cell it follows the
// ring's centre line (an arc), and it changes ring on a radial line through the
// opening, at the centre angle of whichever of the two cells is narrower.
const cellFrac = ([r, s]) => (s + 0.5) / sectorsPerRing[r];
const cellRadius = ([r]) => (r === 0 ? 0 : r + 0.5);
const centreArc = (radius, f0, f1) => {
  let d = f1 - f0;
  if (d > 0.5) d -= 1;
  if (d < -0.5) d += 1;
  const steps = Math.max(1, Math.ceil(Math.abs(d) * 96));
  return Array.from({ length: steps + 1 }, (_, k) => polar(radius, angleAt(f0 + (d * k) / steps)));
};
const solutionPoints = [polar(RINGS, angleAt(cellFrac(solutionPath[0])))];
solutionPath.slice(1).forEach((cell, i) => {
  const prev = solutionPath[i];
  const crossFrac = sectorsPerRing[cell[0]] >= sectorsPerRing[prev[0]] ? cellFrac(cell) : cellFrac(prev);
  if (cell[0] === prev[0]) {
    solutionPoints.push(...centreArc(cellRadius(cell), cellFrac(prev), cellFrac(cell)));
  } else {
    solutionPoints.push(
      ...centreArc(cellRadius(prev), cellFrac(prev), crossFrac),
      ...centreArc(cellRadius(cell), crossFrac, cellFrac(cell))
    );
  }
});
solutionPoints.push({ x: 0, y: 0 });

// Hover reveal of the solution path (Chart.js's own afterEvent lifecycle); the
// static PNG never carries a hover state.
let pathHovered = false;
let pxPerUnit = 1;
const wallWidth = 3;

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// Page furniture around the datasets: a square plot area (equal units on both
// axes), the maze disc behind the walls, and the START / GOAL / hint captions.
const mazeFurniture = {
  id: "mazeFurniture",
  afterEvent(chart, args) {
    const { type } = args.event;
    const next = type === "mouseout" ? false : type === "mousemove" || type === "mouseenter" ? true : pathHovered;
    if (next !== pathHovered) {
      pathHovered = next;
      args.changed = true;
    }
  },
  afterLayout(chart) {
    const { chartArea, scales } = chart;
    const side = Math.min(chartArea.width, chartArea.height);
    const left = (chartArea.left + chartArea.right - side) / 2;
    const top = (chartArea.top + chartArea.bottom - side) / 2;
    Object.assign(chartArea, { left, right: left + side, top, bottom: top + side, width: side, height: side });
    Object.assign(scales.x, { left, right: left + side, width: side });
    Object.assign(scales.y, { top, bottom: top + side, height: side });
    scales.x.configure();
    scales.y.configure();
    pxPerUnit = side / (2 * LIMIT);
  },
  // The Solution dataset (index 0) is drawn only while the pointer is over the
  // picture; a redraw keeps the layout untouched, so nothing else moves.
  beforeDatasetDraw(chart, args) {
    if (args.index === 0 && !pathHovered) return false;
    return true;
  },
  beforeDatasetsDraw(chart) {
    const { ctx, scales } = chart;
    const cx = scales.x.getPixelForValue(0);
    const cy = scales.y.getPixelForValue(0);
    ctx.save();
    ctx.shadowColor = t.grid;
    ctx.shadowBlur = pxPerUnit * RINGS * 0.05;
    ctx.shadowOffsetY = pxPerUnit * RINGS * 0.015;
    ctx.beginPath();
    ctx.arc(cx, cy, pxPerUnit * RINGS, 0, Math.PI * 2);
    ctx.fillStyle = t.elevatedBg;
    ctx.fill();
    ctx.restore();
    ctx.beginPath();
    ctx.arc(cx, cy, pxPerUnit * RINGS, 0, Math.PI * 2);
    ctx.strokeStyle = t.grid;
    ctx.lineWidth = 1.5;
    ctx.stroke();
  },
  afterDatasetsDraw(chart) {
    const { ctx, scales, chartArea } = chart;
    const cx = scales.x.getPixelForValue(0);
    const cy = scales.y.getPixelForValue(0);
    const labelSize = Math.round(chartArea.width * 0.024);
    ctx.save();
    ctx.font = `600 ${labelSize}px sans-serif`;
    ctx.textAlign = "center";
    ctx.fillStyle = t.pageBg;
    ctx.textBaseline = "middle";
    ctx.fillText("GOAL", cx, cy);
    const label = polar(RINGS * 1.24, entryAngle);
    ctx.fillStyle = t.palette[0];
    ctx.textBaseline = label.y < 0 ? "top" : "bottom";
    ctx.fillText("START", scales.x.getPixelForValue(label.x), scales.y.getPixelForValue(label.y));
    ctx.fillStyle = t.inkSoft;
    ctx.font = `400 ${Math.round(labelSize * 0.75)}px sans-serif`;
    ctx.textAlign = "left";
    ctx.textBaseline = "top";
    ctx.fillText("Hover to trace the solution path", chartArea.left, chartArea.top);
    ctx.restore();
    window.__anyplotReady = true;
  },
};

// --- Title (scale fontsize to the rendered length, see plot-generator.md) --
const title = "maze-circular · javascript · chartjs · anyplot.ai";
const titleFontSize = Math.round(22 * Math.min(1, 67 / title.length));

const line = { showLine: true, fill: false, pointRadius: 0, pointHitRadius: 0, tension: 0, clip: false };

const chart = new Chart(canvas, {
  type: "scatter",
  data: {
    datasets: [
      { ...line, label: "Solution", data: solutionPoints, borderColor: t.palette[0] + "8C", borderWidth: wallWidth * 2.2, borderCapStyle: "round", borderJoinStyle: "round" },
      { ...line, label: "Walls", data: walls, spanGaps: false, borderColor: t.ink, borderWidth: wallWidth, borderCapStyle: "round", borderJoinStyle: "round" },
      { ...line, label: "Entry", data: entryPoints, borderColor: t.palette[0], borderWidth: wallWidth * 1.4, borderCapStyle: "round" },
      { label: "Goal", data: [{ x: 0, y: 0 }], showLine: false, clip: false, backgroundColor: t.palette[2], hoverBackgroundColor: t.palette[2], borderColor: t.pageBg, hoverBorderColor: t.pageBg, borderWidth: 2, pointRadius: () => pxPerUnit * 0.8, pointHoverRadius: () => pxPerUnit * 0.8 },
    ],
  },
  plugins: [mazeFurniture],
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: 24 },
    events: ["mousemove", "mouseout"],
    plugins: {
      title: { display: true, text: title, color: t.ink, font: { size: titleFontSize, weight: "500" }, padding: { bottom: 20 } },
      legend: { display: false },
      tooltip: { enabled: false },
    },
    scales: {
      x: { display: false, min: -LIMIT, max: LIMIT },
      y: { display: false, min: -LIMIT, max: LIMIT },
    },
  },
});
