// anyplot.ai
// heatmap-calendar: Basic Calendar Heatmap
// Library: muix 9.18.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-12
import Box from "@mui/material/Box";
import Typography from "@mui/material/Typography";
import { ChartsDataProvider } from "@mui/x-charts/ChartsDataProvider";
import { ContinuousColorLegend } from "@mui/x-charts/ChartsLegend";
import { ChartsSurface } from "@mui/x-charts/ChartsSurface";
import { ChartsWrapper } from "@mui/x-charts/ChartsWrapper";
import { BarPlot } from "@mui/x-charts/BarChart";
import { ChartsXAxis } from "@mui/x-charts/ChartsXAxis";
import { ChartsYAxis } from "@mui/x-charts/ChartsYAxis";

const t = window.ANYPLOT_TOKENS;

// Constants
const DAY_MS = 86400000;
const WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];
const NO_DATA_LABEL = "No data";
const TITLE = "heatmap-calendar · javascript · muix · anyplot.ai";
const TITLE_H = 84;
const LEGEND_H = 64;
const MONTH_LABEL_H = 40;
const Y_AXIS_W = 56;

// Columns: set these to your data's column names
const DATE = "Date"; // role: date
const COMMITS = "Commits per day"; // role: value

// Data: replace this block with your own records, one object per row
// One year of daily commit counts for a developer (GitHub-style): busier weekdays, a release-day
// spike every 37 days, and a 9-day trip in August with no rows at all
const data = (() => {
  let s = 42 >>> 0;
  const rng = () => {
    s = (Math.imul(s, 1664525) + 1013904223) >>> 0;
    return s / 4294967296;
  };
  const rows: { [DATE]: string; [COMMITS]: number }[] = [];
  for (let i = 0; i < 365; i += 1) {
    const day = new Date(Date.UTC(2023, 0, 1 + i));
    if (i >= 215 && i < 224) continue;
    const weekend = day.getUTCDay() === 0 || day.getUTCDay() === 6;
    let commits = weekend ? 1 + rng() * 3 : 3 + rng() * 7;
    if (i % 37 === 17) commits += 4 + rng() * 4;
    rows.push({ [DATE]: day.toISOString().slice(0, 10), [COMMITS]: Math.round(commits) });
  }
  return rows;
})();

// Plot: reads only data and the constants above
const valueByDay = new Map<number, number>();
data.forEach((d) => {
  const ms = Date.parse(d[DATE]);
  if (Number.isFinite(ms) && Number.isFinite(d[COMMITS])) valueByDay.set(Math.floor(ms / DAY_MS), d[COMMITS]);
});
const dayNumbers = [...valueByDay.keys()].sort((a, b) => a - b);
const firstDay = dayNumbers[0];
const lastDay = dayNumbers[dayNumbers.length - 1];

// Calendar grid: one column per week starting on the Monday on or before the first day, one row per weekday
const firstMonday = firstDay - ((new Date(firstDay * DAY_MS).getUTCDay() + 6) % 7);
const days = Array.from({ length: lastDay - firstDay + 1 }, (_, i) => {
  const dayNumber = firstDay + i;
  const date = new Date(dayNumber * DAY_MS);
  return {
    dayNumber,
    week: Math.floor((dayNumber - firstMonday) / 7),
    weekday: WEEKDAYS[(dayNumber - firstMonday) % 7],
    value: valueByDay.get(dayNumber),
    monthStart: date.getUTCDate() === 1 || i === 0,
    newYear: date.getUTCMonth() === 0 || i === 0,
  };
});
const weeks = Array.from({ length: days[days.length - 1].week + 1 }, (_, i) => i);
const values = [...valueByDay.values()];
const valueMin = Math.min(...values);
const valueMax = Math.max(...values);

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
const yearFormat = new Intl.DateTimeFormat("en-US", { year: "numeric", timeZone: "UTC" });
const fullDateFormat = new Intl.DateTimeFormat("en-US", { year: "numeric", month: "short", day: "numeric", timeZone: "UTC" });
const monthStartWeeks = new Map(days.filter((d) => d.monthStart).map((d) => [d.week, d]));
const legendTicks = [1, 5, 10, 15, valueMax].filter((v, i, a) => v >= valueMin && v <= valueMax && a.indexOf(v) === i);
const noDataFill = `${t.inkSoft}33`;
// One stacked series per weekday (Sun at the bottom, Mon on top): every bar is one day, height 1
const weekdaySeries = [...WEEKDAYS].reverse().map((wd) => {
  const byWeek = new Map(days.filter((d) => d.weekday === wd).map((d) => [d.week, d]));
  return {
    id: wd,
    type: "bar" as const,
    stack: "calendar",
    label: wd,
    data: weeks.map((w) => (byWeek.has(w) ? 1 : null)),
    colorGetter: ({ dataIndex }: { dataIndex: number }) => {
      const d = byWeek.get(dataIndex);
      return d === undefined || d.value === undefined ? noDataFill : rampAt(t.seqFields, (d.value - valueMin) / (valueMax - valueMin));
    },
    valueFormatter: (_v: number | null, { dataIndex }: { dataIndex: number }) => {
      const d = byWeek.get(dataIndex);
      return d === undefined || d.value === undefined ? NO_DATA_LABEL : `${d.value} ${COMMITS}`;
    },
  };
});
const missingDays = days.filter((d) => d.value === undefined).length;
const subtitle = `${fullDateFormat.format(firstDay * DAY_MS)} – ${fullDateFormat.format(lastDay * DAY_MS)} · ${values.length} days with data, ${missingDays} without (shaded cells) · ${values.reduce((a, b) => a + b, 0)} in total`;

export default function Chart() {
  const { width, height } = window.ANYPLOT_SIZE;
  // The grid takes all the height left under the header and above the legend, so no band of the canvas stays empty
  const chartH = height - TITLE_H - LEGEND_H;
  return (
    <Box sx={{ width, height, display: "flex", flexDirection: "column" }}>
      <Box sx={{ height: TITLE_H, pt: "20px", textAlign: "center", boxSizing: "border-box" }}>
        <Typography sx={{ fontSize: 22, fontWeight: 600, color: t.ink, lineHeight: 1.2 }}>{TITLE}</Typography>
        <Typography sx={{ fontSize: 15, color: t.inkSoft, mt: "6px" }}>{subtitle}</Typography>
      </Box>
      <Box sx={{ flex: 1 }}>
        <ChartsDataProvider
          width={width}
          height={chartH}
          series={weekdaySeries}
          skipAnimation
          margin={{ top: 8, right: 32, bottom: 8, left: 16 }}
          xAxis={[
            {
              scaleType: "band",
              data: weeks,
              position: "top",
              height: MONTH_LABEL_H,
              categoryGapRatio: 0,
              disableLine: true,
              disableTicks: true,
              tickLabelInterval: (w: number) => monthStartWeeks.has(w),
              tickLabelStyle: { fontSize: 15, fill: t.inkSoft, textAnchor: "start" },
              valueFormatter: (w: number) => {
                const d = monthStartWeeks.get(w);
                if (!d) return "";
                const ms = d.dayNumber * DAY_MS;
                return d.newYear ? `${monthFormat.format(ms)} ${yearFormat.format(ms)}` : monthFormat.format(ms);
              },
            },
          ]}
          yAxis={[
            {
              min: 0,
              max: 7,
              width: Y_AXIS_W,
              disableLine: true,
              disableTicks: true,
              tickInterval: [0.5, 1.5, 2.5, 3.5, 4.5, 5.5, 6.5],
              tickLabelStyle: { fontSize: 15, fill: t.inkSoft },
              valueFormatter: (v: number) => [...WEEKDAYS].reverse()[Math.floor(v)],
            },
          ]}
          zAxis={[{ colorMap: { type: "continuous", min: valueMin, max: valueMax, color: (v: number) => rampAt(t.seqFields, v) } }]}
        >
          <ChartsWrapper
            legendPosition={{ vertical: "bottom", horizontal: "end" }}
            legendDirection="horizontal"
            sx={{ width, height: chartH + LEGEND_H }}
          >
            <Box
              sx={{
                gridArea: "legend",
                height: LEGEND_H,
                display: "flex",
                alignItems: "center",
                justifyContent: "flex-end",
                gap: "16px",
                pr: "32px",
              }}
            >
              <Typography sx={{ fontSize: 15, color: t.ink }}>{COMMITS}</Typography>
              <Box sx={{ position: "relative", width: 320, height: 44 }}>
                <ContinuousColorLegend
                  direction="horizontal"
                  thickness={16}
                  minLabel=""
                  maxLabel=""
                  sx={{ width: 320, color: t.inkSoft }}
                />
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
              <Box
                sx={{
                  width: 22,
                  height: 22,
                  ml: "20px",
                  borderRadius: "3px",
                  bgcolor: noDataFill,
                  boxSizing: "border-box",
                }}
              />
              <Typography sx={{ fontSize: 15, color: t.inkSoft }}>{NO_DATA_LABEL}</Typography>
            </Box>
            <ChartsSurface>
              <BarPlot
                borderRadius={0}
                skipAnimation
                slotProps={{ bar: { stroke: t.pageBg, strokeWidth: 6 } }}
              />
              <ChartsXAxis />
              <ChartsYAxis />
            </ChartsSurface>
          </ChartsWrapper>
        </ChartsDataProvider>
      </Box>
    </Box>
  );
}
