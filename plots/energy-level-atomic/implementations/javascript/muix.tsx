// anyplot.ai
// energy-level-atomic: Atomic Energy Level Diagram
// Library: muix 9.18.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-12

import * as React from "react";
import { ChartsContainer } from "@mui/x-charts/ChartsContainer";
import { ChartsReferenceLine } from "@mui/x-charts/ChartsReferenceLine";
import { ChartsYAxis } from "@mui/x-charts/ChartsYAxis";
import { ChartsGrid } from "@mui/x-charts/ChartsGrid";
import { LinePlot } from "@mui/x-charts/LineChart";
import { useXScale, useYScale } from "@mui/x-charts/hooks";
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
const LEVEL_X_START_SHARE = 0.15;
const LEVEL_X_END_SHARE = 0.9;
const ARROW_INNER_PAD_SHARE = 0.08;
const Y_TOP_PAD_EV = 0.15;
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
  .map(([label, ev]) => ({ id: label, label, energy: ev }))
  .sort((a, b) => a.energy - b.energy);
const levelById = new Map(levels.map((l) => [l.id, l]));

const transitionRows = data.filter(
  (row) => levelById.has(row[LEVEL]) && levelById.has(row[TRANSITION_TO]) && Number.isFinite(row[WAVELENGTH]),
);
const bandOf = (nm: number) => SPECTRAL_BANDS.find((b) => nm <= b.maxNm)!;
const spectralGroups = [...new Set(transitionRows.map((row) => bandOf(row[WAVELENGTH]).label))];
const legendItems = spectralGroups.map((label, idx) => ({ label, color: t.palette[idx] }));
const colorOfBand = new Map(legendItems.map((g) => [g.label, g.color]));

const minEv = Math.min(...levels.map((l) => l.energy));
const maxEv = Math.max(IONIZATION_EV, ...levels.map((l) => l.energy));

const levelSpanX = LEVEL_X_END_SHARE - LEVEL_X_START_SHARE;
const arrowStartX = LEVEL_X_START_SHARE + levelSpanX * ARROW_INNER_PAD_SHARE;
const arrowEndX = LEVEL_X_END_SHARE - levelSpanX * ARROW_INNER_PAD_SHARE;

const transitions = transitionRows.map((row, idx) => {
  const from = levelById.get(row[LEVEL])!;
  const to = levelById.get(row[TRANSITION_TO])!;
  const lower = from.energy <= to.energy ? from : to;
  const nextAbove = levels.find((l) => l.energy > lower.energy);
  const isEmission = from.energy > to.energy;
  return {
    id: `transition-${idx}`,
    x: arrowStartX + ((arrowEndX - arrowStartX) * idx) / Math.max(1, transitionRows.length - 1),
    from: from.energy,
    to: to.energy,
    labelY: (lower.energy + (nextAbove ? nextAbove.energy : IONIZATION_EV)) / 2,
    color: colorOfBand.get(bandOf(row[WAVELENGTH]).label)!,
    isEmission,
    wavelengthText: `${row[WAVELENGTH].toFixed(1)} ${WAVELENGTH_UNIT} ${isEmission ? "↓" : "↑"}`,
  };
});

// Shared x positions: two per level line (its ends), two per arrow (start and end share one x)
const xs = [LEVEL_X_START_SHARE, LEVEL_X_END_SHARE, ...transitions.flatMap((tr) => [tr.x, tr.x])];
const lineSeries = (id: string, color: string, first: number, second: number, offset: number) => ({
  type: "line" as const,
  id,
  color,
  showMark: false,
  connectNulls: true,
  data: xs.map((_, i) => (i === offset ? first : i === offset + 1 ? second : null)),
  valueFormatter: (v: number | null) => (v == null ? "" : `${v.toFixed(2)} ${ENERGY_UNIT}`),
});
const series = [
  ...levels.map((l) => lineSeries(`level-${l.id}`, t.ink, l.energy, l.energy, 0)),
  ...transitions.map((tr, i) => lineSeries(tr.id, tr.color, tr.from, tr.to, 2 + 2 * i)),
];
const tickEnergies = [...new Set([maxEv, ...levels.map((l) => Number(l.energy.toFixed(2)))])];

// Small extras beside the library's lines: level names, energies, arrowheads, wavelength labels
function Annotations() {
  const xScale = useXScale() as (v: number) => number;
  const yScale = useYScale() as (v: number) => number;
  const x1 = xScale(LEVEL_X_START_SHARE);
  const x2 = xScale(LEVEL_X_END_SHARE);
  return (
    <g fontFamily={FONT}>
      {levels.map((l) => (
        <g key={l.id}>
          <text x={x1 - 16} y={yScale(l.energy)} textAnchor="end" dominantBaseline="central" fontSize={15} fill={t.ink}>
            {l.label}
          </text>
          <text x={x2 + 16} y={yScale(l.energy)} textAnchor="start" dominantBaseline="central" fontSize={14} fill={t.inkSoft}>
            {l.energy.toFixed(2)} {ENERGY_UNIT}
          </text>
        </g>
      ))}
      {transitions.map((tr) => {
        const x = xScale(tr.x);
        const tip = yScale(tr.to);
        const back = tip + Math.sign(yScale(tr.from) - tip) * 14;
        const labelY = yScale(tr.labelY);
        return (
          <g key={tr.id}>
            <path d={`M${x},${tip} L${x - 6},${back} L${x + 6},${back} Z`} fill={tr.color} />
            <text
              x={x + 16}
              y={labelY}
              fontSize={14}
              fontWeight={600}
              fill={tr.color}
              stroke={t.pageBg}
              strokeWidth={3.5}
              paintOrder="stroke"
              textAnchor="middle"
              transform={`rotate(-90 ${x + 16} ${labelY})`}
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

export default function Chart() {
  const { width, height } = window.ANYPLOT_SIZE;
  return (
    <Box sx={{ width, height, bgcolor: t.pageBg, boxSizing: "border-box", display: "flex", flexDirection: "column", fontFamily: FONT }}>
      <Box sx={{ height: TITLE_H, display: "flex", alignItems: "center", pl: "28px" }}>
        <Typography sx={{ color: t.ink, fontSize: 22, fontWeight: 600, fontFamily: FONT }}>{TITLE}</Typography>
      </Box>
      <Box sx={{ height: CONTEXT_H, display: "flex", alignItems: "center", pl: "28px" }}>
        <Typography sx={{ color: t.inkSoft, fontSize: 14, fontFamily: FONT }}>
          {`${SYSTEM} (${levels.length} bound states, ${transitions.length} transitions: ↓ emission, ↑ absorption) · square-root energy scale (${minEv.toFixed(1)} to ${maxEv} ${ENERGY_UNIT})`}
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
      <ChartsContainer
        width={width}
        height={height - TITLE_H - CONTEXT_H - LEGEND_H}
        skipAnimation
        series={series}
        xAxis={[{ id: "x", data: xs, min: 0, max: 1, scaleType: "linear", position: "none" }]}
        yAxis={[
          {
            id: "y",
            scaleType: "sqrt",
            min: minEv,
            max: maxEv + Y_TOP_PAD_EV,
            width: 110,
            label: ENERGY_AXIS_TITLE,
            tickInterval: tickEnergies,
            tickLabelStyle: { fontSize: 14, fontFamily: FONT },
            labelStyle: { fontSize: 16, fontWeight: 600, fontFamily: FONT },
            valueFormatter: (v: number) => `${v} ${ENERGY_UNIT}`,
          },
        ]}
        margin={{ top: 28, right: 24, bottom: 28, left: 8 }}
      >
        <ChartsGrid horizontal />
        <ChartsYAxis axisId="y" />
        <LinePlot
          sx={{
            "& .MuiLineChart-line": { strokeWidth: 2.5 },
            '& .MuiLineChart-line[data-series^="level-"]': { strokeWidth: 3.5, strokeLinecap: "round" },
          }}
        />
        <ChartsReferenceLine
          y={IONIZATION_EV}
          axisId="y"
          label={IONIZATION_LABEL}
          labelAlign="end"
          lineStyle={{ stroke: t.amber, strokeWidth: 2, strokeDasharray: "6 4" }}
          labelStyle={{ fill: t.ink, fontSize: 14, fontWeight: 600, fontFamily: FONT }}
        />
        <Annotations />
      </ChartsContainer>
    </Box>
  );
}
