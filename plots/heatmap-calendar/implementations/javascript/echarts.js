// anyplot.ai
// heatmap-calendar: Basic Calendar Heatmap
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;

// Imprint sequential ramp (fields stops) sampled at 256 even steps for visualMap
const rampAt = (stops, v) => {
  if (!Number.isFinite(v)) return "transparent";
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};
const ramp = Array.from({ length: 256 }, (_, k) => rampAt(t.seqFields, k / 255));

// Columns: set these to your data's column names
const DAY = "Date"; // role: date
const COUNT = "Cyclists counted per day"; // role: value

// Data: replace this block with your own records, one row per day (ISO dates); an absent day is null
let seed = 7; // fixed-seed LCG: summer peak, quieter weekends, rainy days at about half
const nextRand = () => {
  seed = (seed * 1103515245 + 12345) % 2147483648;
  return seed / 2147483648;
};
const data = Array.from({ length: 731 }, (_, k) => {
  const ms = Date.UTC(2024, 0, 1) + k * 864e5; // 2024-01-01 .. 2025-12-31
  const day = new Date(ms);
  const dow = day.getUTCDay();
  const doy = (ms - Date.UTC(day.getUTCFullYear(), 0, 1)) / 864e5;
  const season = 0.5 - 0.5 * Math.cos((2 * Math.PI * (doy - 15)) / 365); // 0 in mid-January, 1 in mid-July
  const rain = nextRand() < 0.25 ? 0.5 : 1;
  const count = (1500 + 3600 * season) * (dow === 0 || dow === 6 ? 0.7 : 1) * rain * (0.9 + 0.2 * nextRand());
  const gap = ms >= Date.UTC(2025, 2, 10) && ms <= Date.UTC(2025, 2, 19); // counter offline
  return { [DAY]: day.toISOString().slice(0, 10), [COUNT]: gap ? null : Math.min(6000, Math.max(200, Math.round(count))) };
});

// Plot: reads only data and the constants above
const UNIT = "cyclists"; // shown after the count in the hover text
const fmt = (n) => n.toLocaleString("en-US");
const years = [...new Set(data.map((d) => new Date(d[DAY]).getUTCFullYear()))].sort();
const maxValue = Math.max(...data.map((d) => d[COUNT]).filter((v) => v != null));

// Six equal classes from zero; the width is the smallest round step that covers the maximum
const classes = 6;
const step = Math.ceil(maxValue / classes / 1000) * 1000;
const classLabel = (k) => (k === 0 ? `under ${fmt(step)}` : `${fmt(k * step)}–${fmt((k + 1) * step)}`);
const NO_DATA = -1; // encoded value of a missing day, so the key can list it as its own entry
const noDataColor = window.ANYPLOT_THEME === "dark" ? "#34332F" : "#E3E0D4";
const longDate = (iso) =>
  new Date(iso).toLocaleDateString("en-US", { weekday: "short", month: "short", day: "numeric", year: "numeric", timeZone: "UTC" });
const byDay = new Map(data.map((d) => [d[DAY], d[COUNT]]));

// Square tiles: 53 week columns across the width
const left = 80;
const right = 30;
const cell = Math.floor((window.ANYPLOT_SIZE.width - left - right) / 53);
const calendarHeight = 7 * cell;
const headerGap = 70; // year header and month names sit above each calendar
const calendarGap = headerGap + 40;
const blockHeight = years.length * calendarHeight + (years.length - 1) * calendarGap + headerGap;
const calendarTop = Math.round(60 + (window.ANYPLOT_SIZE.height - 60 - 110 - blockHeight) / 2) + headerGap;

const chart = echarts.init(document.getElementById("container"));
chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: [
    {
      text: "heatmap-calendar · javascript · echarts · anyplot.ai",
      left: "center",
      top: 20,
      textStyle: { color: t.ink, fontSize: 22, fontWeight: 500 },
    },
    ...years.map((year, i) => ({
      text: String(year),
      left,
      top: calendarTop + i * (calendarHeight + calendarGap) - headerGap,
      textStyle: { color: t.ink, fontSize: 20, fontWeight: 600 },
    })),
    {
      text: COUNT,
      left: "center",
      bottom: 6,
      textStyle: { color: t.inkSoft, fontSize: 16, fontWeight: 400 },
    },
  ],
  tooltip: {
    trigger: "item",
    backgroundColor: t.elevatedBg,
    borderColor: t.grid,
    textStyle: { color: t.ink, fontSize: 15 },
    formatter: (p) => {
      const v = byDay.get(p.value[0]);
      return `${longDate(p.value[0])}: ${v == null ? "no data" : `${fmt(v)} ${UNIT}`}`;
    },
  },
  visualMap: {
    type: "piecewise",
    orient: "horizontal",
    left: "center",
    bottom: 38,
    selectedMode: false,
    hoverLink: false,
    itemWidth: 40,
    itemHeight: 22,
    itemGap: 14,
    pieces: [
      ...Array.from({ length: classes }, (_, k) => ({
        gte: k * step,
        ...(k === classes - 1 ? { lte: (k + 1) * step } : { lt: (k + 1) * step }),
        label: classLabel(k),
        color: ramp[Math.round((k / (classes - 1)) * 255)],
      })),
      { value: NO_DATA, label: "No data", color: noDataColor },
    ],
    textStyle: { color: t.ink, fontSize: 16 },
  },
  calendar: years.map((year, i) => ({
    top: calendarTop + i * (calendarHeight + calendarGap),
    left,
    cellSize: [cell, cell],
    range: String(year),
    splitLine: { lineStyle: { color: t.inkSoft, width: 1.5 } },
    itemStyle: { borderColor: t.pageBg, borderWidth: 3 },
    dayLabel: {
      firstDay: 1,
      nameMap: ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"],
      color: t.inkSoft,
      fontSize: 14,
    },
    monthLabel: { color: t.inkSoft, fontSize: 16, margin: 14 },
    yearLabel: { show: false },
  })),
  series: years.map((year, i) => ({
    type: "heatmap",
    coordinateSystem: "calendar",
    calendarIndex: i,
    data: data
      .filter((d) => new Date(d[DAY]).getUTCFullYear() === year)
      .map((d) => [d[DAY], d[COUNT] ?? NO_DATA]),
  })),
});
