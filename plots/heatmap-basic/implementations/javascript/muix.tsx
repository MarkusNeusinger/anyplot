// anyplot.ai
// heatmap-basic: Basic Heatmap
// Library: muix 9.18.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-12
//# anyplot-orientation: square
import Box from "@mui/material/Box";
import Typography from "@mui/material/Typography";
import { BarChart } from "@mui/x-charts/BarChart";
import { ContinuousColorLegend } from "@mui/x-charts/ChartsLegend";

const t = window.ANYPLOT_TOKENS;

// Constants
const SIZE = window.ANYPLOT_SIZE;
const TITLE = "heatmap-basic · javascript · muix · anyplot.ai";
const DOMAIN_MIN = -1;
const DOMAIN_MAX = 1;

// Columns: set these to your data's column names
const COL_METRIC = "Column metric"; // role: x
const ROW_METRIC = "Row metric"; // role: y
const CORRELATION = "Correlation coefficient"; // role: value

// Data: replace this block with your own records
const METRIC_NAMES = [
  "Revenue",
  "Marketing",
  "CSAT",
  "Headcount",
  "R&D",
  "Mkt Share",
  "OpEx",
  "Churn",
];

const UPPER_TRIANGLE_ROWS = [
  "0.72,0.45,0.68,0.55,0.81,0.60,-0.52",
  "0.30,0.40,0.25,0.66,0.58,-0.20",
  "0.35,0.28,0.50,-0.10,-0.78",
  "0.62,0.47,0.71,-0.18",
  "0.58,0.33,-0.25",
  "0.40,-0.44",
  "0.15",
];

const parsedUpper = UPPER_TRIANGLE_ROWS.map((s) => s.split(",").map(Number));
const data: Record<string, string | number>[] = METRIC_NAMES.flatMap((rowName, row) =>
  METRIC_NAMES.map((colName, col) => {
    const lo = Math.min(row, col);
    const hi = Math.max(row, col);
    return {
      [ROW_METRIC]: rowName,
      [COL_METRIC]: colName,
      [CORRELATION]: row === col ? 1.0 : parsedUpper[lo][hi - lo - 1],
    };
  }),
);

// Plot: reads only data and the constants above
// Order metrics by their mean correlation with the others so related metrics sit adjacent
const names = Array.from(new Set(data.map((r) => String(r[COL_METRIC]))));
const meanCorr = (name: string) => {
  const others = data.filter((r) => r[ROW_METRIC] === name && r[COL_METRIC] !== name);
  return others.reduce((sum, r) => sum + Number(r[CORRELATION]), 0) / others.length;
};
const categories = [...names].sort((a, b) => meanCorr(b) - meanCorr(a));
const n = categories.length;

const valueAt = (row: string, col: string) =>
  Number(data.find((r) => r[ROW_METRIC] === row && r[COL_METRIC] === col)?.[CORRELATION]);

// imprint_div (fields): red at 0, page-colored midpoint at 0.5, blue at 1
const hexToRgb = (hex: string) => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16));
const DIV_STOPS: [number, string][] = t.divFields;

function divergingColor(frac: number): string {
  const f = Math.min(1, Math.max(0, frac));
  const i = Math.max(1, DIV_STOPS.findIndex(([p]) => p >= f));
  const [[p0, c0], [p1, c1]] = [DIV_STOPS[i - 1], DIV_STOPS[i]];
  const local = (f - p0) / (p1 - p0);
  const [from, to] = [hexToRgb(c0), hexToRgb(c1)];
  const [r, g, b] = from.map((c, k) => Math.round(c + (to[k] - c) * local));
  return `rgb(${r}, ${g}, ${b})`;
}

const cellColor = (v: number) => divergingColor((v - DOMAIN_MIN) / (DOMAIN_MAX - DOMAIN_MIN));
const inkOn = (fill: string) => {
  const [r, g, b] = (fill.match(/[\d.]+/g) ?? ["128", "128", "128"]).map(Number);
  return 0.2126 * r + 0.7152 * g + 0.0722 * b > 140 ? "#1A1A17" : "#FAF8F1";
};

// One stacked bar series per matrix row; every bar has height 1, so the stack tiles the grid.
// Listed bottom-up, so the first category lands on the top row.
const series = [...categories].reverse().map((row) => ({
  id: row,
  type: "bar" as const,
  stack: "grid",
  barLabel: () => " ",
  barLabelPlacement: "center" as const,
  data: categories.map(() => 1),
  colorGetter: ({ dataIndex }: { dataIndex: number }) => cellColor(valueAt(row, categories[dataIndex])),
}));

// In-cell value, in dark or light ink by the fill's luminance
function CellValue(props: any) {
  const { seriesId, dataIndex, x, y, width, height, color } = props;
  const text = valueAt(String(seriesId), categories[dataIndex]).toFixed(2);
  return (
    <text
      x={x + width / 2}
      y={y + height / 2}
      fontSize={16}
      fontWeight={600}
      fill={inkOn(color)}
      textAnchor="middle"
      dominantBaseline="central"
      pointerEvents="none"
    >
      {text}
    </text>
  );
}

function CorrelationLegend({ sx, ...legendProps }: any) {
  return (
    <Box sx={{ gridArea: "legend", width: "46%", mb: "14px", mr: "20px", fontFamily: "inherit" }}>
      <Typography sx={{ color: t.inkSoft, fontSize: 15, fontFamily: "inherit", mb: "4px" }}>{CORRELATION}</Typography>
      <ContinuousColorLegend {...legendProps} sx={{ ...sx, width: "100%" }} />
    </Box>
  );
}

export default function Chart() {
  const { width, height } = SIZE;
  const subtitle = `${CORRELATION} matrix (${n} × ${n})`;
  const axisStyle = { fontSize: 15, fill: t.inkSoft };

  return (
    <Box sx={{ width, height, display: "flex", flexDirection: "column" }}>
      <Box sx={{ height: 84, pt: "16px", textAlign: "center", fontFamily: "inherit" }}>
        <Typography sx={{ color: t.ink, fontSize: 22, fontWeight: 600, lineHeight: 1.2, fontFamily: "inherit" }}>
          {TITLE}
        </Typography>
        <Typography sx={{ color: t.inkSoft, fontSize: 15, fontFamily: "inherit" }}>{subtitle}</Typography>
      </Box>
      <BarChart
        width={width}
        height={height - 84 - 70}
        series={series}
        skipAnimation
        margin={{ top: 8, right: 24, bottom: 8, left: 12 }}
        slots={{ barLabel: CellValue, legend: CorrelationLegend }}
        xAxis={[
          {
            scaleType: "band",
            data: categories,
            position: "bottom",
            height: 44,
            categoryGapRatio: 0,
            disableLine: true,
            disableTicks: true,
            tickLabelStyle: axisStyle,
          },
        ]}
        yAxis={[
          {
            min: 0,
            max: n,
            width: 112,
            disableLine: true,
            disableTicks: true,
            tickInterval: categories.map((_, i) => i + 0.5),
            valueFormatter: (v: number) => [...categories].reverse()[Math.floor(v)] ?? "",
            tickLabelStyle: axisStyle,
          },
        ]}
        zAxis={[
          {
            id: "corr",
            min: DOMAIN_MIN,
            max: DOMAIN_MAX,
            colorMap: { type: "continuous", min: DOMAIN_MIN, max: DOMAIN_MAX, color: divergingColor },
          },
        ]}
        slotProps={{
          legend: {
            axisId: "corr",
            axisDirection: "z",
            direction: "horizontal",
            position: { vertical: "bottom", horizontal: "center" },
            thickness: 14,
            sx: { color: t.inkSoft, fontSize: 15, fontFamily: "inherit" },
          } as any,
        }}
        hideLegend={false}
        sx={{ "& .MuiBarChart-element, & .MuiBarElement-root": { stroke: t.pageBg, strokeWidth: 2 } }}
      />
    </Box>
  );
}
