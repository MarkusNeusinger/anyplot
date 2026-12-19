// anyplot.ai
// heatmap-correlation: Correlation Matrix Heatmap
// Library: muix 9.18.1 | JavaScript 22.24.0
// Quality: pending | Updated: 2026-12-19
//# anyplot-orientation: square
import Box from "@mui/material/Box";
import Typography from "@mui/material/Typography";
import { BarChart, BarLabel } from "@mui/x-charts/BarChart";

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
const CELL_FONT = 24;
const BAR_W = 22;
const BAR_PAD = 12;
// Imprint diverging stops of the theme (red at -1, the page colour at 0, blue at +1) as [position, hex]
const channel = (hex: string, k: number) => parseInt(hex.slice(1 + 2 * k, 3 + 2 * k), 16);
const rampAt = (stops: [number, string][], x: number) => {
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  return "#" + [0, 1, 2].map((k) => Math.round(channel(c0, k) + (channel(c1, k) - channel(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};
const fillOf = (r: number) => rampAt(t.divFields, (r - R_MIN) / (R_MAX - R_MIN));
const inkOn = (fill: string) =>
  (0.2126 * channel(fill, 0) + 0.7152 * channel(fill, 1) + 0.0722 * channel(fill, 2)) / 255 > 0.5 ? "#1A1A17" : "#FAF8F1";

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

const matrix = variables.map((row) => variables.map((col) => pearson(row, col)));

// Each matrix column is one stacked series of unit-width bars; the lower-triangle cell (row i, column j <= i) sits at
// stack position j, and the masked upper cells are null, so they add nothing to the stack.
const series = variables.map((col, j) => ({
  id: col,
  label: col,
  stack: "matrix",
  data: variables.map((_, i) => (j <= i && Number.isFinite(matrix[i][j]) ? 1 : null)),
  colorGetter: ({ dataIndex }: { dataIndex: number }) => fillOf(matrix[dataIndex][j]),
  barLabel: ({ dataIndex }: { dataIndex: number }) => matrix[dataIndex][j].toFixed(2),
  barLabelPlacement: "center" as const,
}));
const offDiagonal = variables.flatMap((row, i) => variables.slice(0, i).map((col, j) => ({ row, col, r: matrix[i][j] })));
const strongest = offDiagonal.reduce((best, c) => (Math.abs(c.r) > Math.abs(best.r) ? c : best), offDiagonal[0]);
const subtitle = `${variables.length} variables, ${data.length} observations · lower triangle shown (the upper one mirrors it) · strongest pair: ${strongest.row} – ${strongest.col}, r = ${strongest.r.toFixed(2)}`;

// Cell values in dark or light ink, whichever reads on the cell's own fill
function CellLabel(props: React.ComponentProps<typeof BarLabel>) {
  return <BarLabel {...props} style={{ fontSize: CELL_FONT, fontWeight: 600, fill: inkOn(props.color) }} />;
}

export default function Chart() {
  const { width, height } = window.ANYPLOT_SIZE;
  // Square cells: the matrix is a square of the smaller available side
  const side = Math.min(width - 16 - Y_AXIS_W - COLORBAR_AREA_W, height - TITLE_H - 32 - X_AXIS_H);
  const n = variables.length;
  const stops = t.divFields.map(([p, c]: [number, string]) => `${c} ${(p * 100).toFixed(1)}%`).join(", ");
  return (
    <Box sx={{ width, height, display: "flex", flexDirection: "column" }}>
      <Box sx={{ height: TITLE_H, pt: "20px", px: "24px", textAlign: "center", boxSizing: "border-box" }}>
        <Typography sx={{ fontSize: 22, fontWeight: 600, color: t.ink, lineHeight: 1.2 }}>{TITLE}</Typography>
        <Typography sx={{ fontSize: 15, color: t.inkSoft, mt: "6px" }}>{subtitle}</Typography>
      </Box>
      <Box sx={{ flex: 1, display: "flex", alignItems: "center", justifyContent: "center" }}>
        <BarChart
          layout="horizontal"
          width={Y_AXIS_W + side}
          height={side + X_AXIS_H}
          margin={0}
          series={series}
          hideLegend
          skipAnimation
          slots={{ barLabel: CellLabel }}
          sx={{ "& .MuiBarChart-element": { stroke: t.grid, strokeWidth: 1 } }}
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
          xAxis={[
            {
              min: 0,
              max: n,
              height: X_AXIS_H,
              tickInterval: variables.map((_, k) => k + 0.5),
              valueFormatter: (v: number) => variables[Math.floor(v)],
              disableLine: true,
              disableTicks: true,
              tickLabelStyle: { fontSize: 16, fill: t.inkSoft },
            },
          ]}
        />
        <Box sx={{ position: "relative", width: COLORBAR_AREA_W, height: side + X_AXIS_H, pl: `${BAR_PAD}px`, boxSizing: "border-box" }}>
          <Box
            sx={{
              position: "absolute",
              left: BAR_PAD + 24,
              top: 0,
              width: BAR_W,
              height: side,
              background: `linear-gradient(to top, ${stops})`,
              border: `1px solid ${t.inkSoft}`,
              boxSizing: "border-box",
            }}
          />
          {COLORBAR_TICKS.map((tick) => (
            <Typography
              key={tick}
              sx={{
                position: "absolute",
                left: BAR_PAD + 24 + BAR_W + 8,
                top: side * (1 - (tick - R_MIN) / (R_MAX - R_MIN)),
                transform: "translateY(-50%)",
                fontSize: 14,
                color: t.inkSoft,
              }}
            >
              {tick.toFixed(1)}
            </Typography>
          ))}
          <Typography
            sx={{
              position: "absolute",
              left: BAR_PAD + 24 + BAR_W + 62,
              top: side / 2,
              transform: "translate(-50%, -50%) rotate(-90deg)",
              whiteSpace: "nowrap",
              fontSize: 16,
              color: t.ink,
            }}
          >
            {CORRELATION}
          </Typography>
        </Box>
      </Box>
    </Box>
  );
}
