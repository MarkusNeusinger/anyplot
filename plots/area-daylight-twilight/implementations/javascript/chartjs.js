// anyplot.ai
// area-daylight-twilight: Daylight and Twilight Chart over the Year
// Library: chartjs 4.6.1 | JavaScript 22.24.0
// Quality: pending | Updated: 2026-12-24
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;
const THEME = window.ANYPLOT_THEME;

// Constants
const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const BAND_NAMES = ["Astronomical twilight", "Nautical twilight", "Civil twilight", "Daylight"];
const NIGHT = "Night";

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
const ASTRONOMICAL_DAWN = "Astronomical dawn";  // role: astronomical_dawn
const NAUTICAL_DAWN = "Nautical dawn";  // role: nautical_dawn
const CIVIL_DAWN = "Civil dawn";  // role: civil_dawn
const SUNRISE = "Sunrise";  // role: sunrise
const SUNSET = "Sunset";  // role: sunset
const CIVIL_DUSK = "Civil dusk";  // role: civil_dusk
const NAUTICAL_DUSK = "Nautical dusk";  // role: nautical_dusk
const ASTRONOMICAL_DUSK = "Astronomical dusk";  // role: astronomical_dusk
const PLACE = "Place";  // role: extra
const TIME_ZONE = "Time zone";  // role: extra

// Data: replace this block with your own records, one object per row
// Sun times for a grain farm at Ås, Norway, from the NOAA solar position formulas
const LAT = 59.66;
const LON = 10.78;
const YEAR = 2025;
const RAD = Math.PI / 180;
const sunAt = (jd) => {
  const T = (jd - 2451545) / 36525;
  const L0 = (280.46646 + 36000.76983 * T) * RAD;
  const M = (357.52911 + 35999.05029 * T) * RAD;
  const e = 0.016708634 - 0.000042037 * T;
  const C = (Math.sin(M) * (1.914602 - 0.004817 * T) + Math.sin(2 * M) * 0.019993 + Math.sin(3 * M) * 0.000289) * RAD;
  const omega = (125.04 - 1934.136 * T) * RAD;
  const lambda = L0 + C - (0.00569 + 0.00478 * Math.sin(omega)) * RAD;
  const eps = (23.4392911 - 0.0130042 * T + 0.00256 * Math.cos(omega)) * RAD;
  const y = Math.tan(eps / 2) ** 2;
  const eot = 4 / RAD * (y * Math.sin(2 * L0) - 2 * e * Math.sin(M) + 4 * e * y * Math.sin(M) * Math.cos(2 * L0)
    - 0.5 * y * y * Math.sin(4 * L0) - 1.25 * e * e * Math.sin(2 * M));
  return [Math.asin(Math.sin(eps) * Math.sin(lambda)), eot];
};
// UTC hours of the morning and the evening crossing of an altitude, null where the sun never crosses it
const sunCrossings = (dayMs, altitude) => [-1, 1].map((side) => {
  let hour = 12 - LON / 15;
  for (let k = 0; k < 4; k++) {
    const [decl, eot] = sunAt(dayMs / 86400000 + 2440587.5 + hour / 24);
    const cosH = (Math.sin(altitude * RAD) - Math.sin(LAT * RAD) * Math.sin(decl)) / (Math.cos(LAT * RAD) * Math.cos(decl));
    if (Math.abs(cosH) > 1) return null;
    hour = 12 - LON / 15 - eot / 60 + side * Math.acos(cosH) / RAD / 15;
  }
  return hour;
});
const lastSunday = (month) => {
  const end = new Date(Date.UTC(YEAR, month + 1, 0));
  return Date.UTC(YEAR, month, end.getUTCDate() - end.getUTCDay());
};
const clock = (utcHour, offset) => {
  if (utcHour == null) return null;
  const minutes = (((Math.round((utcHour + offset) * 60)) % 1440) + 1440) % 1440;
  return `${String(Math.floor(minutes / 60)).padStart(2, "0")}:${String(minutes % 60).padStart(2, "0")}`;
};
const data = Array.from({ length: 365 }, (_, i) => {
  const dayMs = Date.UTC(YEAR, 0, 1 + i);
  const offset = dayMs >= lastSunday(2) && dayMs < lastSunday(9) ? 2 : 1;  // Central European (Summer) Time
  const [astro, nautical, civil, sun] = [-18, -12, -6, -0.833].map((alt) => sunCrossings(dayMs, alt));
  return {
    [DATE]: new Date(dayMs).toISOString().slice(0, 10),
    [ASTRONOMICAL_DAWN]: clock(astro[0], offset),
    [NAUTICAL_DAWN]: clock(nautical[0], offset),
    [CIVIL_DAWN]: clock(civil[0], offset),
    [SUNRISE]: clock(sun[0], offset),
    [SUNSET]: clock(sun[1], offset),
    [CIVIL_DUSK]: clock(civil[1], offset),
    [NAUTICAL_DUSK]: clock(nautical[1], offset),
    [ASTRONOMICAL_DUSK]: clock(astro[1], offset),
    [PLACE]: `Ås, Norway (${LAT}° N, ${LON}° E)`,
    [TIME_ZONE]: "Europe/Oslo",
  };
});

// Plot: reads only data and the constants above
const hours = (s) => {
  if (s == null) return null;
  const [h, m] = String(s).split(":").map(Number);
  return h + m / 60;
};
const fmt = (h) => `${String(Math.floor(h + 1e-9)).padStart(2, "0")}:${String(Math.round((h % 1) * 60) % 60).padStart(2, "0")}`;
const rows = data.filter((d) => d[DATE] != null);
const xs = rows.map((d) => new Date(d[DATE]).getTime());
const levels = [[ASTRONOMICAL_DAWN, ASTRONOMICAL_DUSK], [NAUTICAL_DAWN, NAUTICAL_DUSK], [CIVIL_DAWN, CIVIL_DUSK], [SUNRISE, SUNSET]];

// Each band runs from its dawn to its dusk; a dusk after midnight continues at 00:00 of the next date.
// A band with no dawn and no dusk covers the whole day, unless a darker border occurs that day.
const spans = levels.map(([dawn, dusk], k) => rows.map((d) => {
  const [a, b] = [hours(d[dawn]), hours(d[dusk])];
  if (a == null && b == null) {
    const darkerOccurs = levels.slice(0, k).some(([p, q]) => d[p] != null || d[q] != null);
    return darkerOccurs ? { lo: null, hi: null, wrap: null } : { lo: 0, hi: 24, wrap: null };
  }
  // a dusk before its dawn, or before noon when the dawn is missing, falls after midnight
  const wraps = b != null && b < (a ?? 12);
  return { lo: a ?? 0, hi: wraps || b == null ? 24 : b, wrap: wraps ? b : null };
}).map((s, i, all) => {
  // a dawn after a date that the band filled has no dusk before it, so the band still fills this date from 00:00
  const before = all[i - 1];
  return before?.lo === 0 && before.hi === 24 && before.wrap == null && s.lo > 0 ? { ...s, lo: 0 } : s;
}));
// the part after midnight sits at 00:00 of the next date; it opens and closes in one clean vertical end
const carry = (k, i) => spans[k][i - 1]?.wrap ?? 0;
const DAY_MS = 86400000;
const EDGE_MS = 60000;
// where the start of a band leaves 00:00, it holds its old value up to the new date, like the part after midnight
const upperPart = (k) => spans[k].flatMap((s, i, all) => [
  ...(all[i - 1]?.lo === 0 && s.lo > 0 ? [{ ...all[i - 1], x: xs[i] - EDGE_MS }] : []),
  { ...s, x: xs[i] },
]);
const lowerEdge = (k) => {
  const w = xs.map((_, i) => carry(k, i));
  return w.flatMap((v, i) => [
    ...(i > 0 && (v === 0) !== (w[i - 1] === 0) ? [{ x: xs[i] - EDGE_MS, y: w[i - 1], from: 0 }] : []),
    { x: xs[i], y: v, from: 0 },
  ]);
};

// Tooltip: the band under the pointer on the hovered date and the clock times between which it is visible there
const bandNames = [NIGHT, ...BAND_NAMES];
const regionOf = (k, i) => {  // k = -1 is the whole day, behind every band
  if (k < 0) return [[0, 24]];
  const s = spans[k][i];
  return [...(s.lo == null ? [] : [[s.lo, s.hi]]), ...(carry(k, i) > 0 ? [[0, carry(k, i)]] : [])];
};
const minus = (parts, holes) => holes.reduce((left, [h0, h1]) =>
  left.flatMap(([a, b]) => [[a, Math.min(b, h0)], [Math.max(a, h1), b]].filter(([p, q]) => q > p)), parts);
let pointerY = 0;
const hovered = (item) => {
  const i = Math.min(xs.length - 1, Math.max(0, Math.round((item.raw.x - xs[0]) / DAY_MS)));
  const hour = item.chart.scales.y.getValueForPixel(pointerY);
  for (let k = levels.length - 1; k >= -1; k--) {
    const seg = minus(regionOf(k, i), k + 1 < levels.length ? regionOf(k + 1, i) : []).find(([a, b]) => hour >= a && hour <= b);
    if (seg) return { k, seg };
  }
  return { k: -1, seg: [0, 24] };
};
Chart.Tooltip.positioners.pointer = (_, position) => { pointerY = position.y; return position; };

// Ordered steps of the Imprint fields ramp: night at its dark end, daylight at its light end, in both themes
const darkEnd = THEME === "dark" ? 0 : 1;
const stepColor = (step) => rampAt(t.seqFields, Math.abs(darkEnd - step / levels.length));
const line = { pointRadius: 0, pointHitRadius: 0, borderWidth: 0, tension: 0, spanGaps: false };

const datasets = [];
for (let k = levels.length - 1; k >= 0; k--) {
  const color = stepColor(k + 1);
  const lowerIndex = datasets.length;
  datasets.push({ ...line, label: "", data: upperPart(k).map((s) => ({ x: s.x, y: s.lo })), fill: false });
  datasets.push({
    ...line, label: BAND_NAMES[k], backgroundColor: color, borderColor: color, fill: lowerIndex,
    data: upperPart(k).map((s) => ({ x: s.x, y: s.hi, from: s.lo })),
  });
  datasets.push({
    ...line, label: "", backgroundColor: color, borderColor: color, fill: "origin", data: lowerEdge(k),
  });
}
datasets.push({ ...line, label: NIGHT, backgroundColor: stepColor(0), borderColor: stepColor(0), fill: "origin",
  data: xs.map((x) => ({ x, y: 24 })) });

const year = rows.length ? rows[0][DATE].slice(0, 4) : "";
const monthStarts = [...new Set(xs.map((x) => new Date(x).toISOString().slice(0, 7)))].map((m) => new Date(`${m}-01`).getTime());
const place = rows[0]?.[PLACE] ?? "";
const zone = rows[0]?.[TIME_ZONE] ?? "local time";
const title = `${place} · ${zone} · area-daylight-twilight · javascript · chartjs · anyplot.ai`;
const titleSize = Math.max(15, Math.round(22 * Math.min(1, 67 / title.length)));

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "line",
  data: { datasets },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 8, right: 24, bottom: 8, left: 8 } },
    interaction: { mode: "nearest", axis: "x", intersect: false },
    plugins: {
      title: { display: true, text: title, color: t.ink, font: { size: titleSize, weight: "600" }, padding: { top: 6, bottom: 4 } },
      subtitle: {
        display: true,
        color: t.inkSoft,
        font: { size: 15 },
        padding: { bottom: 14 },
        text: `Daylight and twilight through ${year} in local clock time; the borders step by one hour where daylight saving time starts and ends`,
      },
      legend: {
        position: "right",
        labels: {
          color: t.ink, font: { size: 16 }, boxWidth: 26, boxHeight: 18, padding: 18,
          filter: (item) => item.text !== "",
        },
      },
      tooltip: {
        position: "pointer",
        filter: (item, index) => index === 0,
        callbacks: {
          title: (items) => new Date(items[0].raw.x).toISOString().slice(0, 10),
          label: (item) => {
            const { k, seg } = hovered(item);
            return `${bandNames[k + 1]}: ${fmt(seg[0])} – ${fmt(seg[1])}`;
          },
          labelColor: (item) => {
            const color = stepColor(hovered(item).k + 1);
            return { backgroundColor: color, borderColor: color };
          },
        },
      },
    },
    scales: {
      x: {
        type: "linear",
        min: xs[0],
        max: xs[xs.length - 1],
        afterBuildTicks: (axis) => { axis.ticks = monthStarts.map((value) => ({ value })); },
        ticks: { color: t.inkSoft, font: { size: 14 }, callback: (v) => MONTHS[new Date(v).getUTCMonth()] },
        grid: { color: t.grid, drawTicks: true, tickLength: 10, tickWidth: 2, tickColor: t.inkSoft },
        border: { display: false },
        title: { display: true, text: `${DATE} (${year})`, color: t.ink, font: { size: 16 } },
      },
      y: {
        min: 0,
        max: 24,
        ticks: { stepSize: 1, autoSkip: false, color: t.inkSoft, font: { size: 13 }, callback: (v) => `${String(v).padStart(2, "0")}:00` },
        grid: { color: t.grid, drawTicks: false },
        border: { display: false },
        title: { display: true, text: `Clock time (${zone})`, color: t.ink, font: { size: 16 } },
      },
    },
  },
});
