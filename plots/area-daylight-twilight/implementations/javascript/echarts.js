// anyplot.ai
// area-daylight-twilight: Daylight and Twilight Chart over the Year
// Library: echarts 6.1.0 | JavaScript 22.24.0
// Quality: pending | Updated: 2026-12-24
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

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

// Data: replace this block with your own records, one object per row, times as "HH:MM" local clock time or null
// Sun events for Oslo (59.91 N, 10.75 E), 2025, clock time Europe/Oslo, from the NOAA solar position formulas
const LAT = 59.91;
const LON = 10.75;
const YEAR = 2025;
const rad = Math.PI / 180;
const sunAt = (ms) => {
  const T = (ms / 864e5 + 2440587.5 - 2451545) / 36525;
  const L0 = (280.46646 + 36000.76983 * T) * rad;
  const M = (357.52911 + 35999.05029 * T) * rad;
  const e = 0.016708634 - 0.000042037 * T;
  const C = (1.914602 - 0.004817 * T) * Math.sin(M) + 0.019993 * Math.sin(2 * M) + 0.000289 * Math.sin(3 * M);
  const omega = (125.04 - 1934.136 * T) * rad;
  const lambda = L0 + (C - 0.00569 - 0.00478 * Math.sin(omega)) * rad;
  const eps = (23.439291 - 0.0130042 * T + 0.00256 * Math.cos(omega)) * rad;
  const y = Math.tan(eps / 2) ** 2;
  const eot = 4 / rad * (y * Math.sin(2 * L0) - 2 * e * Math.sin(M) + 4 * e * y * Math.sin(M) * Math.cos(2 * L0)
    - 0.5 * y * y * Math.sin(4 * L0) - 1.25 * e * e * Math.sin(2 * M));
  return { decl: Math.asin(Math.sin(eps) * Math.sin(lambda)), eot };
};
const lastSundayUtc = (month) => {
  const d = new Date(Date.UTC(YEAR, month + 1, 0, 1));
  return d.getTime() - d.getUTCDay() * 864e5;
};
const summerStart = lastSundayUtc(2);
const summerEnd = lastSundayUtc(9);
const eventAt = (day, altitude, side) => {
  let ms = day + 12 * 36e5;
  for (let k = 0; k < 3; k++) {
    const { decl, eot } = sunAt(ms);
    const cosH = (Math.sin(altitude * rad) - Math.sin(LAT * rad) * Math.sin(decl)) / (Math.cos(LAT * rad) * Math.cos(decl));
    if (Math.abs(cosH) > 1) return null;
    ms = day + (12 - LON / 15 - eot / 60 + side * Math.acos(cosH) / rad / 15) * 36e5;
  }
  const local = ms / 36e5 + (ms >= summerStart && ms < summerEnd ? 2 : 1);
  const minutes = Math.round((((local % 24) + 24) % 24) * 60) % 1440;
  return `${String(Math.floor(minutes / 60)).padStart(2, "0")}:${String(minutes % 60).padStart(2, "0")}`;
};
const data = Array.from({ length: 365 }, (_, i) => {
  const day = Date.UTC(YEAR, 0, 1 + i);
  return {
    [DATE]: new Date(day).toISOString().slice(0, 10),
    [ASTRONOMICAL_DAWN]: eventAt(day, -18, -1),
    [NAUTICAL_DAWN]: eventAt(day, -12, -1),
    [CIVIL_DAWN]: eventAt(day, -6, -1),
    [SUNRISE]: eventAt(day, -0.833, -1),
    [SUNSET]: eventAt(day, -0.833, 1),
    [CIVIL_DUSK]: eventAt(day, -6, 1),
    [NAUTICAL_DUSK]: eventAt(day, -12, 1),
    [ASTRONOMICAL_DUSK]: eventAt(day, -18, 1),
  };
});

// Plot: reads only data and the constants above
const hoursOf = (v) => {
  if (v == null || v === "") return null;
  const [h, m] = String(v).split(":").map(Number);
  return Number.isFinite(h) ? h + (m || 0) / 60 : null;
};
// A dusk before noon fell after midnight: on its own date the band runs to 24:00, on the next date it starts at 00:00
const afterMidnight = (v) => (v != null && v < 12 ? v : null);

const BANDS = ["Night", "Astronomical twilight", "Nautical twilight", "Civil twilight", "Daylight"];
// Steps of the sequential fields ramp, night at the dark end and daylight at the light end in both themes
const lum = (hex) => [1, 3, 5].reduce((s, k, j) => s + [0.299, 0.587, 0.114][j] * parseInt(hex.slice(k, k + 2), 16), 0);
const darkAtHigh = lum(t.seqFields[t.seqFields.length - 1][1]) < lum(t.seqFields[0][1]);
const rampAt = (stops, v) => {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};
const bandColor = Object.fromEntries(BANDS.map((name, k) => {
  const darkness = 1 - k / (BANDS.length - 1);
  return [name, rampAt(t.seqFields, darkAtHigh ? darkness : 1 - darkness)];
}));

// The day from 00:00 to 24:00, bottom to top, as twelve stacked segments
const SEGMENTS = [
  "Civil twilight", "Nautical twilight", "Astronomical twilight", "Night",
  "Astronomical twilight", "Nautical twilight", "Civil twilight", "Daylight",
  "Civil twilight", "Nautical twilight", "Astronomical twilight", "Night",
];
const rows = data.filter((d) => d[DATE] != null).sort((a, b) => (a[DATE] < b[DATE] ? -1 : 1));
// Borders of each day, bottom to top: 13 values from 0 to 24
const days = rows.map((d, i) => {
  const prev = i > 0 ? rows[i - 1] : null;
  const carry = [CIVIL_DUSK, NAUTICAL_DUSK, ASTRONOMICAL_DUSK].map((c) => (prev ? afterMidnight(hoursOf(prev[c])) : null) ?? 0);
  // A dawn after a date that the band filled has no dusk before it, so the band still fills this date from 00:00
  const levels = [[ASTRONOMICAL_DAWN, ASTRONOMICAL_DUSK], [NAUTICAL_DAWN, NAUTICAL_DUSK], [CIVIL_DAWN, CIVIL_DUSK], [SUNRISE, SUNSET]];
  const occurs = ([dawn, dusk]) => prev[dawn] != null || prev[dusk] != null;
  const morning = levels.map(([dawn, dusk], k) =>
    (prev && !occurs([dawn, dusk]) && levels.slice(k + 1).some(occurs) ? null : hoursOf(d[dawn])));
  const evening = [SUNSET, CIVIL_DUSK, NAUTICAL_DUSK, ASTRONOMICAL_DUSK].map((c) => {
    const v = hoursOf(d[c]);
    return v == null || v < 12 ? 24 : v;
  });
  // A missing dawn takes the border below it, a missing dusk 24:00, so a band that does not occur has no height
  const borders = [0];
  [...carry, ...morning].forEach((v) => borders.push(Math.max(borders[borders.length - 1], v ?? borders[borders.length - 1])));
  evening.forEach((v) => borders.push(Math.min(24, Math.max(borders[borders.length - 1], v))));
  borders.push(24);
  return { x: new Date(d[DATE]).getTime(), borders };
});
const heightsOf = (borders) => SEGMENTS.map((_, s) => borders[s + 1] - borders[s]);
// Where a band stops or starts between two days, its height folds into the nearest band above (else below) that has height on both days, so the end is one clean edge
const withoutBands = (heights, edge) => {
  const out = [...heights];
  edge.forEach((isEdge, s) => {
    if (!isEdge) return;
    const stays = (k) => !edge[k] && heights[k] > 0;
    const keep = edge.findIndex((_, k) => k > s && stays(k));
    const target = keep >= 0 ? keep : edge.findLastIndex((_, k) => k < s && stays(k));
    if (target >= 0) out[target] += out[s];
    out[s] = 0;
  });
  return out;
};
const EDGE_MS = 36e5;
const points = [];
days.forEach((day, i) => {
  if (i > 0) {
    const prevHeights = heightsOf(days[i - 1].borders);
    const heights = heightsOf(day.borders);
    const edge = heights.map((h, s) => h > 0 !== prevHeights[s] > 0);
    if (edge.some(Boolean)) {
      points.push({ x: days[i - 1].x + EDGE_MS, heights: withoutBands(prevHeights, edge) });
      points.push({ x: day.x - EDGE_MS, heights: withoutBands(heights, edge) });
    }
  }
  points.push({ x: day.x, heights: heightsOf(day.borders) });
});
const heights = SEGMENTS.map((_, s) => points.map((p) => [p.x, p.heights[s]]));

const clock = (h) => {
  const m = Math.round(h * 60);
  return `${String(Math.floor(m / 60)).padStart(2, "0")}:${String(m % 60).padStart(2, "0")}`;
};
const hidden = new Set();
const legendData = () => BANDS.map((name) => ({
  name,
  itemStyle: { color: hidden.has(name) ? "transparent" : bandColor[name], borderColor: t.inkSoft, borderWidth: 0.6 },
  textStyle: { color: t.ink, fontSize: 15, opacity: hidden.has(name) ? 0.45 : 1 },
}));
// The tooltip names the band under the pointer, so it reads the pointer height from the page
const container = document.getElementById("container");
let pointerY = 0;
container.addEventListener("mousemove", (e) => { pointerY = e.clientY - container.getBoundingClientRect().top; }, true);
const tooltipFor = (params) => {
  const i = Math.min(days.length - 1, Math.max(0, Math.round((params[0].axisValue - days[0].x) / 864e5)));
  const { borders } = days[i];
  const hour = chart.convertFromPixel({ yAxisIndex: 0 }, pointerY);
  const under = SEGMENTS.findIndex((_, s) => borders[s + 1] > borders[s] && hour >= borders[s] && hour < borders[s + 1]);
  const name = SEGMENTS[under >= 0 ? under : SEGMENTS.length - 1];
  const spans = SEGMENTS.flatMap((n, s) => (n === name && borders[s + 1] > borders[s] ? [`${clock(borders[s])}–${clock(borders[s + 1])}`] : []));
  const date = new Date(days[i].x).toLocaleDateString("en-GB", { timeZone: "UTC", day: "numeric", month: "short", year: "numeric" });
  return `<b>${date}</b><br/><span style="display:inline-block;width:10px;height:10px;background:${bandColor[name]};border:1px solid ${t.inkSoft};margin-right:6px"></span>${name}<br/>${hidden.has(name) ? "hidden" : spans.join(", ")}`;
};

const title = `Oslo ${rows[0][DATE].slice(0, 4)} · Europe/Oslo · area-daylight-twilight · javascript · echarts · anyplot.ai`;
const firstDay = days[0].x;
const lastDay = days[days.length - 1].x;

const chart = echarts.init(container);
chart.setOption({
  animation: false,
  useUTC: true,
  backgroundColor: "transparent",
  textStyle: { color: t.inkSoft },
  title: { text: title, left: "center", top: 18, textStyle: { color: t.ink, fontSize: 22, fontWeight: 500 } },
  legend: {
    data: legendData(),
    top: 58, icon: "rect", itemWidth: 28, itemHeight: 16, itemGap: 28,
    textStyle: { color: t.ink, fontSize: 15 },
  },
  tooltip: {
    trigger: "axis",
    axisPointer: { type: "line", lineStyle: { color: t.inkSoft } },
    backgroundColor: t.elevatedBg, borderColor: t.grid,
    textStyle: { color: t.ink, fontSize: 15 },
    formatter: tooltipFor,
  },
  grid: { left: 96, right: 48, top: 104, bottom: 72 },
  xAxis: {
    type: "time", min: firstDay, max: lastDay, name: DATE, nameLocation: "middle", nameGap: 40,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    minInterval: 28 * 864e5, maxInterval: 31 * 864e5,
    axisLabel: { color: t.inkSoft, fontSize: 14, formatter: "{MMM}" },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: true, length: 10, lineStyle: { color: t.inkSoft, width: 2 } },
    splitLine: { show: false },
  },
  yAxis: {
    type: "value", min: 0, max: 24, interval: 1, name: "Local clock time (CET / CEST)",
    nameLocation: "middle", nameGap: 62, nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14, formatter: (v) => `${String(v).padStart(2, "0")}:00` },
    axisLine: { show: true, lineStyle: { color: t.inkSoft } },
    splitLine: { show: false },
  },
  series: SEGMENTS.map((name, s) => ({
    type: "line",
    id: `segment-${s}`,
    name,
    stack: "day",
    data: heights[s],
    showSymbol: false,
    lineStyle: { width: 0 },
    areaStyle: { color: bandColor[name], opacity: 1 },
    itemStyle: { color: bandColor[name] },
    emphasis: { disabled: true },
  })),
});
// Hiding a band keeps every other band at its clock times: the legend never removes a series, it only clears the area
chart.on("legendselectchanged", (e) => {
  if (hidden.has(e.name)) hidden.delete(e.name); else hidden.add(e.name);
  chart.setOption({
    legend: { selected: Object.fromEntries(BANDS.map((name) => [name, true])), data: legendData() },
    series: SEGMENTS.map((name, s) => ({ id: `segment-${s}`, areaStyle: { opacity: hidden.has(name) ? 0 : 1 } })),
  });
});
