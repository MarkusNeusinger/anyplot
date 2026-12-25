// anyplot.ai
// area-daylight-twilight: Daylight and Twilight Chart over the Year
// Library: muix 9.18.1 | JavaScript 22.24.0
// Quality: pending | Updated: 2026-12-24
//# anyplot-orientation: landscape
import { LineChart } from "@mui/x-charts/LineChart";
import { ChartsReferenceLine } from "@mui/x-charts/ChartsReferenceLine";
import Box from "@mui/material/Box";
import Typography from "@mui/material/Typography";

const t = window.ANYPLOT_TOKENS;

const rampAt = (stops: [number, string][], v: number) => {
  // a missing value draws nothing, never the low end; "transparent", because a canvas ignores "none" and keeps the last fill
  if (!Number.isFinite(v)) return "transparent";
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c: string, k: number) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};

// Constants
const DAY_HOURS = 24; // the y-axis spans one full day, 00:00 to 24:00

// Columns: set these to your data's column names
const DATE = "Date"; // role: date
const ASTRONOMICAL_DAWN = "Astronomical dawn"; // role: astronomical_dawn
const NAUTICAL_DAWN = "Nautical dawn"; // role: nautical_dawn
const CIVIL_DAWN = "Civil dawn"; // role: civil_dawn
const SUNRISE = "Sunrise"; // role: sunrise
const SUNSET = "Sunset"; // role: sunset
const CIVIL_DUSK = "Civil dusk"; // role: civil_dusk
const NAUTICAL_DUSK = "Nautical dusk"; // role: nautical_dusk
const ASTRONOMICAL_DUSK = "Astronomical dusk"; // role: astronomical_dusk

// Data: replace this block with your own records, one object per row (times as "HH:MM" local clock time, null when the event does not occur)
// Åre, Sweden (63.40 N, 13.08 E), 2025, computed with the NOAA solar position formulas
const data = (() => {
  const lat = 63.4;
  const lon = 13.08;
  const rad = Math.PI / 180;
  const clock = new Intl.DateTimeFormat("en-GB", { timeZone: "Europe/Stockholm", hour: "2-digit", minute: "2-digit", hourCycle: "h23" });
  const sunAt = (ms: number) => {
    const T = (ms / 86400000 + 2440587.5 - 2451545) / 36525;
    const L0 = (280.46646 + T * (36000.76983 + 0.0003032 * T)) % 360;
    const M = 357.52911 + T * (35999.05029 - 0.0001537 * T);
    const e = 0.016708634 - T * (0.000042037 + 0.0000001267 * T);
    const C = Math.sin(M * rad) * (1.914602 - T * (0.004817 + 0.000014 * T)) + Math.sin(2 * M * rad) * (0.019993 - 0.000101 * T) + Math.sin(3 * M * rad) * 0.000289;
    const om = 125.04 - 1934.136 * T;
    const lam = L0 + C - 0.00569 - 0.00478 * Math.sin(om * rad);
    const eps = 23 + (26 + (21.448 - T * (46.815 + T * (0.00059 - T * 0.001813))) / 60) / 60 + 0.00256 * Math.cos(om * rad);
    const y = Math.tan((eps / 2) * rad) ** 2;
    const eot = (4 / rad) * (y * Math.sin(2 * L0 * rad) - 2 * e * Math.sin(M * rad) + 4 * e * y * Math.sin(M * rad) * Math.cos(2 * L0 * rad) - 0.5 * y * y * Math.sin(4 * L0 * rad) - 1.25 * e * e * Math.sin(2 * M * rad));
    return { dec: Math.asin(Math.sin(eps * rad) * Math.sin(lam * rad)), eot };
  };
  // clock time when the sun's centre crosses altitude h (degrees), morning sign -1, evening +1
  const event = (day: number, h: number, sign: number) => {
    let ms = day + 43200000;
    for (let k = 0; k < 2; k++) {
      const { dec, eot } = sunAt(ms);
      const c = (Math.sin(h * rad) - Math.sin(lat * rad) * Math.sin(dec)) / (Math.cos(lat * rad) * Math.cos(dec));
      if (Math.abs(c) > 1) return null;
      ms = day + (720 - 4 * lon - eot + (sign * 4 * Math.acos(c)) / rad) * 60000;
    }
    return clock.format(new Date(Math.round(ms / 60000) * 60000));
  };
  return Array.from({ length: 365 }, (_, i) => {
    const day = Date.UTC(2025, 0, 1 + i);
    return {
      [DATE]: new Date(day).toISOString().slice(0, 10),
      [ASTRONOMICAL_DAWN]: event(day, -18, -1),
      [NAUTICAL_DAWN]: event(day, -12, -1),
      [CIVIL_DAWN]: event(day, -6, -1),
      [SUNRISE]: event(day, -0.833, -1),
      [SUNSET]: event(day, -0.833, 1),
      [CIVIL_DUSK]: event(day, -6, 1),
      [NAUTICAL_DUSK]: event(day, -12, 1),
      [ASTRONOMICAL_DUSK]: event(day, -18, 1),
    };
  });
})();

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[DATE] != null);
const dates = rows.map((d) => new Date(d[DATE]));
// "HH:MM" (or "HH:MM:SS") to decimal hours; anything that is not a clock time counts as an absent event
const hours = (s: string | null) => {
  const m = /^(\d{1,2}):(\d{2})/.exec(String(s ?? ""));
  return m ? Number(m[1]) + Number(m[2]) / 60 : null;
};
const hhmm = (h: number) => `${String(Math.floor(h + 1 / 120) % 24).padStart(2, "0")}:${String(Math.round((h % 1) * 60) % 60).padStart(2, "0")}`;

// Twilight levels from the deepest to daylight; each spans the hours the sun stands above its depth
const LEVELS = [
  { name: "Astronomical twilight (sun 12–18° below)", dawn: ASTRONOMICAL_DAWN, dusk: ASTRONOMICAL_DUSK },
  { name: "Nautical twilight (6–12° below)", dawn: NAUTICAL_DAWN, dusk: NAUTICAL_DUSK },
  { name: "Civil twilight (0–6° below)", dawn: CIVIL_DAWN, dusk: CIVIL_DUSK },
  { name: "Daylight", dawn: SUNRISE, dusk: SUNSET },
];
const intervals = rows.map((d) => {
  const raw = LEVELS.map((lv) => [hours(d[lv.dawn]), hours(d[lv.dusk])]);
  return raw.map(([dawn, dusk], k) => {
    if (dawn == null && dusk == null) {
      // no crossing: the sun stays above this depth when a shallower level is crossed, else below it
      const above = raw.slice(k + 1).some(([a, b]) => a != null || b != null);
      return above ? [0, DAY_HOURS] : [0, 0];
    }
    const start = dawn ?? 0;
    const end = dusk == null ? DAY_HOURS : dusk < DAY_HOURS / 2 ? dusk + DAY_HOURS : dusk; // a dusk before noon fell after midnight
    return [start, end];
  });
}).map((iv, i, all) =>
  // a dawn after a date that the band filled has no dusk before it, so the band still fills this date from 00:00
  iv.map(([start, end], k) => (i > 0 && all[i - 1][k][0] === 0 && all[i - 1][k][1] === DAY_HOURS ? [0, end] : [start, end])),
);

// Band colours: ordered steps of the Imprint fields ramp, night at its dark end and daylight at its light end
const lum = (c: string) => [1, 3, 5].reduce((s, k, j) => s + [0.2126, 0.7152, 0.0722][j] * parseInt(c.slice(k, k + 2), 16), 0);
const lightLow = lum(t.seqFields[0][1]) > lum(t.seqFields[t.seqFields.length - 1][1]);
const step = (b: number) => rampAt(t.seqFields, lightLow ? 1 - b / LEVELS.length : b / LEVELS.length);

// The part of an evening band past midnight continues at 00:00 of the next date
const tailOf = (i: number, k: number) => (i > 0 ? Math.max(0, intervals[i - 1][k][1] - DAY_HOURS) : 0);

// What a reader sees on one date: paint the night, then each level's band and tail in order, and keep the topmost paint per stretch
const visibleOn = (d: number) => {
  const paints = [{ id: "night", a: 0, b: DAY_HOURS }];
  LEVELS.forEach((_, k) => {
    const [s, e] = intervals[d][k];
    if (Math.min(e, DAY_HOURS) > s) paints.push({ id: `band-${k}`, a: s, b: Math.min(e, DAY_HOURS) });
    if (tailOf(d, k) > 0) paints.push({ id: `band-${k}`, a: 0, b: tailOf(d, k) });
  });
  const cuts = [...new Set(paints.flatMap((p) => [p.a, p.b]))].sort((x, y) => x - y);
  const seen = new Map<string, number[][]>();
  cuts.slice(1).forEach((end, j) => {
    const start = cuts[j];
    const top = paints.filter((p) => p.a <= start && end <= p.b).pop();
    if (!top) return;
    const parts = seen.get(top.id) ?? [];
    const last = parts[parts.length - 1];
    if (last && last[1] === start) last[1] = end;
    else parts.push([start, end]);
    seen.set(top.id, parts);
  });
  const clock = (h: number) => (h >= DAY_HOURS ? "24:00" : hhmm(h));
  return new Map(
    [...seen].map(([id, parts]) => [id, parts.filter(([a, b]) => b - a >= 1 / 60).map(([a, b]) => `${clock(a)}–${clock(b)}`).join(", ") || null] as const),
  );
};
const visible = rows.map((_, d) => visibleOn(d));

const defs = [
  { id: "night", label: "Night", data: rows.map(() => DAY_HOURS), area: true, color: step(0), labelMarkType: "square" },
  ...LEVELS.flatMap((lv, k) => {
    const starts = intervals.map((iv) => iv[k][0]);
    const lengths = intervals.map((iv) => Math.min(iv[k][1], DAY_HOURS) - iv[k][0]);
    const tails = intervals.map((_, i) => tailOf(i, k));
    return [
      { id: `base-${k}`, stack: `level-${k}`, data: starts, color: "transparent", edge: lengths, starts },
      { id: `band-${k}`, stack: `level-${k}`, label: lv.name, data: lengths, area: true, color: step(k + 1), labelMarkType: "square", edge: lengths, starts },
      { id: `tail-${k}`, data: tails, area: true, color: step(k + 1), edge: tails },
    ];
  }),
];

// A band that starts or stops occurring, or whose start leaves 00:00, holds its old value up to the new date, so it ends in one vertical edge there, not in a slanted sliver
const flips = (s: { edge?: number[]; starts?: number[] }, i: number) =>
  (!!s.edge && s.edge[i] > 0 !== s.edge[i + 1] > 0) || (s.starts?.[i] === 0 && s.starts[i + 1] > 0);
const MINUTE = 60000;
const columns = rows.flatMap((_, i) => [
  { day: i, to: i, x: dates[i] },
  ...(i < rows.length - 1 && defs.some((s) => flips(s, i)) ? [{ day: i, to: i + 1, x: new Date(+dates[i + 1] - MINUTE) }] : []),
]);

const series = defs.map(({ edge, starts, ...s }, n) => ({
  showMark: false,
  curve: "linear",
  ...s,
  data: columns.map((c) => defs[n].data[c.to !== c.day && !flips(defs[n], c.day) ? c.to : c.day]),
  valueFormatter: s.label ? (_v: number, { dataIndex }: { dataIndex: number }) => visible[columns[dataIndex].day].get(s.id) ?? null : () => null,
}));

const monthStarts = dates.filter((d) => d.getUTCDate() === 1);
const year = rows[0][DATE].slice(0, 4);
const TITLE = "Åre, Sweden (63.4° N) · Europe/Stockholm · area-daylight-twilight · javascript · muix · anyplot.ai";
const TITLE_SIZE = Math.round(26 * Math.min(1, 67 / TITLE.length));
const SUBTITLE = `Hours of daylight and twilight across the ${year} ski and hiking seasons — local clock time, with the daylight saving time shifts`;
const HEADER_H = 84;
const LEGEND_H = 44;

export default function Chart() {
  const { width, height } = window.ANYPLOT_SIZE;
  return (
    <Box sx={{ width, height, bgcolor: t.pageBg, display: "flex", flexDirection: "column" }}>
      <Box sx={{ height: HEADER_H, px: "48px", pt: "18px", boxSizing: "border-box" }}>
        <Typography sx={{ color: t.ink, fontSize: `${TITLE_SIZE}px`, fontWeight: 600, lineHeight: 1.2 }}>{TITLE}</Typography>
        <Typography sx={{ color: t.inkSoft, fontSize: "17px", lineHeight: 1.6 }}>{SUBTITLE}</Typography>
      </Box>
      <LineChart
        width={width}
        height={height - HEADER_H - LEGEND_H}
        skipAnimation
        series={series}
        xAxis={[
          {
            data: columns.map((c) => c.x),
            scaleType: "utc",
            min: dates[0],
            max: dates[dates.length - 1],
            tickInterval: monthStarts,
            valueFormatter: (v: Date, ctx: { location: string }) =>
              v.toLocaleDateString("en-US", ctx.location === "tick" ? { month: "short", timeZone: "UTC" } : { month: "short", day: "numeric", year: "numeric", timeZone: "UTC" }),
            height: 72,
            label: `Date (${year})`,
            tickLabelStyle: { fontSize: 16, fill: t.inkSoft },
            labelStyle: { fontSize: 18, fill: t.ink },
          },
        ]}
        yAxis={[
          {
            min: 0,
            max: DAY_HOURS,
            tickInterval: Array.from({ length: DAY_HOURS + 1 }, (_, h) => h),
            valueFormatter: (v: number) => `${String(v).padStart(2, "0")}:00`,
            width: 96,
            label: "Local clock time (CET / CEST)",
            tickLabelStyle: { fontSize: 15, fill: t.inkSoft },
            labelStyle: { fontSize: 18, fill: t.ink },
          },
        ]}
        margin={{ top: 14, right: 48, bottom: 8, left: 24 }}
        slotProps={{
          legend: {
            direction: "horizontal",
            position: { vertical: "bottom", horizontal: "center" },
            sx: { fontSize: 17, color: t.ink, gap: "28px" },
          },
        }}
        sx={{
          "& .MuiLineChart-line": { display: "none" },
          "& .MuiLineChart-area": { filter: "none" }, // MUI X brightens areas by default; the bands keep the ramp's exact steps
          "& .MuiChartsAxis-line": { stroke: t.inkSoft },
          "& .MuiChartsAxis-tick": { stroke: t.inkSoft },
        }}
      >
        {[1, 2, 3].map((q) => (q * DAY_HOURS) / 4).map((h) => (
          <ChartsReferenceLine key={h} y={h} lineStyle={{ stroke: t.pageBg, strokeOpacity: 0.45, strokeWidth: 1, strokeDasharray: "4 6" }} />
        ))}
      </LineChart>
    </Box>
  );
}
