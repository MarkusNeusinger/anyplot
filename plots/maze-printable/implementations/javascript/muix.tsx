// anyplot.ai
// maze-printable: Printable Maze Puzzle
// Library: muix 9.18.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-12
//# anyplot-orientation: square
import { ScatterChart } from "@mui/x-charts/ScatterChart";
import { useXScale } from "@mui/x-charts/hooks";

const t = window.ANYPLOT_TOKENS;

// Constants
// The maze is a print artifact: black walls on white paper in both themes; only the page chrome flips
const PAPER = "#FAF8F1";
const WALL_INK = "#1A1A17";
const START_MARK = "S";
const GOAL_MARK = "G";
const TITLE = "maze-printable · javascript · muix · anyplot.ai";
const TITLE_H = 64;
const CAPTION_H = 48;
const PAGE_MARGIN = 48; // empty page around the maze, px
const WALL_SHARE = 0.075; // interior wall thickness as a share of the cell side
const MIN_WALL_PX = 4;
const BORDER_FACTOR = 1.75; // outer boundary weight relative to an interior wall
const MARK_SHARE = 0.55; // start and goal letters as a share of the cell side
const GOAL_DISC_SHARE = 0.4; // radius of the disc behind the goal letter, share of the cell side
const CARD_PAD_CELLS = 0.75; // paper margin around the outer boundary, in cells

// Data: replace these parameters with your own maze size and seed
const MAZE_WIDTH = 22; // cells across
const MAZE_HEIGHT = 22; // cells down
const SEED = 42; // seeds the maze generator

// Plot: reads only the parameters and the constants above
// Randomized depth-first search (recursive backtracker, run iteratively): every carved
// passage links a visited cell to a new one, so the passages form a spanning tree and
// exactly one route joins the start (top-left) and the goal (bottom-right).
const startId = 0;
const goalId = MAZE_WIDTH * MAZE_HEIGHT - 1;
const passages = new Set([]);
const visited = new Set([startId]);
const stack = [startId];
let rngState = SEED | 0; // mulberry32, the browser has no seeded RNG
while (stack.length > 0) {
  const current = stack[stack.length - 1];
  const row = Math.floor(current / MAZE_WIDTH);
  const col = current % MAZE_WIDTH;
  const candidates = [
    row > 0 ? current - MAZE_WIDTH : -1,
    row < MAZE_HEIGHT - 1 ? current + MAZE_WIDTH : -1,
    col > 0 ? current - 1 : -1,
    col < MAZE_WIDTH - 1 ? current + 1 : -1,
  ].filter((id) => id >= 0 && !visited.has(id));
  if (candidates.length === 0) {
    stack.pop();
    continue;
  }
  rngState = (rngState + 0x6d2b79f5) | 0;
  let z = Math.imul(rngState ^ (rngState >>> 15), 1 | rngState);
  z = (z + Math.imul(z ^ (z >>> 7), 61 | z)) ^ z;
  const next = candidates[Math.floor((((z ^ (z >>> 14)) >>> 0) / 4294967296) * candidates.length)];
  passages.add(`${Math.min(current, next)}|${Math.max(current, next)}`);
  visited.add(next);
  stack.push(next);
}

// Length of the one solution route, a difficulty cue for the caption; the route itself stays hidden
const cameFrom = new Map([[startId, startId]]);
const queue = [startId];
for (let head = 0; head < queue.length; head++) {
  const current = queue[head];
  const row = Math.floor(current / MAZE_WIDTH);
  const col = current % MAZE_WIDTH;
  const neighbours = [
    row > 0 ? current - MAZE_WIDTH : -1,
    row < MAZE_HEIGHT - 1 ? current + MAZE_WIDTH : -1,
    col > 0 ? current - 1 : -1,
    col < MAZE_WIDTH - 1 ? current + 1 : -1,
  ];
  for (const next of neighbours) {
    if (next >= 0 && !cameFrom.has(next) && passages.has(`${Math.min(current, next)}|${Math.max(current, next)}`)) {
      cameFrom.set(next, current);
      queue.push(next);
    }
  }
}
let solutionSteps = 0;
for (let node = goalId; node !== startId; node = cameFrom.get(node)) solutionSteps++;

// Walls as scatter points at the midpoint of their cell edge, in cell units (y grows downwards):
// every shared edge without a carved passage, plus the closed outer boundary
const wallsV = []; // vertical interior walls
const wallsH = []; // horizontal interior walls
for (let row = 0; row < MAZE_HEIGHT; row++) {
  for (let col = 0; col < MAZE_WIDTH; col++) {
    const id = row * MAZE_WIDTH + col;
    if (col < MAZE_WIDTH - 1 && !passages.has(`${id}|${id + 1}`)) wallsV.push({ x: col + 1, y: row + 0.5 });
    if (row < MAZE_HEIGHT - 1 && !passages.has(`${id}|${id + MAZE_WIDTH}`)) wallsH.push({ x: col + 0.5, y: row + 1 });
  }
}
const borderH = [];
for (let col = 0; col < MAZE_WIDTH; col++) {
  borderH.push({ x: col + 0.5, y: 0 }, { x: col + 0.5, y: MAZE_HEIGHT });
}
const borderV = [];
for (let row = 0; row < MAZE_HEIGHT; row++) {
  borderV.push({ x: 0, y: row + 0.5 }, { x: MAZE_WIDTH, y: row + 0.5 });
}
const startPoint = [{ x: 0.5, y: 0.5 }];
const goalPoint = [{ x: MAZE_WIDTH - 0.5, y: MAZE_HEIGHT - 0.5 }];

const CAPTION = `${MAZE_WIDTH} × ${MAZE_HEIGHT} cells · seed ${SEED} · solution route of ${solutionSteps} steps`;

// Marker slot of the scatter series: each point is drawn as a wall segment (or a mark) one cell long
function MazeMarker({ seriesId, x, y }) {
  const xScale = useXScale();
  const cell = Math.abs(xScale(1) - xScale(0));
  const wallStroke = Math.max(MIN_WALL_PX, cell * WALL_SHARE);
  const half = cell / 2;
  const wall = (dx, dy, width) => (
    <line x1={x - dx} y1={y - dy} x2={x + dx} y2={y + dy} stroke={WALL_INK} strokeWidth={width} strokeLinecap="square" />
  );
  if (seriesId === "walls-v") return wall(0, half, wallStroke);
  if (seriesId === "walls-h") return wall(half, 0, wallStroke);
  if (seriesId === "border-v") return wall(0, half, wallStroke * BORDER_FACTOR);
  if (seriesId === "border-h") return wall(half, 0, wallStroke * BORDER_FACTOR);
  const isGoal = seriesId === "goal";
  return (
    <g>
      {isGoal && <circle cx={x} cy={y} r={cell * GOAL_DISC_SHARE} fill={t.palette[0]} />}
      <text
        x={x}
        y={y}
        fontSize={cell * MARK_SHARE}
        fontWeight={700}
        fill={WALL_INK}
        textAnchor="middle"
        dominantBaseline="central"
      >
        {isGoal ? GOAL_MARK : START_MARK}
      </text>
    </g>
  );
}

// Every series is plotted by MUI X as scatter points in cell units; the marker slot shapes them
const mazeSeries = [
  { id: "walls-v", data: wallsV },
  { id: "walls-h", data: wallsH },
  { id: "border-v", data: borderV },
  { id: "border-h", data: borderH },
  { id: "start", data: startPoint },
  { id: "goal", data: goalPoint },
].map(({ id, data: points }) => ({ id, data: points.map((p, i) => ({ ...p, id: `${id}-${i}` })), markerSize: 1 }));

export default function Chart() {
  const { width, height } = window.ANYPLOT_SIZE;
  const mazeSide = Math.min(width, height - TITLE_H - CAPTION_H) - PAGE_MARGIN * 2;

  return (
    <div style={{ width, height, display: "flex", flexDirection: "column", alignItems: "center" }}>
      <div
        style={{
          height: TITLE_H,
          lineHeight: `${TITLE_H}px`,
          fontSize: 26,
          fontWeight: 500,
          color: t.ink,
        }}
      >
        {TITLE}
      </div>
      <div style={{ flex: 1, display: "flex", alignItems: "center", justifyContent: "center" }}>
        <div style={{ background: PAPER, border: `1.5px solid ${t.grid}`, borderRadius: 8 }}>
          <ScatterChart
            width={mazeSide}
            height={mazeSide}
            series={mazeSeries}
            xAxis={[{ min: -CARD_PAD_CELLS, max: MAZE_WIDTH + CARD_PAD_CELLS, position: "none" }]}
            yAxis={[{ min: -CARD_PAD_CELLS, max: MAZE_HEIGHT + CARD_PAD_CELLS, reverse: true, position: "none" }]}
            margin={0}
            hideLegend
            disableHitArea
            slots={{ marker: MazeMarker }}
            skipAnimation
          />
        </div>
      </div>
      <div style={{ height: CAPTION_H, fontSize: 16, color: t.inkSoft }}>{CAPTION}</div>
    </div>
  );
}
