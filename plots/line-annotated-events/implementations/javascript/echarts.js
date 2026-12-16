// anyplot.ai
// line-annotated-events: Annotated Line Plot with Event Markers
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-16

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const DAY = "Date"; // role: date
const DAU = "Daily active users"; // role: value
const EVENT_DATE = "Event date"; // role: event_date
const EVENT = "Event"; // role: event_label

// Daily active users over one year, with product-launch events boosting growth.
let lcgState = 20260905;
function nextRandom() {
  lcgState = (lcgState * 1103515245 + 12345) % 2147483648;
  return lcgState / 2147483648;
}
const EVENT_LABELS = { 35: "v2.0 Launch", 90: "Referral Program", 140: "Mobile App Release", 175: "Premium Tier", 225: "Holiday Campaign" };
const START_MS = Date.UTC(2024, 0, 2);
const BUSINESS_DAYS = 252;

// Data: replace this block with your own records, one object per row
let dau = 12000;
const data = Array.from({ length: Math.ceil((BUSINESS_DAYS * 7) / 5) + 2 }, (_, i) => new Date(START_MS + i * 86400000))
  .filter((day) => day.getUTCDay() !== 0 && day.getUTCDay() !== 6)
  .slice(0, BUSINESS_DAYS)
  .map((day, n) => {
    const boost = n in EVENT_LABELS ? 900 + nextRandom() * 400 : 0;
    dau = Math.max(8000, dau + 18 + n * 0.15 + (nextRandom() - 0.5) * 220 + boost);
    const date = day.toISOString().slice(0, 10);
    return { [DAY]: date, [DAU]: Math.round(dau), [EVENT_DATE]: n in EVENT_LABELS ? date : null, [EVENT]: EVENT_LABELS[n] ?? null };
  });

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[DAY] != null);
const series = rows.map((d) => [new Date(d[DAY]).getTime(), d[DAU]]);
const events = rows.flatMap((d, i) => (d[EVENT_DATE] != null ? [{ idx: i, x: new Date(d[EVENT_DATE]).getTime(), label: d[EVENT] }] : []));

// Labels alternate above (left of the marker) and below (shifted forward in
// time, over the flatter post-event trace) so none sits on the dashed line or
// the rising data line.
const eventPoints = events.map((e, k) => {
  const below = k % 2 !== 0;
  return {
    coord: [e.x, series[e.idx][1]],
    label: e.label,
    offset: [below ? 16 : -16, below ? 40 : -34],
    align: below ? "left" : "right",
  };
});

// Shade a 10-day post-event window to show how quickly each event moved the trend.
const postEventWindows = events.map((e) => [{ xAxis: e.x }, { xAxis: series[Math.min(series.length - 1, e.idx + 10)][0] }]);

// --- Init --------------------------------------------------------------------
const chart = echarts.init(document.getElementById("container"));

// --- Option -------------------------------------------------------------------
chart.setOption({
  useUTC: true,
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "line-annotated-events · javascript · echarts · anyplot.ai",
    left: "center",
    textStyle: { color: t.ink, fontSize: 22, fontWeight: 500 },
  },
  tooltip: {
    trigger: "axis",
    valueFormatter: (v) => `${v.toLocaleString()} DAU`,
  },
  grid: { left: 100, right: 60, top: 110, bottom: 90 },
  xAxis: {
    type: "time",
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { show: false },
  },
  yAxis: {
    type: "value",
    scale: true,
    name: DAU,
    nameLocation: "middle",
    nameGap: 70,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14, formatter: (v) => (v / 1000).toFixed(1) + "k" },
    axisLine: { show: false },
    splitLine: { lineStyle: { color: t.grid } },
  },
  series: [
    {
      name: DAU,
      type: "line",
      data: series,
      showSymbol: false,
      lineStyle: { width: 3, color: t.palette[0] },
      itemStyle: { color: t.palette[0] },
      markLine: {
        silent: true,
        symbol: "none",
        label: { show: false },
        lineStyle: { type: "dashed", width: 1.5, color: t.palette[1] },
        data: events.map((e) => ({ xAxis: e.x })),
      },
      markArea: {
        silent: true,
        itemStyle: { color: t.palette[1], opacity: 0.1 },
        data: postEventWindows,
      },
      markPoint: {
        symbol: "circle",
        symbolSize: 12,
        itemStyle: { color: t.palette[1] },
        label: {
          show: true,
          formatter: (p) => p.data.label,
          color: t.ink,
          fontSize: 14,
          fontWeight: 500,
        },
        data: eventPoints.map((p) => ({
          coord: p.coord,
          label: {
            position: p.offset,
            align: p.align,
            verticalAlign: "middle",
            formatter: () => p.label,
          },
        })),
      },
    },
  ],
});
