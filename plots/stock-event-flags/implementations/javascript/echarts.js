// anyplot.ai
// stock-event-flags: Stock Chart with Event Flags
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14

const t = window.ANYPLOT_TOKENS;

// Constants
// Colors per event type from the Imprint palette (positions 2, 3, 4, 6; 1 and 5 stay
// with the candlestick's bullish and bearish colors). A type without an entry takes
// the next free palette slot.
const EVENT_COLORS = { earnings: t.palette[1], dividend: t.palette[2], split: t.palette[3], news: t.palette[5] };
// Pin letters: white only on the dark blue pin, dark ink on the lighter pins
const LETTER_DARK = "#1A1A17";
const LETTER_COLORS = { dividend: "#FFFDF6" };
const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

// Columns: set these to your data's column names
const DATE = "Date"; // role: date
const OPEN = "Open"; // role: open
const HIGH = "High"; // role: high
const LOW = "Low"; // role: low
const CLOSE = "Close"; // role: close
const EVENT_DATE = "Event date"; // role: event_date
const EVENT_TYPE = "Event type"; // role: event_type
const EVENT_LABEL = "Event label"; // role: event_label

// Data: replace this block with your own records, one object per trading day;
// the event columns are null on days without an event
const data = (() => {
  // Small LCG PRNG — the browser has no seeded Math.random.
  let seed = 42;
  const rand = () => {
    seed = (seed * 1103515245 + 12345) & 0x7fffffff;
    return seed / 0x7fffffff;
  };
  // Quarterly results come about 90 days apart, each after its quarter has ended
  const EVENTS = {
    "2024-01-25": ["earnings", "Q4 earnings beat"],
    "2024-02-16": ["dividend", "$0.24 dividend"],
    "2024-03-22": ["news", "AI chip launch"],
    "2024-04-25": ["earnings", "Q1 earnings miss"],
    "2024-05-15": ["dividend", "$0.24 dividend"],
    "2024-06-28": ["split", "2-for-1 split"],
    "2024-07-25": ["earnings", "Q2 earnings beat"],
    "2024-08-23": ["news", "Analyst upgrade"],
    "2024-10-24": ["earnings", "Q3 earnings beat"],
  };
  const rows = [];
  const cursor = new Date(Date.UTC(2024, 0, 2));
  let price = 145;
  for (let i = 0; i < 220; i++) {
    while (cursor.getUTCDay() === 0 || cursor.getUTCDay() === 6) {
      cursor.setUTCDate(cursor.getUTCDate() + 1);
    }
    const open = price;
    const close = Math.max(20, open + (rand() - 0.48) * 4.5);
    const high = Math.max(open, close) + rand() * 2.2;
    const low = Math.min(open, close) - rand() * 2.2;
    const day = cursor.toISOString().slice(0, 10);
    const [type, label] = EVENTS[day] ?? [null, null];
    rows.push({
      [DATE]: day,
      [OPEN]: Number(open.toFixed(2)),
      [HIGH]: Number(high.toFixed(2)),
      [LOW]: Number(low.toFixed(2)),
      [CLOSE]: Number(close.toFixed(2)),
      [EVENT_DATE]: type == null ? null : day,
      [EVENT_TYPE]: type,
      [EVENT_LABEL]: label,
    });
    price = close;
    cursor.setUTCDate(cursor.getUTCDate() + 1);
  }
  return rows;
})();

// Plot: reads only data and the constants above
const axisLabels = data.map((d) => {
  const day = new Date(d[DATE]);
  return `${MONTHS[day.getUTCMonth()]} ${day.getUTCDate()}`;
});
const candles = data.map((d) => [d[OPEN], d[CLOSE], d[LOW], d[HIGH]]); // echarts candlestick order
const closes = data.map((d) => d[CLOSE]);

const priceMax = Math.max(...data.map((d) => d[HIGH]));
const priceMin = Math.min(...data.map((d) => d[LOW]));
const pricePad = (priceMax - priceMin) * 0.05;
const upperLane = priceMax + pricePad * 2.5;
const lowerLane = priceMin - pricePad * 2.5;

// Events alternate between the upper and the lower lane in date order, so flags
// never obscure the price series and neighbours sit in opposite lanes.
const events = data
  .map((d, index) => ({ index, date: d[EVENT_DATE], type: d[EVENT_TYPE], note: d[EVENT_LABEL] }))
  .filter((e) => e.date != null)
  .map((e, k) => ({ ...e, lane: k % 2 === 0 ? "upper" : "lower" }));

// Legend order: known types first (in their fixed order), then any other type as it appears.
const eventTypes = [
  ...Object.keys(EVENT_COLORS).filter((type) => events.some((e) => e.type === type)),
  ...new Set(events.map((e) => e.type).filter((type) => !(type in EVENT_COLORS))),
];
const eventName = (type) => type.charAt(0).toUpperCase() + type.slice(1);

// One scatter series per event type — gives each type its own legend entry
// and connector-line color, while sharing the upper/lower lane placement.
const eventSeries = eventTypes.map((type, k) => {
  const color = EVENT_COLORS[type] ?? t.palette[(6 + k) % t.palette.length];
  const typeEvents = events.filter((e) => e.type === type);
  return {
    name: eventName(type),
    type: "scatter",
    z: 5,
    data: typeEvents.map((e) => ({
      value: [e.index, e.lane === "upper" ? upperLane : lowerLane],
      symbol: "pin",
      symbolSize: 44,
      symbolRotate: e.lane === "upper" ? 0 : 180,
      label: {
        show: true,
        formatter: type.charAt(0).toUpperCase(),
        color: LETTER_COLORS[type] ?? LETTER_DARK,
        fontSize: 14,
        fontWeight: "bold",
        offset: [0, e.lane === "upper" ? 0 : 14], // an inverted pin carries its letter in the round head
      },
      note: e.note,
    })),
    itemStyle: { color, opacity: 1 },
    markLine: {
      silent: true,
      symbol: ["none", "none"],
      lineStyle: { type: "dashed", color, width: 1.5, opacity: 1 },
      data: typeEvents.map((e) => [
        { coord: [e.index, e.lane === "upper" ? upperLane : lowerLane] },
        { coord: [e.index, closes[e.index]] },
      ]),
    },
    tooltip: {
      formatter: (p) => `${eventName(type)}<br/>${axisLabels[p.data.value[0]]} · ${p.data.note}`,
    },
  };
});

// Event labels: one invisible scatter per type whose labels sit beyond the pin head,
// above the upper lane and below the lower one.
const labelSeries = eventTypes.map((type) => ({
  type: "scatter",
  silent: true,
  symbol: "circle",
  symbolSize: 1,
  itemStyle: { color: "transparent" },
  z: 6,
  data: events
    .filter((e) => e.type === type)
    .map((e) => ({
      value: [e.index, e.lane === "upper" ? upperLane : lowerLane],
      label: {
        show: true,
        formatter: e.note,
        position: e.lane === "upper" ? "top" : "bottom",
        distance: 52,
        color: t.ink,
        fontSize: 14,
      },
    })),
}));

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: "stock-event-flags · javascript · echarts · anyplot.ai",
    left: "center",
    textStyle: { color: t.ink, fontSize: 22 },
  },
  legend: {
    top: 46,
    data: ["Price", ...eventTypes.map(eventName)],
    textStyle: { color: t.inkSoft, fontSize: 14 },
    itemWidth: 16,
    itemHeight: 10,
  },
  grid: { left: 110, right: 60, top: 130, bottom: 100 },
  xAxis: {
    type: "category",
    data: axisLabels,
    boundaryGap: true,
    name: "Trading date",
    nameLocation: "middle",
    nameGap: 44,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14, interval: "auto" },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: false },
  },
  yAxis: {
    type: "value",
    name: "Price (USD)",
    nameLocation: "middle",
    nameGap: 64,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    min: Math.floor((lowerLane - pricePad * 3.5) / 10) * 10,
    max: Math.ceil((upperLane + pricePad * 3.5) / 10) * 10,
    axisLabel: { color: t.inkSoft, fontSize: 14, formatter: "${value}" },
    axisLine: { show: false },
    axisTick: { show: false },
    splitLine: { lineStyle: { color: t.grid } },
  },
  tooltip: { trigger: "item" },
  series: [
    {
      name: "Price",
      type: "candlestick",
      data: candles,
      itemStyle: {
        color: t.palette[0], // bullish (close > open) — brand green, finance semantic
        color0: t.palette[4], // bearish (close < open) — matte red, finance semantic
        borderColor: t.palette[0],
        borderColor0: t.palette[4],
      },
    },
    ...eventSeries,
    ...labelSeries,
  ],
});
