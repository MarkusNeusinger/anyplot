// anyplot.ai
// volcano-basic: Volcano Plot for Statistical Significance
// Library: muix 9.17.0 | JavaScript 22.23.4
// Quality: pending | Updated: 2026-11-08
import { ScatterChart } from "@mui/x-charts/ScatterChart";
import { ChartsReferenceLine } from "@mui/x-charts/ChartsReferenceLine";

const t = window.ANYPLOT_TOKENS;

// Constants
const P_CUTOFF = 0.05; // significance cutoff on the p-value
const FC_CUTOFF = 1; // effect-size cutoff on |log2 fold change|, a 2-fold change
const X_PAD = 0.12; // share of the largest |fold change| added on both sides
const Y_PAD = 0.08; // share of the largest -log10 p-value added above it
const Y_FLOOR_PAD = 0.02; // share of the axis height left below zero, so points at p = 1 clear the axis line
const X_TICKS = 10; // tick count hint for the fold-change axis
const MARKER_SIZE = 3.5; // one size for every feature: colour and alpha alone carry the status
// Status colors follow the omics convention the spec names (Semantic exception
// in the style guide): up-regulated matte red, down-regulated blue, the rest a
// translucent neutral gray. Hex alpha suffixes give the points transparency:
// colored points about 90 % opaque, gray ones about 35 %, so overlaps read as density.
const UP_COLOR = `${t.palette[4]}E6`;
const DOWN_COLOR = `${t.palette[2]}E6`;
const NS_COLOR = `${t.inkSoft}59`;
const N_FEATURES = 1500; // metabolite features tested
const N_UP = 70; // features that rise after fasting
const N_DOWN = 45; // features that fall after fasting
const TITLE = "Blood Plasma After a Fasting Day · volcano-basic · javascript · muix · anyplot.ai";
const TITLE_H = 72;
const LEGEND_H = 44;

// Columns: set these to your data's column names
const FEATURE = "feature"; // role: label
const LOG2_FC = "log₂ fold change (after vs. before fasting)"; // role: log2_fold_change
const NEG_LOG10_P = "−log₁₀(p-value)"; // role: neg_log10_pvalue

// Data: replace this block with your own records, one object per row
// Invented plasma metabolomics comparison, after vs. before a fasting day.
// Most features do not change: their fold changes sit close to zero and their
// raw p-values spread evenly from 0 to 1, which crowds the bottom of the plot.
// A few features rise or fall, and larger changes tend to carry stronger
// evidence, so they continue the cloud in two loose arms.
const data = (() => {
  let seed = 42;
  const rand = () => {
    seed = (Math.imul(seed, 1103515245) + 12345) & 0x7fffffff;
    return seed / 0x7fffffff;
  };
  const gaussian = () => Math.sqrt(-2 * Math.log(Math.max(rand(), 1e-9))) * Math.cos(2 * Math.PI * rand());
  const code = () => `M${100 + Math.floor(rand() * 800)}T${100 + Math.floor(rand() * 900)}`;
  const arm = (sign) => {
    const reach = rand();
    const log2FoldChange = Math.max(1.03 + reach * 2.2 + gaussian() * 0.15, 1.03);
    const negLog10P = Math.max(1.5 + reach * 8.5 + rand() * 3, 1.5);
    return { [FEATURE]: code(), [LOG2_FC]: sign * log2FoldChange, [NEG_LOG10_P]: negLog10P };
  };
  const unchanged = () => ({
    [FEATURE]: code(),
    [LOG2_FC]: gaussian() * 0.35,
    [NEG_LOG10_P]: -Math.log10(Math.max(rand(), 1e-6)),
  });
  const rows = [
    ...Array.from({ length: N_UP }, () => arm(1)),
    ...Array.from({ length: N_DOWN }, () => arm(-1)),
    ...Array.from({ length: N_FEATURES - N_UP - N_DOWN }, unchanged),
  ];
  return rows.map((r) => ({ ...r, [LOG2_FC]: Number(r[LOG2_FC].toFixed(3)), [NEG_LOG10_P]: Number(r[NEG_LOG10_P].toFixed(3)) }));
})();

// Plot: reads only data and the constants above
const P_THRESHOLD = -Math.log10(P_CUTOFF);
const points = data
  .filter((d) => d[LOG2_FC] != null && d[NEG_LOG10_P] != null)
  .map((d, i) => ({ id: i, x: d[LOG2_FC], y: d[NEG_LOG10_P], code: d[FEATURE] }));
const hoverText = (p) => `${p.code} · fold change ${p.x.toFixed(2)} · −log₁₀ p ${p.y.toFixed(2)}`;
const upRegulated = points.filter((p) => p.y > P_THRESHOLD && p.x > FC_CUTOFF);
const downRegulated = points.filter((p) => p.y > P_THRESHOLD && p.x < -FC_CUTOFF);
const notSignificant = points.filter((p) => !(p.y > P_THRESHOLD && Math.abs(p.x) > FC_CUTOFF));

const xAbsMax = Math.max(...points.map((p) => Math.abs(p.x)), FC_CUTOFF);
const xLimit = xAbsMax * (1 + X_PAD);
const yLimit = Math.max(...points.map((p) => p.y), P_THRESHOLD) * (1 + Y_PAD);
const FOLD = 2 ** FC_CUTOFF;
const THRESHOLD_LINE = { stroke: t.inkSoft, strokeDasharray: "7 5", strokeWidth: 1.5 };
const THRESHOLD_LABEL = { fontSize: 15, fill: t.inkSoft };

export default function Chart() {
  const { width, height } = window.ANYPLOT_SIZE;

  return (
    <div style={{ width, height, background: t.pageBg, display: "flex", flexDirection: "column" }}>
      <div
        style={{
          height: TITLE_H,
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          fontSize: 22,
          fontWeight: 600,
          color: t.ink,
        }}
      >
        {TITLE}
      </div>
      <ScatterChart
        width={width}
        height={height - TITLE_H - LEGEND_H}
        skipAnimation
        grid={{ horizontal: true, vertical: true }}
        margin={{ left: 24, right: 40, top: 16, bottom: 12 }}
        slotProps={{
          legend: {
            direction: "horizontal",
            position: { vertical: "top", horizontal: "center" },
            sx: { fontSize: 16, color: t.ink },
          },
        }}
        xAxis={[
          {
            min: -xLimit,
            max: xLimit,
            tickNumber: X_TICKS,
            height: 72,
            label: LOG2_FC,
            labelStyle: { fontSize: 16, fill: t.ink },
            tickLabelStyle: { fontSize: 15, fill: t.inkSoft },
          },
        ]}
        yAxis={[
          {
            min: -yLimit * Y_FLOOR_PAD,
            max: yLimit,
            width: 80,
            label: NEG_LOG10_P,
            labelStyle: { fontSize: 16, fill: t.ink },
            tickLabelStyle: { fontSize: 15, fill: t.inkSoft },
          },
        ]}
        series={[
          { id: "not-significant", label: "Not significant", data: notSignificant, markerSize: MARKER_SIZE, color: NS_COLOR, valueFormatter: hoverText },
          { id: "down", label: "Decreased", data: downRegulated, markerSize: MARKER_SIZE, color: DOWN_COLOR, valueFormatter: hoverText },
          { id: "up", label: "Increased", data: upRegulated, markerSize: MARKER_SIZE, color: UP_COLOR, valueFormatter: hoverText },
        ]}
        sx={{
          "& .MuiScatterChart-marker": { stroke: t.pageBg, strokeWidth: 0.5 },
          "& .MuiChartsAxis-line": { stroke: t.inkSoft },
          "& .MuiChartsAxis-tick": { stroke: t.inkSoft },
          "& .MuiChartsGrid-line": { stroke: t.grid },
        }}
      >
        <ChartsReferenceLine y={P_THRESHOLD} label={`p = ${P_CUTOFF}`} labelAlign="end" labelStyle={THRESHOLD_LABEL} lineStyle={THRESHOLD_LINE} />
        <ChartsReferenceLine x={FC_CUTOFF} label={`FC = ${FOLD}`} labelAlign="start" labelStyle={THRESHOLD_LABEL} lineStyle={THRESHOLD_LINE} />
        <ChartsReferenceLine x={-FC_CUTOFF} label={`FC = −${FOLD}`} labelAlign="start" labelStyle={THRESHOLD_LABEL} lineStyle={THRESHOLD_LINE} />
      </ScatterChart>
    </div>
  );
}
