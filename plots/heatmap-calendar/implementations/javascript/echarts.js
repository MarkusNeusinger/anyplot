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
const COMMITS = "Commits per day"; // role: value

// Data: replace this block with your own records, one row per day (ISO dates)
let seed = 42; // fixed-seed LCG, weekday-biased with streak/rest cycles
const nextRand = () => {
  seed = (seed * 1103515245 + 12345) % 2147483648;
  return seed / 2147483648;
};
const data = Array.from({ length: 731 }, (_, k) => {
  const ms = Date.UTC(2023, 0, 1) + k * 864e5; // 2023-01-01 .. 2024-12-31
  const dow = new Date(ms).getUTCDay();
  const streak = Math.sin(ms / 6.5e8) > 0.3 ? 3 : 0;
  const r1 = nextRand();
  const r2 = nextRand();
  return {
    [DAY]: new Date(ms).toISOString().slice(0, 10),
    [COMMITS]: Math.round((dow === 0 || dow === 6 ? 1.5 : 6) * r1 + streak * r2),
  };
});

// Plot: reads only data and the constants above
const years = [...new Set(data.map((d) => new Date(d[DAY]).getUTCFullYear()))].sort();
const valid = data.map((d) => d[COMMITS]).filter((v) => v != null);
const maxValue = Math.max(...valid);

// Busiest 7-day window per year: its dates get an amber outline and a callout
const busiest = years.map((year) => {
  const rows = data.filter((d) => new Date(d[DAY]).getUTCFullYear() === year);
  let best = 0;
  let bestSum = -1;
  for (let s = 0; s + 7 <= rows.length; s++) {
    const sum = rows.slice(s, s + 7).reduce((a, d) => a + (d[COMMITS] ?? 0), 0);
    if (sum > bestSum) {
      bestSum = sum;
      best = s;
    }
  }
  const week = rows.slice(best, best + 7);
  const short = (d) => new Date(d[DAY]).toLocaleDateString("en-US", { month: "short", day: "numeric", timeZone: "UTC" });
  return { dates: new Set(week.map((d) => d[DAY])), label: `${short(week[0])} – ${short(week[week.length - 1])}` };
});

const legendSteps = Math.max(1, Math.min(maxValue, 8)); // one legend piece per count, capped at 9
const legendStep = maxValue / legendSteps;
const calendarTop = 130;
const calendarHeight = 300;
const calendarGap = 60;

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
      left: 90,
      top: calendarTop + i * (calendarHeight + calendarGap) - 42,
      textStyle: { color: t.ink, fontSize: 18, fontWeight: 600 },
    })),
    ...years.map((year, i) => ({
      text: `Busiest week: ${busiest[i].label}`,
      right: 60,
      top: calendarTop + i * (calendarHeight + calendarGap) - 42,
      textAlign: "right",
      textStyle: { color: t.inkSoft, fontSize: 14, fontWeight: 500 },
    })),
    {
      text: COMMITS,
      left: "center",
      bottom: 4,
      textStyle: { color: t.inkSoft, fontSize: 12, fontWeight: 400 },
    },
  ],
  visualMap: {
    type: "piecewise",
    orient: "horizontal",
    left: "center",
    bottom: 32,
    itemWidth: 40,
    itemHeight: 22,
    itemGap: 6,
    pieces: Array.from({ length: legendSteps + 1 }, (_, k) => ({
      min: (k - 0.5) * legendStep,
      max: (k + 0.5) * legendStep,
      label: String(Math.round(k * legendStep)),
      color: ramp[Math.round((k / legendSteps) * 255)],
    })),
    textStyle: { color: t.inkSoft, fontSize: 14 },
  },
  calendar: years.map((year, i) => ({
    top: calendarTop + i * (calendarHeight + calendarGap),
    left: 90,
    right: 60,
    cellSize: [24, calendarHeight / 7],
    range: String(year),
    splitLine: { lineStyle: { color: t.grid, width: 1 } },
    itemStyle: { borderColor: t.pageBg, borderWidth: 3 },
    dayLabel: {
      firstDay: 1,
      nameMap: ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"],
      color: t.inkSoft,
      fontSize: 13,
    },
    monthLabel: { color: t.inkSoft, fontSize: 14 },
    yearLabel: { show: false },
  })),
  series: years.map((year, i) => ({
    type: "heatmap",
    coordinateSystem: "calendar",
    calendarIndex: i,
    data: data
      .filter((d) => new Date(d[DAY]).getUTCFullYear() === year)
      .map((d) =>
        busiest[i].dates.has(d[DAY])
          ? { value: [d[DAY], d[COMMITS]], itemStyle: { borderColor: t.amber, borderWidth: 2 } }
          : [d[DAY], d[COMMITS]],
      ),
  })),
});
