// anyplot.ai
// energy-level-atomic: Atomic Energy Level Diagram
// Library: muix 9.16.0 | JavaScript 22.23.3
// Quality: pending | Updated: 2026-10-24

import * as React from "react";
import { ChartsContainer } from "@mui/x-charts/ChartsContainer";
import { ChartsReferenceLine } from "@mui/x-charts/ChartsReferenceLine";
import { useXScale, useYScale, useDrawingArea } from "@mui/x-charts/hooks";
import { Box, Typography } from "@mui/material";

const t = window.ANYPLOT_TOKENS;

// Constants
const SYSTEM = "Hydrogen atom (Z = 1)";
const TITLE = "energy-level-atomic · javascript · muix · anyplot.ai";
const FONT = "'Roboto', 'Helvetica Neue', Arial, sans-serif";
const ENERGY_UNIT = "eV";
const ENERGY_AXIS_TITLE = `Energy (${ENERGY_UNIT})`;
const WAVELENGTH_UNIT = "nm";
const IONIZATION_EV = 0;
const IONIZATION_LABEL = `Ionization limit (E = ${IONIZATION_EV} ${ENERGY_UNIT})`;
const COMPRESS_POWER = 0.35;
const LEVEL_X_START_SHARE = 0.15;
const LEVEL_X_END_SHARE = 0.9;
const ARROW_INNER_PAD_SHARE = 0.08;
const Y_TOP_PAD_SHARE = 0.03;
const UV_MAX_NM = 400;
const VISIBLE_MAX_NM = 700;
const SPECTRAL_BANDS = [
  { maxNm: UV_MAX_NM, label: `Ultraviolet (< ${UV_MAX_NM} ${WAVELENGTH_UNIT})` },
  { maxNm: VISIBLE_MAX_NM, label: `Visible (${UV_MAX_NM}–${VISIBLE_MAX_NM} ${WAVELENGTH_UNIT})` },
  { maxNm: Infinity, label: `Infrared (> ${VISIBLE_MAX_NM} ${WAVELENGTH_UNIT})` },
];

// Columns: set these to your data's column names
const LEVEL = "level"; // role: level
const ENERGY = "energy"; // role: energy
const TRANSITION_TO = "transition_to"; // role: transition_to
const WAVELENGTH = "wavelength"; // role: wavelength

// Data: Hydrogen atom bound states (E_n = -13.6 / n² eV), one row per level and transition
const N1 = "n = 1 (1s) — ground state";
const N2 = "n = 2 (2s, 2p)";
const N3 = "n = 3 (3s, 3p, 3d)";
const N4 = "n = 4 (4s–4f)";
const N5 = "n = 5 (5s–5g)";
const N6 = "n = 6 (6s–6h)";
const data = [
  { [LEVEL]: N2, [ENERGY]: -13.6 / 4, [TRANSITION_TO]: N1, [WAVELENGTH]: 121.6 },
  { [LEVEL]: N3, [ENERGY]: -13.6 / 9, [TRANSITION_TO]: N1, [WAVELENGTH]: 102.6 },
  { [LEVEL]: N4, [ENERGY]: -13.6 / 16, [TRANSITION_TO]: N1, [WAVELENGTH]: 97.3 },
  { [LEVEL]: N3, [ENERGY]: -13.6 / 9, [TRANSITION_TO]: N2, [WAVELENGTH]: 656.3 },
  { [LEVEL]: N4, [ENERGY]: -13.6 / 16, [TRANSITION_TO]: N2, [WAVELENGTH]: 486.1 },
  { [LEVEL]: N1, [ENERGY]: -13.6, [TRANSITION_TO]: N3, [WAVELENGTH]: 102.6 },
  { [LEVEL]: N1, [ENERGY]: -13.6, [TRANSITION_TO]: N4, [WAVELENGTH]: 97.3 },
  { [LEVEL]: N2, [ENERGY]: -13.6 / 4, [TRANSITION_TO]: N6, [WAVELENGTH]: 410.2 },
  { [LEVEL]: N5, [ENERGY]: -13.6 / 25, [TRANSITION_TO]: null, [WAVELENGTH]: null },
  { [LEVEL]: N6, [ENERGY]: -13.6 / 36, [TRANSITION_TO]: null, [WAVELENGTH]: null },
];

// Plot: reads only data and the constants above
const levels = [...new Map(data.filter((row) => Number.isFinite(row[ENERGY])).map((row) => [row[LEVEL], row[ENERGY]]))]
  .map(([label, ev]) => ({
    id: label,
    label,
    energy: ev,
    compressedY: ev >= 0 ? ev : -((-ev) ** COMPRESS_POWER),
  }))
  .sort((a, b) => a.energy - b.energy);

const levelById = new Map(levels.map((l) => [l.id, l]));
const TRANSITIONS_SPEC = data.filter(
  (row) => levelById.has(row[LEVEL]) && levelById.has(row[TRANSITION_TO]) && Number.isFinite(row[WAVELENGTH]),
);

const spectralGroups: string[] = [];
for (const tr of TRANSITIONS_SPEC) {
  const band = SPECTRAL_BANDS.find((b) => tr[WAVELENGTH] <= b.maxNm)!;
  if (!spectralGroups.includes(band.label)) {
    spectralGroups.push(band.label);
  }
}

const groupColorMap = new Map<string, string>();
spectralGroups.forEach((g, idx) => {
  groupColorMap.set(g, t.palette[idx]);
});

const legendItems = spectralGroups.map((g) => ({
  label: g,
  color: groupColorMap.get(g)!,
}));

const minEv = Math.min(...levels.map((l) => l.energy));
const maxEv = Math.max(IONIZATION_EV, ...levels.map((l) => l.energy));

// Derive ticks in eV from the level energies and ionization limit
const tickEvCandidates = [maxEv, ...levels.map((l) => Number(l.energy.toFixed(1)))].sort(
  (a, b) => b - a,
);
const yTicks: { value: number; compressedY: number }[] = [];
for (const val of tickEvCandidates) {
  const compressedY = val >= 0 ? val : -((-val) ** COMPRESS_POWER);
  if (
    yTicks.length === 0 ||
    Math.abs(compressedY - yTicks[yTicks.length - 1].compressedY) >= 0.28
  ) {
    yTicks.push({ value: val, compressedY });
  }
}

const yDomainMin = Math.min(...levels.map((l) => l.compressedY));
const yCompressedSpan = Math.abs(yDomainMin);
const yDomainMax = yCompressedSpan * Y_TOP_PAD_SHARE;

const levelSpanX = LEVEL_X_END_SHARE - LEVEL_X_START_SHARE;
const arrowStartX = LEVEL_X_START_SHARE + levelSpanX * ARROW_INNER_PAD_SHARE;
const arrowEndX = LEVEL_X_END_SHARE - levelSpanX * ARROW_INNER_PAD_SHARE;
const transitionCount = TRANSITIONS_SPEC.length;

const transitions = TRANSITIONS_SPEC.map((row, idx) => {
  const xFrac = arrowStartX + ((arrowEndX - arrowStartX) * idx) / Math.max(1, transitionCount - 1);
  const fromLvl = levelById.get(row[LEVEL])!;
  const toLvl = levelById.get(row[TRANSITION_TO])!;
  const lowerLvl = fromLvl.energy <= toLvl.energy ? fromLvl : toLvl;
  const upperCandidates = levels
    .filter((l) => l.energy > lowerLvl.energy)
    .sort((a, b) => a.energy - b.energy);
  const nextAboveLvl = upperCandidates[0];
  const band = SPECTRAL_BANDS.find((b) => row[WAVELENGTH] <= b.maxNm)!;
  const color = groupColorMap.get(band.label)!;
  const isEmission = fromLvl.energy > toLvl.energy;
  return {
    x: xFrac,
    y1Compressed: fromLvl.compressedY,
    y2Compressed: toLvl.compressedY,
    labelLowCompressed: lowerLvl.compressedY,
    labelHighCompressed: (nextAboveLvl ?? { compressedY: 0 }).compressedY,
    color,
    isEmission,
    wavelengthText: `${row[WAVELENGTH].toFixed(1)} ${WAVELENGTH_UNIT} ${isEmission ? "↓" : "↑"}`,
  };
});

function EnergyLevelCanvas() {
  const xScale = useXScale() as (v: number) => number;
  const yScale = useYScale() as (v: number) => number;
  const { left, top, width, height } = useDrawingArea();

  const x1 = xScale(LEVEL_X_START_SHARE);
  const x2 = xScale(LEVEL_X_END_SHARE);

  return (
    <g>
      <defs>
        {legendItems.map((item) => (
          <marker
            key={item.color}
            id={`arrowhead-${item.color.replace("#", "")}`}
            viewBox="0 0 10 10"
            refX={8}
            refY={5}
            markerWidth={7}
            markerHeight={7}
            orient="auto"
          >
            <path d="M0,0 L10,5 L0,10 z" fill={item.color} />
          </marker>
        ))}
      </defs>

      {/* Energy axis and horizontal grid lines */}
      <line x1={left} x2={left} y1={top} y2={top + height} stroke={t.inkSoft} strokeWidth={1.5} />
      {yTicks.map((tick) => {
        const y = yScale(tick.compressedY);
        return (
          <g key={tick.value}>
            <line x1={left} x2={left + width} y1={y} y2={y} stroke={t.grid} strokeWidth={1} />
            <line x1={left - 8} x2={left} y1={y} y2={y} stroke={t.inkSoft} strokeWidth={1.5} />
            <text
              x={left - 14}
              y={y}
              textAnchor="end"
              dominantBaseline="central"
              fontSize={14}
              fill={t.inkSoft}
              fontFamily={FONT}
            >
              {tick.value} {ENERGY_UNIT}
            </text>
          </g>
        );
      })}

      {/* Quantized energy level bars and labels */}
      {levels.map((level) => {
        const y = yScale(level.compressedY);
        return (
          <g key={level.id}>
            <line x1={x1} x2={x2} y1={y} y2={y} stroke={t.ink} strokeWidth={3} strokeLinecap="round" />
            <text
              x={x1 - 16}
              y={y}
              textAnchor="end"
              dominantBaseline="central"
              fontSize={15}
              fill={t.ink}
              fontFamily={FONT}
            >
              {level.label}
            </text>
            <text
              x={x2 + 16}
              y={y}
              textAnchor="start"
              dominantBaseline="central"
              fontSize={14}
              fill={t.inkSoft}
              fontFamily={FONT}
            >
              {level.energy.toFixed(2)} {ENERGY_UNIT}
            </text>
          </g>
        );
      })}

      {/* Transition arrows and wavelength labels */}
      {transitions.map((tr, index) => {
        const x = xScale(tr.x);
        const y1 = yScale(tr.y1Compressed);
        const y2 = yScale(tr.y2Compressed);
        const midY = (yScale(tr.labelLowCompressed) + yScale(tr.labelHighCompressed)) / 2;
        return (
          <g key={index}>
            <line
              x1={x}
              x2={x}
              y1={y1}
              y2={y2}
              stroke={tr.color}
              strokeWidth={2.5}
              markerEnd={`url(#arrowhead-${tr.color.replace("#", "")})`}
            />
            <text
              x={x + 16}
              y={midY}
              fontSize={14}
              fontWeight={600}
              fill={tr.color}
              stroke={t.pageBg}
              strokeWidth={3.5}
              paintOrder="stroke"
              fontFamily={FONT}
              textAnchor="middle"
              transform={`rotate(-90 ${x + 16} ${midY})`}
            >
              {tr.wavelengthText}
            </text>
          </g>
        );
      })}
    </g>
  );
}

const TITLE_H = 52;
const CONTEXT_H = 30;
const LEGEND_H = 36;
const Y_LABEL_W = 40;

export default function Chart() {
  const { width, height } = window.ANYPLOT_SIZE;
  const chartAreaHeight = height - TITLE_H - CONTEXT_H - LEGEND_H;
  const chartWidth = width - Y_LABEL_W;

  return (
    <Box
      sx={{
        width,
        height,
        bgcolor: t.pageBg,
        boxSizing: "border-box",
        display: "flex",
        flexDirection: "column",
        fontFamily: FONT,
      }}
    >
      <Box sx={{ height: TITLE_H, display: "flex", alignItems: "center", pl: "28px" }}>
        <Typography sx={{ color: t.ink, fontSize: 22, fontWeight: 600, fontFamily: FONT }}>
          {TITLE}
        </Typography>
      </Box>
      <Box sx={{ height: CONTEXT_H, display: "flex", alignItems: "center", pl: "28px" }}>
        <Typography sx={{ color: t.inkSoft, fontSize: 14, fontFamily: FONT }}>
          {`${SYSTEM} (${levels.length} bound states, ${transitions.length} transitions: ↓ emission, ↑ absorption) · compressed energy scale (${minEv.toFixed(1)} to ${maxEv} ${ENERGY_UNIT})`}
        </Typography>
      </Box>
      <Box sx={{ height: LEGEND_H, display: "flex", alignItems: "center", gap: "24px", pl: "28px" }}>
        {legendItems.map((item) => (
          <Box key={item.label} sx={{ display: "flex", alignItems: "center", gap: "8px" }}>
            <Box sx={{ width: 14, height: 14, bgcolor: item.color, borderRadius: "3px", flexShrink: 0 }} />
            <Typography sx={{ color: t.inkSoft, fontSize: 14, fontFamily: FONT }}>{item.label}</Typography>
          </Box>
        ))}
      </Box>

      <Box sx={{ display: "flex", flexDirection: "row", height: chartAreaHeight }}>
        <Box sx={{ width: Y_LABEL_W, display: "flex", alignItems: "center", justifyContent: "center" }}>
          <Typography
            sx={{ fontSize: 16, fontWeight: 600, color: t.ink, whiteSpace: "nowrap", transform: "rotate(-90deg)", fontFamily: FONT }}
          >
            {ENERGY_AXIS_TITLE}
          </Typography>
        </Box>
        <ChartsContainer
          width={chartWidth}
          height={chartAreaHeight}
          skipAnimation
          series={[]}
          xAxis={[{ id: "x", min: 0, max: 1, scaleType: "linear", position: "none" }]}
          yAxis={[{ id: "y", min: yDomainMin, max: yDomainMax, scaleType: "linear", position: "none" }]}
          margin={{ top: 28, right: 24, bottom: 28, left: 68 }}
        >
          <EnergyLevelCanvas />
          <ChartsReferenceLine
            y={IONIZATION_EV}
            axisId="y"
            label={IONIZATION_LABEL}
            labelAlign="end"
            lineStyle={{ stroke: t.amber, strokeWidth: 2, strokeDasharray: "6 4" }}
            labelStyle={{ fill: t.ink, fontSize: 14, fontWeight: 600, fontFamily: FONT }}
          />
        </ChartsContainer>
      </Box>
    </Box>
  );
}
