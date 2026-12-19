// anyplot.ai
// heatmap-correlation: Correlation Matrix Heatmap
// Library: muix 9.17.0 | JavaScript 22.23.4
// Quality: pending | Updated: 2026-12-19
//# anyplot-orientation: square
import Box from "@mui/material/Box";
import Typography from "@mui/material/Typography";
import { ChartsContainer } from "@mui/x-charts/ChartsContainer";
import { ChartsXAxis } from "@mui/x-charts/ChartsXAxis";
import { ChartsYAxis } from "@mui/x-charts/ChartsYAxis";
import { useDrawingArea, useXScale, useYScale, useZColorScale } from "@mui/x-charts/hooks";

const t = window.ANYPLOT_TOKENS;

// Constants
const R_MIN = -1; // the colour bar spans the full correlation range
const R_MAX = 1;
const COLORBAR_TICKS = [-1, -0.5, 0, 0.5, 1];
const TITLE = "heatmap-correlation · javascript · muix · anyplot.ai";
const TITLE_H = 92;
const Y_AXIS_W = 130;
const X_AXIS_H = 48;
const COLORBAR_AREA_W = 150;
const DIV_RGB = t.div.map((hex: string) => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16)));

const CORRELATION = "Correlation (Pearson r)";

// Columns: set these to your data's column names (one column per variable, one row per observation)
const VARIABLES = ["Equities", "Bonds", "Real Estate", "Commodities", "Gold", "Cash"]; // role: variable_

// Data: replace this block with your own observations, one object per row, one numeric field per variable
// 240 monthly return observations of six asset classes, drawn from a fixed-seed generator
// whose underlying dependence structure is the matrix below (Cholesky-mixed standard normals)

const DEPENDENCE = [
  [1.0, -0.35, 0.55, 0.2, -0.1, -0.05],
  [-0.35, 1.0, 0.15, -0.2, 0.3, 0.1],
  [0.55, 0.15, 1.0, 0.25, 0.05, -0.15],
  [0.2, -0.2, 0.25, 1.0, 0.65, -0.1],
  [-0.1, 0.3, 0.05, 0.65, 1.0, 0.2],
  [-0.05, 0.1, -0.15, -0.1, 0.2, 1.0],
];
const makeLcg = (seed: number) => () => (seed = (seed * 1664525 + 1013904223) % 4294967296) / 4294967296;
const uniform = makeLcg(42);
const normal = () => Math.sqrt(-2 * Math.log(1 - uniform())) * Math.cos(2 * Math.PI * uniform());
const chol = DEPENDENCE.map((row) => row.map(() => 0));
DEPENDENCE.forEach((row, i) =>
  row.forEach((v, j) => {
    if (j > i) return;
    const dot = chol[i].slice(0, j).reduce((acc, c, k) => acc + c * chol[j][k], 0);
    chol[i][j] = i === j ? Math.sqrt(v - dot) : (v - dot) / chol[j][j];
  }),
);
const data = Array.from({ length: 240 }, () => {
  const z = VARIABLES.map(normal);
  return Object.fromEntries(VARIABLES.map((name, i) => [name, chol[i].reduce((acc, c, k) => acc + c * z[k], 0)]));
});

// Plot: reads only data and the constants above
// The variables are the numeric fields of the observations, in order of first appearance
const variables = VARIABLES.filter((name) => data.some((d) => d[name] != null));
const columnOf = (name: string) => data.map((d) => Number(d[name])).filter((v) => Number.isFinite(v));
const pearson = (a: string, b: string) => {
  const xs = columnOf(a);
  const ys = columnOf(b);
  const mx = xs.reduce((s, v) => s + v, 0) / xs.length;
  const my = ys.reduce((s, v) => s + v, 0) / ys.length;
  const sxy = xs.reduce((s, v, i) => s + (v - mx) * (ys[i] - my), 0);
  const sxx = xs.reduce((s, v) => s + (v - mx) ** 2, 0);
  const syy = ys.reduce((s, v) => s + (v - my) ** 2, 0);
  return sxy / Math.sqrt(sxx * syy);
};

// The matrix is symmetric: show the diagonal and the lower triangle, mask the mirrored upper triangle
const cells = variables.flatMap((row, i) =>
  variables.slice(0, i + 1).map((col) => ({ key: `${row}|${col}`, row, col, r: pearson(row, col) })),
);
const offDiagonal = cells.filter((c) => c.row !== c.col && Number.isFinite(c.r));
const strongest = offDiagonal.reduce((best, c) => (Math.abs(c.r) > Math.abs(best.r) ? c : best), offDiagonal[0]);
const subtitle = `${variables.length} variables, ${data.length} observations · lower triangle shown (the upper one mirrors it) · strongest pair: ${strongest.row} – ${strongest.col}, r = ${strongest.r.toFixed(2)}`;

function CorrelationLayer() {
  const xScale = useXScale() as unknown as ((v: string) => number) & { bandwidth: () => number };
  const yScale = useYScale() as unknown as ((v: string) => number) & { bandwidth: () => number };
  const colorScale = useZColorScale() as unknown as (v: number) => string;
  const { left, top, width, height } = useDrawingArea();
  const cellW = xScale.bandwidth();
  const cellH = yScale.bandwidth();
  const barX = left + width + 36;
  const barW = 22;
  return (
    <g>
      <defs>
        <linearGradient id="correlation-colorbar" x1="0" y1="1" x2="0" y2="0">
          <stop offset="0%" stopColor={t.div[0]} />
          <stop offset="50%" stopColor={t.div[1]} />
          <stop offset="100%" stopColor={t.div[2]} />
        </linearGradient>
      </defs>
      {cells
        .filter((c) => Number.isFinite(c.r))
        .map((c) => {
          const fill = colorScale(c.r);
          const [r, g, b] = (fill.match(/\d+/g) ?? []).map(Number);
          const luminance = (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255;
          return (
            <g key={c.key}>
              <rect x={xScale(c.col)} y={yScale(c.row)} width={cellW} height={cellH} fill={fill} stroke={t.grid} strokeWidth={1} />
              <text
                x={xScale(c.col) + cellW / 2}
                y={yScale(c.row) + cellH / 2}
                textAnchor="middle"
                dominantBaseline="central"
                fontSize={24}
                fontWeight={600}
                fill={luminance > 0.5 ? "#1A1A17" : "#FAF8F1"}
              >
                {c.r.toFixed(2)}
              </text>
            </g>
          );
        })}
      <rect x={barX} y={top} width={barW} height={height} fill="url(#correlation-colorbar)" stroke={t.inkSoft} strokeWidth={1} />
      {COLORBAR_TICKS.map((tick) => {
        const ty = top + height * (1 - (tick - R_MIN) / (R_MAX - R_MIN));
        return (
          <g key={tick}>
            <line x1={barX + barW} x2={barX + barW + 6} y1={ty} y2={ty} stroke={t.inkSoft} strokeWidth={1} />
            <text x={barX + barW + 10} y={ty} fontSize={14} fill={t.inkSoft} dominantBaseline="central">
              {tick.toFixed(1)}
            </text>
          </g>
        );
      })}
      <text
        x={barX + barW + 66}
        y={top + height / 2}
        fontSize={16}
        fill={t.ink}
        textAnchor="middle"
        transform={`rotate(-90, ${barX + barW + 66}, ${top + height / 2})`}
      >
        {CORRELATION}
      </text>
    </g>
  );
}

export default function Chart() {
  const { width, height } = window.ANYPLOT_SIZE;
  const chartH = height - TITLE_H;
  // Square cells: the matrix is a square of the smaller available side, centred vertically
  const availW = width - 16 - Y_AXIS_W - COLORBAR_AREA_W;
  const availH = chartH - 32 - X_AXIS_H;
  const side = Math.min(availW, availH);
  return (
    <Box sx={{ width, height, display: "flex", flexDirection: "column" }}>
      <Box sx={{ height: TITLE_H, pt: "20px", px: "24px", textAlign: "center", boxSizing: "border-box" }}>
        <Typography sx={{ fontSize: 22, fontWeight: 600, color: t.ink, lineHeight: 1.2 }}>{TITLE}</Typography>
        <Typography sx={{ fontSize: 15, color: t.inkSoft, mt: "6px" }}>{subtitle}</Typography>
      </Box>
      <ChartsContainer
        width={width}
        height={chartH}
        series={[]}
        skipAnimation
        margin={{
          top: 16 + (availH - side) / 2,
          bottom: 16 + (availH - side) / 2,
          left: 16,
          right: COLORBAR_AREA_W + availW - side,
        }}
        xAxis={[
          {
            scaleType: "band",
            data: variables,
            height: X_AXIS_H,
            categoryGapRatio: 0.04,
            disableLine: true,
            disableTicks: true,
            tickLabelStyle: { fontSize: 16, fill: t.inkSoft },
          },
        ]}
        yAxis={[
          {
            scaleType: "band",
            data: variables,
            width: Y_AXIS_W,
            categoryGapRatio: 0.04,
            disableLine: true,
            disableTicks: true,
            tickLabelStyle: { fontSize: 16, fill: t.inkSoft },
          },
        ]}
        zAxis={[
          {
            colorMap: {
              type: "continuous",
              min: R_MIN,
              max: R_MAX,
              // Three-stop Imprint diverging ramp: red at −1, the page colour at 0, blue at +1
              color: (f: number) => {
                const [from, to, share] = f < 0.5 ? [DIV_RGB[0], DIV_RGB[1], f * 2] : [DIV_RGB[1], DIV_RGB[2], f * 2 - 1];
                return `rgb(${from.map((c: number, i: number) => Math.round(c + (to[i] - c) * share)).join(", ")})`;
              },
            },
          },
        ]}
      >
        <CorrelationLayer />
        <ChartsXAxis />
        <ChartsYAxis />
      </ChartsContainer>
    </Box>
  );
}
