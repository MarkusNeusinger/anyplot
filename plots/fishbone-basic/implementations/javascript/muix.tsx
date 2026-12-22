// anyplot.ai
// fishbone-basic: Fishbone Diagram for Root Cause Analysis (Ishikawa)
// Library: MUI X Charts | React | Node
// License: @mui/x-charts — MIT (community). Pro/Premium are out of scope.
// Quality: pending | Created: 2026-12-22
//# anyplot-orientation: landscape
import * as React from "react";
import { LineChart } from "@mui/x-charts/LineChart";
import { useXScale, useYScale } from "@mui/x-charts/hooks";

const t = window.ANYPLOT_TOKENS;

// Constants
const PROBLEM = "High scrap rate on line 3"; // the effect at the head, one text for the whole diagram
const TITLE = "fishbone-basic · javascript · muix · anyplot.ai";
const HEADER_H = 64;
const CHAR_W = 0.53; // average glyph width as a share of the font size
const CAUSE_FS = 15;
const SUB_FS = 13;
const CATEGORY_FS = 17;
const HEAD_FS = 20;
const LEAN = 0.55; // horizontal run of a bone per unit of its rise, leaning away from the head
const HEAD_W = 230;
const TWIG_DX = 14;
const TWIG_DY = 26;

// Columns: set these to your data's column names
const CATEGORY = "Category"; // role: category
const CAUSE = "Cause"; // role: cause
const SUB_CAUSE = "Sub-cause"; // role: sub_cause

// Data: replace this block with your own records, one object per row
const data = [
  { [CATEGORY]: "Machine", [CAUSE]: "Worn extruder bearing", [SUB_CAUSE]: "Missed lubrication" },
  { [CATEGORY]: "Machine", [CAUSE]: "Die temperature drift", [SUB_CAUSE]: null },
  { [CATEGORY]: "Machine", [CAUSE]: "Cutter blade dull", [SUB_CAUSE]: "No change interval" },
  { [CATEGORY]: "Method", [CAUSE]: "Unclear setup sheet", [SUB_CAUSE]: "Outdated revision" },
  { [CATEGORY]: "Method", [CAUSE]: "Rushed changeovers", [SUB_CAUSE]: null },
  { [CATEGORY]: "Method", [CAUSE]: "No first-piece check", [SUB_CAUSE]: null },
  { [CATEGORY]: "Material", [CAUSE]: "Resin moisture too high", [SUB_CAUSE]: "Dryer undersized" },
  { [CATEGORY]: "Material", [CAUSE]: "Supplier lot variation", [SUB_CAUSE]: null },
  { [CATEGORY]: "Material", [CAUSE]: "Regrind ratio too high", [SUB_CAUSE]: null },
  { [CATEGORY]: "Man", [CAUSE]: "New night-shift staff", [SUB_CAUSE]: "Training incomplete" },
  { [CATEGORY]: "Man", [CAUSE]: "Fatigue on long shifts", [SUB_CAUSE]: null },
  { [CATEGORY]: "Man", [CAUSE]: "Skipped visual checks", [SUB_CAUSE]: null },
  { [CATEGORY]: "Measurement", [CAUSE]: "Gauge out of calibration", [SUB_CAUSE]: "Overdue certificate" },
  { [CATEGORY]: "Measurement", [CAUSE]: "Sampling too infrequent", [SUB_CAUSE]: null },
  { [CATEGORY]: "Measurement", [CAUSE]: "Vague reject criteria", [SUB_CAUSE]: null },
  { [CATEGORY]: "Environment", [CAUSE]: "Humid summer air", [SUB_CAUSE]: null },
  { [CATEGORY]: "Environment", [CAUSE]: "Floor vibration nearby", [SUB_CAUSE]: "Press next to line" },
  { [CATEGORY]: "Environment", [CAUSE]: "Dust from packing area", [SUB_CAUSE]: null },
];

// Plot: reads only data and the constants above
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 10, bottom: 10, left: 20, right: 20 };
const plotW = width - margin.left - margin.right;
const plotH = height - HEADER_H - margin.top - margin.bottom;
const textW = (s: string | null, fs: number) => (s == null ? 0 : String(s).length * fs * CHAR_W);

const categories = [...new Set(data.map((d) => d[CATEGORY]))];
const slots = Math.ceil(categories.length / 2);
const boneRise = plotH / 2 - CATEGORY_FS * 2.6;
const ribExtent = Math.max(
  ...data.map((d) => Math.max(textW(d[CAUSE], CAUSE_FS) + 20, textW(d[CAUSE], CAUSE_FS) * 0.55 + TWIG_DX + 8 + textW(d[SUB_CAUSE], SUB_FS))),
);
const headX = plotW - HEAD_W;
const spineGap = 50;
const slotW = slots > 1 ? (headX - spineGap - 20 - LEAN * boneRise - ribExtent) / (slots - 1) : 0;
const leftmostJoin = headX - spineGap - (slots - 1) * slotW;

// Every drawn stroke is one two-point line segment: the spine, one bone per category, one rib per
// cause and one twig per sub-cause. Labels are positioned at the segment ends.
const segments: { id: string; kind: string; color: string; x0: number; y0: number; x1: number; y1: number }[] = [];
const labels: { x: number; y: number; text: string; kind: string; color: string }[] = [];

segments.push({ id: "spine", kind: "spine", color: t.ink, x0: Math.min(20, leftmostJoin - 30), y0: 0, x1: headX, y1: 0 });

categories.forEach((cat, i) => {
  const color = t.palette[i % t.palette.length];
  const side = i % 2 === 0 ? 1 : -1;
  const joinX = headX - spineGap - Math.floor(i / 2) * slotW;
  const outerX = joinX - LEAN * boneRise;
  const outerY = side * boneRise;
  segments.push({ id: `bone-${i}`, kind: "bone", color, x0: outerX, y0: outerY, x1: joinX, y1: 0 });
  labels.push({ x: outerX, y: outerY + side * CATEGORY_FS * 1.3, text: cat, kind: "category", color });

  const causes = data.filter((d) => d[CATEGORY] === cat);
  causes.forEach((row, k) => {
    const rise = (boneRise * (k + 1)) / (causes.length + 1);
    const y = side * rise;
    const boneX = joinX - LEAN * rise;
    const ribLen = textW(row[CAUSE], CAUSE_FS) + 20;
    segments.push({ id: `rib-${i}-${k}`, kind: "rib", color, x0: boneX - ribLen, y0: y, x1: boneX, y1: y });
    labels.push({ x: boneX - LEAN * 22 - 8, y: y + 7, text: row[CAUSE], kind: "cause", color });
    if (row[SUB_CAUSE] != null && row[SUB_CAUSE] !== "") {
      const twigX = boneX - ribLen * 0.55;
      segments.push({ id: `twig-${i}-${k}`, kind: "twig", color, x0: twigX - TWIG_DX, y0: y - TWIG_DY, x1: twigX, y1: y });
      labels.push({ x: twigX - TWIG_DX - 6, y: y - TWIG_DY, text: row[SUB_CAUSE], kind: "sub", color });
    }
  });
});

// One shared x axis holds every segment end; each series is null except at its own two ends
const xs = [...new Set(segments.flatMap((s) => [s.x0, s.x1]))].sort((a, b) => a - b);
const xIndex = new Map(xs.map((x, i) => [x, i]));
const series = segments.map((s) => {
  const values: (number | null)[] = xs.map(() => null);
  values[xIndex.get(s.x0)!] = s.y0;
  values[xIndex.get(s.x1)!] = s.y1;
  return { id: s.id, data: values, color: s.color, connectNulls: true, showMark: false, curve: "linear" as const };
});

const STROKE = { spine: 6, bone: 4, rib: 2.4, twig: 1.6 };
const lineSx = Object.fromEntries(
  Object.entries(STROKE).map(([kind, w]) => [`& .MuiLineChart-line[data-series^="${kind}"]`, { strokeWidth: w, strokeLinecap: "round" }]),
);

const headWords = PROBLEM.split(" ");
const headLines = headWords.reduce<string[]>((acc, w) => {
  const last = acc[acc.length - 1];
  if (last != null && textW(`${last} ${w}`, HEAD_FS) < HEAD_W - 36) acc[acc.length - 1] = `${last} ${w}`;
  else acc.push(w);
  return acc;
}, []);

function FishboneLabels() {
  const xScale = useXScale();
  const yScale = useYScale();
  const headH = headLines.length * HEAD_FS * 1.3 + 40;
  const hx = xScale(headX)!;
  const hy = yScale(0)!;
  return (
    <g>
      <path
        d={`M ${hx} ${hy - headH / 2} L ${hx + HEAD_W - 40} ${hy - headH / 2} Q ${hx + HEAD_W} ${hy} ${hx + HEAD_W - 40} ${hy + headH / 2} L ${hx} ${hy + headH / 2} Z`}
        fill={t.elevatedBg}
        stroke={t.ink}
        strokeWidth={2.5}
      />
      {headLines.map((line, i) => (
        <text
          key={line}
          x={hx + (HEAD_W - 20) / 2}
          y={hy + (i - (headLines.length - 1) / 2) * HEAD_FS * 1.3 + HEAD_FS * 0.35}
          textAnchor="middle"
          fontSize={HEAD_FS}
          fontWeight={700}
          fill={t.ink}
        >
          {line}
        </text>
      ))}
      {labels.map((l, i) => {
        const x = xScale(l.x)!;
        const y = yScale(l.y)!;
        if (l.kind === "category") {
          const w = textW(l.text, CATEGORY_FS) + 26;
          return (
            <g key={`l-${i}`}>
              <rect x={x - w / 2} y={y - CATEGORY_FS * 0.85} width={w} height={CATEGORY_FS * 1.7} rx={6} fill={t.pageBg} stroke={l.color} strokeWidth={2.5} />
              <text x={x} y={y + CATEGORY_FS * 0.35} textAnchor="middle" fontSize={CATEGORY_FS} fontWeight={700} fill={t.ink}>
                {l.text}
              </text>
            </g>
          );
        }
        const sub = l.kind === "sub";
        return (
          <text
            key={`l-${i}`}
            x={x}
            y={y + (sub ? SUB_FS * 0.35 : 0)}
            textAnchor="end"
            fontSize={sub ? SUB_FS : CAUSE_FS}
            fontStyle={sub ? "italic" : "normal"}
            fill={sub ? t.inkSoft : t.ink}
          >
            {l.text}
          </text>
        );
      })}
    </g>
  );
}

export default function Chart() {
  return (
    <div style={{ width, height, display: "flex", flexDirection: "column" }}>
      <div style={{ height: HEADER_H, padding: "18px 0 0 40px", boxSizing: "border-box", fontSize: 22, fontWeight: 600, color: t.ink }}>
        {TITLE}
      </div>
      <LineChart
        width={width}
        height={height - HEADER_H}
        margin={margin}
        skipAnimation
        hideLegend
        disableAxisListener
        axisHighlight={{ x: "none", y: "none" }}
        slotProps={{ tooltip: { trigger: "none" } }}
        xAxis={[{ scaleType: "linear", data: xs, min: 0, max: plotW, position: "none" }]}
        yAxis={[{ min: -plotH / 2, max: plotH / 2, position: "none" }]}
        series={series}
        sx={lineSx}
      >
        <FishboneLabels />
      </LineChart>
    </div>
  );
}
