// anyplot.ai
// heatmap-missingness: Missing Data Matrix (Nullity Matrix)
// Library: muix 9.18.1 | JavaScript 22.24.0
// Quality: pending | Created: 2026-12-23
//# anyplot-orientation: landscape
import { BarChart } from "@mui/x-charts/BarChart";

const t = window.ANYPLOT_TOKENS;
const W = window.ANYPLOT_SIZE.width;
const H = window.ANYPLOT_SIZE.height;
const TITLE = "heatmap-missingness · javascript · muix · anyplot.ai";
const PRESENT_COLOR = t.palette[0];
const MISSING_COLOR = t.pageBg; // a missing cell stays empty: the page shows through

// Columns: set these to your data's column names
const BOOKING = "Booking (table order)"; // role: record
const VARIABLES = [
  "Check-in",
  "Guest age",
  "Nationality",
  "Party size",
  "Nights",
  "Rate (EUR)",
  "Channel",
  "Loyalty tier",
  "Breakfast",
  "Review score",
  "Requests",
]; // role: variable_

// Data: replace this block with your own records, one object per row (absent values as null)
const makeLcg = (seed: number) => () => {
  seed = (seed * 1664525 + 1013904223) % 4294967296;
  return seed / 4294967296;
};
const rand = makeLcg(20261223);
const pick = (items: string[]) => items[Math.floor(rand() * items.length)];
const SYNC_OUTAGE = { from: 118, to: 141 }; // channel-manager sync failed for these bookings
const data = Array.from({ length: 200 }, (_, i) => {
  const outage = i >= SYNC_OUTAGE.from && i < SYNC_OUTAGE.to;
  const day = new Date(Date.UTC(2026, 4, 1) + Math.floor(i / 2.2) * 86400000);
  const gap = (share: number) => rand() < share;
  return {
    [BOOKING]: 1001 + i,
    [VARIABLES[0]]: day.toISOString().slice(0, 10),
    [VARIABLES[1]]: gap(0.07) ? null : 22 + Math.floor(rand() * 50),
    [VARIABLES[2]]: gap(0.04) ? null : pick(["DE", "FR", "IT", "NL", "US", "JP", "ES", "GB"]),
    [VARIABLES[3]]: gap(0.015) ? null : 1 + Math.floor(rand() * 4),
    [VARIABLES[4]]: gap(0.01) ? null : 1 + Math.floor(rand() * 9),
    [VARIABLES[5]]: outage || gap(0.03) ? null : Math.round(85 + rand() * 160),
    [VARIABLES[6]]: outage || gap(0.02) ? null : pick(["Direct", "OTA", "Travel agent", "Phone"]),
    [VARIABLES[7]]: outage || gap(0.09) ? null : pick(["None", "Silver", "Gold"]),
    [VARIABLES[8]]: outage || gap(0.05) ? null : rand() < 0.45,
    [VARIABLES[9]]: gap(0.32) ? null : Math.round((6 + rand() * 4) * 10) / 10,
    [VARIABLES[10]]: gap(0.1) ? null : Math.floor(rand() * 3),
  };
});

// Plot: reads only data and the constants above
const n = data.length;
const ROW_PX = 3; // whole CSS px per record: MUI X rounds bar edges to whole pixels, so every cell row is equally thick
const AXIS_TOP = 64;
const AXIS_BOTTOM = 60;
const MARGIN = { top: 40, right: 32, bottom: 40, left: 16 };
const isPresent = (v: unknown) => v != null && v !== "";

// Each column becomes alternating runs (present, missing, present, …) in table order;
// stacked run k of every column is one bar series, so the cells keep their record positions.
const runs = VARIABLES.map((col) => {
  const lengths = [0];
  data.forEach((d) => {
    const state = isPresent(d[col]) ? 0 : 1;
    if ((lengths.length - 1) % 2 !== state) lengths.push(0);
    lengths[lengths.length - 1] += 1;
  });
  return lengths;
});
const runCount = Math.max(2, ...runs.map((r) => r.length));
const presentShare = VARIABLES.map((col) => data.filter((d) => isPresent(d[col])).length / n);

const runStart = (col: number, k: number) => runs[col].slice(0, k).reduce((a, b) => a + b, 0);

const series = Array.from({ length: runCount }, (_, k) => ({
  id: `run-${k}`,
  stack: "matrix",
  data: runs.map((r) => r[k] ?? 0),
  color: k % 2 === 0 ? PRESENT_COLOR : MISSING_COLOR,
  // the legend names the two states once; the tooltip names the state of the run under the pointer
  label: (location: string) => (location === "tooltip" ? (k % 2 === 0 ? "Present" : "Missing") : k === 0 ? "Present" : k === 1 ? "Missing" : undefined),
  valueFormatter: (v: number | null, ctx: { dataIndex: number }) => {
    if (!v) return null;
    const first = data[runStart(ctx.dataIndex, k)][BOOKING];
    const last = data[runStart(ctx.dataIndex, k) + v - 1][BOOKING];
    return `${VARIABLES[ctx.dataIndex]}: bookings ${first}${v > 1 ? `–${last}` : ""}`;
  },
}));

const recordLabel = (v: number) => {
  const i = Math.round(v);
  return i >= 0 && i < n ? String(data[i][BOOKING]) : "";
};

export default function Chart() {
  return (
    <div style={{ width: W, height: H, display: "flex", flexDirection: "column" }}>
      <div style={{ height: 64, display: "flex", alignItems: "center", justifyContent: "center", fontSize: 22, fontWeight: 600, color: t.ink }}>
        {TITLE}
      </div>
      <BarChart
        width={W}
        height={n * ROW_PX + AXIS_TOP + AXIS_BOTTOM + MARGIN.top + MARGIN.bottom}
        colors={t.palette}
        skipAnimation
        series={series}
        borderRadius={0}
        margin={MARGIN}
        xAxis={[
          {
            id: "variables",
            scaleType: "band",
            data: VARIABLES,
            categoryGapRatio: 0.14,
            label: "Variable",
            height: AXIS_BOTTOM,
            labelStyle: { fontSize: 17, fill: t.ink },
            tickLabelStyle: { fontSize: 15, fill: t.ink },
            disableTicks: true,
          },
          {
            id: "share",
            scaleType: "band",
            position: "top",
            data: VARIABLES,
            valueFormatter: (col: string) => `${(presentShare[VARIABLES.indexOf(col)] * 100).toFixed(1)}%`,
            categoryGapRatio: 0.14,
            label: "Share of present values",
            height: AXIS_TOP,
            labelStyle: { fontSize: 17, fill: t.ink },
            tickLabelStyle: { fontSize: 16, fontWeight: 600, fill: t.ink },
            disableTicks: true,
          },
        ]}
        yAxis={[
          {
            id: "records",
            min: 0,
            max: n,
            reverse: true,
            label: BOOKING,
            width: 92,
            labelStyle: { fontSize: 17, fill: t.ink },
            tickLabelStyle: { fontSize: 15, fill: t.inkSoft },
            valueFormatter: recordLabel,
          },
        ]}
        slotProps={{
          tooltip: { trigger: "item" },
          legend: {
            direction: "horizontal",
            position: { vertical: "top", horizontal: "center" },
            sx: {
              fontSize: 16,
              color: t.ink,
              "& .MuiChartsLegend-mark": { outline: `1.5px solid ${t.inkSoft}`, outlineOffset: -1 },
            },
          },
        }}
        sx={{ "& .MuiBarChart-element": { shapeRendering: "geometricPrecision" } }}
      />
    </div>
  );
}
