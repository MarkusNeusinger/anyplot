// anyplot.ai
// profile-semantic-differential: Semantic Differential Profile (Polarity Profile)
// Library: muix 9.18.1 | JavaScript 22.24.0
// Quality: pending | Created: 2026-12-23
//# anyplot-orientation: landscape
import Box from "@mui/material/Box";
import Typography from "@mui/material/Typography";
import { ChartsDataProvider } from "@mui/x-charts/ChartsDataProvider";
import { ChartsGrid } from "@mui/x-charts/ChartsGrid";
import { ChartsLegend } from "@mui/x-charts/ChartsLegend";
import { ChartsReferenceLine } from "@mui/x-charts/ChartsReferenceLine";
import { ChartsSurface } from "@mui/x-charts/ChartsSurface";
import { ChartsTooltip } from "@mui/x-charts/ChartsTooltip";
import { ChartsWrapper } from "@mui/x-charts/ChartsWrapper";
import { ChartsXAxis } from "@mui/x-charts/ChartsXAxis";
import { ChartsYAxis } from "@mui/x-charts/ChartsYAxis";
import { LinePlot, MarkPlot } from "@mui/x-charts/LineChart";

const t = window.ANYPLOT_TOKENS;
const SIZE = window.ANYPLOT_SIZE;

// Constants
const SCALE_MIN = 1; // rating of the left word
const SCALE_MAX = 7; // rating of the right word
const NEUTRAL = (SCALE_MIN + SCALE_MAX) / 2;
const SHAPES = ["circle", "square", "diamond", "triangle", "star", "wye", "cross"];

// Columns: set these to your data's column names
const ITEM_ORDER = "Item order"; // role: item_order
const LEFT_POLE = "Left word"; // role: left_pole
const RIGHT_POLE = "Right word"; // role: right_pole
const FESTIVAL = "Festival"; // role: group
const MEAN_RATING = "Mean rating"; // role: mean_rating

// Data: replace this block with your own records, one object per row
// An invented survey of festivalgoers rating three invented music festivals on ten word pairs
const pairs = [
  ["intimate", "massive"],
  ["traditional", "experimental"],
  ["calm", "energetic"],
  ["affordable", "expensive"],
  ["chaotic", "well-organized"],
  ["local", "international"],
  ["predictable", "surprising"],
  ["uncomfortable", "comfortable"],
  ["dull", "exciting"],
  ["forgettable", "memorable"],
];
const ratings = {
  "Hollow Pine Folk Gathering": [1.9, 2.3, 2.6, 2.8, 5.4, 2.4, 3.1, 4.6, 4.8, 5.6],
  "Saltmarsh Sound": [4.3, 4.1, 4.7, 4.5, 4.9, 4.6, 4.0, 4.3, 5.2, 5.0],
  "Neon Quarry Weekender": [6.2, 6.1, 6.6, 5.6, 3.2, 5.8, 5.7, 2.9, 6.0, 5.9],
};
const data = Object.entries(ratings).flatMap(([festival, values]) =>
  pairs.map(([left, right], i) => ({
    [ITEM_ORDER]: i + 1,
    [LEFT_POLE]: left,
    [RIGHT_POLE]: right,
    [FESTIVAL]: festival,
    [MEAN_RATING]: values[i],
  })),
);

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[ITEM_ORDER] != null);
const orders = [...new Set(rows.map((d) => d[ITEM_ORDER]))].sort((a, b) => a - b);
const leftWord = new Map(orders.map((o) => [o, rows.find((d) => d[ITEM_ORDER] === o)[LEFT_POLE]]));
const rightWord = new Map(orders.map((o) => [o, rows.find((d) => d[ITEM_ORDER] === o)[RIGHT_POLE]]));
const festivals = [...new Set(rows.map((d) => d[FESTIVAL]))];
const rated = rows.filter((d) => d[MEAN_RATING] != null);
const profiles = festivals.map((f) =>
  rated.filter((d) => d[FESTIVAL] === f).sort((a, b) => a[ITEM_ORDER] - b[ITEM_ORDER]),
);
const allRatings = rated.map((d) => d[MEAN_RATING]);
const xMin = Math.min(SCALE_MIN, ...allRatings) - 0.25;
const xMax = Math.max(SCALE_MAX, ...allRatings) + 0.25;
const scaleTicks = Array.from({ length: SCALE_MAX - SCALE_MIN + 1 }, (_, i) => SCALE_MIN + i);
const rowMin = Math.min(...orders) - 0.6;
const rowMax = Math.max(...orders) + 0.6;
const tickFont = { fontSize: 17, fill: t.ink };
const markFills = Object.fromEntries(
  festivals.map((_, i) => [`& .MuiLineChart-mark[data-series="festival-${i}"]`, { fill: t.palette[i] }]),
);

// Each festival gets its own hidden rating axis, so its line runs from row to row top to bottom
const xAxes = festivals.map((_, i) => ({
  id: `rating-${i}`,
  data: profiles[i].map((d) => d[MEAN_RATING]),
  min: xMin,
  max: xMax,
  tickInterval: scaleTicks,
  valueFormatter: (v, ctx) => (ctx.location === "tick" ? `${v}` : v.toFixed(1)),
  position: i === 0 ? "bottom" : "none",
  label: `${MEAN_RATING} (${SCALE_MIN} = left word, ${SCALE_MAX} = right word)`,
  labelStyle: { fontSize: 18, fill: t.ink },
  tickLabelStyle: tickFont,
  height: 70,
}));
const rowAxis = {
  min: rowMin,
  max: rowMax,
  reverse: true,
  tickInterval: orders,
  disableTicks: true,
  width: 175,
};

const yAxes = [
  {
    ...rowAxis,
    id: "left-words",
    position: "left",
    valueFormatter: (v) => leftWord.get(v) ?? "",
    tickLabelStyle: { ...tickFont, textAnchor: "end" },
  },
  {
    ...rowAxis,
    id: "right-words",
    position: "right",
    valueFormatter: (v) => rightWord.get(v) ?? "",
    tickLabelStyle: { ...tickFont, textAnchor: "start" },
  },
];
// The tooltip of a marker names its own row: both words and the festival's mean rating there
const seriesList = festivals.map((f, i) => ({
  type: "line",
  id: `festival-${i}`,
  label: f,
  xAxisId: `rating-${i}`,
  yAxisId: "left-words",
  data: profiles[i].map((d) => d[ITEM_ORDER]),
  curve: "linear",
  showMark: true,
  shape: SHAPES[i % SHAPES.length],
  valueFormatter: (_, { dataIndex }) => {
    const d = profiles[i][dataIndex];
    return d ? `${d[LEFT_POLE]} \u2013 ${d[RIGHT_POLE]}: ${d[MEAN_RATING].toFixed(1)}` : "";
  },
}));

export default function Chart() {
  return (
    <Box sx={{ width: SIZE.width, height: SIZE.height }}>
      <Typography sx={{ fontSize: 22, fontWeight: 600, color: t.ink, textAlign: "center", pt: 2, height: 56 }}>
        profile-semantic-differential · javascript · muix · anyplot.ai
      </Typography>
      <ChartsDataProvider
        width={SIZE.width}
        height={SIZE.height - 56 - 44}
        skipAnimation
        colors={t.palette}
        margin={{ top: 16, right: 40, bottom: 10, left: 40 }}
        xAxis={xAxes}
        yAxis={yAxes}
        series={seriesList}
      >
        <ChartsWrapper>
          <ChartsLegend position={{ vertical: "top", horizontal: "center" }} sx={{ fontSize: 17 }} />
          <ChartsSurface
            sx={{
              "& .MuiChartsGrid-line": { stroke: t.grid, strokeDasharray: "2 6" },
              "& .MuiLineChart-line": { strokeWidth: 3.5 },
              "& .MuiLineChart-mark": { strokeWidth: 7, strokeLinejoin: "round" },
              ...markFills,
            }}
          >
            <ChartsGrid horizontal />
            <ChartsReferenceLine
              x={NEUTRAL}
              axisId="rating-0"
              label="neutral"
              labelAlign="start"
              lineStyle={{ stroke: t.inkSoft, strokeWidth: 2, strokeDasharray: "8 6", strokeOpacity: 0.7 }}
              labelStyle={{ fontSize: 16, fill: t.inkSoft, fontStyle: "italic" }}
            />
            <LinePlot />
            <ChartsXAxis axisId="rating-0" />
            <ChartsYAxis axisId="left-words" />
            <ChartsYAxis axisId="right-words" />
            <MarkPlot />
          </ChartsSurface>
          <ChartsTooltip trigger="item" />
        </ChartsWrapper>
      </ChartsDataProvider>
    </Box>
  );
}
