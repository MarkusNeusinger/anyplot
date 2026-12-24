// anyplot.ai
// area-daylight-twilight: Daylight and Twilight Chart over the Year
// Library: highcharts 13.1.1 | JavaScript 22.24.0
// Quality: pending | Created: 2026-12-23
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Constants
// Bands from dark to light, the order of the sun's depression below the horizon
const BANDS = ["Night", "Astronomical twilight", "Nautical twilight", "Civil twilight", "Daylight"];
const DAY_HOURS = 24;  // the y-axis spans one clock day, 00:00 to 24:00
const PLACE = "Edinburgh (55.95° N, 3.19° W), 2025, Europe/London";

// the color at v (0..1) along [position, hex] stops, blended linearly in sRGB
const rampAt = (stops, v) => {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};

// Columns: set these to your data's column names
const DATE = "Date";  // role: date
const ASTRO_DAWN = "Astronomical dawn";  // role: astronomical_dawn
const NAUTICAL_DAWN = "Nautical dawn";  // role: nautical_dawn
const CIVIL_DAWN = "Civil dawn";  // role: civil_dawn
const SUNRISE = "Sunrise";  // role: sunrise
const SUNSET = "Sunset";  // role: sunset
const CIVIL_DUSK = "Civil dusk";  // role: civil_dusk
const NAUTICAL_DUSK = "Nautical dusk";  // role: nautical_dusk
const ASTRO_DUSK = "Astronomical dusk";  // role: astronomical_dusk

// Data: replace this block with your own records, one object per row
// Sun times for a film crew's location shoots, from the sunrise equation (NOAA solar position, event times iterated)
const latitude = 55.95 * (Math.PI / 180);
const longitude = -3.19;
const year = 2025;
const lastSunday = (month) => {
  const end = new Date(Date.UTC(year, month + 1, 0));
  return end.getTime() - end.getUTCDay() * 864e5;
};
const summerStart = lastSunday(2);  // British Summer Time, UTC+1
const summerEnd = lastSunday(9);
const rad = Math.PI / 180;
// NOAA solar position (Meeus series) at a UTC time: declination in radians, equation of time in minutes
const sunAt = (ms) => {
  const T = (ms / 864e5 + 2440587.5 - 2451545) / 36525;
  const L0 = (280.46646 + T * (36000.76983 + T * 0.0003032)) % 360;
  const M = (357.52911 + T * (35999.05029 - 0.0001537 * T)) * rad;
  const e = 0.016708634 - T * (0.000042037 + 0.0000001267 * T);
  const C = Math.sin(M) * (1.914602 - T * (0.004817 + 0.000014 * T)) + Math.sin(2 * M) * (0.019993 - 0.000101 * T) + Math.sin(3 * M) * 0.000289;
  const omega = (125.04 - 1934.136 * T) * rad;
  const lambda = (L0 + C - 0.00569 - 0.00478 * Math.sin(omega)) * rad;
  const eps = (23 + (26 + (21.448 - T * (46.815 + T * (0.00059 - T * 0.001813))) / 60) / 60 + 0.00256 * Math.cos(omega)) * rad;
  const y = Math.tan(eps / 2) ** 2;
  const eq = y * Math.sin(2 * L0 * rad) - 2 * e * Math.sin(M) + 4 * e * y * Math.sin(M) * Math.cos(2 * L0 * rad)
    - 0.5 * y * y * Math.sin(4 * L0 * rad) - 1.25 * e * e * Math.sin(2 * M);
  return { decl: Math.asin(Math.sin(eps) * Math.sin(lambda)), eqTime: 4 * eq / rad };
};
// UTC minutes after midnight of the day when the sun crosses `depression` degrees below the horizon; side -1 morning, +1 evening.
// The sun's position is re-read at the event time itself, so the declination drift during the day is included.
const eventMinutes = (day, depression, side) => {
  let minutes = 720 - 4 * longitude + side * 360;
  for (let k = 0; k < 4; k++) {
    const { decl, eqTime } = sunAt(day + minutes * 6e4);
    const c = (Math.sin(-depression * rad) - Math.sin(latitude) * Math.sin(decl)) / (Math.cos(latitude) * Math.cos(decl));
    if (Math.abs(c) > 1) return null;
    minutes = 720 - 4 * longitude - eqTime + side * 4 * Math.acos(c) / rad;
  }
  return minutes;
};
const clock = (rawMinutes) => {
  if (rawMinutes == null) return null;
  const minutes = ((Math.round(rawMinutes) % 1440) + 1440) % 1440;
  return `${String(Math.floor(minutes / 60)).padStart(2, "0")}:${String(minutes % 60).padStart(2, "0")}`;
};
const data = Array.from({ length: 365 }, (_, i) => {
  const day = Date.UTC(year, 0, 1 + i);
  const offset = day >= summerStart && day < summerEnd ? 60 : 0;
  const at = (depression, side) => {
    const minutes = eventMinutes(day, depression, side);
    return minutes == null ? null : clock(minutes + offset);
  };
  return {
    [DATE]: new Date(day).toISOString().slice(0, 10),
    [ASTRO_DAWN]: at(18, -1),
    [NAUTICAL_DAWN]: at(12, -1),
    [CIVIL_DAWN]: at(6, -1),
    [SUNRISE]: at(0.833, -1),
    [SUNSET]: at(0.833, 1),
    [CIVIL_DUSK]: at(6, 1),
    [NAUTICAL_DUSK]: at(12, 1),
    [ASTRO_DUSK]: at(18, 1),
  };
});

// Plot: reads only data and the constants above
// Each event starts the band it names; a dusk before noon fell after midnight
const EVENTS = [
  [ASTRO_DAWN, 1, false], [NAUTICAL_DAWN, 2, false], [CIVIL_DAWN, 3, false], [SUNRISE, 4, false],
  [SUNSET, 3, true], [CIVIL_DUSK, 2, true], [NAUTICAL_DUSK, 1, true], [ASTRO_DUSK, 0, true],
];
const hoursOf = (value) => {
  if (value == null || value === "") return null;
  if (typeof value === "number") return value;
  const [h, m = 0] = String(value).split(":").map(Number);
  return Number.isFinite(h) ? h + m / 60 : null;
};
const eventsOf = (d) => EVENTS
  .map(([column, enters, dusk]) => {
    const v = hoursOf(d[column]);
    return v == null ? null : { at: dusk && v < DAY_HOURS / 2 ? v + DAY_HOURS : v, enters, dusk };
  })
  .filter(Boolean)
  .sort((a, b) => a.at - b.at);

const rows = data.filter((d) => d[DATE] != null).sort((a, b) => new Date(a[DATE]) - new Date(b[DATE]));
const days = rows.map((d, i) => {
  // the evening before lights the start of the day; the first row borrows the last
  const evening = eventsOf(rows[i > 0 ? i - 1 : rows.length - 1]).map((e) => ({ ...e, at: e.at - DAY_HOURS }));
  const today = eventsOf(d);
  // a dusk after midnight counts only when the same depression is crossed again at dawn
  const paired = (e) => e.at < 0 || today.some((m) => !m.dusk && m.enters === e.enters + 1);
  const events = [...evening.filter(paired), ...today].sort((a, b) => a.at - b.at);
  let band = events.filter((e) => e.at < 0).pop()?.enters ?? today.at(-1)?.enters ?? 0;
  let from = 0;
  const segments = [];
  for (const e of events.filter((e) => e.at >= 0 && e.at < DAY_HOURS)) {
    if (e.at > from) segments.push({ from, to: e.at, band });
    band = e.enters;
    from = e.at;
  }
  segments.push({ from, to: DAY_HOURS, band });
  return { x: new Date(d[DATE]).getTime(), segments };
});
const slots = Math.max(...days.map((d) => d.segments.length));

// Ordered steps of the Imprint fields ramp: night at the dark end, daylight at the light end
const lightEndLow = t.theme === "light";
const bandColors = BANDS.map((_, k) => rampAt(t.seqFields, lightEndLow ? 1 - k / (BANDS.length - 1) : k / (BANDS.length - 1)));
// clock text for an hour value; the end of the day reads 24:00 rather than wrapping to 00:00
const hourLabel = (h) => {
  const ms = Math.round(h * 60) * 6e4;
  return ms >= DAY_HOURS * 36e5 ? "24:00" : Highcharts.dateFormat("%H:%M", ms);
};

const title = `${PLACE} · area-daylight-twilight · javascript · highcharts · anyplot.ai`;
Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: { type: "column", backgroundColor: "transparent", animation: false,
           style: { fontFamily: "inherit" }, spacing: [24, 32, 20, 20] },
  credits: { enabled: false },
  colors: t.palette,
  time: { timezone: "UTC" },
  title: { text: title,
           style: { color: t.ink, fontSize: "22px", fontWeight: "600" } },
  subtitle: { text: "Light for location shoots: sun center 0.833°, 6°, 12° and 18° below the horizon",
              style: { color: t.inkSoft, fontSize: "14px" } },
  xAxis: {
    type: "datetime",
    tickInterval: 30 * 864e5,
    units: [["month", [1]]],
    labels: { format: "{value:%b}", style: { color: t.inkSoft, fontSize: "14px" } },
    title: { text: DATE, style: { color: t.inkSoft, fontSize: "16px" } },
    lineColor: t.inkSoft, tickColor: t.inkSoft,
  },
  yAxis: {
    min: 0, max: DAY_HOURS, tickInterval: 1, reversedStacks: false,
    title: { text: "Local clock time (h)", style: { color: t.inkSoft, fontSize: "16px" } },
    labels: { formatter: function () { return hourLabel(this.value); },
              style: { color: t.inkSoft, fontSize: "14px" } },
    gridLineColor: t.grid, gridZIndex: 4,
  },
  legend: { itemStyle: { color: t.inkSoft, fontSize: "14px", fontWeight: "500" },
            itemHoverStyle: { color: t.ink }, symbolRadius: 2, symbolHeight: 14, symbolWidth: 22, margin: 14 },
  tooltip: {
    formatter: function () {
      return `${Highcharts.dateFormat("%e %b", this.x)}<br><b>${this.point.name}</b>: ${hourLabel(this.point.from)}–${hourLabel(this.point.to)}`;
    },
  },
  plotOptions: {
    series: { animation: false, states: { inactive: { enabled: false } } },
    column: { stacking: "normal", pointPadding: 0, groupPadding: 0, borderWidth: 1.5, crisp: false, pointRange: 864e5 },
  },
  series: [
    ...Array.from({ length: slots }, (_, s) => ({
      name: `Segment ${s + 1}`,
      showInLegend: false,
      data: days.map((d) => {
        const seg = d.segments[s];
        return seg
          ? { x: d.x, y: seg.to - seg.from, color: bandColors[seg.band], borderColor: bandColors[seg.band], name: BANDS[seg.band], from: seg.from, to: seg.to }
          : { x: d.x, y: null };
      }),
    })),
    ...BANDS.map((name, k) => ({ name, color: bandColors[k], data: [], stacking: undefined })),
  ],
});
