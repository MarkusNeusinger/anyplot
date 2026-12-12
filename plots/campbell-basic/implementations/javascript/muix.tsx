// anyplot.ai
// campbell-basic: Campbell Diagram
// Library: muix 9.16.0 | JavaScript 22.23.3
// Quality: pending | Updated: 2026-10-24
import { ChartsContainer } from "@mui/x-charts/ChartsContainer";
import { ChartsGrid } from "@mui/x-charts/ChartsGrid";
import { ChartsXAxis } from "@mui/x-charts/ChartsXAxis";
import { ChartsYAxis } from "@mui/x-charts/ChartsYAxis";
import { LinePlot } from "@mui/x-charts/LineChart";
import { ScatterPlot } from "@mui/x-charts/ScatterChart";
import { useDrawingArea, useXScale, useYScale } from "@mui/x-charts/hooks";

const t = window.ANYPLOT_TOKENS;

// Constants
const ORDER_DASHES = ["12 6", "7 5", "3 4"]; // one step per engine order, in order
const ORDER_OPACITIES = [0.9, 0.75, 0.65];
const RPM_PER_HZ = 60;
const CRITICAL_PALETTE_IDX = 4; // red marks the critical speeds; the modes take the other positions
const Y_PAD_SHARE = 0.08;
const ORDER_LABEL_SHARE = 0.94; // order labels sit at this share of the speed range
const END_LABEL_CHAR_PX = 8.4; // width of one 14 px semibold character
const HEADER_H = 122;

// Columns: set these to your data's column names
const SPEED = "Rotational speed (RPM)"; // role: speed
const MODES = ["1st Bending", "1st Torsional", "2nd Bending", "Axial"]; // role: frequency_mode_
const ENGINE_ORDER = "Engine order"; // role: engine_order
const CRITICAL = "Critical speed (RPM)"; // role: critical_speeds

// Data: replace this block with your own records, one object per row.
// A speed row holds every mode frequency (Hz); a critical-speed row holds the
// crossing speed, the engine order of the line that crosses and the frequency
// of the mode that is crossed.
const data = (() => {
  const modeParams = [
    [42, 0.0027],
    [88, 0.0008],
    [125, -0.0025],
    [152, -0.0012],
  ];
  const step = 100;
  const modeAt = (m: number, s: number) =>
    Math.round((modeParams[m][0] + modeParams[m][1] * s) * 100) / 100;
  const orders = [1, 2, 3];
  const orderAt = (o: number, s: number) => (orders[o] * s) / RPM_PER_HZ;
  const rows: { [key: string]: number | null }[] = [];
  const crossings: { [key: string]: number | null }[] = [];
  for (let s = 0; s <= 6000; s += step) {
    rows.push({
      [SPEED]: s,
      ...Object.fromEntries(MODES.map((name, m) => [name, modeAt(m, s)])),
      [ENGINE_ORDER]: null,
      [CRITICAL]: null,
    });
    if (s === 6000) continue;
    for (let m = 0; m < MODES.length; m += 1) {
      for (let o = 0; o < orders.length; o += 1) {
        const diffA = modeAt(m, s) - orderAt(o, s);
        const diffB = modeAt(m, s + step) - orderAt(o, s + step);
        if (diffA === 0 || diffA * diffB < 0) {
          const frac = diffA / (diffA - diffB);
          const speed = s + frac * step;
          crossings.push({
            [SPEED]: speed,
            ...Object.fromEntries(MODES.map((name) => [name, null])),
            [ENGINE_ORDER]: orders[o],
            [MODES[m]]: modeAt(m, s) + frac * (modeAt(m, s + step) - modeAt(m, s)),
            [CRITICAL]: speed,
          });
        }
      }
    }
  }
  return [...rows, ...crossings];
})();

// Plot: reads only data and the constants above
const lineRows = data.filter((d) => d[CRITICAL] == null);
const speeds = lineRows.map((d) => Number(d[SPEED]));
const speedMin = Math.min(...speeds);
const speedMax = Math.max(...speeds);
const modePalette = t.palette.filter((_, i) => i !== CRITICAL_PALETTE_IDX);
const criticalColor = t.palette[CRITICAL_PALETTE_IDX];

const modeSeries = MODES.map((name, idx) => ({
  id: `mode-${idx}`,
  label: name,
  color: modePalette[idx],
  values: lineRows.map((d) => (d[name] == null ? null : Number(d[name]))),
}));

const engineOrders = Array.from(
  new Set(
    data.filter((d) => d[ENGINE_ORDER] != null).map((d) => Number(d[ENGINE_ORDER])),
  ),
).sort((a, b) => a - b);

const orderCurves = engineOrders.map((order, idx) => ({
  id: `eo-${idx}`,
  order,
  label: `${order}x EO`,
  shortLabel: `${order}x`,
  dash: ORDER_DASHES[idx],
  opacity: ORDER_OPACITIES[idx],
  values: speeds.map((s) => (order * s) / RPM_PER_HZ),
}));

// Each critical speed sits on the mode curve it crosses
const criticalSpeeds = data
  .filter((d) => d[CRITICAL] != null)
  .map((d, i) => ({
    id: `critical-${i}`,
    speed: Number(d[CRITICAL]),
    freq: Number(d[MODES.find((name) => d[name] != null) as string]),
  }));

const allFreqs = [
  ...modeSeries.flatMap((m) => m.values.filter((v) => v !== null)),
  ...orderCurves.flatMap((o) => o.values),
];
const freqMax = Math.max(...allFreqs) * (1 + Y_PAD_SHARE);
const endLabelWidth =
  Math.max(...MODES.map((name) => name.length)) * END_LABEL_CHAR_PX + 32;

const TITLE = "campbell-basic · javascript · muix · anyplot.ai";
const SUBTITLE = `${modeSeries.length} rotor modes · ${orderCurves.length} engine orders (${orderCurves.map((o) => o.shortLabel).join(", ")}) · ${criticalSpeeds.length} critical-speed intersections`;

function CampbellLabels() {
  const xScale = useXScale("speed");
  const yScale = useYScale("freq");
  const { left, width } = useDrawingArea();
  const labelSpeed = speedMin + (speedMax - speedMin) * ORDER_LABEL_SHARE;
  const lineEnd = left + width;

  return (
    <g>
      {orderCurves.map((o) => {
        const lx = xScale(labelSpeed);
        const ly = yScale((o.order * labelSpeed) / RPM_PER_HZ) - 10;
        return (
          <g key={o.id}>
            <rect
              x={lx - 18}
              y={ly - 11}
              width={36}
              height={20}
              rx={4}
              fill={t.pageBg}
              fillOpacity={0.88}
            />
            <text
              x={lx}
              y={ly}
              textAnchor="middle"
              dominantBaseline="central"
              fontSize={14}
              fontWeight={600}
              fill={t.inkSoft}
            >
              {o.shortLabel}
            </text>
          </g>
        );
      })}

      {modeSeries.map((m) => {
        const endVal = m.values[m.values.length - 1];
        if (endVal === null) return null;
        const ly = yScale(endVal);
        return (
          <g key={m.id}>
            <line
              x1={lineEnd + 6}
              x2={lineEnd + 18}
              y1={ly}
              y2={ly}
              stroke={m.color}
              strokeWidth={3.2}
              strokeLinecap="round"
            />
            <text
              x={lineEnd + 24}
              y={ly}
              dominantBaseline="central"
              fontSize={14}
              fontWeight={600}
              fill={t.ink}
            >
              {m.label}
            </text>
          </g>
        );
      })}
    </g>
  );
}

export default function Chart() {
  const { width, height } = window.ANYPLOT_SIZE;
  const chartHeight = height - HEADER_H;

  return (
    <div
      style={{
        width,
        height,
        background: t.pageBg,
        fontFamily: "Inter, system-ui, sans-serif",
        display: "flex",
        flexDirection: "column",
      }}
    >
      <div
        style={{
          height: HEADER_H,
          display: "flex",
          flexDirection: "column",
          alignItems: "center",
          justifyContent: "center",
          gap: 8,
          paddingTop: 6,
        }}
      >
        <div style={{ fontSize: 22, fontWeight: 600, color: t.ink }}>
          {TITLE}
        </div>
        <div style={{ fontSize: 15, color: t.inkSoft }}>{SUBTITLE}</div>
        <div
          style={{
            display: "flex",
            flexWrap: "wrap",
            gap: 22,
            alignItems: "center",
            fontSize: 14,
            color: t.inkSoft,
          }}
        >
          {modeSeries.map((m) => (
            <div
              key={m.id}
              style={{ display: "flex", alignItems: "center", gap: 8 }}
            >
              <span
                style={{
                  width: 24,
                  height: 3.5,
                  background: m.color,
                  borderRadius: 2,
                  display: "inline-block",
                }}
              />
              <span style={{ color: t.ink, fontWeight: 500 }}>{m.label}</span>
            </div>
          ))}
          {orderCurves.map((o) => (
            <div
              key={o.id}
              style={{ display: "flex", alignItems: "center", gap: 6 }}
            >
              <svg width={28} height={10}>
                <line
                  x1={0}
                  y1={5}
                  x2={28}
                  y2={5}
                  stroke={t.inkSoft}
                  strokeWidth={2}
                  strokeDasharray={o.dash}
                  opacity={o.opacity}
                />
              </svg>
              <span>{o.label}</span>
            </div>
          ))}
          <div style={{ display: "flex", alignItems: "center", gap: 7 }}>
            <svg width={20} height={20}>
              <circle
                cx={10}
                cy={10}
                r={8.5}
                fill={criticalColor}
                stroke={t.pageBg}
                strokeWidth={2}
              />
            </svg>
            <span style={{ color: t.ink, fontWeight: 500 }}>
              Critical Speeds ({criticalSpeeds.length})
            </span>
          </div>
        </div>
      </div>

      <ChartsContainer
        width={width}
        height={chartHeight}
        skipAnimation
        margin={{ top: 20, right: endLabelWidth, bottom: 20, left: 40 }}
        series={[
          ...orderCurves.map((o) => ({
            type: "line",
            id: o.id,
            label: o.label,
            data: o.values,
            color: t.inkSoft,
            showMark: false,
            curve: "linear",
          })),
          ...modeSeries.map((m) => ({
            type: "line",
            id: m.id,
            label: m.label,
            data: m.values,
            color: m.color,
            showMark: false,
            curve: "linear",
          })),
          {
            type: "scatter",
            id: "critical",
            label: "Critical Speeds",
            data: criticalSpeeds.map((cs) => ({
              id: cs.id,
              x: cs.speed,
              y: cs.freq,
            })),
            color: criticalColor,
            markerSize: 8.5,
          },
        ]}
        xAxis={[
          {
            id: "speed",
            scaleType: "linear",
            data: speeds,
            min: speedMin,
            max: speedMax,
            tickNumber: 7,
            height: 64,
            label: SPEED,
            labelStyle: { fontSize: 16, fill: t.ink, fontWeight: 500 },
            tickLabelStyle: { fontSize: 14, fill: t.inkSoft },
          },
        ]}
        yAxis={[
          {
            id: "freq",
            min: 0,
            max: freqMax,
            tickNumber: 8,
            width: 88,
            label: "Natural frequency (Hz)",
            labelStyle: { fontSize: 16, fill: t.ink, fontWeight: 500 },
            tickLabelStyle: { fontSize: 14, fill: t.inkSoft },
          },
        ]}
        sx={{
          "& .MuiChartsAxis-line": { stroke: t.inkSoft },
          "& .MuiChartsAxis-tick": { stroke: t.inkSoft },
          "& .MuiChartsGrid-line": {
            stroke: t.grid,
            opacity: 0.65,
            strokeDasharray: "3 4",
          },
          "& .MuiLineChart-line": {
            strokeWidth: 3.2,
            strokeLinecap: "round",
            strokeLinejoin: "round",
          },
          ...Object.fromEntries(
            orderCurves.map((o) => [
              `& .MuiLineChart-line[data-series="${o.id}"]`,
              {
                strokeWidth: 2,
                strokeDasharray: o.dash,
                strokeLinecap: "butt",
                opacity: o.opacity,
              },
            ]),
          ),
          "& .MuiScatterChart-marker": { stroke: t.pageBg, strokeWidth: 2.2 },
        }}
      >
        <ChartsGrid horizontal vertical />
        <LinePlot />
        <ScatterPlot />
        <CampbellLabels />
        <ChartsXAxis axisId="speed" />
        <ChartsYAxis axisId="freq" />
      </ChartsContainer>
    </div>
  );
}
