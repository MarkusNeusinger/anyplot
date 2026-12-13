// anyplot.ai
// area-basic: Basic Area Chart
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-01

//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const DAY = "Date";  // role: x
const VISITS = "Daily Visitors";  // role: y

// Data: replace this block with your own records, one object per row
// Daily website visitors across 30 days: gentle upward trend + weekly cycle
// (weekdays peak, weekends dip) + small noise (deterministic LCG).
let seed = 42;
const rng = () => { seed = (seed * 1664525 + 1013904223) >>> 0; return seed / 4294967296; };

const data = Array.from({ length: 30 }, (_, i) => {
  const d = new Date(Date.UTC(2026, 4, 1 + i)); // from 2026-05-01
  const dow = d.getUTCDay(); // 0 = Sun, 6 = Sat
  const weekly = (dow === 0 || dow === 6) ? -1800 : 600;
  const noise = (rng() - 0.5) * 1400;
  return { [DAY]: d.toISOString().slice(0, 10), [VISITS]: Math.round(8200 + i * 180 + weekly + noise) };
});

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[DAY] != null);
const dates = rows.map((d) => d[DAY]);
const visitors = rows.map((d) => d[VISITS]);
const month = new Date(dates[0]).toLocaleString("en-US", { month: "long", year: "numeric", timeZone: "UTC" });
const chart = echarts.init(document.getElementById("container"));

// --- Option -----------------------------------------------------------------
chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "area-basic · javascript · echarts · anyplot.ai",
    left: "center",
    top: 24,
    textStyle: { color: t.ink, fontSize: 30, fontWeight: "bold" },
  },
  tooltip: {
    trigger: "axis",
    backgroundColor: t.elevatedBg,
    borderColor: t.grid,
    textStyle: { color: t.ink, fontSize: 14 },
    valueFormatter: (v) => `${v.toLocaleString()} visitors`,
  },
  grid: { left: 130, right: 70, top: 100, bottom: 95, borderWidth: 0 },
  xAxis: {
    type: "category",
    data: dates,
    boundaryGap: false,
    name: `${DAY} (${month})`,
    nameLocation: "middle",
    nameGap: 58,
    nameTextStyle: { color: t.inkSoft, fontSize: 20, fontWeight: "normal" },
    axisLabel: {
      color: t.inkSoft,
      fontSize: 16,
      formatter: (val) => val.slice(-2), // show day-of-month only
      interval: 2,
    },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { lineStyle: { color: t.inkSoft } },
    splitLine: { show: false },
  },
  yAxis: {
    type: "value",
    min: 0,
    name: VISITS,
    nameLocation: "middle",
    nameRotate: 90,
    nameGap: 90,
    nameTextStyle: { color: t.inkSoft, fontSize: 20, fontWeight: "normal" },
    axisLabel: {
      color: t.inkSoft,
      fontSize: 16,
      formatter: (v) => v >= 1000 ? `${(v / 1000).toFixed(0)}k` : `${v}`,
    },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { lineStyle: { color: t.inkSoft } },
    splitLine: { lineStyle: { color: t.grid } },
  },
  series: [
    {
      type: "line",
      data: visitors,
      smooth: false,
      symbol: "circle",
      symbolSize: 8,
      showSymbol: false,
      lineStyle: { color: t.palette[0], width: 3 },
      itemStyle: { color: t.palette[0], borderColor: t.pageBg, borderWidth: 2 },
      // ECharts-distinctive: vertical LinearGradient fill from line down to axis
      areaStyle: {
        opacity: 1,
        color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
          { offset: 0, color: t.palette[0] + "80" }, // ~50% alpha at top
          { offset: 1, color: t.palette[0] + "1A" }, // ~10% alpha at axis
        ]),
      },
      emphasis: { focus: "series" },
    },
  ],
});
