// anyplot.ai
// pdp-basic: Partial Dependence Plot
// Library: muix 9.17.0 | JavaScript 22.23.4
// Quality: pending | Updated: 2026-11-08
import { LineChart } from "@mui/x-charts/LineChart";
import { ChartsReferenceLine } from "@mui/x-charts/ChartsReferenceLine";

const t = window.ANYPLOT_TOKENS;

// Constants
const CI_LEVEL = 95; // percent, the confidence level of the interval columns
// Line widths and opacities shared by the marks and the key, so each glyph matches its mark
const PD_STROKE = 3.5;
const CI_OPACITY = 0.2;
const TITLE_H = 48;
const SUBTITLE_H = 28;
const LEGEND_H = 40;

// Columns: set these to your data's column names
const SPEND = "Weekly marketing spend ($1,000s)"; // role: feature_values
const PD = "Partial dependence (units sold/week)"; // role: partial_dependence
const CI_LOW = "CI lower (units sold/week)"; // role: ci_lower
const CI_HIGH = "CI upper (units sold/week)"; // role: ci_upper

// Data: replace this block with your own records, one object per row
// PartialDependenceDisplay-style output of a GradientBoostingRegressor that predicts weekly
// units sold from marketing spend: one row per point of a 61-point grid, the average prediction
// and a 95 % band whose half-width grows with spend (fixed-seed LCG, no browser RNG)
let lcgState = 20260905 >>> 0;
const nextDraw = () => {
  lcgState = (Math.imul(lcgState, 1664525) + 1013904223) >>> 0;
  return lcgState / 4294967296;
};
const data = Array.from({ length: 61 }, (_, i) => {
  const x = 5 + i;
  const mean = 620 / (1 + Math.exp(-(x - 32) / 7)) + (nextDraw() - 0.5) * 8;
  const halfWidth = 12 + 0.16 * (x - 5) ** 1.3 * (0.85 + nextDraw() * 0.3);
  return {
    [SPEND]: x,
    [PD]: Math.round(mean * 10) / 10,
    [CI_LOW]: Math.round((mean - halfWidth) * 10) / 10,
    [CI_HIGH]: Math.round((mean + halfWidth) * 10) / 10,
  };
});

// Plot: reads only data and the constants above
const rows = data.filter((d) => Number.isFinite(d[SPEND])).sort((a, b) => a[SPEND] - b[SPEND]);
const spend = rows.map((d) => d[SPEND]);

// Centre every curve on the mean of the partial dependence, as the spec allows
const pdValues = rows.map((d) => d[PD]).filter((v) => Number.isFinite(v));
const centre = pdValues.reduce((a, b) => a + b, 0) / pdValues.length;
const centred = Object.fromEntries(
  [PD, CI_LOW].map((column) => [column, rows.map((d) => (Number.isFinite(d[column]) ? d[column] - centre : null))]),
);
// Stacked areas cannot take a gap, so a row without bounds gets a zero-width band on its curve
const hasBand = rows.map((d) => Number.isFinite(d[CI_LOW]) && Number.isFinite(d[CI_HIGH]));
const ciWidth = rows.map((d, i) => (hasBand[i] ? d[CI_HIGH] - d[CI_LOW] : 0));
const ciBase = rows.map((_, i) => (hasBand[i] ? centred[CI_LOW][i] : (centred[PD][i] ?? 0)));

const unitMatch = PD.match(/\(([^)]+)\)/);
const unit = unitMatch ? unitMatch[1] : "";

const TITLE = "pdp-basic · javascript · muix · anyplot.ai";
const SUBTITLE = `${rows.length}-point feature grid · curves centred on the mean partial dependence of ${centre.toFixed(0)} ${unit}`;
const CI_LABEL = `${CI_LEVEL}% confidence interval`;

export default function Chart() {
  const { width, height } = window.ANYPLOT_SIZE;

  return (
    <div style={{ width, height, display: "flex", flexDirection: "column" }}>
      <div style={{ height: TITLE_H, display: "flex", alignItems: "flex-end", justifyContent: "center", fontSize: 22, fontWeight: 600, color: t.ink }}>
        {TITLE}
      </div>
      <div style={{ height: SUBTITLE_H, display: "flex", alignItems: "center", justifyContent: "center", fontSize: 15, color: t.inkSoft }}>
        {SUBTITLE}
      </div>
      <div style={{ height: LEGEND_H, display: "flex", alignItems: "center", justifyContent: "center", gap: 32, fontSize: 15, color: t.inkSoft }}>
        <span style={{ display: "flex", alignItems: "center", gap: 8 }}>
          <svg width={30} height={14}>
            <line x1={2} y1={7} x2={28} y2={7} stroke={t.palette[0]} strokeWidth={PD_STROKE} strokeLinecap="round" />
          </svg>
          {PD}
        </span>
        <span style={{ display: "flex", alignItems: "center", gap: 8 }}>
          <svg width={30} height={14}>
            <rect x={1} y={1} width={28} height={12} fill={t.inkSoft} fillOpacity={CI_OPACITY} />
          </svg>
          {CI_LABEL}
        </span>
      </div>
      <LineChart
        width={width}
        height={height - TITLE_H - SUBTITLE_H - LEGEND_H}
        skipAnimation
        hideLegend
        margin={{ top: 16, right: 48, bottom: 8, left: 16 }}
        grid={{ horizontal: true }}
        series={[
          {
            id: "ci-lower",
            data: ciBase,
            stack: "ci",
            area: true,
            showMark: false,
            curve: "linear",
            color: t.inkSoft,
            valueFormatter: () => null,
          },
          {
            id: "ci-band",
            data: ciWidth,
            stack: "ci",
            area: true,
            showMark: false,
            curve: "linear",
            color: t.inkSoft,
            label: CI_LABEL,
            valueFormatter: (v) => (v === null ? null : `± ${(v / 2).toFixed(0)} ${unit}`),
          },
          {
            id: "pd",
            data: centred[PD],
            showMark: false,
            curve: "linear",
            color: t.palette[0],
            label: PD,
          },
        ]}
        xAxis={[
          {
            data: spend,
            scaleType: "linear",
            label: SPEND,
            height: 64,
            labelStyle: { fontSize: 16, fill: t.ink },
            tickLabelStyle: { fontSize: 14, fill: t.inkSoft },
          },
        ]}
        yAxis={[
          {
            label: `${PD}, centred`,
            width: 84,
            labelStyle: { fontSize: 16, fill: t.ink },
            tickLabelStyle: { fontSize: 14, fill: t.inkSoft },
          },
        ]}
        sx={{
          "& .MuiLineChart-area[data-series='ci-lower']": { fill: "none" },
          "& .MuiLineChart-area[data-series='ci-band']": { fillOpacity: CI_OPACITY },
          "& .MuiLineChart-line[data-series='ci-lower'], & .MuiLineChart-line[data-series='ci-band']": { strokeWidth: 0 },
          "& .MuiLineChart-line[data-series='pd']": { strokeWidth: PD_STROKE },
          "& .MuiChartsGrid-line": { stroke: t.grid },
          "& .MuiChartsAxis-line": { stroke: t.inkSoft },
          "& .MuiChartsAxis-tick": { stroke: t.inkSoft },
        }}
      >
        <ChartsReferenceLine
          y={0}
          label="mean partial dependence"
          labelAlign="end"
          labelStyle={{ fontSize: 14, fill: t.inkSoft }}
          lineStyle={{ stroke: t.inkSoft, strokeDasharray: "6 4" }}
        />
      </LineChart>
    </div>
  );
}
