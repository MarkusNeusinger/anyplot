// anyplot.ai
// feynman-basic: Feynman Diagram for Particle Interactions
// Library: muix 9.18.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-01

import * as React from "react";
import { ChartsContainer } from "@mui/x-charts/ChartsContainer";
import { LinePlot, MarkPlot } from "@mui/x-charts/LineChart";
import { useXScale, useYScale } from "@mui/x-charts/hooks";

const t = window.ANYPLOT_TOKENS;

// Constants
const SIZE = window.ANYPLOT_SIZE;
const TITLE = "feynman-basic · javascript · muix · anyplot.ai";
const TIME_AXIS_LABEL = "time";

const FONT =
  '-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif';

// Schematic coordinate domain: equal pixels per unit in x and y (1576 px / 116 units)
const X_DOMAIN = [-8, 108];
const PX = (SIZE.width - 24) / (X_DOMAIN[1] - X_DOMAIN[0]);
const Y_HALF_SPAN = ((SIZE.height - 24) / PX) / 2;
const Y_CENTER = 50;
const TITLE_Y = 79.5;
const TIME_AXIS_Y = 23.5;
const STYLE_KEY_Y = 20.5;

// Geometry in CSS px, converted to data units where used
const PHOTON_WAVES = 6;
const PHOTON_AMP_PX = 12;
const GLUON_LOOPS = 8;
const GLUON_C_PX = 11;
const ARROW_LEN_PX = 22;
const ARROW_HALF_W_PX = 9;
const KEY_SWATCH_W_PX = 60;
const KEY_WAVES = 2.5;
const KEY_AMP_PX = 8;
const KEY_LOOPS = 4;
const KEY_LOOP_C_PX = 7;
const LINE_W = 4.5;

type Kind = "fermion" | "photon" | "gluon" | "boson";

const STYLE_KEY: { kind: Kind; label: string }[] = [
  { kind: "fermion", label: "Fermion (t)" },
  { kind: "photon", label: "Photon (γ)" },
  { kind: "gluon", label: "Gluon (g)" },
  { kind: "boson", label: "Scalar boson (H)" },
];

// Data: gluon fusion into a Higgs boson that decays into two photons, gg → H → γγ
const VERTICES = [ // role: vertices
  { id: "gIn1", x: 3, y: 70, isInteraction: false },
  { id: "gIn2", x: 3, y: 30, isInteraction: false },
  { id: "a", x: 22, y: 60, isInteraction: true },
  { id: "b", x: 22, y: 40, isInteraction: true },
  { id: "c", x: 40, y: 50, isInteraction: true },
  { id: "d", x: 60, y: 50, isInteraction: true },
  { id: "e", x: 78, y: 60, isInteraction: true },
  { id: "f", x: 78, y: 40, isInteraction: true },
  { id: "pOut1", x: 97, y: 70, isInteraction: false },
  { id: "pOut2", x: 97, y: 30, isInteraction: false },
];

const PARTICLES: { id: string; type: Kind; label: string }[] = [ // role: particles
  { id: "g", type: "gluon", label: "g" },
  { id: "t", type: "fermion", label: "t" },
  { id: "H", type: "boson", label: "H" },
  { id: "gamma", type: "photon", label: "γ" },
];

// loop: the closed top-quark triangle a propagator belongs to; arrows run around it in one direction
const PROPAGATORS = [ // role: propagators
  { fromVertex: "gIn1", toVertex: "a", particleId: "g", loop: "" },
  { fromVertex: "gIn2", toVertex: "b", particleId: "g", loop: "" },
  { fromVertex: "a", toVertex: "b", particleId: "t", loop: "top1" },
  { fromVertex: "b", toVertex: "c", particleId: "t", loop: "top1" },
  { fromVertex: "c", toVertex: "a", particleId: "t", loop: "top1" },
  { fromVertex: "c", toVertex: "d", particleId: "H", loop: "" },
  { fromVertex: "d", toVertex: "e", particleId: "t", loop: "top2" },
  { fromVertex: "e", toVertex: "f", particleId: "t", loop: "top2" },
  { fromVertex: "f", toVertex: "d", particleId: "t", loop: "top2" },
  { fromVertex: "e", toVertex: "pOut1", particleId: "gamma", loop: "" },
  { fromVertex: "f", toVertex: "pOut2", particleId: "gamma", loop: "" },
];

// Plot: reads only data and the constants above
const vertexMap = new Map(VERTICES.map((v) => [v.id, v]));
const particleMap = new Map(PARTICLES.map((p) => [p.id, p]));

const typeColorMap = new Map<string, string>();
STYLE_KEY.forEach((entry, idx) => {
  typeColorMap.set(entry.kind, t.palette[idx]);
});

// Centroid of each closed loop, so loop labels sit outside their triangle
const loopCentroid = new Map<string, { x: number; y: number }>();
PROPAGATORS.filter((p) => p.loop).forEach((p) => {
  const ids = new Set(PROPAGATORS.filter((q) => q.loop === p.loop).flatMap((q) => [q.fromVertex, q.toVertex]));
  const vs = [...ids].map((id) => vertexMap.get(id)!);
  loopCentroid.set(p.loop, {
    x: vs.reduce((s, v) => s + v.x, 0) / vs.length,
    y: vs.reduce((s, v) => s + v.y, 0) / vs.length,
  });
});

const interactionVertices = VERTICES.filter((v) => v.isInteraction);
const minVx = Math.min(...VERTICES.map((v) => v.x));
const maxVx = Math.max(...VERTICES.map((v) => v.x));
const midVx = (minVx + maxVx) / 2;

type Pt = [number, number];

// Wavy photon line from p1 to p2 (data units; amplitude given in px)
function wavePath(p1: Pt, p2: Pt, waves: number, ampPx: number): Pt[] {
  const [dx, dy] = [p2[0] - p1[0], p2[1] - p1[1]];
  const len = Math.hypot(dx, dy);
  const [ux, uy] = [dx / len, dy / len];
  const steps = Math.round(waves * 22);
  return Array.from({ length: steps + 1 }, (_, s) => {
    const u = s / steps;
    const off = (ampPx / PX) * Math.sin(u * waves * 2 * Math.PI);
    return [p1[0] + ux * u * len - uy * off, p1[1] + uy * u * len + ux * off] as Pt;
  });
}

// Curly gluon line: prolate cycloid, loops touch the line at both ends
function loopPath(p1: Pt, p2: Pt, loops: number, cPx: number): Pt[] {
  const [dx, dy] = [p2[0] - p1[0], p2[1] - p1[1]];
  const len = Math.hypot(dx, dy);
  const [ux, uy] = [dx / len, dy / len];
  const c = cPx / PX;
  const steps = loops * 24;
  return Array.from({ length: steps + 1 }, (_, s) => {
    const u = s / steps;
    const theta = u * loops * 2 * Math.PI;
    const along = u * len - c * Math.sin(theta);
    const perp = c * (1 - Math.cos(theta)) * 0.9;
    return [p1[0] + ux * along - uy * perp, p1[1] + uy * along + ux * perp] as Pt;
  });
}

// Closed arrowhead triangle with its tip at `tip`, pointing along unit vector (ux, uy)
function arrowHead(tip: Pt, ux: number, uy: number, lenPx = ARROW_LEN_PX, halfPx = ARROW_HALF_W_PX): Pt[] {
  const [l, w] = [lenPx / PX, halfPx / PX];
  const base: Pt = [tip[0] - ux * l, tip[1] - uy * l];
  const [a, b]: [Pt, Pt] = [
    [base[0] - uy * w, base[1] + ux * w],
    [base[0] + uy * w, base[1] - ux * w],
  ];
  return [tip, a, b, tip];
}

type Shape = { id: string; color: string; width: number; dash?: string; pts: Pt[] };
const shapes: Shape[] = [];

PROPAGATORS.forEach((prop, i) => {
  const [v1, v2] = [vertexMap.get(prop.fromVertex)!, vertexMap.get(prop.toVertex)!];
  const kind = particleMap.get(prop.particleId)!.type;
  const color = typeColorMap.get(kind)!;
  const [p1, p2]: [Pt, Pt] = [[v1.x, v1.y], [v2.x, v2.y]];
  const id = `prop${i}`;
  if (kind === "photon") {
    shapes.push({ id, color, width: LINE_W, pts: wavePath(p1, p2, PHOTON_WAVES, PHOTON_AMP_PX) });
  } else if (kind === "gluon") {
    shapes.push({ id, color, width: 3.6, pts: loopPath(p1, p2, GLUON_LOOPS, GLUON_C_PX) });
  } else if (kind === "boson") {
    shapes.push({ id, color, width: LINE_W, dash: "14,8", pts: [p1, p2] });
  } else {
    // Fermion: straight line, arrowhead centred on it, pointing from -> to
    const len = Math.hypot(p2[0] - p1[0], p2[1] - p1[1]);
    const [ux, uy] = [(p2[0] - p1[0]) / len, (p2[1] - p1[1]) / len];
    const mid: Pt = [(p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2];
    const tip: Pt = [mid[0] + (ux * ARROW_LEN_PX * 0.35) / PX, mid[1] + (uy * ARROW_LEN_PX * 0.35) / PX];
    shapes.push({ id, color, width: LINE_W, pts: [p1, p2] });
    shapes.push({ id: `${id}-head`, color, width: 3, pts: arrowHead(tip, ux, uy) });
  }
});

// Time arrow under the diagram
shapes.push({ id: "time", color: t.inkSoft, width: 1.5, pts: [[minVx, TIME_AXIS_Y], [maxVx, TIME_AXIS_Y]] });
shapes.push({ id: "time-head", color: t.inkSoft, width: 1.5, pts: arrowHead([maxVx, TIME_AXIS_Y], 1, 0, 11, 4.5) });

// Style key: one swatch per propagator kind
const keyX = (idx: number) => minVx + 6 + ((maxVx - minVx - 20) * idx) / (STYLE_KEY.length - 1);
STYLE_KEY.forEach(({ kind }, idx) => {
  const color = typeColorMap.get(kind)!;
  const p1: Pt = [keyX(idx), STYLE_KEY_Y];
  const p2: Pt = [p1[0] + KEY_SWATCH_W_PX / PX, STYLE_KEY_Y];
  const id = `key-${kind}`;
  if (kind === "photon") {
    shapes.push({ id, color, width: 4, pts: wavePath(p1, p2, KEY_WAVES, KEY_AMP_PX) });
  } else if (kind === "gluon") {
    const pts = loopPath(p1, p2, KEY_LOOPS, KEY_LOOP_C_PX).map(([x, y]) => [x, y - (KEY_LOOP_C_PX * 0.9) / PX] as Pt);
    shapes.push({ id, color, width: 3.2, pts });
  } else if (kind === "boson") {
    shapes.push({ id, color, width: 4, dash: "14,8", pts: [p1, p2] });
  } else {
    shapes.push({ id, color, width: 4, pts: [p1, p2] });
    shapes.push({ id: `${id}-head`, color, width: 3, pts: arrowHead(p2, 1, 0) });
  }
});

// One shared x array holds every sample; each series fills only its own slice (null elsewhere = gap)
const vertexPts = interactionVertices.map((v) => [v.x, v.y] as Pt);
// A null slot after every vertex keeps the vertex series from joining its dots
const allPts = [...shapes.flatMap((s) => s.pts), ...vertexPts.flatMap((p) => [p, p])];
const xData = allPts.map((p) => p[0]);
let cursor = 0;
const lineSeries = shapes.map((s) => {
  const data: (number | null)[] = allPts.map(() => null);
  s.pts.forEach((p, k) => (data[cursor + k] = p[1]));
  cursor += s.pts.length;
  return { type: "line" as const, id: s.id, data, color: s.color, showMark: false, curve: "linear" as const };
});
const vertexData: (number | null)[] = allPts.map(() => null);
vertexPts.forEach((p, k) => (vertexData[cursor + 2 * k] = p[1]));
const series = [
  ...lineSeries,
  { type: "line" as const, id: "vertices", data: vertexData, color: t.ink, showMark: true, curve: "linear" as const },
];

const lineStyles: Record<string, object> = {};
shapes.forEach((s) => {
  lineStyles[`& [data-series="${s.id}"]`] = {
    strokeWidth: s.width,
    strokeLinecap: "round",
    strokeLinejoin: "round",
    ...(s.dash ? { strokeDasharray: s.dash } : {}),
  };
});
lineStyles['& [data-series="vertices"]'] = { strokeWidth: 0 };
// Filled arrowheads
shapes.filter((s) => s.id.endsWith("-head")).forEach((s) => {
  (lineStyles[`& [data-series="${s.id}"]`] as Record<string, unknown>).fill = s.color;
});

// Interaction-vertex dot drawn through MarkPlot's mark slot
function VertexDot({ x, y }: { x: number; y: number }) {
  return <circle cx={x} cy={y} r={9} fill={t.ink} />;
}

// Text layer: particle symbols, time label, key labels, title (positions from the chart's scales)
function Labels() {
  const xs = useXScale() as (v: number) => number;
  const ys = useYScale() as (v: number) => number;

  return (
    <g fontFamily={FONT}>
      {PROPAGATORS.map((prop, i) => {
        const [v1, v2] = [vertexMap.get(prop.fromVertex)!, vertexMap.get(prop.toVertex)!];
        const particle = particleMap.get(prop.particleId)!;
        const [x1, y1, x2, y2] = [xs(v1.x), ys(v1.y), xs(v2.x), ys(v2.y)];
        const [mx, my] = [(x1 + x2) / 2, (y1 + y2) / 2];
        const len = Math.hypot(x2 - x1, y2 - y1);
        const [px, py] = [-(y2 - y1) / len, (x2 - x1) / len];
        // Perpendicular to the line, pointing away from its loop centroid (or off the axis)
        const centroid = loopCentroid.get(prop.loop);
        const refX = centroid ? xs(centroid.x) : mx;
        const refY = centroid ? ys(centroid.y) : ys(Y_CENTER) + 1;
        const side = (mx - refX) * px + (my - refY) * py >= 0 ? 1 : -1;
        const offset = particle.type === "fermion" ? 28 : 38;
        return (
          <text
            key={i}
            x={mx + side * px * offset}
            y={my + side * py * offset}
            textAnchor="middle"
            dominantBaseline="central"
            fontSize={24}
            fontWeight={700}
            fontStyle="italic"
            fill={typeColorMap.get(particle.type)}
          >
            {particle.label}
          </text>
        );
      })}

      <text x={xs(maxVx) + 14} y={ys(TIME_AXIS_Y) + 5} fontSize={16} fill={t.inkSoft}>
        {TIME_AXIS_LABEL}
      </text>

      {STYLE_KEY.map((item, idx) => (
        <text key={item.kind} x={xs(keyX(idx))} y={ys(STYLE_KEY_Y) + 28} fontSize={15} fill={t.inkSoft}>
          {item.label}
        </text>
      ))}

      <text x={xs(midVx)} y={ys(TITLE_Y)} textAnchor="middle" fontSize={22} fontWeight={600} fill={t.ink}>
        {TITLE}
      </text>
    </g>
  );
}

export default function Chart() {
  return (
    <div style={{ width: SIZE.width, height: SIZE.height, backgroundColor: t.pageBg }}>
      <ChartsContainer
        width={SIZE.width}
        height={SIZE.height}
        margin={{ top: 12, right: 12, bottom: 12, left: 12 }}
        series={series}
        xAxis={[{ id: "x", scaleType: "linear", data: xData, min: X_DOMAIN[0], max: X_DOMAIN[1], position: "none" }]}
        yAxis={[
          { id: "y", scaleType: "linear", min: Y_CENTER - Y_HALF_SPAN, max: Y_CENTER + Y_HALF_SPAN, position: "none" },
        ]}
        skipAnimation
      >
        <LinePlot sx={lineStyles} skipAnimation />
        <MarkPlot slots={{ mark: VertexDot }} skipAnimation />
        <Labels />
      </ChartsContainer>
    </div>
  );
}
