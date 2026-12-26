// anyplot.ai
// line-3d-trajectory: 3D Line Plot for Trajectory Visualization
// Library: muix 9.18.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-12

import { ChartsContainer } from "@mui/x-charts/ChartsContainer";
import { LinePlot } from "@mui/x-charts/LineChart";
import { useDrawingArea } from "@mui/x-charts/hooks";

const t = window.ANYPLOT_TOKENS;

// Constants
const FONT = '"Plus Jakarta Sans", "Inter", -apple-system, BlinkMacSystemFont, sans-serif';
const MONO = '"JetBrains Mono", "SFMono-Regular", Menlo, monospace';
const ELEV_DEG = 24;
const AZIM_DEG = -40;
const ELEV_RAD = (ELEV_DEG * Math.PI) / 180;
const AZIM_RAD = (AZIM_DEG * Math.PI) / 180;
const COS_AZ = Math.cos(AZIM_RAD);
const SIN_AZ = Math.sin(AZIM_RAD);
const COS_EL = Math.cos(ELEV_RAD);
const SIN_EL = Math.sin(ELEV_RAD);
// Half-extents of the drawn box per axis (x, y, z): a flatter box fits the landscape canvas
const BOX = [1, 1, 0.52];
const PAD_SHARE = 0.05;
// Shared-start callout: the leader ends 80 px from the dot, up and to the right; the label sits clear beyond its tip
const CALLOUT_DX = 70;
const CALLOUT_DY = 40;

// Columns: set these to your data's column names
const X = "Convection rate (X)"; // role: x
const Y = "Horizontal temperature variation (Y)"; // role: y
const Z = "Vertical temperature variation (Z)"; // role: z
const TRAJECTORY = "Trajectory"; // role: color

// Data: replace this block with your own records
const SIGMA = 10;
const RHO = 28;
const BETA = 8 / 3;
const DT = 0.01;
const STEPS = 2200;
const TRANSIENT = 200;

const INITIAL_STATES: Array<{ label: string; init: [number, number, number] }> = [
  { label: "Trajectory A (x₀ = 5.0000)", init: [5, 5, 20] },
  { label: "Trajectory B (x₀ = 5.0001)", init: [5.0001, 5, 20] },
];

const data = INITIAL_STATES.flatMap(({ label, init }) => {
  const rows: Array<{ [TRAJECTORY]: string; [X]: number; [Y]: number; [Z]: number }> = [];
  let x = init[0];
  let y = init[1];
  let z = init[2];

  for (let i = 0; i < STEPS; i += 1) {
    const k1x = SIGMA * (y - x);
    const k1y = x * (RHO - z) - y;
    const k1z = x * y - BETA * z;

    const x2 = x + 0.5 * DT * k1x;
    const y2 = y + 0.5 * DT * k1y;
    const z2 = z + 0.5 * DT * k1z;
    const k2x = SIGMA * (y2 - x2);
    const k2y = x2 * (RHO - z2) - y2;
    const k2z = x2 * y2 - BETA * z2;

    const x3 = x + 0.5 * DT * k2x;
    const y3 = y + 0.5 * DT * k2y;
    const z3 = z + 0.5 * DT * k2z;
    const k3x = SIGMA * (y3 - x3);
    const k3y = x3 * (RHO - z3) - y3;
    const k3z = x3 * y3 - BETA * z3;

    const x4 = x + DT * k3x;
    const y4 = y + DT * k3y;
    const z4 = z + DT * k3z;
    const k4x = SIGMA * (y4 - x4);
    const k4y = x4 * (RHO - z4) - y4;
    const k4z = x4 * y4 - BETA * z4;

    x += (DT / 6) * (k1x + 2 * k2x + 2 * k3x + k4x);
    y += (DT / 6) * (k1y + 2 * k2y + 2 * k3y + k4y);
    z += (DT / 6) * (k1z + 2 * k2z + 2 * k3z + k4z);

    if (i >= TRANSIENT) {
      rows.push({ [TRAJECTORY]: label, [X]: x, [Y]: y, [Z]: z });
    }
  }
  return rows;
});

// Plot: reads only data and the constants above
const trajectoryNames = Array.from(new Set(data.map((d) => d[TRAJECTORY])));

const COLS = [X, Y, Z] as const;
const ranges = COLS.map((c) => {
  const vals = data.map((d) => d[c]);
  return { min: Math.min(...vals), max: Math.max(...vals) };
});

interface ScreenPt {
  sx: number;
  sy: number;
  depth: number;
}

// Orthographic oblique projection of box coordinates (each in [-1, 1])
function project(n: [number, number, number]): ScreenPt {
  const bx = n[0] * BOX[0];
  const by = n[1] * BOX[1];
  const bz = n[2] * BOX[2];
  const xRot = bx * COS_AZ - by * SIN_AZ;
  const depth = bx * SIN_AZ + by * COS_AZ;
  return { sx: xRot, sy: depth * SIN_EL + bz * COS_EL, depth };
}

const projectedTrajectories = trajectoryNames.map((name, idx) => ({
  name,
  color: t.palette[idx],
  points: data
    .filter((d) => d[TRAJECTORY] === name)
    .map((d) =>
      project(
        COLS.map(
          (c, k) => (2 * (d[c] - ranges[k].min)) / (ranges[k].max - ranges[k].min) - 1,
        ) as [number, number, number],
      ),
    ),
}));

// Floor corners sorted into near / left / right / far for the current view
const floor = (
  [
    [-1, -1],
    [1, -1],
    [1, 1],
    [-1, 1],
  ] as Array<[number, number]>
).map(([a, b]) => ({ a, b, bottom: project([a, b, -1]), top: project([a, b, 1]) }));
const byDepth = [...floor].sort((p, q) => p.bottom.depth - q.bottom.depth);
const near = byDepth[0];
const far = byDepth[3];
const [leftC, rightC] = [byDepth[1], byDepth[2]].sort((p, q) => p.bottom.sx - q.bottom.sx);

const allScreenPts = [
  ...projectedTrajectories.flatMap((tr) => tr.points),
  ...floor.flatMap((c) => [c.bottom, c.top]),
];
const SX_MIN = Math.min(...allScreenPts.map((p) => p.sx));
const SX_MAX = Math.max(...allScreenPts.map((p) => p.sx));
const SY_MIN = Math.min(...allScreenPts.map((p) => p.sy));
const SY_MAX = Math.max(...allScreenPts.map((p) => p.sy));
const PAD = Math.max(SX_MAX - SX_MIN, SY_MAX - SY_MIN) * PAD_SHARE;
const DOM_X0 = SX_MIN - PAD;
const DOM_X1 = SX_MAX + PAD;
const DOM_Y0 = SY_MIN - PAD;
const DOM_Y1 = SY_MAX + PAD;

const AXIS_TITLES: string[] = [...COLS];

const gizmoAxes = ["X", "Y", "Z"].map((label, k) => {
  const unit: [number, number, number] = [0, 0, 0];
  unit[k] = 1;
  const p = project(unit);
  return { label, sx: p.sx / BOX[k], sy: p.sy / BOX[k] };
});

// Round tick values inside [min, max]: a 1/2/5 step giving about four intervals
function niceTicks(min: number, max: number): number[] {
  const raw = (max - min) / 4;
  const pow = 10 ** Math.floor(Math.log10(raw));
  const step = ([1, 2, 5, 10].find((m) => m * pow >= raw) ?? 10) * pow;
  const out: number[] = [];
  for (let v = Math.ceil(min / step) * step; v <= max + 1e-9; v += step) out.push(Math.round(v / step) * step);
  return out;
}

const TICKS = ranges.map((r) => niceTicks(r.min, r.max));
const norm = (k: number, v: number) => (2 * (v - ranges[k].min)) / (ranges[k].max - ranges[k].min) - 1;
const fmtTick = (v: number) => (v > 0 ? `+${v}` : `${v}`);

// Maps projected screen units onto the drawing area (the chart is sized to the domain's aspect)
function usePx() {
  const { left, top, width, height } = useDrawingArea();
  const xSpan = DOM_X1 - DOM_X0;
  const ySpan = DOM_Y1 - DOM_Y0;
  const scale = Math.min(width / xSpan, height / ySpan);
  const offsetX = left + (width - xSpan * scale) / 2;
  const offsetY = top + (height - ySpan * scale) / 2;
  const px = (p: ScreenPt) => ({
    x: offsetX + (p.sx - DOM_X0) * scale,
    y: offsetY + (DOM_Y1 - p.sy) * scale,
  });
  return { px, left, top, height };
}

// Reference frame: floor, back walls, the three labeled edges with ticks and titles
function FrameLayer() {
  const { px } = usePx();
  const pts = (...ps: ScreenPt[]) =>
    ps
      .map(px)
      .map((q) => `${q.x.toFixed(1)},${q.y.toFixed(1)}`)
      .join(" ");
  const boxCenter = px(project([0, 0, -1]));

  // Front floor edges: X or Y runs along each; ticks and the title sit outward of the edge
  const frontEdges = [leftC, rightC].map((c) => {
    const k = c.a !== near.a ? 0 : 1;
    const p0 = px(near.bottom);
    const p1 = px(c.bottom);
    const mid = { x: (p0.x + p1.x) / 2, y: (p0.y + p1.y) / 2 };
    const len = Math.hypot(p1.x - p0.x, p1.y - p0.y);
    let nx = (p1.y - p0.y) / len;
    let ny = -(p1.x - p0.x) / len;
    if (nx * (mid.x - boxCenter.x) + ny * (mid.y - boxCenter.y) < 0) {
      nx = -nx;
      ny = -ny;
    }
    let angle = (Math.atan2(p1.y - p0.y, p1.x - p0.x) * 180) / Math.PI;
    if (angle > 90) angle -= 180;
    if (angle < -90) angle += 180;
    const ticks = TICKS[k].map((v) => {
      const at: [number, number, number] = [near.a, near.b, -1];
      at[k] = norm(k, v);
      const q = px(project(at));
      return { x: q.x, y: q.y, text: fmtTick(v) };
    });
    return { nx, ny, angle, ticks, x: mid.x + nx * 54, y: mid.y + ny * 54, text: AXIS_TITLES[k] };
  });

  const zBottom = px(leftC.bottom);
  const zTop = px(leftC.top);
  const zTicks = TICKS[2].map((v) => {
    const q = px(project([leftC.a, leftC.b, norm(2, v)]));
    return { x: q.x, y: q.y, text: fmtTick(v) };
  });
  const zTitle = { x: zBottom.x - 66, y: (zBottom.y + zTop.y) / 2 };

  // Grid lines at the tick values: on the floor along both axes, on each far wall along its axis and Z
  const seg = (a: [number, number, number], b: [number, number, number]) => {
    const p = px(project(a));
    const q = px(project(b));
    return { x1: p.x, y1: p.y, x2: q.x, y2: q.y };
  };
  const gridSegs: Array<ReturnType<typeof seg>> = [];
  TICKS[0].forEach((v) => gridSegs.push(seg([norm(0, v), -1, -1], [norm(0, v), 1, -1])));
  TICKS[1].forEach((v) => gridSegs.push(seg([-1, norm(1, v), -1], [1, norm(1, v), -1])));
  [leftC, rightC].forEach((c) => {
    const k = c.a !== far.a ? 0 : 1; // the horizontal axis that varies along this wall
    TICKS[k].forEach((v) => {
      const lo: [number, number, number] = [far.a, far.b, -1];
      const hi: [number, number, number] = [far.a, far.b, 1];
      lo[k] = norm(k, v);
      hi[k] = norm(k, v);
      gridSegs.push(seg(lo, hi));
    });
    TICKS[2].forEach((v) => {
      const from: [number, number, number] = [c.a, c.b, norm(2, v)];
      const to: [number, number, number] = [far.a, far.b, norm(2, v)];
      gridSegs.push(seg(from, to));
    });
  });

  return (
    <g>
      {/* Floor and the two back walls as a light reference frame */}
      <polygon
        points={pts(near.bottom, rightC.bottom, far.bottom, leftC.bottom)}
        fill={t.elevatedBg}
        fillOpacity={0.35}
        stroke={t.grid}
        strokeWidth={1.2}
      />
      {[leftC, rightC].map((c) => (
        <polygon
          key={`wall-${c.a}-${c.b}`}
          points={pts(c.bottom, far.bottom, far.top, c.top)}
          fill={t.elevatedBg}
          fillOpacity={0.18}
          stroke={t.grid}
          strokeWidth={1.2}
          strokeDasharray="4 4"
        />
      ))}

      {gridSegs.map((s, i) => (
        <line key={`grid-${i}`} {...s} stroke={t.grid} strokeWidth={1} strokeOpacity={0.5} />
      ))}

      {/* Labeled outer axis edges */}
      {[leftC, rightC].map((c) => {
        const a = px(near.bottom);
        const b = px(c.bottom);
        return (
          <line key={`edge-${c.a}-${c.b}`} x1={a.x} y1={a.y} x2={b.x} y2={b.y} stroke={t.inkSoft} strokeWidth={2} />
        );
      })}
      <line x1={zBottom.x} y1={zBottom.y} x2={zTop.x} y2={zTop.y} stroke={t.inkSoft} strokeWidth={2} />
      {frontEdges.map((fe) => (
        <g key={fe.text}>
          {fe.ticks.map((tk) => (
            <g key={tk.text}>
              <line
                x1={tk.x}
                y1={tk.y}
                x2={tk.x + fe.nx * 7}
                y2={tk.y + fe.ny * 7}
                stroke={t.inkSoft}
                strokeWidth={1.6}
              />
              <text
                x={tk.x + fe.nx * 22}
                y={tk.y + fe.ny * 22}
                fill={t.inkSoft}
                fontSize={14}
                fontFamily={MONO}
                textAnchor="middle"
                dominantBaseline="middle"
              >
                {tk.text}
              </text>
            </g>
          ))}
          <text
            x={fe.x}
            y={fe.y}
            fill={t.ink}
            fontSize={14}
            fontWeight={600}
            textAnchor="middle"
            dominantBaseline="middle"
            transform={`rotate(${fe.angle.toFixed(1)} ${fe.x.toFixed(1)} ${fe.y.toFixed(1)})`}
          >
            {fe.text}
          </text>
        </g>
      ))}
      {zTicks.map((tk) => (
        <g key={`z-${tk.text}`}>
          <line x1={tk.x} y1={tk.y} x2={tk.x - 7} y2={tk.y} stroke={t.inkSoft} strokeWidth={1.6} />
          <text
            x={tk.x - 12}
            y={tk.y}
            fill={t.inkSoft}
            fontSize={14}
            fontFamily={MONO}
            textAnchor="end"
            dominantBaseline="middle"
          >
            {tk.text}
          </text>
        </g>
      ))}
      <text
        x={zTitle.x}
        y={zTitle.y}
        fill={t.ink}
        fontSize={14}
        fontWeight={600}
        textAnchor="middle"
        dominantBaseline="middle"
        transform={`rotate(-90 ${zTitle.x.toFixed(1)} ${zTitle.y.toFixed(1)})`}
      >
        {AXIS_TITLES[2]}
      </text>
    </g>
  );
}

// Drawn above the library's line series: end markers, shared-start callout, orientation triad
function MarkersLayer() {
  const { px, left, top, height: areaHeight } = usePx();
  const starts = projectedTrajectories.map((tr) => px(tr.points[0]));
  const startsClose = starts.length > 1 && starts.every((s) => Math.hypot(s.x - starts[0].x, s.y - starts[0].y) < 6);
  const gizmoOrigin = { x: left + 96, y: top + areaHeight - 104 };
  const ARM = 52;

  return (
    <g>
      {/* End markers drawn above both strands */}
      {projectedTrajectories.map((traj) => {
        const end = px(traj.points[traj.points.length - 1]);
        return (
          <circle
            key={`end-${traj.name}`}
            cx={end.x}
            cy={end.y}
            r={6}
            fill={traj.color}
            stroke={t.pageBg}
            strokeWidth={1.8}
          />
        );
      })}

      {/* Start marker and conditional shared-start callout */}
      {startsClose ? (
        <g>
          <line
            x1={starts[0].x + 6}
            y1={starts[0].y - 3.5}
            x2={starts[0].x + CALLOUT_DX}
            y2={starts[0].y - CALLOUT_DY}
            stroke={t.inkSoft}
            strokeWidth={1.2}
          />
          <circle cx={starts[0].x} cy={starts[0].y} r={6.5} fill={t.ink} stroke={t.pageBg} strokeWidth={1.5} />
          <text
            x={starts[0].x + CALLOUT_DX + 36}
            y={starts[0].y - CALLOUT_DY - 18}
            fill={t.ink}
            fontSize={14}
            fontWeight={600}
            fontFamily={MONO}
            textAnchor="start"
          >
            Shared start
          </text>
        </g>
      ) : (
        projectedTrajectories.map((traj, i) => (
          <circle
            key={`start-${traj.name}`}
            cx={starts[i].x}
            cy={starts[i].y}
            r={5}
            fill={t.ink}
            stroke={traj.color}
            strokeWidth={2}
          />
        ))
      )}

      {/* 3D orientation triad */}
      {gizmoAxes.map((a) => (
        <g key={a.label}>
          <line
            x1={gizmoOrigin.x}
            y1={gizmoOrigin.y}
            x2={gizmoOrigin.x + a.sx * ARM}
            y2={gizmoOrigin.y - a.sy * ARM}
            stroke={t.inkSoft}
            strokeWidth={2}
          />
          <text
            x={gizmoOrigin.x + a.sx * (ARM + 16)}
            y={gizmoOrigin.y - a.sy * (ARM + 16)}
            fill={t.ink}
            textAnchor="middle"
            dominantBaseline="middle"
            fontSize={15}
            fontWeight={700}
          >
            {a.label}
          </text>
        </g>
      ))}
      <text
        x={gizmoOrigin.x}
        y={gizmoOrigin.y + 72}
        fill={t.inkSoft}
        textAnchor="middle"
        fontSize={14}
        fontFamily={MONO}
      >
        elev {ELEV_DEG}°, azim {AZIM_DEG}°
      </text>
    </g>
  );
}

export default function Chart() {
  const W = window.ANYPLOT_SIZE.width;
  const H = window.ANYPLOT_SIZE.height;
  const HEADER_H = 84;
  const chartH = H - HEADER_H;
  // Size the drawing area to the projected domain's aspect so one screen unit is one scale unit on both axes
  const fit = Math.min((W - 64) / (DOM_X1 - DOM_X0), (chartH - 36) / (DOM_Y1 - DOM_Y0));
  const marginX = (W - (DOM_X1 - DOM_X0) * fit) / 2;
  const marginY = (chartH - (DOM_Y1 - DOM_Y0) * fit) / 2;

  return (
    <div
      style={{
        width: W,
        height: H,
        background: t.pageBg,
        color: t.ink,
        fontFamily: FONT,
        display: "flex",
        flexDirection: "column",
        boxSizing: "border-box",
      }}
    >
      <div
        style={{
          height: HEADER_H,
          padding: "14px 44px 4px 44px",
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          boxSizing: "border-box",
        }}
      >
        <div>
          <div
            style={{
              fontSize: 22,
              fontWeight: 700,
              color: t.ink,
              lineHeight: 1.2,
            }}
          >
            line-3d-trajectory · javascript · muix · anyplot.ai
          </div>
          <div
            style={{
              fontSize: 14,
              color: t.inkSoft,
              marginTop: 4,
              fontFamily: MONO,
            }}
          >
            {projectedTrajectories.length} trajectories ·{" "}
            {projectedTrajectories[0].points.length.toLocaleString()} points per
            trajectory · Δx₀ = 0.0001
          </div>
        </div>

        <div
          style={{
            display: "flex",
            alignItems: "center",
            gap: 24,
            fontSize: 15,
            color: t.ink,
          }}
        >
          {projectedTrajectories.map((traj) => (
            <div
              key={traj.name}
              style={{ display: "flex", alignItems: "center", gap: 8 }}
            >
              <span
                style={{
                  width: 22,
                  height: 3,
                  borderRadius: 2,
                  background: traj.color,
                  display: "inline-block",
                }}
              />
              <span>{traj.name}</span>
            </div>
          ))}
        </div>
      </div>

      <ChartsContainer
        width={W}
        height={chartH}
        skipAnimation
        series={projectedTrajectories.map((traj, i) => ({
          type: "line" as const,
          id: `traj-${i}`,
          label: traj.name,
          xAxisId: `x-${i}`,
          data: traj.points.map((p) => p.sy),
          color: traj.color,
          curve: "catmullRom" as const,
          showMark: false,
        }))}
        xAxis={projectedTrajectories.map((traj, i) => ({
          id: `x-${i}`,
          scaleType: "linear" as const,
          data: traj.points.map((p) => p.sx),
          min: DOM_X0,
          max: DOM_X1,
          position: "none" as const,
        }))}
        yAxis={[{ min: DOM_Y0, max: DOM_Y1, position: "none" }]}
        margin={{ top: marginY, bottom: marginY, left: marginX, right: marginX }}
        sx={{ "& .MuiLineChart-line": { strokeWidth: 1.7, strokeOpacity: 0.68, strokeLinejoin: "round" } }}
      >
        <FrameLayer />
        <LinePlot />
        <MarkersLayer />
      </ChartsContainer>
    </div>
  );
}
