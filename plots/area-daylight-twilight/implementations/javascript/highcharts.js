// anyplot.ai
// area-daylight-twilight: Daylight and Twilight Chart over the Year
// Library: Highcharts | Node
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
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
// Sun times for a film crew's location shoots, from the sunrise equation (NOAA approximation)
const latitude = 55.95 * (Math.PI / 180);
const longitude = -3.19;
const year = 2025;
const lastSunday = (month) => {
  const end = new Date(Date.UTC(year, month + 1, 0));
  return end.getTime() - end.getUTCDay() * 864e5;
};
const summerStart = lastSunday(2);  // British Summer Time, UTC+1
const summerEnd = lastSunday(9);
const halfArc = (depression, decl) => {
  const c = (Math.sin(-depression * (Math.PI / 180)) - Math.sin(latitude) * Math.sin(decl)) / (Math.cos(latitude) * Math.cos(decl));
  return Math.abs(c) > 1 ? null : Math.acos(c) * (12 / Math.PI);
};
const clock = (hours) => {
  if (hours == null) return null;
  const minutes = ((Math.round(hours * 60) % 1440) + 1440) % 1440;
  return `${String(Math.floor(minutes / 60)).padStart(2, "0")}:${String(minutes % 60).padStart(2, "0")}`;
};
const data = Array.from({ length: 365 }, (_, i) => {
  const day = Date.UTC(year, 0, 1 + i);
  const g = (2 * Math.PI * i) / 365;
  const eqTime = 229.18 * (0.000075 + 0.001868 * Math.cos(g) - 0.032077 * Math.sin(g) - 0.014615 * Math.cos(2 * g) - 0.040849 * Math.sin(2 * g));
  const decl = 0.006918 - 0.399912 * Math.cos(g) + 0.070257 * Math.sin(g) - 0.006758 * Math.cos(2 * g) + 0.000907 * Math.sin(2 * g) - 0.002697 * Math.cos(3 * g) + 0.00148 * Math.sin(3 * g);
  const noon = 12 - longitude / 15 - eqTime / 60 + (day >= summerStart && day < summerEnd ? 1 : 0);
  const at = (depression, side) => {
    const arc = halfArc(depression, decl);
    return arc == null ? null : clock(noon + side * arc);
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
const hourLabel = (h) => `${String(Math.floor(h)).padStart(2, "0")}:${String(Math.round((h % 1) * 60)).padStart(2, "0")}`;

const title = `${PLACE} · area-daylight-twilight · javascript · highcharts · anyplot.ai`;
Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: { type: "column", backgroundColor: "transparent", animation: false,
           style: { fontFamily: "inherit" }, spacing: [24, 32, 20, 20] },
  credits: { enabled: false },
  colors: t.palette,
  time: { timezone: "UTC" },
  title: { text: title,
           style: { color: t.ink, fontSize: `${Math.max(15, Math.round(22 * Math.min(1, 67 / title.length)))}px`, fontWeight: "600" } },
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
              style: { color: t.inkSoft, fontSize: "13px" } },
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
