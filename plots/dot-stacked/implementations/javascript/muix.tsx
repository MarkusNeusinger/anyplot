// anyplot.ai
// dot-stacked: Stacked Dot Plot (Wilkinson Dot Plot) for Small Samples
// Library: muix 9.18.1 | JavaScript 22.24.0
// Quality: pending | Created: 2026-12-24
//# anyplot-orientation: landscape
import { ScatterChart } from "@mui/x-charts/ScatterChart";
import { ChartsReferenceLine } from "@mui/x-charts/ChartsReferenceLine";
import { useYScale, useDrawingArea } from "@mui/x-charts/hooks";

const t = window.ANYPLOT_TOKENS;

// Constants
const DOT_NOTE = "One dot is one basket";
const MAX_STEP_BINS = 60; // values on a grid of at most this many steps stack exactly above their value
const TARGET_BINS = 25; // otherwise the span is cut into about this many equal bins

// Columns: set these to your data's column names
const ITEMS = "Items in basket"; // role: value
const BRANCH = "Branch"; // role: group

// Data: replace this block with your own records, one object per row
// Items scanned per basket at the checkout of three grocery branches on one
// weekday afternoon, recorded as whole items.
const data = (() => {
  let seed = 20261224;
  const rand = () => {
    seed = (seed * 1664525 + 1013904223) % 4294967296;
    return seed / 4294967296;
  };
  const gaussian = () => Math.sqrt(-2 * Math.log(Math.max(rand(), 1e-9))) * Math.cos(2 * Math.PI * rand());
  const branches = [
    { name: "Northgate", n: 34, mean: 9, sd: 3.2 },
    { name: "Riverside", n: 28, mean: 14, sd: 4.5 },
    { name: "Market Square", n: 39, mean: 5, sd: 2.2 },
  ];
  const rows = branches.flatMap((b) =>
    Array.from({ length: b.n }, () => ({
      [BRANCH]: b.name,
      [ITEMS]: Math.max(1, Math.round(b.mean + gaussian() * b.sd)),
    })),
  );
  // One weekly stock-up shop far above the rest of Market Square
  rows.push({ [BRANCH]: "Market Square", [ITEMS]: 27 });
  return rows;
})();

// Plot: reads only data and the constants above
const rows = data
  .filter((d) => d[ITEMS] != null && Number.isFinite(Number(d[ITEMS])))
  .map((d) => ({ group: d[BRANCH] == null ? "Missing" : String(d[BRANCH]), value: Number(d[ITEMS]) }));
const groups = [...new Set(rows.map((r) => r.group))];
const values = rows.map((r) => r.value);
const vMin = Math.min(...values);
const vMax = Math.max(...values);
const span = vMax - vMin;

// Coarse values (a recording step that repeats) stack on their value; fine values go into equal bins
const uniq = [...new Set(values.map((v) => Number(v.toPrecision(12))))].sort((a, b) => a - b);
const gaps = uniq.slice(1).map((v, i) => Number((v - uniq[i]).toPrecision(12)));
const step = gaps.length ? Math.min(...gaps) : 1;
const binned = span / step > MAX_STEP_BINS;
const niceWidth = (raw: number) => {
  const pow = 10 ** Math.floor(Math.log10(raw));
  return ([1, 2, 2.5, 5, 10].find((m) => m * pow >= raw) ?? 10) * pow;
};
const binWidth = binned ? niceWidth(span / TARGET_BINS) : step;
const origin = binned ? Math.floor(vMin / binWidth) * binWidth : vMin;
// A value on the border of two bins belongs to the bin on the right
const binOf = (v: number) => (binned ? Math.floor((v - origin) / binWidth + 1e-9) : Math.round((v - origin) / binWidth));
const centerOf = (k: number) => origin + (binned ? (k + 0.5) * binWidth : k * binWidth);

const stacks = groups.map((g) => {
  const counts = new Map<number, number>();
  rows.filter((r) => r.group === g).forEach((r) => counts.set(binOf(r.value), (counts.get(binOf(r.value)) ?? 0) + 1));
  return counts;
});
const tallest = stacks.map((c) => Math.max(...c.values()));
const allBins = stacks.flatMap((c) => [...c.keys()]);
const xMin = centerOf(Math.min(...allBins)) - binWidth * 0.9;
const xMax = centerOf(Math.max(...allBins)) + binWidth * 0.9;

// Layout in CSS px; the y axis runs in pixels of the drawing area so every dot stays round
const { width: W, height: H } = window.ANYPLOT_SIZE;
const TITLE_H = 84;
const MARGIN = { left: 250, right: 48, top: 18, bottom: 10 };
const X_AXIS_H = 70;
const AREA_W = W - MARGIN.left - MARGIN.right;
const AREA_H = H - TITLE_H - MARGIN.top - MARGIN.bottom - X_AXIS_H;
const BAND_PAD = 30; // room between one group's tallest stack and the next baseline
const pxPerUnit = AREA_W / (xMax - xMin);
const dot = Math.min(binWidth * pxPerUnit, (AREA_H - BAND_PAD * groups.length) / tallest.reduce((a, b) => a + b, 0));
const EDGE = 1.2;

// Baselines from the bottom up, so the first group sits on top
const baselines: number[] = [];
let floor = 0;
for (let g = groups.length - 1; g >= 0; g -= 1) {
  baselines[g] = floor;
  floor += tallest[g] * dot + BAND_PAD;
}
const spare = AREA_H - floor;
const baseOf = (g: number) => baselines[g] + spare * ((groups.length - 1 - g + 1) / groups.length);

// Hover text per dot: the value (or bin range) and the stack it belongs to, rounded like the picture's labels
const fmtHover = (v: number) => String(Number(v.toFixed(2)));
const hoverText = (gi: number, k: number) => {
  const count = stacks[gi].get(k) ?? 0;
  const where = binned
    ? `${ITEMS}: ${fmtHover(origin + k * binWidth)} to ${fmtHover(origin + (k + 1) * binWidth)}`
    : `${ITEMS}: ${fmtHover(centerOf(k))}`;
  return `${where} · ${count} ${count === 1 ? "basket" : "baskets"} in this stack`;
};

const hoverTexts = stacks.map((counts, gi) => [...counts.keys()].flatMap((k) => Array(counts.get(k)).fill(hoverText(gi, k))));

const series = groups.map((g, gi) => ({
  id: `group-${gi}`,
  label: g,
  color: t.palette[gi],
  valueFormatter: (_v: unknown, ctx: { dataIndex: number }) => hoverTexts[gi][ctx.dataIndex],
  markerSize: dot / 2, // the page-coloured edge straddles the rim, so touching dots stay countable
  data: [...stacks[gi].entries()].flatMap(([k, count]) =>
    Array.from({ length: count }, (_, j) => ({
      id: `${gi}-${k}-${j}`,
      x: centerOf(k),
      y: baseOf(gi) + dot / 2 + j * dot,
    })),
  ),
}));

const unit = ITEMS.match(/\(([^)]+)\)\s*$/)?.[1];
const fmt = (v: number) => String(Number(v.toPrecision(6)));
const binNote = binned ? ` · Bin width: ${fmt(binWidth)}${unit ? ` ${unit}` : ""}` : "";
const TITLE = "Items per Checkout Basket · dot-stacked · javascript · muix · anyplot.ai";
const titleSize = Math.round(22 * Math.min(1, 67 / TITLE.length));

function GroupLabels() {
  const yScale = useYScale();
  const area = useDrawingArea();
  return (
    <g>
      {groups.map((g, gi) => (
        <text
          key={g}
          x={area.left - 18}
          y={(yScale(baseOf(gi)) ?? 0) - 6}
          textAnchor="end"
          fontSize={17}
          fill={t.ink}
        >
          <tspan fontWeight={600} fill={t.palette[gi]}>
            ●{" "}
          </tspan>
          <tspan fontWeight={600}>{g}</tspan>
          <tspan fill={t.inkSoft}>{` (n = ${rows.filter((r) => r.group === g).length})`}</tspan>
        </text>
      ))}
    </g>
  );
}

export default function Chart() {
  return (
    <div style={{ width: W, height: H, display: "flex", flexDirection: "column", background: t.pageBg }}>
      <div
        style={{
          height: TITLE_H,
          display: "flex",
          flexDirection: "column",
          alignItems: "center",
          justifyContent: "center",
          gap: 8,
          paddingTop: 8,
        }}
      >
        <div style={{ fontSize: titleSize, fontWeight: 600, color: t.ink }}>{TITLE}</div>
        <div style={{ fontSize: 16, color: t.inkSoft }}>{`${DOT_NOTE}${binNote}`}</div>
      </div>
      <ScatterChart
        width={W}
        height={H - TITLE_H}
        skipAnimation
        hideLegend
        disableVoronoi
        series={series}
        margin={MARGIN}
        xAxis={[
          {
            min: xMin,
            max: xMax,
            label: ITEMS,
            height: X_AXIS_H,
            tickMinStep: binned ? undefined : step,
            labelStyle: { fontSize: 17, fill: t.ink },
            tickLabelStyle: { fontSize: 15, fill: t.inkSoft },
          },
        ]}
        yAxis={[{ min: 0, max: AREA_H, position: "none", width: 0 }]}
        sx={{
          "& .MuiChartsAxis-line": { stroke: t.inkSoft },
          "& .MuiChartsAxis-tick": { stroke: t.inkSoft },
          "& .MuiScatterChart-marker": { stroke: t.pageBg, strokeWidth: EDGE },
        }}
      >
        {groups.map((g, gi) => (
          <ChartsReferenceLine key={g} y={baseOf(gi)} lineStyle={{ stroke: t.inkSoft, strokeWidth: 1.5 }} />
        ))}
        <GroupLabels />
      </ScatterChart>
    </div>
  );
}
