// anyplot.ai
// point-and-figure-basic: Point and Figure Chart
// Library: muix 9.18.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-12

import { ChartsContainer } from "@mui/x-charts/ChartsContainer";
import { ChartsXAxis } from "@mui/x-charts/ChartsXAxis";
import { ChartsYAxis } from "@mui/x-charts/ChartsYAxis";
import { ScatterPlot } from "@mui/x-charts/ScatterChart";
import { LinePlot } from "@mui/x-charts/LineChart";
import { ChartsGrid } from "@mui/x-charts/ChartsGrid";
import { Box, Typography } from "@mui/material";

const t = window.ANYPLOT_TOKENS;

// Constants
const TITLE = "point-and-figure-basic · javascript · muix · anyplot.ai";
const X_TITLE = "Column (price reversal, not time)";
const REVERSAL_BOXES = 3;
const MIN_TREND_SPAN = 2;
const Y_PAD_BOXES = 2;
const TICK_EVERY_N_COLS = 5;
const ATR_FACTOR = 1.25;
const BOX_ROUNDING = 0.5;
const TREND_STROKE = 2;
const GLYPH_SIZE = 22;
const TREND_OPACITY = 0.95;

const RISING_SYMBOL = "X";
const FALLING_SYMBOL = "O";
const RISING_LABEL = "Rising column";
const FALLING_LABEL = "Falling column";
const SUPPORT_LABEL = "Support";
const RESISTANCE_LABEL = "Resistance";

// Columns: set these to your data's column names
const SESSION = "Trading session"; // role: date
const HIGH = "High (USD)"; // role: high
const LOW = "Low (USD)"; // role: low
const CLOSE = "Close (USD)"; // role: close

// Data: replace this block with your own records
const NUM_SESSIONS = 360;
const INITIAL_PRICE = 148;
const MIN_PRICE_FLOOR = 60;
const DRIFT_STEP = 0.01;
const VOLATILITY_STEP = 4.3;
const SPREAD_BASE = 1.2;
const SPREAD_JITTER = 0.6;

const rows: Array<Record<string, number>> = [];
let lcgState = 42 >>> 0;
let runningPrice = INITIAL_PRICE;
for (let session = 1; session <= NUM_SESSIONS; session += 1) {
  lcgState = (Math.imul(lcgState, 1664525) + 1013904223) >>> 0;
  const randUnit = lcgState / 4294967296;
  runningPrice = Math.max(
    MIN_PRICE_FLOOR,
    runningPrice + DRIFT_STEP + (randUnit - 0.5) * VOLATILITY_STEP,
  );
  const close = Math.round(runningPrice * 100) / 100;
  const halfSpread = (SPREAD_BASE + (randUnit - 0.5) * SPREAD_JITTER) / 2;
  rows.push({
    [SESSION]: session,
    [HIGH]: Math.round((close + halfSpread) * 100) / 100,
    [LOW]: Math.round((close - halfSpread) * 100) / 100,
    [CLOSE]: close,
  });
}
const data = rows;

// Plot: reads only data and the constants above
// Box size: ATR-style, the mean high-low range scaled and rounded to a half dollar
const meanRange = data.reduce((sum, d) => sum + (d[HIGH] - d[LOW]), 0) / data.length;
const BOX_SIZE = Math.round((meanRange * ATR_FACTOR) / BOX_ROUNDING) * BOX_ROUNDING;
const sortedRows = [...data].sort((a, b) => Number(a[SESSION]) - Number(b[SESSION]));

interface PnfColumn {
  direction: string;
  boxes: number[];
}

const columns: PnfColumn[] = [];
let boxIndex = Math.round(Number(sortedRows[0][CLOSE]) / BOX_SIZE);
let direction: string | null = null;
let boxesInColumn: number[] = [boxIndex];

for (let i = 1; i < sortedRows.length; i += 1) {
  const nextBox = Math.round(Number(sortedRows[i][CLOSE]) / BOX_SIZE);
  if (direction === null) {
    if (nextBox > boxIndex) {
      direction = RISING_SYMBOL;
      for (let b = boxIndex + 1; b <= nextBox; b += 1) boxesInColumn.push(b);
      boxIndex = nextBox;
    } else if (nextBox < boxIndex) {
      direction = FALLING_SYMBOL;
      for (let b = boxIndex - 1; b >= nextBox; b -= 1) boxesInColumn.push(b);
      boxIndex = nextBox;
    }
    continue;
  }
  if (direction === RISING_SYMBOL) {
    if (nextBox > boxIndex) {
      for (let b = boxIndex + 1; b <= nextBox; b += 1) boxesInColumn.push(b);
      boxIndex = nextBox;
    } else if (nextBox <= boxIndex - REVERSAL_BOXES) {
      columns.push({ direction, boxes: boxesInColumn });
      direction = FALLING_SYMBOL;
      boxesInColumn = [];
      for (let b = boxIndex - 1; b >= nextBox; b -= 1) boxesInColumn.push(b);
      boxIndex = nextBox;
    }
  } else if (nextBox < boxIndex) {
    for (let b = boxIndex - 1; b >= nextBox; b -= 1) boxesInColumn.push(b);
    boxIndex = nextBox;
  } else if (nextBox >= boxIndex + REVERSAL_BOXES) {
    columns.push({ direction, boxes: boxesInColumn });
    direction = RISING_SYMBOL;
    boxesInColumn = [];
    for (let b = boxIndex + 1; b <= nextBox; b += 1) boxesInColumn.push(b);
    boxIndex = nextBox;
  }
}
columns.push({ direction: String(direction), boxes: boxesInColumn });

const allBoxes = columns.flatMap((column) => column.boxes);
const minBox = Math.min(...allBoxes);
const maxBox = Math.max(...allBoxes);
const yMinBox = minBox - Y_PAD_BOXES;
const yMaxBox = maxBox + Y_PAD_BOXES;
const columnIndices = columns.map((_, index) => index + 1);

// Box lattice: one horizontal rule between every pair of price rows
const gridRows: number[] = [];
for (let box = yMinBox; box < yMaxBox; box += 1) {
  gridRows.push(box + 0.5);
}
const lastColumn = columns.length;

interface TrendLine {
  startIndex: number;
  startBox: number;
  endIndex: number;
  endBox: number;
}

const supportLines: TrendLine[] = [];
const resistanceLines: TrendLine[] = [];
for (let i = 1; i < columns.length; i += 1) {
  const column = columns[i];
  const prevColumn = columns[i - 1];
  if (column.direction === RISING_SYMBOL && prevColumn.direction === FALLING_SYMBOL) {
    // Drawn one box below the low so the line runs through empty boxes
    const startBox = Math.min(...column.boxes) - 1;
    let endIndex = i;
    for (let j = i + 1; j < columns.length; j += 1) {
      const projected = startBox + (j - i);
      if (columns[j].direction === FALLING_SYMBOL && Math.min(...columns[j].boxes) <= projected)
        break;
      endIndex = j;
    }
    if (endIndex - i >= MIN_TREND_SPAN) {
      supportLines.push({ startIndex: i, startBox, endIndex, endBox: startBox + (endIndex - i) });
    }
  }
  if (column.direction === FALLING_SYMBOL && prevColumn.direction === RISING_SYMBOL) {
    // Drawn one box above the high so the line runs through empty boxes
    const startBox = Math.max(...column.boxes) + 1;
    let endIndex = i;
    for (let j = i + 1; j < columns.length; j += 1) {
      const projected = startBox - (j - i);
      if (columns[j].direction === RISING_SYMBOL && Math.max(...columns[j].boxes) >= projected)
        break;
      endIndex = j;
    }
    if (endIndex - i >= MIN_TREND_SPAN) {
      resistanceLines.push({
        startIndex: i,
        startBox,
        endIndex,
        endBox: startBox - (endIndex - i),
      });
    }
  }
}

const risingColor = t.palette[0];
const fallingColor = t.palette[4];

const legendItems = [
  { label: RISING_LABEL, color: risingColor, glyph: RISING_SYMBOL, rising: true },
  { label: FALLING_LABEL, color: fallingColor, glyph: FALLING_SYMBOL, rising: false },
  { label: SUPPORT_LABEL, color: risingColor, glyph: "", rising: true },
  { label: RESISTANCE_LABEL, color: fallingColor, glyph: "", rising: false },
];

// One scatter series per direction: x = column, y = box index
const scatterSeries = [RISING_SYMBOL, FALLING_SYMBOL].map((symbol) => ({
  type: "scatter" as const,
  id: symbol,
  label: symbol === RISING_SYMBOL ? RISING_LABEL : FALLING_LABEL,
  xAxisId: "columns",
  yAxisId: "price",
  markerSize: GLYPH_SIZE,
  color: symbol === RISING_SYMBOL ? risingColor : fallingColor,
  data: columns.flatMap((column, columnIndex) =>
    column.direction === symbol
      ? column.boxes.map((box, k) => ({ x: columnIndex + 1, y: box, id: `${symbol}-${columnIndex}-${k}` }))
      : [],
  ),
}));

// One line series per trend line: a value in each column it spans, null elsewhere
const trendSeries = [
  ...supportLines.map((line, index) => ({ line, id: `support-${index}`, color: risingColor })),
  ...resistanceLines.map((line, index) => ({ line, id: `resistance-${index}`, color: fallingColor })),
].map(({ line, id, color }) => ({
  type: "line" as const,
  id,
  xAxisId: "columns",
  yAxisId: "price",
  color,
  showMark: false,
  connectNulls: false,
  data: columnIndices.map((c) => {
    const offset = c - 1 - line.startIndex;
    return offset >= 0 && c - 1 <= line.endIndex
      ? line.startBox + Math.sign(line.endBox - line.startBox) * offset
      : null;
  }),
}));

// X / O glyph drawn as the scatter marker, one per box
function GlyphMarker({ seriesId, x, y, color, size }: any) {
  return (
    <text
      x={x}
      y={y}
      fontSize={size}
      fontWeight={700}
      fill={color}
      textAnchor="middle"
      dominantBaseline="central"
    >
      {seriesId}
    </text>
  );
}

export default function Chart() {
  const size = window.ANYPLOT_SIZE;
  const padding = { top: 28, right: 44, bottom: 20, left: 16 };
  const headerHeight = 56;
  const chartWidth = size.width - padding.left - padding.right;
  const chartHeight = size.height - padding.top - padding.bottom - headerHeight;

  return (
    <Box
      sx={{
        width: size.width,
        height: size.height,
        backgroundColor: t.pageBg,
        boxSizing: "border-box",
        padding: `${padding.top}px ${padding.right}px ${padding.bottom}px ${padding.left}px`,
        display: "flex",
        flexDirection: "column",
      }}
    >
      <Box
        sx={{
          display: "flex",
          alignItems: "baseline",
          justifyContent: "space-between",
          mb: "18px",
        }}
      >
        <Typography sx={{ fontSize: 22, fontWeight: 600, color: t.ink, lineHeight: 1 }}>
          {TITLE}
        </Typography>
        <Box sx={{ display: "flex", alignItems: "center", gap: "20px" }}>
          {legendItems.map((item) => (
            <Box key={item.label} sx={{ display: "flex", alignItems: "center", gap: "6px" }}>
              {item.glyph ? (
                <Typography
                  sx={{ fontSize: 16, fontWeight: 700, color: item.color, lineHeight: 1 }}
                >
                  {item.glyph}
                </Typography>
              ) : (
                <svg width="20" height="14" aria-hidden="true">
                  <line
                    x1="2"
                    y1={item.rising ? 12 : 2}
                    x2="18"
                    y2={item.rising ? 2 : 12}
                    stroke={item.color}
                    strokeWidth={TREND_STROKE}
                    strokeDasharray="4 3"
                    strokeOpacity={TREND_OPACITY}
                  />
                </svg>
              )}
              <Typography sx={{ fontSize: 14, color: t.inkSoft, lineHeight: 1 }}>
                {item.label}
              </Typography>
            </Box>
          ))}
        </Box>
      </Box>
      <ChartsContainer
        width={chartWidth}
        height={chartHeight}
        series={[...scatterSeries, ...trendSeries]}
        skipAnimation
        margin={{ top: 10, right: 16, bottom: 12, left: 12 }}
        sx={{
          "& .MuiLineChart-line": {
            strokeWidth: TREND_STROKE,
            strokeDasharray: "7 4",
            strokeOpacity: TREND_OPACITY,
          },
          "& .MuiChartsGrid-line": { stroke: t.grid, strokeWidth: 1 },
        }}
        xAxis={[
          {
            id: "columns",
            scaleType: "linear",
            data: columnIndices,
            min: 0.5,
            max: lastColumn + 0.5,
            height: 56,
            label: X_TITLE,
            labelStyle: { fontSize: 15, fill: t.ink },
            tickLabelStyle: { fontSize: 14, fill: t.inkSoft },
            tickInterval: columnIndices.filter((c) => (c - 1) % TICK_EVERY_N_COLS === 0),
          },
        ]}
        yAxis={[
          {
            id: "grid",
            scaleType: "linear",
            position: "right",
            width: 0,
            min: yMinBox,
            max: yMaxBox,
            tickInterval: gridRows,
          },
          {
            id: "price",
            scaleType: "linear",
            position: "left",
            min: yMinBox,
            max: yMaxBox,
            width: 82,
            label: CLOSE,
            labelStyle: { fontSize: 15, fill: t.ink },
            valueFormatter: (boxValue: number) => (Number(boxValue) * BOX_SIZE).toFixed(1),
            tickLabelStyle: { fontSize: 14, fill: t.inkSoft },
            tickNumber: 10,
          },
        ]}
      >
        <ChartsGrid horizontal />
        <LinePlot />
        <ScatterPlot slots={{ marker: GlyphMarker }} />
        <ChartsXAxis axisId="columns" />
        <ChartsYAxis axisId="price" />
      </ChartsContainer>
    </Box>
  );
}
