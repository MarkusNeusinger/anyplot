// anyplot.ai
// pie-breakout-bar: Bar of Pie Chart with the Small Slices Broken Out into a Stacked Bar
// Library: MUI X Charts | React | Node
// License: @mui/x-charts — MIT (community). Pro/Premium are out of scope.
// Quality: pending | Created: 2026-12-25
//# anyplot-orientation: landscape
import { BarChart } from "@mui/x-charts/BarChart";
import { PieChart } from "@mui/x-charts/PieChart";

const t = window.ANYPLOT_TOKENS;
const { width: W, height: H } = window.ANYPLOT_SIZE;
const MUTED = window.ANYPLOT_THEME === "dark" ? "#A8A79F" : "#6B6A63"; // Imprint muted anchor, theme-adaptive
const DARK_INK = "#1A1A17"; // label inks on coloured fills, chosen per fill by contrast
const LIGHT_INK = "#FAF8F1";

// Constants
const N_BAR = 4; // how many of the smallest categories move into the bar (ties with the last one move too)
const OTHER = "Other"; // name of the merged slice
const TITLE = "pie-breakout-bar · javascript · muix · anyplot.ai";
const TITLE_H = 96; // band for the title and the subtitle
const R = Math.round(0.37 * H); // pie radius
const PIE_CX = Math.round(0.33 * W);
const PIE_CY = Math.round(TITLE_H + (H - TITLE_H) / 2);
const BAR_X = PIE_CX + R + Math.round(0.12 * W); // near (left) side of the bar
const BAR_W = 270;
const BAR_H = Math.round(1.55 * R); // taller than the slice's corner span, shorter than the diameter
const BAR_Y = PIE_CY - BAR_H / 2;
const LABEL_FONT = 17;
const OUT_GAP = 26; // vertical spacing of labels placed right of the bar

// Columns: set these to your data's column names
const PROGRAM = "Science program"; // role: category
const HOURS = "Allocated observing time (hours)"; // role: value

// Data: replace this block with your own records, one object per row
// One semester of granted time on an invented 4-m optical telescope
const data = [
  { [PROGRAM]: "Galaxy evolution", [HOURS]: 412 },
  { [PROGRAM]: "Exoplanets", [HOURS]: 268 },
  { [PROGRAM]: "Stellar physics", [HOURS]: 155 },
  { [PROGRAM]: "Solar System", [HOURS]: 58 },
  { [PROGRAM]: "Transients", [HOURS]: 41 },
  { [PROGRAM]: "Interstellar medium", [HOURS]: 33 },
  { [PROGRAM]: "Engineering", [HOURS]: 21 },
];

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[HOURS] != null && d[HOURS] > 0).sort((a, b) => b[HOURS] - a[HOURS]);
const total = rows.reduce((s, d) => s + d[HOURS], 0);
// at least N_BAR (fewer only for tiny tables), more when the pie and its merged slice would outrun the palette
const nMove = Math.max(Math.min(N_BAR, Math.max(1, rows.length - 2)), rows.length - (t.palette.length - 1));
const cutoff = rows[rows.length - nMove][HOURS];
const pieRows = rows.filter((d) => d[HOURS] > cutoff);
const barRows = rows.filter((d) => d[HOURS] <= cutoff); // largest first = top of the bar
const merged = barRows.reduce((s, d) => s + d[HOURS], 0);
const pct = (v: number) => `${((100 * v) / total).toFixed(1)}%`;

// Merged slice centred on the direction of the bar (90° = 3 o'clock in MUI's clockwise-from-top angles)
const mergedDeg = (360 * merged) / total;
const startAngle = 90 - mergedDeg / 2;
const half = (mergedDeg / 2) * (Math.PI / 180);
const cornerX = PIE_CX + R * Math.cos(half);
const cornerUpY = PIE_CY - R * Math.sin(half);
const cornerLowY = PIE_CY + R * Math.sin(half);

// Colours: pie slices in Imprint order, the merged slice takes the next one; segments are its shades
const hex = (c: string) => [1, 3, 5].map((k) => parseInt(c.slice(k, k + 2), 16));
const mergedColor = t.palette[pieRows.length];
const mix = (c: string, f: number) =>
  "#" +
  hex(c)
    .map((v) => Math.round(f < 0 ? v * (1 + f) : v + (255 - v) * f).toString(16).padStart(2, "0"))
    .join("");
const shade = (j: number) => mix(mergedColor, barRows.length === 1 ? 0 : -0.3 + (0.72 * j) / (barRows.length - 1));
const lum = (c: string) =>
  hex(c)
    .map((v) => (v / 255 <= 0.03928 ? v / 255 / 12.92 : ((v / 255 + 0.055) / 1.055) ** 2.4))
    .reduce((s, v, k) => s + v * [0.2126, 0.7152, 0.0722][k], 0);
const inkOn = (c: string) => ((lum(c) + 0.05) / (lum(DARK_INK) + 0.05) > (lum(LIGHT_INK) + 0.05) / (lum(c) + 0.05) ? DARK_INK : LIGHT_INK);

const slices = [
  { id: "other", label: OTHER, value: merged, color: mergedColor },
  ...pieRows.map((d, i) => ({ id: `slice-${i}`, label: d[PROGRAM], value: d[HOURS], color: t.palette[i] })),
];

// Bar segments: stacked bottom-up, so the smallest row goes first; labels that do not fit move right of the bar
const segments = barRows.map((d, j) => ({ ...d, color: shade(j), h: (BAR_H * d[HOURS]) / merged }));
const fitsInside = (s) => s.h >= LABEL_FONT * 1.8 && `${s[PROGRAM]} ${pct(s[HOURS])}`.length * LABEL_FONT * 0.55 <= BAR_W - 20;
let cursor = BAR_Y;
const outside = segments
  .map((s) => {
    const mid = cursor + s.h / 2;
    cursor += s.h;
    return { ...s, mid };
  })
  .filter((s) => !fitsInside(s));
outside.forEach((s, i) => {
  s.y = i === 0 ? s.mid : Math.max(s.mid, outside[i - 1].y + OUT_GAP);
});

const inkRules = Object.fromEntries([
  ...slices.map((s, i) => [`& .MuiPieChart-arcLabel:nth-of-type(${i + 1})`, { fill: inkOn(s.color) }]),
  ...segments.map((s, j) => [`& [data-series="seg-${j}"] .MuiBarChart-label`, { fill: inkOn(s.color) }]),
]);

export default function Chart() {
  return (
    <div style={{ position: "relative", width: W, height: H }}>
      <div style={{ position: "absolute", top: 26, width: W, textAlign: "center", color: t.ink }}>
        <div style={{ fontSize: 22, fontWeight: 600 }}>{TITLE}</div>
        <div style={{ fontSize: 16, color: t.inkSoft, marginTop: 6 }}>
          {`${HOURS} by ${PROGRAM.toLowerCase()} · ${total.toLocaleString("en-US")} in total`}
        </div>
      </div>

      <div style={{ position: "absolute", left: 0, top: 0 }}>
        <PieChart
          width={BAR_X - 40}
          height={H}
          margin={0}
          skipAnimation
          hideLegend
          series={[
            {
              data: slices,
              cx: PIE_CX,
              cy: PIE_CY,
              outerRadius: R,
              startAngle,
              endAngle: startAngle + 360,
              arcLabel: (item) => `${item.label} ${pct(item.value)}`,
              arcLabelRadius: R * 0.64,
              valueFormatter: (item) => `${item.value} h · ${pct(item.value)}`,
            },
          ]}
          sx={{
            "& .MuiPieChart-arc": { stroke: t.pageBg, strokeWidth: 2 },
            "& .MuiPieChart-arcLabel": { fontSize: LABEL_FONT, fontWeight: 600 },
            ...inkRules,
          }}
        />
      </div>

      <div style={{ position: "absolute", left: BAR_X, top: BAR_Y }}>
        <BarChart
          width={BAR_W}
          height={BAR_H}
          margin={0}
          skipAnimation
          hideLegend
          xAxis={[{ scaleType: "band", data: [OTHER], position: "none", categoryGapRatio: 0 }]}
          yAxis={[{ position: "none", min: 0, max: merged }]}
          series={[...segments].reverse().map((s) => {
            const j = segments.indexOf(s);
            return {
              id: `seg-${j}`,
              stack: "breakout",
              label: s[PROGRAM],
              data: [s[HOURS]],
              color: s.color,
              valueFormatter: (v) => `${v} h · ${pct(v)}`,
              barLabel: () => (fitsInside(s) ? `${s[PROGRAM]} ${pct(s[HOURS])}` : null),
            };
          })}
          sx={{
            "& .MuiBarChart-element": { stroke: t.pageBg, strokeWidth: 2 },
            "& .MuiBarChart-label": { fontSize: LABEL_FONT, fontWeight: 600 },
            ...inkRules,
          }}
        />
      </div>

      <svg width={W} height={H} style={{ position: "absolute", left: 0, top: 0, pointerEvents: "none" }}>
        <line x1={cornerX} y1={cornerUpY} x2={BAR_X} y2={BAR_Y} stroke={MUTED} strokeWidth={1.5} />
        <line x1={cornerX} y1={cornerLowY} x2={BAR_X} y2={BAR_Y + BAR_H} stroke={MUTED} strokeWidth={1.5} />
        {outside.map((s) => (
          <g key={s[PROGRAM]}>
            <polyline
              points={`${BAR_X + BAR_W + 4},${s.mid} ${BAR_X + BAR_W + 18},${s.y} ${BAR_X + BAR_W + 26},${s.y}`}
              fill="none"
              stroke={MUTED}
              strokeWidth={1.2}
            />
            <text x={BAR_X + BAR_W + 32} y={s.y} dominantBaseline="middle" fontSize={LABEL_FONT} fill={t.ink}>
              {`${s[PROGRAM]} ${pct(s[HOURS])}`}
            </text>
          </g>
        ))}
      </svg>
    </div>
  );
}
