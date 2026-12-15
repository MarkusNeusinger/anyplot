// anyplot.ai
// maze-circular: Circular Maze Puzzle
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Updated: 2026-12-15

//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;
const size = window.ANYPLOT_SIZE;

// Constants
const NUM_RINGS = 7; // concentric rings, hub included
const SEED = 42; // reproducible maze
const TITLE_CLEARANCE = 80; // px reserved for the title above the maze
const SIDE_MARGIN = 20; // px kept free at the bottom of the canvas
const WALL_WIDTH = 3.5; // interior wall thickness; the outer perimeter is heavier
const HUB_RADIUS = 16; // goal marker radius in px
const ARC_STEPS = 10; // line segments per sampled arc
const EXTENT = 1.14; // half-width of the hidden axes in units of the outer radius

// Data: a perfect maze on concentric rings; replace this block with your own
// ring layout (counts per ring) and the open passages between cells.
// Ring 0 is a single hub cell; each outer ring multiplies its sector count
// whenever cells would otherwise grow too wide for the ring's thickness,
// keeping cells close to square (theta maze, after Jamis Buck).
const data = (() => {
  let seed = SEED;
  const rand = () => {
    seed = (seed * 1664525 + 1013904223) % 4294967296;
    return seed / 4294967296;
  };

  const counts = [1];
  for (let r = 1; r < NUM_RINGS; r++) {
    const cellWidth = (2 * Math.PI * (r / NUM_RINGS)) / counts[r - 1];
    counts.push(counts[r - 1] * Math.max(1, Math.round(cellWidth * NUM_RINGS)));
  }

  // Randomized recursive backtracker: a spanning tree over every cell leaves
  // exactly one route between any two cells, so one from entry to goal.
  const visited = new Set(['0-0']);
  const ringOpen = new Set(); // "r-i": cell i of ring r opens inward to its parent
  const sideOpen = new Set(); // "r-i": cell i of ring r opens to its clockwise neighbor
  const stack = [{ r: 0, i: 0 }];
  while (stack.length) {
    const cur = stack[stack.length - 1];
    const options = [];
    const count = counts[cur.r];
    options.push({ r: cur.r, i: (cur.i + 1) % count, open: sideOpen, key: cur.r + '-' + cur.i });
    options.push({ r: cur.r, i: (cur.i - 1 + count) % count, open: sideOpen, key: cur.r + '-' + ((cur.i - 1 + count) % count) });
    if (cur.r > 0) {
      const ratio = count / counts[cur.r - 1];
      options.push({ r: cur.r - 1, i: Math.floor(cur.i / ratio), open: ringOpen, key: cur.r + '-' + cur.i });
    }
    if (cur.r < NUM_RINGS - 1) {
      const ratio = counts[cur.r + 1] / count;
      for (let k = 0; k < ratio; k++) {
        options.push({ r: cur.r + 1, i: cur.i * ratio + k, open: ringOpen, key: cur.r + 1 + '-' + (cur.i * ratio + k) });
      }
    }
    const fresh = options.filter((n) => !visited.has(n.r + '-' + n.i));
    if (fresh.length === 0) {
      stack.pop();
      continue;
    }
    const next = fresh[Math.floor(rand() * fresh.length)];
    next.open.add(next.key);
    visited.add(next.r + '-' + next.i);
    stack.push({ r: next.r, i: next.i });
  }

  return { counts, ringOpen, sideOpen, entryIndex: 0 };
})();

// Plot: reads only data, the constants and the theme tokens.
// Walls become polylines in unit coordinates (outer radius = 1) on hidden axes;
// a null point breaks the line between wall pieces.
const outerRow = data.counts.length - 1;
const entryCount = data.counts[outerRow];
const BREAK = [0, null]; // a null y leaves a gap in the line
const interiorWalls = [];
const perimeterWalls = [];

// Angle of the boundary before cell i of a ring with `count` cells (top = start).
const angleAt = (i, count) => (i / count) * 2 * Math.PI - Math.PI / 2;

// Ring boundaries: one arc per cell, skipped where a passage crosses.
for (let r = 1; r < NUM_RINGS; r++) {
  const radius = r / NUM_RINGS;
  const count = data.counts[r];
  for (let i = 0; i < count; i++) {
    if (data.ringOpen.has(r + '-' + i)) continue;
    for (let s = 0; s <= ARC_STEPS; s++) {
      const a = angleAt(i + s / ARC_STEPS, count);
      interiorWalls.push([radius * Math.cos(a), radius * Math.sin(a)]);
    }
    interiorWalls.push(BREAK);
  }
}

// Radial walls between a cell and its clockwise neighbor, skipped where a passage crosses.
for (let r = 1; r < NUM_RINGS; r++) {
  const count = data.counts[r];
  for (let i = 0; i < count; i++) {
    if (data.sideOpen.has(r + '-' + i)) continue;
    const a = angleAt(i + 1, count);
    interiorWalls.push([(r / NUM_RINGS) * Math.cos(a), (r / NUM_RINGS) * Math.sin(a)]);
    interiorWalls.push([((r + 1) / NUM_RINGS) * Math.cos(a), ((r + 1) / NUM_RINGS) * Math.sin(a)]);
    interiorWalls.push(BREAK);
  }
}

// Outer perimeter, drawn heavier, with one gap at the entry cell.
for (let i = 0; i < entryCount; i++) {
  if (i === data.entryIndex) continue;
  for (let s = 0; s <= ARC_STEPS; s++) {
    const a = angleAt(i + s / ARC_STEPS, entryCount);
    perimeterWalls.push([Math.cos(a), Math.sin(a)]);
  }
  perimeterWalls.push(BREAK);
}

// Entry tick just outside the perimeter gap, centered on the entry cell.
const entryAngle = angleAt(data.entryIndex + 0.5, entryCount);
const entryTick = [
  [0.99 * Math.cos(entryAngle), 0.99 * Math.sin(entryAngle)],
  { x: 1.05 * Math.cos(entryAngle), y: 1.05 * Math.sin(entryAngle), dataLabels: { enabled: true, format: 'START', y: -14, style: { color: t.palette[0], fontSize: '15px', fontWeight: '600', textOutline: 'none' } } },
];

// Plot area is forced square so one unit is the same length on both axes.
const side = size.height - TITLE_CLEARANCE - SIDE_MARGIN;
const hiddenAxis = { min: -EXTENT, max: EXTENT, visible: false, startOnTick: false, endOnTick: false };

Highcharts.chart('container', {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: 'transparent',
    animation: false,
    style: { fontFamily: 'inherit' },
    marginTop: TITLE_CLEARANCE,
    marginBottom: SIDE_MARGIN,
    marginLeft: (size.width - side) / 2,
    marginRight: (size.width - side) / 2,
  },
  title: {
    text: 'maze-circular · javascript · highcharts · anyplot.ai',
    style: { color: t.ink, fontSize: '27px', fontWeight: '600' },
  },
  credits: { enabled: false },
  legend: { enabled: false },
  tooltip: { enabled: false },
  xAxis: hiddenAxis,
  yAxis: { ...hiddenAxis, reversed: true },
  plotOptions: {
    series: { animation: false, enableMouseTracking: false, states: { inactive: { enabled: false } }, cropThreshold: Infinity },
    line: { marker: { enabled: false }, linecap: 'round' },
  },
  series: [
    { type: 'line', name: 'Interior walls', data: interiorWalls, color: t.ink, lineWidth: WALL_WIDTH },
    { type: 'line', name: 'Outer perimeter', data: perimeterWalls, color: t.ink, lineWidth: WALL_WIDTH + 1.5 },
    { type: 'line', name: 'Entry', data: entryTick, color: t.palette[0], lineWidth: 5 },
    {
      type: 'scatter',
      name: 'Goal',
      data: [{ x: 0, y: 0, dataLabels: { enabled: true, format: 'GOAL', y: -30, style: { color: t.ink, fontSize: '15px', fontWeight: '600', textOutline: 'none' } } }],
      color: t.palette[1],
      marker: {
        symbol: 'circle',
        radius: HUB_RADIUS,
        fillColor: {
          radialGradient: { cx: 0.35, cy: 0.35, r: 0.75 },
          stops: [
            [0, Highcharts.color(t.palette[1]).brighten(0.35).get()],
            [1, t.palette[1]],
          ],
        },
        lineColor: t.pageBg,
        lineWidth: 3,
      },
    },
  ],
});
