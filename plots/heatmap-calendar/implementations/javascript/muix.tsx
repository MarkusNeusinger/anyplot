// anyplot.ai
// heatmap-calendar: Basic Calendar Heatmap
// Library: muix 9.18.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-12
import Box from "@mui/material/Box";
import Typography from "@mui/material/Typography";
import { ChartsDataProvider } from "@mui/x-charts/ChartsDataProvider";
import { ChartsSurface } from "@mui/x-charts/ChartsSurface";
import { BarPlot } from "@mui/x-charts/BarChart";
import { ChartsXAxis } from "@mui/x-charts/ChartsXAxis";
import { ChartsYAxis } from "@mui/x-charts/ChartsYAxis";
import { ChartsTooltipContainer, useItemTooltip } from "@mui/x-charts/ChartsTooltip";

const t = window.ANYPLOT_TOKENS;

// Constants
const DAY_MS = 86400000;
const WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];
const NO_DATA_LABEL = "No data";
const TITLE = "heatmap-calendar · javascript · muix · anyplot.ai";
const SUBTITLE = "Rooms occupied at a lake hotel, closed for two weeks each November";
const TITLE_H = 84;
const LEGEND_H = 64;
const MONTH_LABEL_H = 36;
const Y_AXIS_W = 104;
const YEAR_GAP = 28;
const MARGIN = { top: 6, right: 32, bottom: 6, left: 16 };

// Columns: set these to your data's column names
const DATE = "Date"; // role: date
const OCCUPANCY = "Rooms occupied (%)"; // role: value

// Data: replace this block with your own records, one object per row
// Two years of daily occupancy at an invented lake hotel: a summer season (Jul-Aug near 95 %),
// about 45 % on winter weekdays, Fridays and Saturdays highest, and a two-week closure each November
const data = (() => {
  let s = 2024 >>> 0;
  const rng = () => {
    s = (Math.imul(s, 1664525) + 1013904223) >>> 0;
    return s / 4294967296;
  };
  const weekdayLift = [0, 0, 0, 1, 7, 9, 3]; // Mon..Sun
  const closures = [
    ["2024-11-04", "2024-11-17"],
    ["2025-11-03", "2025-11-16"],
  ];
  const rows: { [DATE]: string; [OCCUPANCY]: number | null }[] = [];
  for (let i = 0; i < 731; i += 1) {
    const day = new Date(Date.UTC(2024, 0, 1 + i));
    const iso = day.toISOString().slice(0, 10);
    const dayOfYear = (Date.UTC(day.getUTCFullYear(), day.getUTCMonth(), day.getUTCDate()) - Date.UTC(day.getUTCFullYear(), 0, 1)) / 86400000;
    const season = Math.exp(-(((dayOfYear - 213) / 58) ** 2));
    const lift = weekdayLift[(day.getUTCDay() + 6) % 7];
    const value = 44 + 51 * season + lift * (1 - 0.35 * season) + (rng() - 0.5) * 12;
    const closed = closures.some(([from, to]) => iso >= from && iso <= to);
    rows.push({ [DATE]: iso, [OCCUPANCY]: closed ? null : Math.round(Math.min(100, Math.max(35, value))) });
  }
  return rows;
})();

// Plot: reads only data and the constants above
const valueByDay = new Map<number, number>();
const dayNumbers: number[] = [];
data.forEach((d) => {
  const ms = Date.parse(d[DATE]);
  if (!Number.isFinite(ms)) return;
  dayNumbers.push(Math.floor(ms / DAY_MS));
  const v = d[OCCUPANCY];
  if (v != null && Number.isFinite(v)) valueByDay.set(Math.floor(ms / DAY_MS), v);
});
const values = [...valueByDay.values()];
const valueMin = Math.min(...values);
const valueMax = Math.max(...values);

// One calendar per year: columns are weeks starting on the Monday on or before the year's first day
const years = [...new Set(dayNumbers.map((n) => new Date(n * DAY_MS).getUTCFullYear()))].sort((a, b) => a - b);
const calendars = years.map((year) => {
  const yearDays = dayNumbers.filter((n) => new Date(n * DAY_MS).getUTCFullYear() === year).sort((a, b) => a - b);
  const first = yearDays[0];
  const firstMonday = first - ((new Date(first * DAY_MS).getUTCDay() + 6) % 7);
  const days = yearDays.map((dayNumber) => ({
    dayNumber,
    week: Math.floor((dayNumber - firstMonday) / 7),
    weekday: WEEKDAYS[(dayNumber - firstMonday) % 7],
    value: valueByDay.get(dayNumber),
    monthStart: new Date(dayNumber * DAY_MS).getUTCDate() === 1 || dayNumber === first,
  }));
  const weeks = Array.from({ length: days[days.length - 1].week + 1 }, (_, i) => i);
  return { year, days, weeks, monthStartWeeks: new Map(days.filter((d) => d.monthStart).map((d) => [d.week, d])) };
});
const columnCount = Math.max(...calendars.map((c) => c.weeks.length));

// Imprint sequential ramp (fields stops of the theme): a value's share of min..max -> colour
const rampAt = (stops: [number, string][], v: number) => {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c: string, k: number) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};

const monthFormat = new Intl.DateTimeFormat("en-US", { month: "short", timeZone: "UTC" });
const tipFormat = new Intl.DateTimeFormat("en-US", { weekday: "short", year: "numeric", month: "short", day: "numeric", timeZone: "UTC" });
const legendTicks = [40, 60, 80, 100].filter((v) => v >= valueMin && v <= valueMax);
const noDataFill = `${t.inkSoft}33`;

// One stacked series per weekday (Sun at the bottom, Mon on top): every bar is one day, height 1
const seriesOf = (cal: (typeof calendars)[number]) =>
  [...WEEKDAYS].reverse().map((wd) => {
    const byWeek = new Map(cal.days.filter((d) => d.weekday === wd).map((d) => [d.week, d]));
    return {
      id: `${cal.year}-${wd}`,
      type: "bar" as const,
      stack: "calendar",
      data: cal.weeks.map(() => 1),
      colorGetter: ({ dataIndex }: { dataIndex: number }) => {
        const d = byWeek.get(dataIndex);
        if (d === undefined) return "transparent";
        return d.value === undefined ? noDataFill : rampAt(t.seqFields, (d.value - valueMin) / (valueMax - valueMin));
      },
      valueFormatter: (_v: number | null, { dataIndex }: { dataIndex: number }) => {
        const d = byWeek.get(dataIndex);
        if (d === undefined) return "";
        return `${tipFormat.format(d.dayNumber * DAY_MS)}: ${d.value === undefined ? "no data" : `${d.value}%`}`;
      },
    };
  });

// Hover text in the theme's colours, one line per day
function DayTip() {
  const item = useItemTooltip();
  if (!item || !item.formattedValue) return null;
  return (
    <Box
      sx={{
        bgcolor: t.elevatedBg,
        color: t.ink,
        border: `1px solid ${t.grid}`,
        borderRadius: "6px",
        px: "12px",
        py: "8px",
        fontSize: 15,
        boxShadow: 3,
      }}
    >
      {item.formattedValue}
    </Box>
  );
}

export default function Chart() {
  const { width, height } = window.ANYPLOT_SIZE;
  // Tiles are square: the cell edge follows from the width, and each calendar is seven cells tall
  const cell = (width - MARGIN.left - MARGIN.right - Y_AXIS_W) / columnCount;
  const calendarH = MARGIN.top + MONTH_LABEL_H + 7 * cell + MARGIN.bottom;
  return (
    <Box sx={{ width, height, display: "flex", flexDirection: "column" }}>
      <Box sx={{ height: TITLE_H, pt: "20px", textAlign: "center", boxSizing: "border-box" }}>
        <Typography sx={{ fontSize: 22, fontWeight: 600, color: t.ink, lineHeight: 1.2 }}>{TITLE}</Typography>
        <Typography sx={{ fontSize: 15, color: t.inkSoft, mt: "6px" }}>{SUBTITLE}</Typography>
      </Box>
      <Box sx={{ flex: 1, display: "flex", flexDirection: "column", justifyContent: "center", gap: `${YEAR_GAP}px` }}>
        {calendars.map((cal) => (
          <ChartsDataProvider
            key={cal.year}
            width={width}
            height={calendarH}
            series={seriesOf(cal)}
            skipAnimation
            margin={MARGIN}
            xAxis={[
              {
                scaleType: "band",
                data: cal.weeks,
                position: "top",
                height: MONTH_LABEL_H,
                categoryGapRatio: 0,
                disableLine: true,
                disableTicks: true,
                tickLabelInterval: (w: number) => cal.monthStartWeeks.has(w),
                tickLabelStyle: { fontSize: 15, fill: t.inkSoft, textAnchor: "start" },
                valueFormatter: (w: number) => {
                  const d = cal.monthStartWeeks.get(w);
                  return d ? monthFormat.format(d.dayNumber * DAY_MS) : "";
                },
              },
            ]}
            yAxis={[
              {
                min: 0,
                max: 7,
                width: Y_AXIS_W,
                label: String(cal.year),
                labelStyle: { fontSize: 22, fontWeight: 600, fill: t.ink },
                disableLine: true,
                disableTicks: true,
                tickInterval: [0.5, 1.5, 2.5, 3.5, 4.5, 5.5, 6.5],
                tickLabelStyle: { fontSize: 15, fill: t.inkSoft },
                valueFormatter: (v: number) => [...WEEKDAYS].reverse()[Math.floor(v)],
              },
            ]}
          >
            <ChartsSurface>
              <BarPlot borderRadius={0} skipAnimation slotProps={{ bar: { stroke: t.pageBg, strokeWidth: 3 } }} />
              <ChartsXAxis />
              <ChartsYAxis />
            </ChartsSurface>
            <ChartsTooltipContainer trigger="item">
              <DayTip />
            </ChartsTooltipContainer>
          </ChartsDataProvider>
        ))}
      </Box>
      <Box
        sx={{
          height: LEGEND_H,
          display: "flex",
          alignItems: "center",
          justifyContent: "flex-end",
          gap: "16px",
          pr: "32px",
        }}
      >
        <Typography sx={{ fontSize: 15, color: t.ink }}>{OCCUPANCY}</Typography>
        <Box sx={{ position: "relative", width: 320, height: 44 }}>
          <Box sx={{ height: 16, borderRadius: "2px", background: `linear-gradient(to right, ${t.seqFields.map(([p, c]) => `${c} ${p * 100}%`).join(", ")})` }} />
          {legendTicks.map((v) => (
            <Typography
              key={v}
              sx={{
                position: "absolute",
                top: 24,
                left: `${((v - valueMin) / (valueMax - valueMin)) * 100}%`,
                transform: "translateX(-50%)",
                fontSize: 14,
                color: t.inkSoft,
                lineHeight: 1,
              }}
            >
              {v}
            </Typography>
          ))}
        </Box>
        <Box sx={{ width: 22, height: 22, ml: "20px", borderRadius: "3px", bgcolor: noDataFill, boxSizing: "border-box" }} />
        <Typography sx={{ fontSize: 15, color: t.inkSoft }}>{NO_DATA_LABEL}</Typography>
      </Box>
    </Box>
  );
}
