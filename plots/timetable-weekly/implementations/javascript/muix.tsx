// anyplot.ai
// timetable-weekly: Weekly Timetable with Event Blocks
// Library: MUI X Charts | React | Node
// License: @mui/x-charts — MIT (community). Pro/Premium are out of scope.
// Quality: pending | Created: 2026-12-22
//# anyplot-orientation: landscape
import { LineChart } from "@mui/x-charts/LineChart";
import { useXScale, useYScale } from "@mui/x-charts/hooks";
import Box from "@mui/material/Box";
import Typography from "@mui/material/Typography";

const t = window.ANYPLOT_TOKENS;

// Constants
const TITLE = "High School Week · timetable-weekly · javascript · muix · anyplot.ai";
const TITLE_H = 56;
const WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"];
const COLUMN_PAD = 0.04; // share of a day column kept free at each side
const TITLE_PX = 14;
const TIME_PX = 13;
const CHAR_W = 0.56; // average glyph width as a share of the font size
const toMinutes = (s: string) => {
  const [h, m] = s.split(":").map(Number);
  return h * 60 + m;
};
const fmtTime = (v: number) =>
  `${String(Math.floor(v / 60)).padStart(2, "0")}:${String(Math.round(v % 60)).padStart(2, "0")}`;
// Greedy word wrap into at most maxLines lines of maxChars, the last one cut with an ellipsis
const wrapWords = (text: string, maxChars: number, maxLines: number) => {
  const lines: string[] = [];
  let line = "";
  for (const word of text.split(/\s+/)) {
    const next = line ? `${line} ${word}` : word;
    if (next.length <= maxChars || !line) line = next;
    else {
      lines.push(line);
      line = word;
    }
  }
  if (line) lines.push(line);
  if (!lines.length) return lines;
  const kept = lines.slice(0, Math.max(1, maxLines));
  const last = kept.length - 1;
  if (lines.length > kept.length || kept[last].length > maxChars) {
    kept[last] = `${kept[last].slice(0, Math.max(1, maxChars - 1))}…`;
  }
  return kept;
};
// Dark or light ink, whichever contrasts more with the block's fill
const inkOn = (hex: string) => {
  const lin = (k: number) => {
    const c = parseInt(hex.slice(1 + 2 * k, 3 + 2 * k), 16) / 255;
    return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
  };
  const lum = 0.2126 * lin(0) + 0.7152 * lin(1) + 0.0722 * lin(2);
  return (lum + 0.05) / 0.05 > 1.05 / (lum + 0.05) ? "#1A1A17" : "#FFFFFF";
};

// Columns: set these to your data's column names
const DAY = "Day"; // role: day
const START = "Start"; // role: start
const END = "End"; // role: end
const TITLE_COL = "Lesson"; // role: title
const CATEGORY = "Subject area"; // role: category

// Data: replace this block with your own records, one object per row
const data = [
  { [DAY]: "Monday", [START]: "08:00", [END]: "09:30", [TITLE_COL]: "Mathematics", [CATEGORY]: "Sciences" },
  { [DAY]: "Monday", [START]: "09:45", [END]: "11:15", [TITLE_COL]: "English literature", [CATEGORY]: "Languages" },
  { [DAY]: "Monday", [START]: "11:15", [END]: "12:00", [TITLE_COL]: "History", [CATEGORY]: "Humanities" },
  { [DAY]: "Monday", [START]: "13:00", [END]: "14:30", [TITLE_COL]: "Biology", [CATEGORY]: "Sciences" },
  { [DAY]: "Monday", [START]: "14:45", [END]: "16:15", [TITLE_COL]: "Football training", [CATEGORY]: "Sport & clubs" },
  { [DAY]: "Tuesday", [START]: "08:00", [END]: "08:45", [TITLE_COL]: "French", [CATEGORY]: "Languages" },
  { [DAY]: "Tuesday", [START]: "08:45", [END]: "10:15", [TITLE_COL]: "Physics", [CATEGORY]: "Sciences" },
  { [DAY]: "Tuesday", [START]: "10:30", [END]: "12:00", [TITLE_COL]: "Geography", [CATEGORY]: "Humanities" },
  { [DAY]: "Tuesday", [START]: "13:00", [END]: "14:30", [TITLE_COL]: "Music", [CATEGORY]: "Arts" },
  { [DAY]: "Tuesday", [START]: "15:00", [END]: "16:30", [TITLE_COL]: "Robotics club", [CATEGORY]: "Sport & clubs" },
  { [DAY]: "Tuesday", [START]: "15:30", [END]: "17:00", [TITLE_COL]: "Choir rehearsal", [CATEGORY]: "Arts" },
  { [DAY]: "Wednesday", [START]: "08:00", [END]: "09:30", [TITLE_COL]: "Chemistry", [CATEGORY]: "Sciences" },
  { [DAY]: "Wednesday", [START]: "09:45", [END]: "10:30", [TITLE_COL]: "Spanish", [CATEGORY]: "Languages" },
  { [DAY]: "Wednesday", [START]: "10:30", [END]: "12:00", [TITLE_COL]: "Swimming", [CATEGORY]: "Sport & clubs" },
  { [DAY]: "Wednesday", [START]: "13:00", [END]: "13:45", [TITLE_COL]: "Economics", [CATEGORY]: "Humanities" },
  { [DAY]: "Wednesday", [START]: "13:00", [END]: "14:30", [TITLE_COL]: "Drama workshop", [CATEGORY]: "Arts" },
  { [DAY]: "Wednesday", [START]: "14:45", [END]: "15:30", [TITLE_COL]: "Debate club", [CATEGORY]: "Humanities" },
  { [DAY]: "Thursday", [START]: "08:00", [END]: "09:30", [TITLE_COL]: "Mathematics", [CATEGORY]: "Sciences" },
  { [DAY]: "Thursday", [START]: "09:45", [END]: "11:15", [TITLE_COL]: "Chemistry lab", [CATEGORY]: "Sciences" },
  { [DAY]: "Thursday", [START]: "10:15", [END]: "11:45", [TITLE_COL]: "Art studio", [CATEGORY]: "Arts" },
  { [DAY]: "Thursday", [START]: "10:30", [END]: "11:15", [TITLE_COL]: "German", [CATEGORY]: "Languages" },
  { [DAY]: "Thursday", [START]: "13:00", [END]: "14:30", [TITLE_COL]: "English literature", [CATEGORY]: "Languages" },
  { [DAY]: "Thursday", [START]: "14:45", [END]: "16:15", [TITLE_COL]: "Basketball", [CATEGORY]: "Sport & clubs" },
  { [DAY]: "Friday", [START]: "08:00", [END]: "09:30", [TITLE_COL]: "Physics", [CATEGORY]: "Sciences" },
  { [DAY]: "Friday", [START]: "09:45", [END]: "10:30", [TITLE_COL]: "French", [CATEGORY]: "Languages" },
  { [DAY]: "Friday", [START]: "10:45", [END]: "12:15", [TITLE_COL]: "History", [CATEGORY]: "Humanities" },
  { [DAY]: "Friday", [START]: "13:00", [END]: "14:30", [TITLE_COL]: "Photography club", [CATEGORY]: "Arts" },
  { [DAY]: "Friday", [START]: "13:30", [END]: "15:00", [TITLE_COL]: "Science fair prep", [CATEGORY]: "Sciences" },
];

// Plot: reads only data and the constants above
const rows = data
  .filter((d) => d[DAY] != null && d[START] != null && d[END] != null)
  .map((d) => ({ ...d, s: toMinutes(String(d[START])), e: toMinutes(String(d[END])) }))
  .filter((d) => Number.isFinite(d.s) && Number.isFinite(d.e) && d.e > d.s);

// Days in calendar order where the name is a weekday, otherwise in order of appearance
const seen = [...new Set(rows.map((d) => String(d[DAY])))];
const rank = (day: string) => {
  const i = WEEKDAYS.indexOf(day);
  return i >= 0 ? i : WEEKDAYS.length + seen.indexOf(day);
};
const days = [...seen].sort((a, b) => rank(a) - rank(b));
const categories = [...new Set(rows.map((d) => String(d[CATEGORY] ?? "")))];
const colorOf = new Map(categories.map((c, i) => [c, t.palette[i % t.palette.length]]));

// Side-by-side lanes: events that overlap in time form a cluster that shares the column
const blocks = days.flatMap((day, di) => {
  const evs = rows.filter((d) => String(d[DAY]) === day).sort((a, b) => a.s - b.s || a.e - b.e);
  const out: { row: (typeof rows)[number]; x0: number; x1: number }[] = [];
  let i = 0;
  while (i < evs.length) {
    const cluster = [evs[i]];
    let clusterEnd = evs[i].e;
    while (i + cluster.length < evs.length && evs[i + cluster.length].s < clusterEnd) {
      clusterEnd = Math.max(clusterEnd, evs[i + cluster.length].e);
      cluster.push(evs[i + cluster.length]);
    }
    const laneEnds: number[] = [];
    const lanes = cluster.map((ev) => {
      const lane = laneEnds.findIndex((end) => end <= ev.s);
      if (lane >= 0) {
        laneEnds[lane] = ev.e;
        return lane;
      }
      laneEnds.push(ev.e);
      return laneEnds.length - 1;
    });
    const w = (1 - 2 * COLUMN_PAD) / laneEnds.length;
    cluster.forEach((ev, k) => {
      const x0 = di + COLUMN_PAD + lanes[k] * w;
      out.push({ row: ev, x0, x1: x0 + w });
    });
    i += cluster.length;
  }
  return out;
});

const xs = [...new Set(blocks.flatMap((b) => [b.x0, b.x1]))].sort((a, b) => a - b);
const yMin = Math.floor(Math.min(...rows.map((d) => d.s)) / 60) * 60;
const yMax = Math.ceil(Math.max(...rows.map((d) => d.e)) / 60) * 60;
const hours = Array.from({ length: (yMax - yMin) / 60 + 1 }, (_, i) => yMin + i * 60);
const firstOfCategory = new Set(categories.map((c) => blocks.findIndex((b) => String(b.row[CATEGORY] ?? "") === c)));

// Each event is an area series: its line at the end time, its baseline at the start time
const series = blocks.map((b, i) => {
  const cat = String(b.row[CATEGORY] ?? "");
  const range = `${fmtTime(b.row.s)}–${fmtTime(b.row.e)}`;
  return {
    id: `event-${i}`,
    data: xs.map((x) => (x >= b.x0 && x <= b.x1 ? b.row.e : null)),
    baseline: b.row.s,
    area: true,
    curve: "linear" as const,
    connectNulls: false,
    color: colorOf.get(cat),
    labelMarkType: "square" as const,
    label: (location: "tooltip" | "legend") =>
      location === "legend" ? (firstOfCategory.has(i) ? cat : undefined) : `${b.row[TITLE_COL] ?? ""} (${cat})`,
    valueFormatter: () => `${b.row[DAY]} ${range}`,
  };
});

// Title and time range inside each block, wrapped to its width and height
function BlockLabels() {
  const xScale = useXScale();
  const yScale = useYScale();
  return (
    <g pointerEvents="none">
      {blocks.map((b, i) => {
        const left = xScale(b.x0) as number;
        const w = (xScale(b.x1) as number) - left;
        const top = yScale(b.row.s) as number;
        const h = (yScale(b.row.e) as number) - top;
        const ink = inkOn(colorOf.get(String(b.row[CATEGORY] ?? "")) ?? t.palette[0]);
        const titleLines = Math.floor((h - 10) / (TITLE_PX + 3));
        if (titleLines < 1) return null;
        const showTime = h >= TITLE_PX + TIME_PX + 18;
        const lines = wrapWords(
          String(b.row[TITLE_COL] ?? ""),
          Math.floor((w - 12) / (TITLE_PX * CHAR_W)),
          showTime ? Math.min(2, Math.floor((h - TIME_PX - 14) / (TITLE_PX + 3))) : 1,
        );
        return (
          <text key={`label-${i}`} x={left + 7} y={top + 6} fill={ink} fontFamily="inherit">
            {lines.map((line, k) => (
              <tspan key={k} x={left + 7} dy={k === 0 ? TITLE_PX : TITLE_PX + 3} fontSize={TITLE_PX} fontWeight={600}>
                {line}
              </tspan>
            ))}
            {showTime && (
              <tspan x={left + 7} dy={TIME_PX + 5} fontSize={TIME_PX} opacity={0.9}>
                {`${fmtTime(b.row.s)}–${fmtTime(b.row.e)}`}
              </tspan>
            )}
          </text>
        );
      })}
    </g>
  );
}

export default function Chart() {
  const { width, height } = window.ANYPLOT_SIZE;
  return (
    <Box sx={{ width, height, bgcolor: t.pageBg, display: "flex", flexDirection: "column" }}>
      <Box sx={{ height: TITLE_H, px: "32px", pt: "20px", boxSizing: "border-box" }}>
        <Typography sx={{ color: t.ink, fontSize: "22px", fontWeight: 600, lineHeight: 1.2 }}>{TITLE}</Typography>
      </Box>
      <LineChart
        width={width}
        height={height - TITLE_H - 44}
        skipAnimation
        margin={{ left: 24, right: 32, top: 8, bottom: 20 }}
        series={series}
        grid={{ horizontal: true, vertical: true }}
        axisHighlight={{ x: "none", y: "none" }}
        xAxis={[
          {
            id: "lanes",
            data: xs,
            scaleType: "linear",
            min: 0,
            max: days.length,
            position: "none",
            tickInterval: days.map((_, i) => i).concat(days.length),
          },
          {
            id: "days",
            scaleType: "band",
            data: days,
            position: "top",
            height: 40,
            disableLine: true,
            disableTicks: true,
            tickLabelStyle: { fontSize: 17, fontWeight: 700, fill: t.ink },
          },
        ]}
        yAxis={[
          {
            min: yMin,
            max: yMax,
            reverse: true,
            tickInterval: hours,
            valueFormatter: (v: number) => fmtTime(v),
            label: "Time of day",
            width: 88,
            labelStyle: { fontSize: 16, fill: t.ink },
            tickLabelStyle: { fontSize: 15, fill: t.inkSoft },
          },
        ]}
        slotProps={{
          legend: {
            direction: "horizontal",
            position: { vertical: "bottom", horizontal: "center" },
            sx: { fontSize: 16, color: t.ink, gap: "28px" },
          },
          tooltip: { trigger: "item" },
        }}
        sx={{
          "& .MuiLineChart-line": { display: "none" },
          // MUI X brightens areas by default; keep the exact Imprint hue the legend shows
          "& .MuiLineChart-area": { filter: "none", stroke: t.pageBg, strokeWidth: 2 },
          "& .MuiChartsGrid-line": { stroke: t.grid, strokeWidth: 1 },
          "& .MuiChartsGrid-verticalLine": { stroke: t.inkSoft, strokeOpacity: 0.35 },
        }}
      >
        <BlockLabels />
      </LineChart>
    </Box>
  );
}
