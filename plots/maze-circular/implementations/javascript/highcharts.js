// anyplot.ai
// maze-circular: Circular Maze Puzzle
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-09-02

//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;
const size = window.ANYPLOT_SIZE;

// Constants
const NUM_RINGS = 7; // concentric rings, hub included
const SEED = 42; // reproducible maze
const TITLE_CLEARANCE = 90; // px reserved for the title above the maze
const WALL_WIDTH = 3.5; // interior wall thickness; the outer perimeter is heavier
const HUB_RADIUS = 16; // goal marker radius in px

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

// Plot: reads only data, the constants and the theme tokens
const outerRow = data.counts.length - 1;
const cx = size.width / 2;
const cy = TITLE_CLEARANCE + (size.height - TITLE_CLEARANCE) / 2;
const maxRadius = Math.min(size.width, size.height - TITLE_CLEARANCE) / 2 - 60;

// Angle of the boundary before cell i of a ring with `count` cells (top = start).
const angleAt = (i, count) => (i / count) * 2 * Math.PI - Math.PI / 2;

function point(radius, angle) {
  return [cx + radius * Math.cos(angle), cy + radius * Math.sin(angle)];
}

Highcharts.chart('container', {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: 'transparent',
    animation: false,
    style: { fontFamily: 'inherit' },
    events: {
      load: function () {
        const renderer = this.renderer;
        const wallStyle = { stroke: t.ink, 'stroke-width': WALL_WIDTH, fill: 'none', 'stroke-linecap': 'round' };
        const perimeterStyle = { ...wallStyle, 'stroke-width': WALL_WIDTH + 1.5 };
        const entryCount = data.counts[outerRow];
        const entryA0 = angleAt(data.entryIndex, entryCount);
        const entryA1 = angleAt(data.entryIndex + 1, entryCount);

        // Soft "first step" highlight: a faint tint over the entry cell.
        const innerRadius = ((outerRow) / NUM_RINGS) * maxRadius;
        const [ix1, iy1] = point(innerRadius, entryA0);
        const [ox1, oy1] = point(maxRadius, entryA0);
        const [ox2, oy2] = point(maxRadius, entryA1);
        const [ix2, iy2] = point(innerRadius, entryA1);
        renderer
          .path(['M', ix1, iy1, 'L', ox1, oy1, 'A', maxRadius, maxRadius, 0, 0, 1, ox2, oy2, 'L', ix2, iy2, 'A', innerRadius, innerRadius, 0, 0, 0, ix1, iy1, 'Z'])
          .attr({ fill: t.palette[0], 'fill-opacity': 0.1, stroke: 'none' })
          .add();

        // Ring boundaries: one arc per cell, skipped where a passage crosses.
        for (let r = 1; r < NUM_RINGS; r++) {
          const radius = (r / NUM_RINGS) * maxRadius;
          const count = data.counts[r];
          for (let i = 0; i < count; i++) {
            if (data.ringOpen.has(r + '-' + i)) continue;
            const [x1, y1] = point(radius, angleAt(i, count));
            const [x2, y2] = point(radius, angleAt(i + 1, count));
            renderer.path(['M', x1, y1, 'A', radius, radius, 0, 0, 1, x2, y2]).attr(wallStyle).add();
          }
        }

        // Outer perimeter, heavier than the interior walls, with one gap for the entry.
        for (let i = 0; i < entryCount; i++) {
          if (i === data.entryIndex) continue;
          const [x1, y1] = point(maxRadius, angleAt(i, entryCount));
          const [x2, y2] = point(maxRadius, angleAt(i + 1, entryCount));
          renderer.path(['M', x1, y1, 'A', maxRadius, maxRadius, 0, 0, 1, x2, y2]).attr(perimeterStyle).add();
        }

        // Radial walls between a cell and its clockwise neighbor, skipped where a passage crosses.
        for (let r = 1; r < NUM_RINGS; r++) {
          const count = data.counts[r];
          for (let i = 0; i < count; i++) {
            if (data.sideOpen.has(r + '-' + i)) continue;
            const angle = angleAt(i + 1, count);
            const [x1, y1] = point((r / NUM_RINGS) * maxRadius, angle);
            const [x2, y2] = point(((r + 1) / NUM_RINGS) * maxRadius, angle);
            renderer.path(['M', x1, y1, 'L', x2, y2]).attr(wallStyle).add();
          }
        }

        // Goal marker at the center hub with a subtle radial gradient for depth.
        const goalFill = {
          radialGradient: { cx: 0.35, cy: 0.35, r: 0.75 },
          stops: [
            [0, Highcharts.color(t.palette[1]).brighten(0.35).get()],
            [1, t.palette[1]],
          ],
        };
        renderer.circle(cx, cy, HUB_RADIUS).attr({ fill: goalFill, stroke: t.pageBg, 'stroke-width': 3 }).add();
        renderer
          .text('GOAL', cx, cy - 28)
          .attr({ align: 'center', zIndex: 5 })
          .css({ color: t.ink, fontSize: '15px', fontWeight: '600' })
          .add();

        // Entry marker just outside the perimeter gap.
        const entryAngle = (entryA0 + entryA1) / 2;
        const [ex1, ey1] = point(maxRadius - 4, entryAngle);
        const [ex2, ey2] = point(maxRadius + 34, entryAngle);
        renderer
          .path(['M', ex1, ey1, 'L', ex2, ey2])
          .attr({ stroke: t.palette[0], 'stroke-width': 5, 'stroke-linecap': 'round' })
          .add();
        renderer
          .text('START', ex2, ey2 - 12)
          .attr({ align: 'center', zIndex: 5 })
          .css({ color: t.palette[0], fontSize: '15px', fontWeight: '600' })
          .add();
      },
    },
  },
  title: {
    text: 'maze-circular · javascript · highcharts · anyplot.ai',
    style: { color: t.ink, fontSize: '27px', fontWeight: '600' },
  },
  credits: { enabled: false },
  plotOptions: { series: { animation: false } },
  series: [],
});
