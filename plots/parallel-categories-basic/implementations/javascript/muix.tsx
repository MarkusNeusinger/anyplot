// anyplot.ai
// parallel-categories-basic: Basic Parallel Categories Plot
// Library: muix 9.18.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-12

import { useState } from "react";
import { LineChart } from "@mui/x-charts/LineChart";

const t = window.ANYPLOT_TOKENS;

// Constants
const TITLE = "parallel-categories-basic · javascript · muix · anyplot.ai";
const HEADER_H = 118;
const PAD = 40;
const STEP = 0.025; // x resolution of the ribbon curves; one step is also the half-width of a node
const GAP_SHARE = 0.05; // gap between the segments of an axis, as a share of all observations
const OUTCOME_COLORS = [t.palette[0], t.palette[1], t.palette[2], t.palette[3], t.palette[5]];

// Columns: set these to your data's column names
const DIMENSIONS = ["Passenger class", "Sex", "Outcome"]; // role: dimension_
const COUNT = "Passengers"; // role: count

// Data: replace this block with your own records
const data: Array<Record<string, string | number>> = [
  { [DIMENSIONS[0]]: "1st", [DIMENSIONS[1]]: "Female", [DIMENSIONS[2]]: "Survived", [COUNT]: 91 },
  { [DIMENSIONS[0]]: "1st", [DIMENSIONS[1]]: "Female", [DIMENSIONS[2]]: "Did not survive", [COUNT]: 3 },
  { [DIMENSIONS[0]]: "1st", [DIMENSIONS[1]]: "Male", [DIMENSIONS[2]]: "Survived", [COUNT]: 45 },
  { [DIMENSIONS[0]]: "1st", [DIMENSIONS[1]]: "Male", [DIMENSIONS[2]]: "Did not survive", [COUNT]: 77 },
  { [DIMENSIONS[0]]: "2nd", [DIMENSIONS[1]]: "Female", [DIMENSIONS[2]]: "Survived", [COUNT]: 70 },
  { [DIMENSIONS[0]]: "2nd", [DIMENSIONS[1]]: "Female", [DIMENSIONS[2]]: "Did not survive", [COUNT]: 6 },
  { [DIMENSIONS[0]]: "2nd", [DIMENSIONS[1]]: "Male", [DIMENSIONS[2]]: "Survived", [COUNT]: 17 },
  { [DIMENSIONS[0]]: "2nd", [DIMENSIONS[1]]: "Male", [DIMENSIONS[2]]: "Did not survive", [COUNT]: 91 },
  { [DIMENSIONS[0]]: "3rd", [DIMENSIONS[1]]: "Female", [DIMENSIONS[2]]: "Survived", [COUNT]: 72 },
  { [DIMENSIONS[0]]: "3rd", [DIMENSIONS[1]]: "Female", [DIMENSIONS[2]]: "Did not survive", [COUNT]: 72 },
  { [DIMENSIONS[0]]: "3rd", [DIMENSIONS[1]]: "Male", [DIMENSIONS[2]]: "Survived", [COUNT]: 47 },
  { [DIMENSIONS[0]]: "3rd", [DIMENSIONS[1]]: "Male", [DIMENSIONS[2]]: "Did not survive", [COUNT]: 300 },
];

// Plot: reads only data and the constants above
const totalCount = data.reduce((sum, row) => sum + Number(row[COUNT]), 0);
const gap = totalCount * GAP_SHARE;

// Category order and totals per axis, in order of appearance
const columnDefs = DIMENSIONS.map((col) => {
  const order = [...new Set(data.map((row) => String(row[col])))];
  const totals = new Map(
    order.map((name) => [name, data.filter((row) => String(row[col]) === name).reduce((s, row) => s + Number(row[COUNT]), 0)]),
  );
  return { col, order, totals };
});
const colCount = columnDefs.length;
const maxNodes = Math.max(...columnDefs.map((d) => d.order.length));
const chartHeight = totalCount + gap * (maxNodes - 1);

// Vertical extent of every category (node) and of every row's slice inside it, in observation units
const nodes: Array<Record<string, { y0: number; y1: number }>> = [];
const slices: Array<Array<{ y0: number; y1: number }>> = [];
for (const def of columnDefs) {
  const content = totalCount + gap * (def.order.length - 1);
  let cursor = (chartHeight - content) / 2;
  const nodeMap: Record<string, { y0: number; y1: number }> = {};
  const fill: Record<string, number> = {};
  for (const name of def.order) {
    const h = def.totals.get(name) ?? 0;
    nodeMap[name] = { y0: cursor, y1: cursor + h };
    fill[name] = cursor;
    cursor += h + gap;
  }
  nodes.push(nodeMap);
  slices.push(
    data.map((row) => {
      const name = String(row[def.col]);
      const y0 = fill[name];
      fill[name] += Number(row[COUNT]);
      return { y0, y1: fill[name] };
    }),
  );
}

// x grid: axes sit at 0, 1, 2, ...; a node spans one step to each side of its axis
const perAxis = Math.round(1 / STEP);
const xs = Array.from({ length: (colCount - 1) * perAxis + 3 }, (_, j) => +((j - 1) * STEP).toFixed(4));
const axisIdx = (ci: number) => 1 + ci * perAxis;
const span = (from: number, to: number, f: (j: number) => number) =>
  xs.map((_, j) => (j >= from && j <= to ? f(j) : null));

// Outcome (last axis) colours every ribbon
const outcomeOrder = columnDefs[colCount - 1].order;
const outcomeColor = (name: string) => OUTCOME_COLORS[outcomeOrder.indexOf(name) % OUTCOME_COLORS.length];

// Labels drawn by the mark slot, keyed by series id
const labels: Record<string, { text: string; anchor: string; dy: number; dx: number }> = {};

const series: any[] = [];
// Ribbons: an invisible base series lifts a constant-width band; each ribbon owns its stack
data.forEach((row, i) => {
  for (let ci = 0; ci < colCount - 1; ci++) {
    const from = axisIdx(ci) + 1;
    const to = axisIdx(ci + 1) - 1;
    const a = slices[ci][i];
    const b = slices[ci + 1][i];
    const count = Number(row[COUNT]);
    const stack = `ribbon-${i}-${ci}`;
    series.push({
      id: `${stack}-base`,
      stack,
      type: "line",
      curve: "linear",
      showMark: false,
      color: "transparent",
      label: "",
      data: span(from, to, (j) => {
        const u = (j - from) / (to - from);
        return a.y0 + (b.y0 - a.y0) * u * u * (3 - 2 * u);
      }),
    });
    series.push({
      id: `${stack}-band`,
      stack,
      type: "line",
      area: true,
      curve: "linear",
      showMark: false,
      color: outcomeColor(String(row[DIMENSIONS[colCount - 1]])),
      label: DIMENSIONS.map((col) => row[col]).join(" · "),
      valueFormatter: () => `${count} ${COUNT.toLowerCase()}`,
      highlightScope: { highlight: "series", fade: "global" },
      data: span(from, to, () => count),
    });
  }
});
// Nodes: a stacked rectangle per category, with its label drawn at the node's edge
columnDefs.forEach((def, ci) => {
  const outer = ci === 0 || ci === colCount - 1;
  for (const name of def.order) {
    const { y0, y1 } = nodes[ci][name];
    const stack = `node-${ci}-${name}`;
    series.push({ id: `${stack}-base`, stack, type: "line", showMark: false, color: "transparent", label: "", data: span(axisIdx(ci) - 1, axisIdx(ci) + 1, () => y0) });
    series.push({ id: `${stack}-band`, stack, type: "line", area: true, showMark: false, color: t.ink, label: `${def.col}: ${name}`, valueFormatter: () => `${def.totals.get(name)} ${COUNT.toLowerCase()}`, data: span(axisIdx(ci) - 1, axisIdx(ci) + 1, () => y1 - y0) });
    const id = `label-${ci}-${name}`;
    labels[id] = {
      text: `${name} · ${def.totals.get(name)}`,
      anchor: outer ? (ci === 0 ? "end" : "start") : "middle",
      dx: outer ? (ci === 0 ? -20 : 20) : 0,
      dy: outer ? 5 : -12,
    };
    series.push({
      id,
      type: "line",
      showMark: true,
      color: t.ink,
      label: "",
      data: span(axisIdx(ci), axisIdx(ci), () => (outer ? (y0 + y1) / 2 : y0)),
    });
  }
});

// Hover text per ribbon and per axis segment, keyed by series id
const tips: Record<string, { title: string; value: string }> = {};
series.forEach((s) => {
  if (s.area) tips[s.id] = { title: s.label, value: s.valueFormatter() };
});

// The library's mark slot draws each category label at its point
function LabelMark(props: any) {
  const spec = labels[props.seriesId];
  if (!spec) return null;
  return (
    <text x={props.x + spec.dx} y={props.y + spec.dy} textAnchor={spec.anchor} fontSize={14} fill={t.ink} pointerEvents="none">
      {spec.text}
    </text>
  );
}

export default function Chart() {
  const { width, height } = window.ANYPLOT_SIZE;
  const [hover, setHover] = useState<{ seriesId: string; x: number; y: number } | null>(null);
  const tip = hover ? tips[hover.seriesId] : null;

  return (
    <div
      style={{
        width,
        height,
        backgroundColor: t.pageBg,
        position: "relative",
        fontFamily: '"Helvetica Neue", Arial, sans-serif',
        boxSizing: "border-box",
      }}
    >
      <div style={{ position: "absolute", top: 26, left: PAD, right: PAD }}>
        <div style={{ color: t.ink, fontSize: 22, fontWeight: 600 }}>{TITLE}</div>
        <div style={{ color: t.inkSoft, fontSize: 15, marginTop: 6 }}>
          {`${DIMENSIONS.join(" → ")} across ${totalCount} ${COUNT.toLowerCase()} — ribbon width is proportional to ${COUNT.toLowerCase()}.`}
        </div>
        <div style={{ display: "flex", gap: 24, marginTop: 12, alignItems: "center" }}>
          {outcomeOrder.map((name) => (
            <div key={name} style={{ display: "flex", alignItems: "center", gap: 8 }}>
              <span style={{ width: 14, height: 14, borderRadius: 3, backgroundColor: outcomeColor(name), display: "inline-block" }} />
              <span style={{ color: t.inkSoft, fontSize: 14 }}>{`${DIMENSIONS[colCount - 1]}: ${name}`}</span>
            </div>
          ))}
        </div>
      </div>
      <div style={{ position: "absolute", top: HEADER_H, left: PAD }}>
        <LineChart
          width={width - PAD * 2}
          height={height - HEADER_H - PAD / 2}
          series={series}
          xAxis={[
            {
              id: "axes",
              scaleType: "linear",
              data: xs,
              min: -0.45,
              max: colCount - 1 + 0.45,
              position: "top",
              height: 44,
              tickInterval: columnDefs.map((_, ci) => ci),
              valueFormatter: (v: number) => columnDefs[Math.round(v)]?.col ?? "",
              tickLabelStyle: { fontSize: 15, fontWeight: 600 },
              disableLine: true,
              disableTicks: true,
            },
          ]}
          yAxis={[{ id: "count", scaleType: "linear", min: -gap, max: chartHeight, reverse: true, position: "none" }]}
          margin={{ top: 8, bottom: 8, left: 8, right: 8 }}
          hideLegend
          grid={{ vertical: false, horizontal: false }}
          axisHighlight={{ x: "none", y: "none" }}
          slots={{ mark: LabelMark, lineHighlight: () => null }}
          slotProps={{
            tooltip: { trigger: "none" },
            area: ({ seriesId }: { seriesId: string }) => ({
              onMouseMove: (e: React.MouseEvent) => {
                const box = (e.currentTarget as Element).ownerSVGElement?.getBoundingClientRect();
                setHover({ seriesId, x: e.clientX - (box?.left ?? 0), y: e.clientY - (box?.top ?? 0) });
              },
              onMouseLeave: () => setHover(null),
            }),
          }}
          skipAnimation
          sx={{
            "& .MuiLineChart-line": { strokeWidth: 0 },
            '& .MuiLineChart-area[data-series^="ribbon"]': { fillOpacity: 0.62 },
            '& .MuiLineChart-area[data-series^="node"]': { fillOpacity: 0.9 },
          }}
        />
        {hover && tip && (
          <div
            style={{
              position: "absolute",
              left: hover.x + 14,
              top: hover.y + 14,
              padding: "6px 10px",
              borderRadius: 4,
              border: `1px solid ${t.inkSoft}`,
              backgroundColor: t.pageBg,
              color: t.ink,
              fontSize: 14,
              pointerEvents: "none",
              whiteSpace: "nowrap",
              zIndex: 10,
            }}
          >
            <div style={{ fontWeight: 600 }}>{tip.title}</div>
            <div>{tip.value}</div>
          </div>
        )}
      </div>
    </div>
  );
}
