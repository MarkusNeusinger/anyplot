// anyplot.ai
// heatmap-adjacency: Network Adjacency Matrix Heatmap
// Library: muix 9.18.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-12
//# anyplot-orientation: square
import Box from "@mui/material/Box";
import Typography from "@mui/material/Typography";
import { ContinuousColorLegend } from "@mui/x-charts/ChartsLegend";
import { ChartsDataProvider } from "@mui/x-charts/ChartsDataProvider";
import { ChartsSurface } from "@mui/x-charts/ChartsSurface";
import { ChartsWrapper } from "@mui/x-charts/ChartsWrapper";
import { ChartsXAxis } from "@mui/x-charts/ChartsXAxis";
import { ChartsYAxis } from "@mui/x-charts/ChartsYAxis";
import { scatterSeriesConfig } from "@mui/x-charts/internals";
import { SCATTER_CHART_PLUGINS, ScatterPlot } from "@mui/x-charts/ScatterChart";
import type { ScatterMarkerProps } from "@mui/x-charts/ScatterChart";
import { useDrawingArea, useXScale, useYScale } from "@mui/x-charts/hooks";

const t = window.ANYPLOT_TOKENS;

// Constants
const TITLE = "heatmap-adjacency · javascript · muix · anyplot.ai";
const TITLE_H = 96;
const LEGEND_W = 190;
const X_AXIS_H = 34;
const Y_AXIS_W = 64;
const TEAM_LABEL_H = 44;

// Columns: set these to your data's column names
const SOURCE = "Source"; // role: source
const TARGET = "Target"; // role: target
const WEIGHT = "Shared threads per month"; // role: weight
const SOURCE_TEAM = "Source team"; // role: extra
const TARGET_TEAM = "Target team"; // role: extra

// Data: replace this block with your own records, one object per row
// Undirected collaboration network of 20 people in four teams: same-team pairs link often and
// strongly, cross-team pairs rarely and weakly; one row per linked pair
const data = (() => {
  let s = 42 >>> 0;
  const random = () => {
    s = (Math.imul(1664525, s) + 1013904223) >>> 0;
    return s / 4294967295;
  };
  const teams = [
    { name: "Engineering", members: ["Ava", "Noah", "Mia", "Liam", "Zoe"] },
    { name: "Design", members: ["Ivy", "Theo", "Nora", "Omar", "Luca"] },
    { name: "Product", members: ["Maya", "Eli", "Ruby", "Finn", "Sara"] },
    { name: "Marketing", members: ["Nina", "Cole", "Ana", "Drew", "Wes"] },
  ];
  const people = teams.flatMap((team) => team.members.map((name) => ({ name, team: team.name })));
  const rows: Record<string, string | number>[] = [];
  people.forEach((a, i) => {
    people.slice(i + 1).forEach((b) => {
      const sameTeam = a.team === b.team;
      const linkRoll = random();
      let weight = 0;
      if (sameTeam && linkRoll < 0.85) weight = Math.round(35 + random() * 65);
      else if (!sameTeam && linkRoll < 0.22) weight = Math.round(5 + random() * 30);
      if (weight > 0) {
        rows.push({ [SOURCE]: a.name, [TARGET]: b.name, [WEIGHT]: weight, [SOURCE_TEAM]: a.team, [TARGET_TEAM]: b.team });
      }
    });
  });
  return rows;
})();

// Plot: reads only data and the constants above
const edges = data.filter((d) => Number.isFinite(Number(d[WEIGHT])));

// Nodes from both endpoint columns (first appearance in the source column, then the target column),
// grouped by team to expose the blocks along the diagonal
const teamOf = new Map<string, string>();
edges.forEach((d) => teamOf.set(String(d[SOURCE]), String(d[SOURCE_TEAM])));
edges.forEach((d) => teamOf.set(String(d[TARGET]), String(d[TARGET_TEAM])));
const teams = [...new Set([...teamOf.values()])];
const nodes = teams.flatMap((team) => [...teamOf.keys()].filter((name) => teamOf.get(name) === team));

// Undirected graph: each pair fills both triangles; an absent pair keeps no entry
const weightOf = new Map<string, number>();
edges.forEach((d) => {
  weightOf.set(`${d[SOURCE]}|${d[TARGET]}`, Number(d[WEIGHT]));
  weightOf.set(`${d[TARGET]}|${d[SOURCE]}`, Number(d[WEIGHT]));
});
// One scatter point per matrix cell: x = column index, y = row index, z = weight
const cells = nodes.flatMap((row, r) =>
  nodes.map((col, c) => ({ id: `${row}|${col}`, x: c, y: r, z: weightOf.get(`${row}|${col}`) })),
);
const linked = cells.filter((c) => c.z !== undefined);
const absent = cells.filter((c) => c.z === undefined);
const maxWeight = Math.max(...weightOf.values());
// Round color-scale range and ticks around the data
const scaleMax = Math.ceil(maxWeight / 20) * 20;
const scaleTicks = Array.from({ length: scaleMax / 20 + 1 }, (_, i) => i * 20);

// Team blocks along the diagonal: first and last node of each team
const blocks = teams.map((team) => {
  const members = nodes.filter((name) => teamOf.get(name) === team);
  return { team, first: members[0], last: members[members.length - 1] };
});
const strongest = edges.filter((d) => Number(d[WEIGHT]) === maxWeight);
const subtitle = `${nodes.length} nodes in ${teams.length} teams · ${edges.length} undirected links, both triangles filled · outlined: strongest link (${maxWeight}), ${strongest.map((d) => `${d[SOURCE]}–${d[TARGET]}`).join(", ")}`;

// Imprint sequential ramp (fields stops of the theme): share 0..1 of the weight range -> hex
const rampAt = (stops: [number, string][], v: number) => {
  if (!Number.isFinite(v)) return "transparent";
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c: string, k: number) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return (
    "#" +
    [0, 1, 2]
      .map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0"))
      .join("")
  );
};

// Marker slot the scatter series calls for each cell: a square of side 2 * size, outlined for the strongest link
function CellMarker({ x, y, size, color, seriesId, dataIndex }: ScatterMarkerProps) {
  const isStrongest = seriesId === "linked" && linked[dataIndex].z === maxWeight;
  return (
    <rect
      x={x - size}
      y={y - size}
      width={2 * size}
      height={2 * size}
      fill={color}
      stroke={isStrongest ? t.ink : "none"}
      strokeWidth={isStrongest ? 2.5 : 0}
    />
  );
}

// Team rules and labels over the matrix; cell centers sit at integer axis values
function TeamLayer() {
  const xScale = useXScale() as unknown as (v: number) => number;
  const yScale = useYScale() as unknown as (v: number) => number;
  const { left, top, width, height } = useDrawingArea();
  const index = (name: string) => nodes.indexOf(name);
  return (
    <g>
      {blocks.slice(1).map((b) => (
        <g key={b.team}>
          <line
            x1={xScale(index(b.first) - 0.5)}
            x2={xScale(index(b.first) - 0.5)}
            y1={top}
            y2={top + height}
            stroke={t.inkSoft}
            strokeWidth={2}
          />
          <line
            x1={left}
            x2={left + width}
            y1={yScale(index(b.first) - 0.5)}
            y2={yScale(index(b.first) - 0.5)}
            stroke={t.inkSoft}
            strokeWidth={2}
          />
        </g>
      ))}
      {blocks.map((b) => (
        <text
          key={`label-${b.team}`}
          x={xScale((index(b.first) + index(b.last)) / 2)}
          y={top + height + 28}
          textAnchor="middle"
          fontSize={15}
          fontWeight={600}
          fill={t.inkSoft}
        >
          {b.team}
        </text>
      ))}
    </g>
  );
}

// Color bar with its title; round ticks run through the weight range, 0 at the bottom
const LEGEND_BAR_H = 440;
function WeightLegend() {
  return (
    <Box
      sx={{
        gridArea: "legend",
        width: LEGEND_W,
        display: "flex",
        flexDirection: "column",
        alignItems: "center",
        pr: "24px",
        boxSizing: "border-box",
      }}
    >
      <Typography sx={{ fontSize: 15, color: t.ink, textAlign: "center", lineHeight: 1.3, maxWidth: 160, mb: "14px", textWrap: "balance" }}>
        {WEIGHT}
      </Typography>
      <Box sx={{ position: "relative", height: LEGEND_BAR_H, width: 80 }}>
        <ContinuousColorLegend
          direction="vertical"
          thickness={20}
          labelPosition="end"
          minLabel=""
          maxLabel=""
          sx={{ height: LEGEND_BAR_H, color: t.inkSoft, fontSize: 14 }}
        />
        {scaleTicks.map((v) => (
          <Typography
            key={v}
            sx={{
              position: "absolute",
              left: 34,
              top: `${(1 - v / scaleMax) * 100}%`,
              transform: "translateY(calc(-50% + 7px))",
              fontSize: 14,
              color: t.inkSoft,
              lineHeight: 1,
            }}
          >
            {v}
          </Typography>
        ))}
      </Box>
    </Box>
  );
}

export default function Chart() {
  const { width, height } = window.ANYPLOT_SIZE;
  const chartW = width - LEGEND_W;
  const chartH = height - TITLE_H;
  // Equal px per node on both axes: the matrix is a square of the smaller available side
  const availW = chartW - 16 - Y_AXIS_W - 12;
  const availH = chartH - 8 - X_AXIS_H - TEAM_LABEL_H;
  const side = Math.min(availW, availH);
  return (
    <Box sx={{ width, height, display: "flex", flexDirection: "column" }}>
      <Box sx={{ height: TITLE_H, pt: "20px", px: "24px", textAlign: "center", boxSizing: "border-box" }}>
        <Typography sx={{ fontSize: 22, fontWeight: 600, color: t.ink, lineHeight: 1.2 }}>{TITLE}</Typography>
        <Typography sx={{ fontSize: 15, color: t.inkSoft, mt: "6px", lineHeight: 1.35 }}>{subtitle}</Typography>
      </Box>
      <ChartsDataProvider
        plugins={SCATTER_CHART_PLUGINS}
        seriesConfig={{ scatter: scatterSeriesConfig }}
        width={chartW}
        height={chartH}
        skipAnimation
        series={[
          { type: "scatter" as const, id: "absent", data: absent, markerSize: side / nodes.length / 2 - 1.5, color: t.elevatedBg },
          { type: "scatter" as const, id: "linked", data: linked, markerSize: side / nodes.length / 2 - 1.5, zAxisId: "weight" },
        ]}
        margin={{
          top: 8 + (availH - side) / 2,
          left: 16,
          right: 12 + availW - side,
          bottom: TEAM_LABEL_H + (availH - side) / 2,
        }}
        xAxis={[
          {
            id: "col",
            min: -0.5,
            max: nodes.length - 0.5,
            position: "top",
            height: X_AXIS_H,
            disableLine: true,
            disableTicks: true,
            tickInterval: nodes.map((_, i) => i),
            valueFormatter: (v: number) => nodes[v],
            tickLabelStyle: { fontSize: 14, fill: t.inkSoft },
          },
        ]}
        yAxis={[
          {
            id: "row",
            min: -0.5,
            max: nodes.length - 0.5,
            reverse: true,
            width: Y_AXIS_W,
            disableLine: true,
            disableTicks: true,
            tickInterval: nodes.map((_, i) => i),
            valueFormatter: (v: number) => nodes[v],
            tickLabelStyle: { fontSize: 14, fill: t.inkSoft },
          },
        ]}
        zAxis={[
          {
            id: "weight",
            colorMap: { type: "continuous", min: 0, max: scaleMax, color: (v: number) => rampAt(t.seqFields, v) },
          },
        ]}
      >
        <ChartsWrapper legendPosition={{ vertical: "middle", horizontal: "end" }} legendDirection="vertical" sx={{ width, height: chartH }}>
          <WeightLegend />
          <ChartsSurface>
            <ChartsXAxis />
            <ChartsYAxis />
            <ScatterPlot slots={{ marker: CellMarker }} />
            <TeamLayer />
          </ChartsSurface>
        </ChartsWrapper>
      </ChartsDataProvider>
    </Box>
  );
}
