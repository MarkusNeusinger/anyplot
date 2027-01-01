// anyplot.ai
// line-annotated-events: Annotated Line Plot with Event Markers
// Library: echarts 6.1.0 | JavaScript 22.24.0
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

// Event names stand right beside the upper end of their own line, in rows above
// the plot. Going from the last event backwards, an event takes the row above every
// later event whose line falls under its name, so no name is crossed by another
// event's line (a line reaches up only to its own row) and names in a row never
// overlap. The rule holds for any number of events, name length or spacing.
const NAME_FONT = "500 14px sans-serif";
const GAP = 8;
const W = window.ANYPLOT_SIZE.width;
const H = window.ANYPLOT_SIZE.height;
const GRID_LEFT = 100;
const GRID_BOTTOM = 90;
const TITLE_BAND = 70;
const measure = document.createElement("canvas").getContext("2d");
measure.font = NAME_FONT;
const t0 = series[0][0];
const t1 = series[series.length - 1][0];
const nameWidth = events.map((e) => measure.measureText(e.label).width);

// The right margin grows until the last name fits beside its line.
let gridRight = 60;
for (let pass = 0; pass < 5; pass++) {
  const span = W - GRID_LEFT - gridRight;
  const overhang = Math.max(0, ...events.map((e, k) => GRID_LEFT + ((e.x - t0) / (t1 - t0)) * span + GAP + nameWidth[k] - (W - gridRight)));
  gridRight = Math.max(60, Math.min(W * 0.3, Math.ceil(overhang) + gridRight + 12));
}
const gridWidth = W - GRID_LEFT - gridRight;
const pxOf = (x) => GRID_LEFT + ((x - t0) / (t1 - t0)) * gridWidth;

const rowOf = new Array(events.length).fill(1);
for (let k = events.length - 1; k >= 0; k--) {
  const reach = pxOf(events[k].x) + GAP + nameWidth[k] + GAP;
  for (let j = k + 1; j < events.length; j++) if (pxOf(events[j].x) < reach) rowOf[k] = Math.max(rowOf[k], rowOf[j] + 1);
}
const rowCount = Math.max(...rowOf);
const rowPitch = Math.min(28, (H * 0.5) / rowCount);
const gridTop = TITLE_BAND + rowCount * rowPitch + 10;
const gridHeight = H - gridTop - GRID_BOTTOM;
const rowY = (r) => gridTop - (r - 0.5) * rowPitch;

const eventGraphics = events.flatMap((e, k) => [
  {
    type: "line",
    silent: true,
    z: 1,
    shape: { x1: pxOf(e.x), y1: gridTop + gridHeight, x2: pxOf(e.x), y2: rowY(rowOf[k]) },
    style: { stroke: t.palette[1], lineWidth: 1.5, lineDash: [8, 6] },
  },
  {
    type: "text",
    silent: true,
    z: 3,
    x: pxOf(e.x) + GAP,
    y: rowY(rowOf[k]),
    style: { text: e.label, fill: t.ink, font: NAME_FONT, textAlign: "left", textVerticalAlign: "middle" },
  },
]);

const eventByTime = new Map(events.map((e) => [e.x, e.label]));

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
    backgroundColor: t.elevatedBg,
    borderColor: t.grid,
    textStyle: { color: t.ink, fontSize: 14 },
    formatter: (params) => {
      const [time, value] = params[0].value;
      const name = eventByTime.get(time);
      return `${name ? `<b>${name}</b><br/>` : ""}${new Date(time).toISOString().slice(0, 10)}<br/>${DAU}: ${value.toLocaleString()}`;
    },
  },
  graphic: { elements: eventGraphics },
  grid: { left: GRID_LEFT, right: gridRight, top: gridTop, bottom: GRID_BOTTOM },
  xAxis: {
    type: "time",
    min: t0,
    max: t1,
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
      markPoint: {
        symbol: "circle",
        symbolSize: 12,
        itemStyle: { color: t.palette[1] },
        silent: true,
        label: { show: false },
        data: events.map((e) => ({ coord: [e.x, series[e.idx][1]] })),
      },
    },
  ],
});
