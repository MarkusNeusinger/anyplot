// anyplot.ai
// scatter-3d: 3D Scatter Plot
// Library: muix 9.18.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-12
//# anyplot-orientation: square

import { ChartsDataProvider } from "@mui/x-charts/ChartsDataProvider";
import { ChartsSurface } from "@mui/x-charts/ChartsSurface";
import { ScatterPlot } from "@mui/x-charts/ScatterChart";
import { ChartsTooltip } from "@mui/x-charts/ChartsTooltip";
import { ContinuousColorLegend } from "@mui/x-charts/ChartsLegend";
import { useXScale, useYScale } from "@mui/x-charts/hooks";

const t = window.ANYPLOT_TOKENS;

// Constants
const NEIGHBOR_DISTANCE = 2.9; // Å between nearest gold neighbors (face-centred cubic lattice)
const MAX_SQUARED_SHELL = 20; // lattice sites up to this squared distance (in (a/2)² units) form the particle
const ENERGY_CORE = -3.8; // eV per atom at the center
const ENERGY_SHELL = -2.7; // eV per atom at the outer shell
const AZIMUTH = (-57 * Math.PI) / 180; // camera direction seen from above: x rises to the right, y to the back
const ELEVATION = (24 * Math.PI) / 180; // camera height above the floor
const TICK_TARGET = 5; // about this many ticks per axis
const NICE_STEPS = [1, 2, 2.5, 5, 10]; // tick steps per power of ten
const RADIUS_FAR = 8; // marker radius in px of the farthest atom
const RADIUS_NEAR = 15; // marker radius in px of the nearest atom
const LABEL_OUT = 0.05; // tick labels sit this far outside the box, as a share of the box edge
const TITLE_OUT = 0.15; // axis titles sit this far outside the box, as a share of the box edge
const PAD_SHARE = 0.02; // padding around the projected box as a share of its span
const COLOR_STEP = 0.2; // a label on the color bar every 0.2 eV

// Columns: set these to your data's column names
const X = "x (Å)"; // role: x
const Y = "y (Å)"; // role: y
const Z = "z (Å)"; // role: z
const ENERGY = "Energy per atom (eV)"; // role: color

// Data: replace this block with your own records, one object per row
// An invented gold nanoparticle: the 201 face-centred cubic sites nearest to one atom, with
// neighbors 2.9 Å apart. The energy per atom rises from the core to the outer shell.
const data = (() => {
  const half = NEIGHBOR_DISTANCE / Math.SQRT2; // half the cubic cell edge
  const reach = Math.ceil(Math.sqrt(MAX_SQUARED_SHELL));
  const sites = [];
  for (let i = -reach; i <= reach; i += 1) {
    for (let j = -reach; j <= reach; j += 1) {
      for (let k = -reach; k <= reach; k += 1) {
        if ((i + j + k) % 2 === 0 && i * i + j * j + k * k <= MAX_SQUARED_SHELL) sites.push([i, j, k]);
      }
    }
  }
  const rMax = Math.sqrt(MAX_SQUARED_SHELL);
  return sites.map(([i, j, k]) => {
    const share = Math.hypot(i, j, k) / rMax;
    return {
      [X]: Number((i * half).toFixed(3)),
      [Y]: Number((j * half).toFixed(3)),
      [Z]: Number((k * half).toFixed(3)),
      [ENERGY]: Number((ENERGY_CORE + (ENERGY_SHELL - ENERGY_CORE) * share ** 2).toFixed(3)),
    };
  });
})();

// Plot: reads only data and the constants above
// All three axes share one scale: each spans the same length, rounded out to nice ticks
const columns = [X, Y, Z];
const ranges = columns.map((column) => {
  const values = data.map((d) => d[column]);
  return [Math.min(...values), Math.max(...values)];
});
const edge = Math.max(...ranges.map(([lo, hi]) => hi - lo));
const rawStep = edge / TICK_TARGET;
const magnitude = 10 ** Math.floor(Math.log10(rawStep));
const step = NICE_STEPS.find((s) => s * magnitude >= rawStep) * magnitude;
const half = Math.ceil(edge / 2 / step) * step;
const axes = ranges.map(([lo, hi]) => {
  const center = Math.round((lo + hi) / 2 / step) * step;
  const start = center - half;
  const ticks = Array.from({ length: Math.round((2 * half) / step) + 1 }, (_, k) => Number((start + k * step).toFixed(6)));
  return { start, end: center + half, ticks };
});
const [[x0, x1], [y0, y1], [z0, z1]] = axes.map(({ start, end }) => [start, end]);
const [xTicks, yTicks, zTicks] = axes.map(({ ticks }) => ticks);
const span = 2 * half;

// Orthographic view from above: screen right, screen up and the direction to the camera
const toCamera = [Math.cos(ELEVATION) * Math.cos(AZIMUTH), Math.cos(ELEVATION) * Math.sin(AZIMUTH), Math.sin(ELEVATION)];
const toRight = [-Math.sin(AZIMUTH), Math.cos(AZIMUTH), 0];
const toUp = [
  toCamera[1] * toRight[2] - toCamera[2] * toRight[1],
  toCamera[2] * toRight[0] - toCamera[0] * toRight[2],
  toCamera[0] * toRight[1] - toCamera[1] * toRight[0],
];
const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const project = (p) => [dot(p, toRight), dot(p, toUp)];

// Back panes (floor and the two far walls) with grid lines at the ticks
const panes = [
  [[x0, y0, z0], [x1, y0, z0], [x1, y1, z0], [x0, y1, z0]],
  [[x0, y0, z0], [x0, y1, z0], [x0, y1, z1], [x0, y0, z1]],
  [[x0, y1, z0], [x1, y1, z0], [x1, y1, z1], [x0, y1, z1]],
].map((corners) => corners.map(project));
const gridLines = [
  ...xTicks.map((v) => [[v, y0, z0], [v, y1, z0]]),
  ...yTicks.map((v) => [[x0, v, z0], [x1, v, z0]]),
  ...yTicks.map((v) => [[x0, v, z0], [x0, v, z1]]),
  ...zTicks.map((v) => [[x0, y0, v], [x0, y1, v]]),
  ...xTicks.map((v) => [[v, y1, z0], [v, y1, z1]]),
  ...zTicks.map((v) => [[x0, y1, v], [x1, y1, v]]),
].map((ends) => ends.map(project));
// The three front edges that carry the axes
const axisEdges = [
  [[x0, y0, z0], [x1, y0, z0]],
  [[x1, y0, z0], [x1, y1, z0]],
  [[x0, y0, z0], [x0, y0, z1]],
].map((ends) => ends.map(project));

// Tick labels just outside the three front edges, axis titles further out and turned along them
const out = LABEL_OUT * span;
const tickLabels = [
  ...xTicks.map((v) => ({ text: `${v}`, at: project([v, y0 - out, z0 - out]), anchor: "middle" })),
  ...yTicks.map((v) => ({ text: `${v}`, at: project([x1 + out, v, z0 - out]), anchor: "start" })),
  ...zTicks.map((v) => ({ text: `${v}`, at: project([x0 - out, y0 - out, v]), anchor: "end" })),
];
const titleOut = TITLE_OUT * span;
const turn = ([ax, ay], [bx, by]) => (-Math.atan2(by - ay, bx - ax) * 180) / Math.PI;
const axisTitles = [
  { text: X, at: project([(x0 + x1) / 2, y0 - titleOut, z0 - titleOut]), rotate: turn(project([x0, y0, z0]), project([x1, y0, z0])) },
  { text: Y, at: project([x1 + titleOut, (y0 + y1) / 2, z0 - titleOut]), rotate: turn(project([x1, y0, z0]), project([x1, y1, z0])) },
  { text: Z, at: project([x0 - titleOut * 1.2, y0 - titleOut * 1.2, (z0 + z1) / 2]), rotate: -90 },
];

// Atoms far to near, so nearer markers paint over farther ones; each marker's radius grows with nearness
const nearness = data.map((d) => dot([d[X], d[Y], d[Z]], toCamera));
const nearMin = Math.min(...nearness);
const nearMax = Math.max(...nearness);
const atoms = data
  .map((d, i) => {
    const [px, py] = project([d[X], d[Y], d[Z]]);
    const share = (nearness[i] - nearMin) / (nearMax - nearMin || 1);
    return { id: i, x: px, y: py, z: d[ENERGY], near: nearness[i], size: RADIUS_FAR + (RADIUS_NEAR - RADIUS_FAR) * share, row: d };
  })
  .sort((a, b) => a.near - b.near);
const series = atoms.map((atom) => ({
  type: "scatter" as const,
  id: `atom-${atom.id}`,
  label: "Atom",
  markerSize: atom.size,
  zAxisId: "energy",
  data: [{ id: atom.id, x: atom.x, y: atom.y, z: atom.z }],
  valueFormatter: () =>
    `${X} ${atom.row[X].toFixed(1)}, ${Y} ${atom.row[Y].toFixed(1)}, ${Z} ${atom.row[Z].toFixed(1)}; ${ENERGY} ${atom.row[ENERGY].toFixed(2)}`,
}));

// Colors: the marks ramp of the theme, opaque, from the lowest to the highest energy
const rampAt = (stops: [number, string][], v: number) => {
  if (!Number.isFinite(v)) return "transparent";
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c: string, k: number) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};
const energies = data.map((d) => d[ENERGY]);
const energyMin = Math.min(...energies);
const energyMax = Math.max(...energies);
const colorTicks = Array.from(
  { length: Math.floor((energyMax - energyMin) / COLOR_STEP + 1e-9) + 1 },
  (_, k) => Number((Math.ceil(energyMin / COLOR_STEP - 1e-9) * COLOR_STEP + k * COLOR_STEP).toFixed(6)),
).filter((v) => v <= energyMax + 1e-9);

// Chart units per px are equal on both screen axes, so the box keeps its shape
const TITLE = "Gold Nanoparticle · scatter-3d · javascript · muix · anyplot.ai";
const SUBTITLE = `${data.length} atoms · larger markers are nearer`;
const HEADER_HEIGHT = 96;
const SIDE_WIDTH = 190;
const BAR_HEIGHT = 440;
const BAR_THICKNESS = 18;
const BAR_INSET = 8; // the legend draws its gradient this far below the top of its box
const MARGIN = { top: 8, right: 8, bottom: 16, left: 8 };
const chartWidth = window.ANYPLOT_SIZE.width - SIDE_WIDTH;
const chartHeight = window.ANYPLOT_SIZE.height - HEADER_HEIGHT;
const drawRatio = (chartWidth - MARGIN.left - MARGIN.right) / (chartHeight - MARGIN.top - MARGIN.bottom);
const extent = [...panes.flat(), ...tickLabels.map((l) => l.at), ...axisTitles.map((l) => l.at)];
const extentX = extent.map((p) => p[0]);
const extentY = extent.map((p) => p[1]);
const centerX = (Math.min(...extentX) + Math.max(...extentX)) / 2;
const centerY = (Math.min(...extentY) + Math.max(...extentY)) / 2;
const halfY =
  (Math.max(Math.max(...extentY) - Math.min(...extentY), (Math.max(...extentX) - Math.min(...extentX)) / drawRatio) *
    (1 + 2 * PAD_SHARE)) /
  2;
const halfX = halfY * drawRatio;

function BoxPanes() {
  const xScale = useXScale();
  const yScale = useYScale();
  return (
    <g>
      {panes.map((corners, i) => (
        <polygon
          key={`pane-${i}`}
          points={corners.map(([px, py]) => `${xScale(px)},${yScale(py)}`).join(" ")}
          fill={t.elevatedBg}
          stroke={t.grid}
          strokeWidth={1}
        />
      ))}
      {gridLines.map(([a, b], i) => (
        <line key={`grid-${i}`} x1={xScale(a[0])} y1={yScale(a[1])} x2={xScale(b[0])} y2={yScale(b[1])} stroke={t.grid} strokeWidth={1} />
      ))}
      {axisEdges.map(([a, b], i) => (
        <line key={`edge-${i}`} x1={xScale(a[0])} y1={yScale(a[1])} x2={xScale(b[0])} y2={yScale(b[1])} stroke={t.inkSoft} strokeWidth={1.5} />
      ))}
    </g>
  );
}

function BoxLabels() {
  const xScale = useXScale();
  const yScale = useYScale();
  return (
    <g>
      {tickLabels.map((label, i) => (
        <text
          key={`tick-${i}`}
          x={xScale(label.at[0])}
          y={yScale(label.at[1])}
          textAnchor={label.anchor}
          dominantBaseline="central"
          fontSize={14}
          fill={t.inkSoft}
        >
          {label.text}
        </text>
      ))}
      {axisTitles.map((title) => (
        <text
          key={`title-${title.text}`}
          transform={`translate(${xScale(title.at[0])}, ${yScale(title.at[1])}) rotate(${title.rotate})`}
          textAnchor="middle"
          dominantBaseline="central"
          fontSize={16}
          fontWeight={500}
          fill={t.ink}
        >
          {title.text}
        </text>
      ))}
    </g>
  );
}

export default function Chart() {
  const { width, height } = window.ANYPLOT_SIZE;
  return (
    <div style={{ width, height, background: t.pageBg, display: "flex", flexDirection: "column" }}>
      <div
        style={{
          height: HEADER_HEIGHT,
          display: "flex",
          flexDirection: "column",
          alignItems: "center",
          justifyContent: "center",
          gap: 6,
        }}
      >
        <div style={{ fontSize: 22, fontWeight: 600, color: t.ink }}>{TITLE}</div>
        <div style={{ fontSize: 15, color: t.inkSoft }}>{SUBTITLE}</div>
      </div>
      <ChartsDataProvider
        width={chartWidth}
        height={chartHeight}
        margin={MARGIN}
        series={series}
        xAxis={[{ id: "screen-x", scaleType: "linear", min: centerX - halfX, max: centerX + halfX }]}
        yAxis={[{ id: "screen-y", scaleType: "linear", min: centerY - halfY, max: centerY + halfY }]}
        zAxis={[
          {
            id: "energy",
            colorMap: { type: "continuous", min: energyMin, max: energyMax, color: (v: number) => rampAt(t.seqMarks, v) },
          },
        ]}
        skipAnimation
      >
        <div style={{ display: "flex", alignItems: "center" }}>
          <ChartsSurface>
            <BoxPanes />
            <ScatterPlot />
            <BoxLabels />
          </ChartsSurface>
          <div style={{ width: SIDE_WIDTH, display: "flex", flexDirection: "column", gap: 14, paddingRight: 8 }}>
            <div style={{ fontSize: 16, fontWeight: 500, color: t.ink }}>{ENERGY}</div>
            <div style={{ position: "relative", height: BAR_HEIGHT + 2 * BAR_INSET }}>
              <ContinuousColorLegend
                axisDirection="z"
                axisId="energy"
                direction="vertical"
                minLabel=""
                maxLabel=""
                thickness={BAR_THICKNESS}
                sx={{ height: BAR_HEIGHT }}
              />
              {colorTicks.map((v) => (
                <div
                  key={v}
                  style={{
                    position: "absolute",
                    left: BAR_THICKNESS + 16,
                    top: BAR_INSET + (1 - (v - energyMin) / (energyMax - energyMin)) * BAR_HEIGHT,
                    transform: "translateY(-50%)",
                    fontSize: 14,
                    color: t.inkSoft,
                  }}
                >
                  {v.toFixed(1)}
                </div>
              ))}
            </div>
          </div>
        </div>
        <ChartsTooltip trigger="item" />
      </ChartsDataProvider>
    </div>
  );
}
