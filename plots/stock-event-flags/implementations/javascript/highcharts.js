// anyplot.ai
// stock-event-flags: Stock Chart with Event Flags
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-08-26

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const DATE = "date"; // role: date
const CLOSE = "close"; // role: close
const EVENT_DATE = "event_date"; // role: event_date
const EVENT_TYPE = "event_type"; // role: event_type
const EVENT_LABEL = "event_label"; // role: event_label

// Seeded generator: the browser has no seedable Math.random
function makeLcg(seed) {
  let state = seed >>> 0;
  return function lcg() {
    state = (1103515245 * state + 12345) >>> 0;
    return state / 4294967296;
  };
}

// Data: one trading year for a fictional tech company, one row per trading day;
// the event columns are null on days without an event
const TRADING_DAYS = 190;
const rng = makeLcg(20260826);
const eventAt = {
  10: ["earnings", "Q4 Earnings Beat"],
  34: ["news", "AI Chip Unveiled"],
  49: ["dividend", "Ex-Div $0.24"],
  71: ["earnings", "Q1 Earnings Miss"],
  96: ["split", "2-for-1 Split"],
  119: ["dividend", "Ex-Div $0.26"],
  141: ["earnings", "Q2 Earnings Beat"],
  169: ["news", "Analyst Upgrade"],
};
const days = [];
const cursor = new Date(Date.UTC(2024, 0, 2));
while (days.length < TRADING_DAYS) {
  const weekday = cursor.getUTCDay();
  if (weekday !== 0 && weekday !== 6) days.push(cursor.toISOString().slice(0, 10));
  cursor.setUTCDate(cursor.getUTCDate() + 1);
}
let price = 148;
const data = days.map((iso, i) => {
  price = Math.max(30, price * 1.00065 + (rng() - 0.5) * 4.4 * 0.4);
  const [type, label] = eventAt[i] ?? [null, null];
  return {
    [DATE]: iso,
    [CLOSE]: Math.round(price * 100) / 100,
    [EVENT_DATE]: type ? iso : null,
    [EVENT_TYPE]: type,
    [EVENT_LABEL]: label,
  };
});

// Plot: reads only data and the constants above
function hexToRgba(hex, alpha) {
  const r = parseInt(hex.slice(1, 3), 16);
  const g = parseInt(hex.slice(3, 5), 16);
  const b = parseInt(hex.slice(5, 7), 16);
  return `rgba(${r}, ${g}, ${b}, ${alpha})`;
}

const priceRows = data.filter((d) => d[DATE] != null && d[CLOSE] != null);
const events = data.filter((d) => d[EVENT_DATE] != null);
const eventTime = (d) => new Date(d[EVENT_DATE]).getTime();

// One series per event type, in legend order; marker shape and color both tell types apart
const EVENT_STYLE = {
  earnings: { name: "Earnings", color: t.palette[1], symbol: "triangle" },
  dividend: { name: "Dividend", color: t.palette[2], symbol: "diamond" },
  split: { name: "Stock Split", color: t.palette[3], symbol: "square" },
  news: { name: "News", color: t.palette[5], symbol: "circle" },
};
const eventSeries = Object.entries(EVENT_STYLE).map(([type, style]) => ({
  name: style.name,
  type: "scatter",
  data: events
    .map((d, idx) => ({ d, idx }))
    .filter(({ d }) => d[EVENT_TYPE] === type)
    .map(({ d, idx }) => ({
      x: eventTime(d),
      y: d[CLOSE],
      label: d[EVENT_LABEL],
      // alternate flag heights so neighbouring labels never collide
      dataLabels: { y: idx % 2 === 0 ? -60 : -96 },
    })),
  color: style.color,
  marker: { symbol: style.symbol },
  dataLabels: { borderColor: style.color },
  zIndex: 3,
}));

// Dashed connector from each flag down to its trading date, theme-adaptive.
const connectorColor = hexToRgba(t.ink, 0.3);

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "line",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "stock-event-flags · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  xAxis: {
    type: "datetime",
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    plotLines: events.map((d) => ({
      value: eventTime(d),
      color: connectorColor,
      dashStyle: "Dash",
      width: 1,
      zIndex: 2,
    })),
  },
  yAxis: {
    title: {
      text: "Close Price (USD)",
      style: { color: t.inkSoft, fontSize: "16px" },
    },
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    maxPadding: 0.38,
    minPadding: 0.08,
  },
  legend: {
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  tooltip: {
    backgroundColor: t.elevatedBg,
    borderColor: t.inkSoft,
    style: { color: t.ink },
    xDateFormat: "%b %e, %Y",
  },
  plotOptions: {
    series: { animation: false },
    line: { marker: { enabled: false } },
    scatter: {
      marker: { radius: 7, lineWidth: 1.5, lineColor: t.pageBg },
      dataLabels: {
        enabled: true,
        format: "{point.label}",
        verticalAlign: "bottom",
        align: "center",
        backgroundColor: t.elevatedBg,
        borderRadius: 4,
        borderWidth: 1,
        padding: 6,
        style: {
          color: t.ink,
          fontSize: "13px",
          fontWeight: "600",
          textOutline: "none",
        },
      },
    },
  },
  series: [
    {
      name: "Close Price",
      type: "line",
      data: priceRows.map((d) => [new Date(d[DATE]).getTime(), d[CLOSE]]),
      color: t.palette[0],
      lineWidth: 2.5,
      zIndex: 1,
    },
    ...eventSeries,
  ],
});
