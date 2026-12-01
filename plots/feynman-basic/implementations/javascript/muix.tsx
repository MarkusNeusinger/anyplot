// anyplot.ai
// feynman-basic: Feynman Diagram for Particle Interactions
// Library: muix 9.16.0 | JavaScript 22.23.3
// Quality: pending | Updated: 2026-10-24

import * as React from "react";
import { ChartsContainer } from "@mui/x-charts/ChartsContainer";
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
const Y_HALF_SPAN = (((X_DOMAIN[1] - X_DOMAIN[0]) / (SIZE.width - 24)) * (SIZE.height - 24)) / 2;
const Y_CENTER = 50;
const TITLE_Y = 79.5;
const TIME_AXIS_Y = 23.5;
const STYLE_KEY_Y = 20.5;

const PHOTON_WAVES = 6;
const PHOTON_AMP_PX = 12;
const GLUON_LOOPS = 8;
const GLUON_C_PX = 11;
const KEY_SWATCH_W_PX = 60;
const KEY_WAVES = 2.5;
const KEY_AMP_PX = 8;
const KEY_LOOPS = 4;
const KEY_LOOP_C_PX = 7;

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

function FeynmanCanvas() {
  const xs = useXScale() as (v: number) => number;
  const ys = useYScale() as (v: number) => number;

  const fermionColor = typeColorMap.get("fermion")!;

  return (
    <g fontFamily={FONT}>
      <defs>
        <marker
          id="arrow-fermion"
          markerWidth="22"
          markerHeight="20"
          refX="14"
          refY="10"
          orient="auto"
          markerUnits="userSpaceOnUse"
        >
          <path d="M0,0 L22,10 L0,20 Z" fill={fermionColor} />
        </marker>
        <marker
          id="arrow-axis"
          markerWidth="9"
          markerHeight="9"
          refX="7"
          refY="4.5"
          orient="auto"
          markerUnits="userSpaceOnUse"
        >
          <path d="M0,0 L9,4.5 L0,9 Z" fill={t.inkSoft} />
        </marker>
      </defs>

      {/* Propagator lines and particle symbol labels */}
      {PROPAGATORS.map((prop, i) => {
        const fromV = vertexMap.get(prop.fromVertex)!;
        const toV = vertexMap.get(prop.toVertex)!;
        const particle = particleMap.get(prop.particleId)!;
        const color = typeColorMap.get(particle.type)!;

        const x1 = xs(fromV.x);
        const y1 = ys(fromV.y);
        const x2 = xs(toV.x);
        const y2 = ys(toV.y);
        const mx = (x1 + x2) / 2;
        const my = (y1 + y2) / 2;

        const dx = x2 - x1;
        const dy = y2 - y1;
        const len = Math.hypot(dx, dy);
        const ux = dx / len;
        const uy = dy / len;
        const px = -uy;
        const py = ux;

        // Label: perpendicular to the line, pointing away from its loop centroid (or up/down off the axis)
        const centroid = loopCentroid.get(prop.loop);
        const refX = centroid ? xs(centroid.x) : mx;
        const refY = centroid ? ys(centroid.y) : ys(Y_CENTER) + 1;
        const side = (mx - refX) * px + (my - refY) * py >= 0 ? 1 : -1;
        const labelOffset = particle.type === "fermion" ? 28 : 38;
        const labelX = mx + side * px * labelOffset;
        const labelY = my + side * py * labelOffset;

        let lineEl: React.ReactNode;
        if (particle.type === "photon") {
          const steps = PHOTON_WAVES * 22;
          let d = "";
          for (let s = 0; s <= steps; s++) {
            const u = s / steps;
            const offset = PHOTON_AMP_PX * Math.sin(u * PHOTON_WAVES * 2 * Math.PI);
            const wx = x1 + ux * u * len + px * offset;
            const wy = y1 + uy * u * len + py * offset;
            d += `${s === 0 ? "M" : "L"} ${wx.toFixed(1)} ${wy.toFixed(1)} `;
          }
          lineEl = <path d={d} stroke={color} strokeWidth={4.5} fill="none" />;
        } else if (particle.type === "gluon") {
          // Prolate cycloid: loops touch the line at both vertices
          const steps = GLUON_LOOPS * 24;
          let d = "";
          for (let s = 0; s <= steps; s++) {
            const u = s / steps;
            const theta = u * GLUON_LOOPS * 2 * Math.PI;
            const along = u * len - GLUON_C_PX * Math.sin(theta);
            const perp = GLUON_C_PX * (1 - Math.cos(theta)) * 0.9;
            const gx = x1 + ux * along + px * perp;
            const gy = y1 + uy * along + py * perp;
            d += `${s === 0 ? "M" : "L"} ${gx.toFixed(1)} ${gy.toFixed(1)} `;
          }
          lineEl = <path d={d} stroke={color} strokeWidth={3.6} fill="none" strokeLinejoin="round" />;
        } else if (particle.type === "boson") {
          lineEl = (
            <line
              x1={x1}
              y1={y1}
              x2={x2}
              y2={y2}
              stroke={color}
              strokeWidth={4.5}
              strokeDasharray="14,8"
              strokeLinecap="round"
            />
          );
        } else {
          lineEl = (
            <g stroke={color} strokeWidth={4.5} strokeLinecap="round">
              <line x1={x1} y1={y1} x2={mx} y2={my} markerEnd="url(#arrow-fermion)" />
              <line x1={x2} y1={y2} x2={mx} y2={my} />
            </g>
          );
        }

        return (
          <g key={i}>
            {lineEl}
            <text
              x={labelX}
              y={labelY}
              textAnchor="middle"
              dominantBaseline="central"
              fontSize={24}
              fontWeight={700}
              fontStyle="italic"
              fill={color}
            >
              {particle.label}
            </text>
          </g>
        );
      })}

      {/* Interaction vertex dots */}
      {interactionVertices.map((v) => (
        <circle key={v.id} cx={xs(v.x)} cy={ys(v.y)} r={9} fill={t.ink} />
      ))}

      {/* Time direction axis */}
      <line
        x1={xs(minVx)}
        y1={ys(TIME_AXIS_Y)}
        x2={xs(maxVx)}
        y2={ys(TIME_AXIS_Y)}
        stroke={t.inkSoft}
        strokeWidth={1.5}
        markerEnd="url(#arrow-axis)"
      />
      <text x={xs(maxVx) + 14} y={ys(TIME_AXIS_Y) + 5} fontSize={16} fill={t.inkSoft}>
        {TIME_AXIS_LABEL}
      </text>

      {/* Four-type propagator style key */}
      {STYLE_KEY.map((item, idx) => {
        const { kind, label } = item;
        const color = typeColorMap.get(kind)!;
        const px = xs(minVx + 6 + ((maxVx - minVx - 20) * idx) / (STYLE_KEY.length - 1));
        const py = ys(STYLE_KEY_Y);
        const x2 = px + KEY_SWATCH_W_PX;

        let swatchEl: React.ReactNode;
        if (kind === "fermion") {
          swatchEl = (
            <line x1={px} y1={py} x2={x2} y2={py} stroke={color} strokeWidth={4} markerEnd="url(#arrow-fermion)" />
          );
        } else if (kind === "photon") {
          const steps = Math.round(KEY_WAVES * 22);
          let d = "";
          for (let s = 0; s <= steps; s++) {
            const u = s / steps;
            const wx = px + u * KEY_SWATCH_W_PX;
            const wy = py + KEY_AMP_PX * Math.sin(u * KEY_WAVES * 2 * Math.PI);
            d += `${s === 0 ? "M" : "L"} ${wx.toFixed(1)} ${wy.toFixed(1)} `;
          }
          swatchEl = <path d={d} stroke={color} strokeWidth={4} fill="none" />;
        } else if (kind === "gluon") {
          const steps = KEY_LOOPS * 24;
          let d = "";
          for (let s = 0; s <= steps; s++) {
            const u = s / steps;
            const theta = u * KEY_LOOPS * 2 * Math.PI;
            const gx = px + u * KEY_SWATCH_W_PX - KEY_LOOP_C_PX * Math.sin(theta);
            const gy = py - KEY_LOOP_C_PX * (1 - Math.cos(theta)) * 0.9 + KEY_LOOP_C_PX * 0.9;
            d += `${s === 0 ? "M" : "L"} ${gx.toFixed(1)} ${gy.toFixed(1)} `;
          }
          swatchEl = <path d={d} stroke={color} strokeWidth={3.2} fill="none" strokeLinejoin="round" />;
        } else {
          swatchEl = (
            <line x1={px} y1={py} x2={x2} y2={py} stroke={color} strokeWidth={4} strokeDasharray="14,8" strokeLinecap="round" />
          );
        }

        return (
          <g key={kind}>
            {swatchEl}
            <text x={px} y={py + 28} fontSize={15} fill={t.inkSoft}>
              {label}
            </text>
          </g>
        );
      })}

      {/* Title */}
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
        series={[]}
        xAxis={[{ id: "x", scaleType: "linear", min: X_DOMAIN[0], max: X_DOMAIN[1], position: "none" }]}
        yAxis={[
          { id: "y", scaleType: "linear", min: Y_CENTER - Y_HALF_SPAN, max: Y_CENTER + Y_HALF_SPAN, position: "none" },
        ]}
        skipAnimation
      >
        <FeynmanCanvas />
      </ChartsContainer>
    </div>
  );
}
