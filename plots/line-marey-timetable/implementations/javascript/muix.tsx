// anyplot.ai
// line-marey-timetable: Marey Train Schedule (Time-Distance Diagram)
// Library: MUI X Charts | React | Node
// License: @mui/x-charts — MIT (community). Pro/Premium are out of scope.
// Quality: pending | Created: 2026-12-23
//# anyplot-orientation: landscape
import Box from "@mui/material/Box";
import Typography from "@mui/material/Typography";
import { LineChart } from "@mui/x-charts/LineChart";

const t = window.ANYPLOT_TOKENS;
const SIZE = window.ANYPLOT_SIZE;

// Constants
const TITLE = "Observatory Line · line-marey-timetable · javascript · muix · anyplot.ai";
const TITLE_SIZE = Math.round(22 * Math.min(1, 67 / TITLE.length));
const HOUR = 60 * 60 * 1000;
const clock = (ms: number) => new Date(ms).toISOString().slice(11, 16);

// Columns: set these to your data's column names
const TRIP = "Trip";  // role: trip_id
const STATION = "Station";  // role: station
const DISTANCE = "Distance along line (km)";  // role: distance_km
const TIME = "Time of day";  // role: time
const DIRECTION = "Direction";  // role: direction

// Data: replace this block with your own records, one object per arrival or departure
const data = (() => {
  // An invented mountain line from the harbour up to an observatory; two tracks, passing loops at every station
  const stations: [string, number][] = [
    ["Harborview Central", 0], ["Meridian", 3.8], ["Equinox Park", 8.9], ["Parallax", 12.4],
    ["Aurora Junction", 19.6], ["Nova Heights", 24.1], ["Comet Ridge", 33.5], ["Perihelion", 38.0],
    ["Zenith Valley", 46.7], ["Telescope Hill", 52.3], ["Observatory Summit", 61.0],
  ];
  const expressStops = new Set(["Harborview Central", "Aurora Junction", "Zenith Valley", "Observatory Summit"]);
  const services = [
    { dir: "Outbound to Observatory Summit", order: stations, locals: [330, 360, 390, 420, 450, 480, 510, 540, 570], expresses: [372, 432, 492, 552, 612], prefix: 1 },
    { dir: "Inbound to Harborview Central", order: [...stations].reverse(), locals: [345, 375, 405, 435, 465, 495, 525, 555, 585], expresses: [395, 455, 515, 575, 635], prefix: 2 },
  ];
  const rows: Record<string, string | number>[] = [];
  const add = (trip: string, i: number, order: [string, number][], minute: number, dir: string) =>
    rows.push({
      [TRIP]: trip,
      [STATION]: order[i][0],
      [DISTANCE]: order[i][1],
      [TIME]: new Date(Date.UTC(2026, 2, 2, 0, minute)).toISOString(),
      [DIRECTION]: dir,
    });

  for (const { dir, order, locals, expresses, prefix } of services) {
    const run = (i: number, speed: number) => Math.max(1, Math.round(Math.abs(order[i + 1][1] - order[i][1]) / speed));
    // Expresses run first at 90 km/h with 1-minute stops at two stations; arrive/leave hold their times at every station
    const passes = expresses.map((start, k) => {
      const trip = `X${prefix}${String(k + 1).padStart(2, "0")}`;
      const arrive: number[] = [];
      const leave: number[] = [];
      let now = start;
      order.forEach(([name], i) => {
        const stops = expressStops.has(name) && i > 0 && i < order.length - 1;
        arrive.push(now);
        if (i > 0) add(trip, i, order, now, dir);
        if (stops) now += 1;
        if (i === 0 || stops) add(trip, i, order, now, dir);
        leave.push(now);
        if (i < order.length - 1) now += run(i, 1.5);
      });
      return { arrive, leave };
    });
    // Stopping trains run at 60 km/h with 1-minute stops and wait at a station until an express has passed
    locals.forEach((start, k) => {
      const trip = `T${prefix}${String(k + 1).padStart(2, "0")}`;
      let now = start;
      order.forEach((_, i) => {
        if (i > 0) add(trip, i, order, now, dir);
        if (i === order.length - 1) return;
        let depart = i === 0 ? now : now + 1;
        let held = true;
        while (held) {
          held = false;
          for (const { arrive, leave } of passes) {
            if (leave[i] >= depart && arrive[i + 1] <= depart + run(i, 1.0)) {
              depart = leave[i] + 2;
              held = true;
            }
          }
        }
        add(trip, i, order, depart, dir);
        now = depart + run(i, 1.0);
      });
    });
  }
  return rows;
})();

// Plot: reads only data and the constants above
const rows = data.filter(
  (d) => d[TRIP] != null && d[DISTANCE] != null && d[TIME] != null && Number.isFinite(new Date(d[TIME]).getTime()),
);
const trips = [...new Set(rows.map((d) => d[TRIP]))];
const directions = [...new Set(rows.map((d) => d[DIRECTION]))];
const stamps = [...new Set(rows.map((d) => new Date(d[TIME]).getTime()))].sort((a, b) => a - b);
const stationAt = new Map(rows.map((d) => [Number(d[DISTANCE]), String(d[STATION])]));
const stationTicks = [...stationAt.keys()].sort((a, b) => a - b);
// hourly grid; a longer table steps by whole hours so at most about 12 labels remain
const firstHour = Math.floor(stamps[0] / HOUR) * HOUR;
const lastHour = Math.ceil(stamps[stamps.length - 1] / HOUR) * HOUR;
const tickStep = Math.max(1, Math.ceil((lastHour - firstHour) / HOUR / 12)) * HOUR;
const hourTicks = Array.from({ length: Math.floor((lastHour - firstHour) / tickStep) + 1 }, (_, i) => new Date(firstHour + tickStep * i));
const legendShown = new Set();

const series = trips.map((trip) => {
  const stops = rows.filter((d) => d[TRIP] === trip);
  const dir = stops[0][DIRECTION];
  const at = new Map(stops.map((d) => [new Date(d[TIME]).getTime(), Number(d[DISTANCE])]));
  const namedInLegend = !legendShown.has(dir);
  legendShown.add(dir);
  return {
    id: String(trip),
    data: stamps.map((s) => at.get(s) ?? null),
    connectNulls: true,
    curve: "linear" as const,
    showMark: false,
    color: t.palette[directions.indexOf(dir)],
    label: (location: string) => (location === "legend" ? (namedInLegend ? String(dir) : undefined) : `${trip} · ${dir}`),
    valueFormatter: (v: number | null) => (v == null ? null : `${stationAt.get(v) ?? ""} (${v} km)`),
  };
});

export default function Chart() {
  return (
    <Box sx={{ width: SIZE.width, height: SIZE.height, display: "flex", flexDirection: "column" }}>
      <Typography sx={{ fontSize: TITLE_SIZE, fontWeight: 600, color: t.ink, textAlign: "center", pt: 2 }}>
        {TITLE}
      </Typography>
      <LineChart
        width={SIZE.width}
        height={SIZE.height - TITLE_SIZE - 96}
        skipAnimation
        series={series}
        grid={{ horizontal: true, vertical: true }}
        margin={{ top: 16, right: 48, bottom: 8, left: 16 }}
        xAxis={[
          {
            scaleType: "utc",
            data: stamps.map((s) => new Date(s)),
            min: new Date(firstHour),
            max: new Date(lastHour),
            tickInterval: hourTicks,
            valueFormatter: (v: Date) => clock(v.getTime()),
            label: TIME,
            height: 60,
            disableTicks: true,
            tickLabelStyle: { fontSize: 15, fill: t.inkSoft },
            labelStyle: { fontSize: 17, fill: t.ink },
          },
        ]}
        yAxis={[
          {
            min: stationTicks[0],
            max: stationTicks[stationTicks.length - 1],
            tickInterval: stationTicks,
            valueFormatter: (v: number) => stationAt.get(v) ?? "",
            label: DISTANCE,
            width: 210,
            disableTicks: true,
            tickLabelStyle: { fontSize: 15, fill: t.inkSoft },
            labelStyle: { fontSize: 17, fill: t.ink },
          },
        ]}
        slotProps={{
          legend: { direction: "horizontal", position: { vertical: "top", horizontal: "center" }, sx: { fontSize: 16, color: t.inkSoft } },
        }}
        sx={{
          "& .MuiChartsGrid-line": { stroke: t.grid, strokeWidth: 1 },
          "& .MuiLineChart-line": { strokeWidth: 2.2 },
          "& .MuiChartsAxis-line": { stroke: t.inkSoft },
        }}
      />
    </Box>
  );
}
