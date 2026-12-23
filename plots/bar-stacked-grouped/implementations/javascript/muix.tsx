// anyplot.ai
// bar-stacked-grouped: Grouped Stacked Bar Chart (Clustered Stacked Bars)
// Library: MUI X Charts | React | Node
// License: @mui/x-charts — MIT (community). Pro/Premium are out of scope.
// Quality: pending | Created: 2026-12-23
import { BarChart } from "@mui/x-charts/BarChart";
import { useDrawingArea, useXScale, useYScale } from "@mui/x-charts/hooks";
import Box from "@mui/material/Box";
import Typography from "@mui/material/Typography";

const t = window.ANYPLOT_TOKENS;

// Constants
const TITLE = "Power Mix Scenarios · bar-stacked-grouped · javascript · muix · anyplot.ai";
const TITLE_SIZE = Math.round(22 * Math.min(1, 67 / TITLE.length));
const TITLE_H = 84;
const LEGEND_H = 44;
const CATEGORY_GAP = 0.3; // share of each cluster's slot left empty between clusters
const STACK_GAP = 0.08; // gap between stacks of one cluster, as a share of a stack's width
const HEADROOM = 0.08; // room above the tallest stack for its total label

// Columns: set these to your data's column names
const YEAR = "Target year"; // role: category
const SCENARIO = "Scenario"; // role: group
const SOURCE = "Source"; // role: component
const GENERATION = "Electricity generation (TWh)"; // role: value

// Data: replace this block with your own records, one object per row
// Projected annual electricity generation of a mid-sized grid under three scenarios
const data = (() => {
  const years = ["2030", "2035", "2040", "2045"];
  const sources = ["Wind", "Solar", "Hydro", "Gas", "Coal"];
  const scenarios = {
    Baseline: [
      [60, 35, 40, 110, 70],
      [75, 50, 40, 115, 60],
      [90, 65, 41, 118, 50],
      [105, 80, 41, 120, 40],
    ],
    Rapid: [
      [75, 45, 40, 100, 50],
      [105, 75, 41, 90, 30],
      [140, 105, 42, 75, 15],
      [175, 135, 42, 60, 0],
    ],
    "Net zero": [
      [85, 55, 40, 95, 35],
      [130, 95, 42, 70, 10],
      [180, 140, 43, 40, 0],
      [225, 180, 44, 15, 0],
    ],
  };
  return years.flatMap((year, yi) =>
    Object.entries(scenarios).flatMap(([scenario, rows]) =>
      sources.map((source, si) => ({
        [YEAR]: year,
        [SCENARIO]: scenario,
        [SOURCE]: source,
        [GENERATION]: rows[yi][si],
      })),
    ),
  );
})();

// Plot: reads only data and the constants above
const years = [...new Set(data.map((d) => d[YEAR]))];
const scenarios = [...new Set(data.map((d) => d[SCENARIO]))];
const sources = [...new Set(data.map((d) => d[SOURCE]))];

const valueOf = (y, g, c) =>
  data.find((d) => d[YEAR] === y && d[SCENARIO] === g && d[SOURCE] === c)?.[GENERATION] ?? null;

// A zero (or missing) value leaves no segment
const segment = (v) => (v != null && v > 0 ? v : null);

// Stack totals come from the segments, one per scenario and year
const totals = scenarios.map((g) =>
  years.map((y) => {
    const vs = sources.map((c) => valueOf(y, g, c)).filter((v) => v != null);
    return vs.length ? vs.reduce((a, v) => a + v, 0) : null;
  }),
);
const maxTotal = Math.max(...totals.flat().filter((v) => v != null));

// Last year: the scenario with the largest and the smallest total
const last = years.length - 1;
const ranked = scenarios.map((g, gi) => ({ g, v: totals[gi][last] })).filter((r) => r.v != null);
ranked.sort((a, b) => b.v - a.v);
const SUBTITLE = [
  `${sources.length} sources stacked per ${SCENARIO.toLowerCase()}, ${scenarios.length} ${SCENARIO.toLowerCase()}s per ${YEAR.toLowerCase()}; totals above each stack`,
  ranked.length > 1
    ? `largest ${years[last]} total: ${ranked[0].g} ${ranked[0].v.toLocaleString("en-US")}, smallest: ${ranked[ranked.length - 1].g} ${ranked[ranked.length - 1].v.toLocaleString("en-US")}`
    : null,
]
  .filter(Boolean)
  .join(" · ");

// Custom layer: a scenario label under each stack and its total above it
function StackLabels() {
  const xScale = useXScale();
  const yScale = useYScale();
  const area = useDrawingArea();
  const n = scenarios.length;
  const barWidth = xScale.bandwidth() / (n + (n - 1) * STACK_GAP);
  const step = barWidth * (1 + STACK_GAP);
  return (
    <g>
      {years.map((y, yi) =>
        scenarios.map((g, gi) => {
          const cx = xScale(y) + gi * step + barWidth / 2;
          const total = totals[gi][yi];
          return (
            <g key={`${y}-${g}`}>
              <text x={cx} y={area.top + area.height + 22} textAnchor="middle" fontSize={15} fill={t.inkSoft}>
                {g}
              </text>
              {total != null && (
                <text
                  x={cx}
                  y={yScale(total) - 8}
                  textAnchor="middle"
                  fontSize={14}
                  fontWeight={600}
                  fill={t.ink}
                >
                  {total.toLocaleString("en-US")}
                </text>
              )}
            </g>
          );
        }),
      )}
    </g>
  );
}

export default function Chart() {
  const { width, height } = window.ANYPLOT_SIZE;

  return (
    <Box sx={{ width, height, bgcolor: t.pageBg, display: "flex", flexDirection: "column" }}>
      <Box sx={{ height: TITLE_H, px: "40px", pt: "18px", boxSizing: "border-box" }}>
        <Typography sx={{ color: t.ink, fontSize: `${TITLE_SIZE}px`, fontWeight: 600, lineHeight: 1.2 }}>
          {TITLE}
        </Typography>
        <Typography sx={{ color: t.inkSoft, fontSize: "15px", lineHeight: 1.2, mt: "8px" }}>{SUBTITLE}</Typography>
      </Box>
      <BarChart
        width={width}
        height={height - TITLE_H - LEGEND_H}
        skipAnimation
        grid={{ horizontal: true }}
        // One series per scenario and source; the stack id groups each scenario's sources
        series={scenarios.flatMap((g, gi) =>
          sources.map((c, ci) => ({
            id: `g${gi}c${ci}`,
            label: gi === 0 ? c : undefined, // one legend entry per source
            stack: `g${gi}`,
            color: t.palette[ci],
            data: years.map((y) => segment(valueOf(y, g, c))),
            valueFormatter: (v) => (v == null ? null : `${g}: ${v.toLocaleString("en-US")}`),
          })),
        )}
        xAxis={[
          {
            scaleType: "band",
            data: years,
            label: YEAR,
            height: 96,
            categoryGapRatio: CATEGORY_GAP,
            barGapRatio: STACK_GAP,
            tickSize: 38,
            tickLabelStyle: { fontSize: 18, fontWeight: 700, fill: t.ink },
            labelStyle: { fontSize: 16, fill: t.ink },
          },
        ]}
        yAxis={[
          {
            min: 0,
            max: maxTotal * (1 + HEADROOM),
            label: GENERATION,
            width: 84,
            disableTicks: true,
            tickLabelStyle: { fontSize: 15, fill: t.inkSoft },
            labelStyle: { fontSize: 16, fill: t.ink },
          },
        ]}
        margin={{ top: 16, right: 40, bottom: 8, left: 24 }}
        slotProps={{
          legend: {
            direction: "horizontal",
            position: { vertical: "top", horizontal: "center" },
            sx: { fontSize: 15, color: t.ink },
          },
        }}
        sx={{
          "& .MuiBarChart-element": { stroke: t.pageBg, strokeWidth: 1 },
          "& .MuiChartsAxis-line": { stroke: t.inkSoft },
          "& .MuiChartsAxis-directionX .MuiChartsAxis-tick": { stroke: t.grid },
          "& .MuiChartsGrid-line": { stroke: t.grid, strokeWidth: 1 },
        }}
      >
        <StackLabels />
      </BarChart>
    </Box>
  );
}
