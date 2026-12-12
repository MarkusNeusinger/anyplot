// anyplot.ai
// heatmap-cohort-retention: Cohort Retention Heatmap
// Library: muix 9.18.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-12
//# anyplot-orientation: square
import Typography from "@mui/material/Typography";
import { ChartsDataProvider } from "@mui/x-charts/ChartsDataProvider";
import { ChartsSurface } from "@mui/x-charts/ChartsSurface";
import { ChartsWrapper } from "@mui/x-charts/ChartsWrapper";
import { ChartsXAxis } from "@mui/x-charts/ChartsXAxis";
import { ChartsYAxis } from "@mui/x-charts/ChartsYAxis";
import { ContinuousColorLegend } from "@mui/x-charts/ChartsLegend";
import { ScatterPlot } from "@mui/x-charts/ScatterChart";
import { useDrawingArea } from "@mui/x-charts/hooks";

const tok = window.ANYPLOT_TOKENS;

// Constants
const W = window.ANYPLOT_SIZE.width;
const H = window.ANYPLOT_SIZE.height;
const TITLE = "heatmap-cohort-retention · javascript · muix · anyplot.ai";
const SCALE_MAX = 100;
const LIGHT_TEXT = "#FAF8F1";
const DARK_TEXT = "#1A1A17";
const PERIOD_UNIT = "Month";

// Columns: set these to your data's column names
const COHORT = "Cohort"; // role: cohort
const COHORT_SIZE = "Cohort size"; // role: cohort_size
const PERIOD = "Months since signup"; // role: period
const RETENTION = "Retention (%)"; // role: retention_rate

// Data: replace this block with your own records
const COHORT_SEEDS = [
  { cohort: "Jan 2024", size: 4821 },
  { cohort: "Feb 2024", size: 3956 },
  { cohort: "Mar 2024", size: 5234 },
  { cohort: "Apr 2024", size: 4102 },
  { cohort: "May 2024", size: 6187 },
  { cohort: "Jun 2024", size: 5543 },
  { cohort: "Jul 2024", size: 4798 },
  { cohort: "Aug 2024", size: 5912 },
  { cohort: "Sep 2024", size: 4445 },
  { cohort: "Oct 2024", size: 3821 },
];

type RetentionRow = {
  [COHORT]: string;
  [COHORT_SIZE]: number;
  [PERIOD]: number;
  [RETENTION]: number;
};

let lcg = 42 >>> 0;
const data: RetentionRow[] = COHORT_SEEDS.flatMap((seed, ci) =>
  Array.from({ length: COHORT_SEEDS.length - ci }, (_, pi) => {
    let retention = SCALE_MAX;
    if (pi > 0) {
      lcg = (lcg * 1664525 + 1013904223) >>> 0;
      const noise = (lcg / 4294967296 - 0.5) * 10;
      const base = SCALE_MAX * Math.pow(0.8, pi) + 5 / (1 + 0.4 * pi);
      retention = Math.max(2, Math.min(97, Math.round(base + noise)));
    }
    return {
      [COHORT]: seed.cohort,
      [COHORT_SIZE]: seed.size,
      [PERIOD]: pi,
      [RETENTION]: retention,
    };
  }),
);

// Plot: reads only data and the constants above
const cohorts: string[] = [];
const cohortSizeByLabel = new Map<string, number>();
const periodSet = new Set<number>();

for (const row of data) {
  const c = row[COHORT];
  if (!cohortSizeByLabel.has(c)) {
    cohorts.push(c);
    cohortSizeByLabel.set(c, row[COHORT_SIZE]);
  }
  periodSet.add(row[PERIOD]);
}

const periods = Array.from(periodSet)
  .sort((a, b) => a - b)
  .map((p) => String(p));

// imprint_seq (fields stops of the active theme): [position, hex], low → high
const stops: [number, string][] = tok.seqFields;
const channel = (hex: string, k: number) => parseInt(hex.slice(1 + 2 * k, 3 + 2 * k), 16);
const rampAt = (v: number) => {
  const x = Math.min(1, Math.max(0, v / SCALE_MAX));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [p0, c0] = stops[i - 1];
  const [p1, c1] = stops[i];
  const f = (x - p0) / (p1 - p0);
  const rgb = [0, 1, 2].map((k) => Math.round(channel(c0, k) + (channel(c1, k) - channel(c0, k)) * f));
  return "#" + rgb.map((c) => c.toString(16).padStart(2, "0")).join("");
};
const isLight = (hex: string) =>
  (0.299 * channel(hex, 0) + 0.587 * channel(hex, 1) + 0.114 * channel(hex, 2)) / 255 > 0.5;

const period1Rows = data.filter((r) => r[PERIOD] === 1);
const avgPeriod1 = period1Rows.reduce((acc, r) => acc + r[RETENTION], 0) / period1Rows.length;
const totalUsers = cohorts.reduce((acc, c) => acc + (cohortSizeByLabel.get(c) ?? 0), 0);

const subtitle = `${cohorts.length} ${COHORT}s (${cohorts[0]}–${cohorts[cohorts.length - 1]}, n=${totalUsers.toLocaleString("en-US")}) · ${PERIOD_UNIT} 1 mean ${RETENTION}: ${avgPeriod1.toFixed(0)}%`;

// One scatter point per cell: x = period, y = cohort row; the zAxis colorMap colours it
const points = data.map((row) => ({
  x: row[PERIOD],
  y: cohorts.indexOf(row[COHORT]),
  id: `${row[COHORT]}-${row[PERIOD]}`,
}));
const values = data.map((row) => row[RETENTION]);

// Marker slot: the library places and colours each point, this draws it as a cell
function CellMarker({ x, y, color, dataIndex }: { x: number; y: number; color: string; dataIndex: number }) {
  const { width, height } = useDrawingArea();
  const cw = width / periods.length;
  const ch = height / cohorts.length;
  return (
    <g>
      <rect x={x - cw / 2 + 1} y={y - ch / 2 + 1} width={cw - 2} height={ch - 2} rx={4} fill={color} />
      <text
        x={x}
        y={y + 5}
        textAnchor="middle"
        fontSize={14}
        fontWeight={600}
        fill={isLight(color) ? DARK_TEXT : LIGHT_TEXT}
      >
        {values[dataIndex]}%
      </text>
    </g>
  );
}

export default function Chart() {
  return (
    <div style={{ width: W, height: H }}>
      <div style={{ textAlign: "center", height: 70, paddingTop: 14, boxSizing: "border-box" }}>
        <Typography sx={{ fontSize: 22, fontWeight: 600, color: tok.ink }}>{TITLE}</Typography>
        <Typography sx={{ fontSize: 15, color: tok.inkSoft }}>{subtitle}</Typography>
      </div>
      <ChartsDataProvider
        width={W - 70}
        height={H - 70}
        margin={{ left: 10, top: 20, right: 20, bottom: 10 }}
        skipAnimation
        xAxis={[
          {
            id: "periods",
            min: -0.5,
            max: periods.length - 0.5,
            tickInterval: periods.map(Number),
            height: 58,
            label: PERIOD,
            valueFormatter: (v: number) => `${PERIOD_UNIT} ${v}`,
            disableTicks: true,
            disableLine: true,
            tickLabelStyle: { fontSize: 14, fill: tok.inkSoft },
            labelStyle: { fontSize: 15, fill: tok.ink },
          },
        ]}
        yAxis={[
          {
            id: "cohorts",
            min: -0.5,
            max: cohorts.length - 0.5,
            reverse: true,
            tickInterval: cohorts.map((_, i) => i),
            width: 125,
            valueFormatter: (v: number) =>
              `${cohorts[v]}\nn=${(cohortSizeByLabel.get(cohorts[v]) ?? 0).toLocaleString("en-US")}`,
            disableTicks: true,
            disableLine: true,
            tickLabelStyle: { fontSize: 14, fill: tok.ink },
          },
        ]}
        zAxis={[
          {
            id: "retention",
            data: values,
            colorMap: { type: "continuous", min: 0, max: SCALE_MAX, color: (share: number) => rampAt(share * SCALE_MAX) },
          },
        ]}
        series={[{ id: "retention", data: points, label: RETENTION, zAxisId: "retention", markerSize: 20, type: "scatter" as const }]}
      >
        <ChartsWrapper legendPosition={{ vertical: "middle", horizontal: "end" }} legendDirection="vertical">
          <ContinuousColorLegend
            axisDirection="z"
            axisId="retention"
            direction="vertical"
            labelPosition="extremes"
            thickness={18}
            minLabel="0%"
            maxLabel="100%"
            sx={{ height: 600, fontSize: 14, mr: 1 }}
          />
          <ChartsSurface>
            <ScatterPlot slots={{ marker: CellMarker }} />
            <ChartsXAxis axisId="periods" />
            <ChartsYAxis axisId="cohorts" />
          </ChartsSurface>
        </ChartsWrapper>
      </ChartsDataProvider>
    </div>
  );
}
