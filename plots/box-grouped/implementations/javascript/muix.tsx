// anyplot.ai
// box-grouped: Grouped Box Plot
// Library: muix 9.18.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-12
import { ChartsContainer } from "@mui/x-charts/ChartsContainer";
import { ChartsXAxis } from "@mui/x-charts/ChartsXAxis";
import { ChartsYAxis } from "@mui/x-charts/ChartsYAxis";
import { ChartsGrid } from "@mui/x-charts/ChartsGrid";
import { BarPlot } from "@mui/x-charts/BarChart";
import { ScatterPlot } from "@mui/x-charts/ScatterChart";

const t = window.ANYPLOT_TOKENS;

// Constants
const IQR_FENCE_MULTIPLIER = 1.5;
const Y_PAD_SHARE = 0.08;
const BOX_FILL_ALPHA = 0.32;
const BOX_STROKE_PX = 2.2;
const WHISKER_PX = 2;
const CAP_PX = 2;
const MEDIAN_PX = 3.5;
const HEADER_H = 106;
const X_AXIS_H = 64;
const Y_AXIS_W = 84;
const CHART_MARGIN = { top: 20, right: 40, bottom: 20, left: 40 };

// Columns: set these to your data's column names
const CATEGORY = "Department"; // role: category
const SUBCATEGORY = "Experience level"; // role: subcategory
const VALUE = "Productivity index (0–100)"; // role: value

// Data: replace this block with your own records, one object per row
const data = (() => {
  let state = 42;
  const depts = ["Engineering", "Sales", "Marketing", "Customer Support"];
  const lvls = ["Junior", "Mid-Level", "Senior"];
  const lvlParams: { [key: string]: { mean: number; std: number } } = {
    Junior: { mean: 52, std: 9 },
    "Mid-Level": { mean: 68, std: 8 },
    Senior: { mean: 82, std: 7 },
  };
  const deptOffsets: { [key: string]: number } = {
    Engineering: 5,
    Sales: -4,
    Marketing: 2,
    "Customer Support": -6,
  };
  const sampleCount = 46;
  const rows: { [key: string]: string | number }[] = [];

  for (let di = 0; di < depts.length; di += 1) {
    const dept = depts[di];
    for (let li = 0; li < lvls.length; li += 1) {
      const lvl = lvls[li];
      const { mean, std } = lvlParams[lvl];
      const offset = deptOffsets[dept];
      for (let i = 0; i < sampleCount; i += 1) {
        state = (state * 1664525 + 1013904223) >>> 0;
        const u1 = Math.max(state / 4294967296, 1e-9);
        state = (state * 1664525 + 1013904223) >>> 0;
        const u2 = state / 4294967296;
        const z = Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
        const val = Math.min(100, Math.max(0, mean + offset + z * std));
        rows.push({
          [CATEGORY]: dept,
          [SUBCATEGORY]: lvl,
          [VALUE]: Number(val.toFixed(2)),
        });
      }
      if ((di + li) % 2 === 0) {
        const outlierVal = Math.min(100, Math.max(0, mean + offset + 3.4 * std));
        rows.push({
          [CATEGORY]: dept,
          [SUBCATEGORY]: lvl,
          [VALUE]: Number(outlierVal.toFixed(2)),
        });
      }
    }
  }
  return rows;
})();

// Plot: reads only data and the constants above
const categories: string[] = [];
const subcategories: string[] = [];
for (const row of data) {
  const c = String(row[CATEGORY]);
  const s = String(row[SUBCATEGORY]);
  if (!categories.includes(c)) categories.push(c);
  if (!subcategories.includes(s)) subcategories.push(s);
}

// One slot per box on a shared band axis, with an empty slot between categories
const slots: { id: string; label: string; subIdx: number; stats: any }[] = [];
categories.forEach((cat, ci) => {
  if (ci > 0) slots.push({ id: `gap-${ci}`, label: "", subIdx: -1, stats: null });
  subcategories.forEach((sub, si) => {
    const sorted = data
      .filter(
        (row) => String(row[CATEGORY]) === cat && String(row[SUBCATEGORY]) === sub,
      )
      .map((row) => Number(row[VALUE]))
      .sort((a, b) => a - b);
    const n = sorted.length;
    const label = si === Math.floor((subcategories.length - 1) / 2) ? cat : "";
    if (n === 0) {
      slots.push({ id: `${cat}|${sub}`, label, subIdx: si, stats: null });
      return;
    }

    const [q1, median, q3] = [0.25, 0.5, 0.75].map((p) => {
      const pos = (n - 1) * p;
      const base = Math.floor(pos);
      return base + 1 < n
        ? sorted[base] + (pos - base) * (sorted[base + 1] - sorted[base])
        : sorted[base];
    });

    const iqr = q3 - q1;
    const lowerFence = q1 - IQR_FENCE_MULTIPLIER * iqr;
    const upperFence = q3 + IQR_FENCE_MULTIPLIER * iqr;
    const inliers = sorted.filter((v) => v >= lowerFence && v <= upperFence);
    const outliers = sorted.filter((v) => v < lowerFence || v > upperFence);

    slots.push({
      id: `${cat}|${sub}`,
      label,
      subIdx: si,
      stats: {
        q1,
        median,
        q3,
        whiskerMin: inliers[0],
        whiskerMax: inliers[inliers.length - 1],
        outliers,
      },
    });
  });
});
const slotLabel: { [key: string]: string } = {};
for (const s of slots) slotLabel[s.id] = s.label;
const slotIds = slots.map((s) => s.id);

const allValues = data.map((row) => Number(row[VALUE]));
const dataMin = Math.min(...allValues);
const dataMax = Math.max(...allValues);
const valSpan = dataMax - dataMin || 1;
const yMin = dataMin - valSpan * Y_PAD_SHARE;
const yMax = dataMax + valSpan * Y_PAD_SHARE;

// Data units per CSS pixel, to give the thin median and cap bars a pixel height
const chartWidth = window.ANYPLOT_SIZE.width;
const chartHeight = window.ANYPLOT_SIZE.height - HEADER_H;
const plotHeightPx = chartHeight - CHART_MARGIN.top - CHART_MARGIN.bottom - X_AXIS_H;
const unitsPerPx = (yMax - yMin) / plotHeightPx;
const capH = CAP_PX * unitsPerPx;
const medH = MEDIAN_PX * unitsPerPx;

// Ordered subcategories: evenly spaced steps of the imprint_seq marks ramp, in order
const rampAt = (stops: [number, string][], v: number) => {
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
const subColors = subcategories.map((_, i) =>
  rampAt(t.seqMarks, subcategories.length > 1 ? i / (subcategories.length - 1) : 0),
);

// Box plot as stacked bars: an invisible spacer lifts each coloured segment to its value.
// One stack per slot, bottom to top: cap, lower whisker, lower box, median, upper box,
// upper whisker, cap. Whisker and cap segments are narrowed with a CSS scaleX (see barSx).
const spacer = (id: string, fn: (s: any) => number) => ({
  type: "bar" as const,
  id,
  stack: "box",
  xAxisId: "box",
  yAxisId: "val",
  color: "transparent",
  data: slots.map((s) => (s.stats ? fn(s.stats) : null)),
});
const perSub = (prefix: string, fn: (s: any) => number) =>
  subcategories.map((_, si) => ({
    type: "bar" as const,
    id: `${prefix}-${si}`,
    stack: "box",
    xAxisId: "box",
    yAxisId: "val",
    color: subColors[si],
    data: slots.map((s) => (s.stats && s.subIdx === si ? fn(s.stats) : null)),
  }));

const series = [
  spacer("base", (s) => s.whiskerMin - capH / 2),
  ...perSub("cap-lo", () => capH),
  ...perSub("whisker-lo", (s) => s.q1 - s.whiskerMin - capH / 2),
  ...perSub("box-lo", (s) => s.median - medH / 2 - s.q1),
  ...perSub("median", () => medH),
  ...perSub("box-hi", (s) => s.q3 - s.median - medH / 2),
  ...perSub("whisker-hi", (s) => s.whiskerMax - capH / 2 - s.q3),
  ...perSub("cap-hi", () => capH),
  ...subcategories.map((_, si) => ({
    type: "scatter" as const,
    id: `outlier-${si}`,
    xAxisId: "slot",
    yAxisId: "val",
    color: subColors[si],
    markerSize: 5,
    data: slots.flatMap((s, i) =>
      s.stats && s.subIdx === si
        ? s.stats.outliers.map((v: number, k: number) => ({ x: i, y: v, id: `${i}-${k}` }))
        : [],
    ),
  })),
];

// Per-series styling: translucent box fill with a solid stroke, solid median, narrowed whisker and cap bars
const BOX_GAP_RATIO = 0.25;
const plotWidthPx = chartWidth - CHART_MARGIN.left - CHART_MARGIN.right - Y_AXIS_W;
const boxWidthPx = (plotWidthPx / slots.length) * (1 - BOX_GAP_RATIO);
const narrow = (px: number) => ({
  transformBox: "fill-box",
  transformOrigin: "center",
  transform: `scaleX(${px / boxWidthPx})`,
});
const barSx: { [key: string]: object } = {};
subcategories.forEach((_, si) => {
  const el = (id: string) => `& [data-series="${id}-${si}"] .MuiBarChart-element`;
  barSx[`${el("box-lo")}, ${el("box-hi")}`] = {
    fillOpacity: BOX_FILL_ALPHA,
    stroke: subColors[si],
    strokeWidth: BOX_STROKE_PX,
  };
  barSx[`${el("whisker-lo")}, ${el("whisker-hi")}`] = narrow(WHISKER_PX);
  barSx[`${el("cap-lo")}, ${el("cap-hi")}`] = narrow(boxWidthPx * 0.5);
  barSx[`& [data-series="outlier-${si}"] .MuiScatterChart-marker`] = {
    fill: t.pageBg,
    stroke: subColors[si],
    strokeWidth: 2,
  };
});

const TITLE = "box-grouped · javascript · muix · anyplot.ai";
const SUBTITLE = `${data.length} observations · ${CATEGORY}: ${categories.length} · ${SUBCATEGORY}: ${subcategories.length} · Whiskers at ${IQR_FENCE_MULTIPLIER}×IQR`;

export default function Chart() {
  return (
    <div
      style={{
        width: chartWidth,
        height: window.ANYPLOT_SIZE.height,
        background: t.pageBg,
        fontFamily: "Inter, system-ui, sans-serif",
        display: "flex",
        flexDirection: "column",
      }}
    >
      <div
        style={{
          height: HEADER_H,
          display: "flex",
          flexDirection: "column",
          alignItems: "center",
          justifyContent: "center",
          gap: 6,
        }}
      >
        <div style={{ fontSize: 22, fontWeight: 600, color: t.ink }}>
          {TITLE}
        </div>
        <div style={{ fontSize: 15, color: t.inkSoft }}>{SUBTITLE}</div>
        <div style={{ display: "flex", alignItems: "center", gap: 28 }}>
          {subcategories.map((sub, i) => (
            <div
              key={sub}
              style={{ display: "flex", alignItems: "center", gap: 8 }}
            >
              <svg width="16" height="16" style={{ display: "inline-block" }}>
                <rect
                  x={BOX_STROKE_PX / 2}
                  y={BOX_STROKE_PX / 2}
                  width={16 - BOX_STROKE_PX}
                  height={16 - BOX_STROKE_PX}
                  rx={3}
                  fill={subColors[i]}
                  fillOpacity={BOX_FILL_ALPHA}
                  stroke={subColors[i]}
                  strokeWidth={BOX_STROKE_PX}
                />
              </svg>
              <span style={{ fontSize: 14, color: t.inkSoft }}>{sub}</span>
            </div>
          ))}
        </div>
      </div>

      <ChartsContainer
        width={chartWidth}
        height={chartHeight}
        series={series}
        colors={t.palette}
        skipAnimation
        margin={CHART_MARGIN}
        xAxis={[
          {
            id: "box",
            scaleType: "band",
            data: slotIds,
            categoryGapRatio: BOX_GAP_RATIO,
            height: X_AXIS_H,
            disableTicks: true,
            label: CATEGORY,
            valueFormatter: (v: string) => slotLabel[v] ?? "",
            labelStyle: { fontSize: 16, fill: t.ink, fontWeight: 500 },
            tickLabelStyle: { fontSize: 14, fill: t.inkSoft },
            tickLabelInterval: () => true,
          },
          {
            id: "slot",
            scaleType: "linear",
            min: -0.5,
            max: slots.length - 0.5,
            position: "none",
          },
        ]}
        yAxis={[
          {
            id: "val",
            min: yMin,
            max: yMax,
            tickNumber: 9,
            width: Y_AXIS_W,
            label: VALUE,
            labelStyle: { fontSize: 16, fill: t.ink, fontWeight: 500 },
            tickLabelStyle: { fontSize: 14, fill: t.inkSoft },
          },
        ]}
        sx={{
          "& .MuiChartsAxis-line": { stroke: t.inkSoft },
          "& .MuiChartsAxis-tick": { stroke: t.inkSoft },
          "& .MuiChartsGrid-line": {
            stroke: t.grid,
            opacity: 0.7,
            strokeDasharray: "3 4",
          },
          ...barSx,
        }}
      >
        <ChartsGrid horizontal />
        <BarPlot />
        <ScatterPlot />
        <ChartsXAxis axisId="box" />
        <ChartsYAxis axisId="val" />
      </ChartsContainer>
    </div>
  );
}
