// anyplot.ai
// stock-event-flags: Stock Chart with Event Flags
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;
const inkMuted = t.theme === "light" ? "#6B6A63" : "#A8A79F";
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 110, right: 60, bottom: 70, left: 100 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Columns: set these to your data's column names
const DATE = "Trading Date (2025)"; // role: date
const CLOSE = "Closing Price (USD)"; // role: close
const EVENT_DATE = "Event date"; // role: event_date
const EVENT_TYPE = "Event type"; // role: event_type
const EVENT_LABEL = "Event label"; // role: event_label

// Deterministic LCG (no seeded Math.random in the browser)
let seed = 42;
function rand() {
  seed = (seed * 1103515245 + 12345) & 0x7fffffff;
  return seed / 0x7fffffff;
}

// Data: replace this block with your own records, one row per trading day;
// the event columns are null on days without an event
const TRADING_DAYS = 180;
const EVENTS = {
  "2025-01-28": ["earnings", "Q4 Earnings Beat"],
  "2025-02-13": ["dividend", "Dividend $0.24"],
  "2025-03-04": ["news", "Product Launch"],
  "2025-04-07": ["split", "3-for-1 Split"],
  "2025-04-24": ["earnings", "Q1 Earnings Miss"],
  "2025-05-16": ["dividend", "Dividend $0.26"],
  "2025-06-10": ["news", "Analyst Upgrade"],
  "2025-07-01": ["news", "Regulatory Filing"],
  "2025-07-24": ["earnings", "Q2 Earnings Beat"],
  "2025-08-22": ["dividend", "Dividend $0.28"],
};
// Monday-to-Friday dates only, starting on Thursday 2 January 2025
const days = [];
for (let t0 = Date.UTC(2025, 0, 2); days.length < TRADING_DAYS; t0 += 86400000) {
  const weekday = new Date(t0).getUTCDay();
  if (weekday !== 0 && weekday !== 6) days.push(new Date(t0).toISOString().slice(0, 10));
}
const launchAt = days.indexOf("2025-03-04");
const upgradeAt = days.indexOf("2025-06-10");
let price = 142;
const data = days.map((day, i) => {
  const shock = (rand() - 0.5) * 4.2;
  // the price rise around the product launch and the dip at the analyst upgrade stay at their flags
  const bump = i > launchAt - 3 && i < launchAt + 3 ? 6 : i > upgradeAt - 3 && i < upgradeAt + 3 ? -5 : 0;
  price = Math.max(60, price + 0.06 + shock + bump * 0.2);
  const [type, label] = EVENTS[day] ?? [null, null];
  return {
    [DATE]: day,
    [CLOSE]: price,
    [EVENT_DATE]: type ? day : null,
    [EVENT_TYPE]: type,
    [EVENT_LABEL]: label,
  };
});

// Plot: reads only data and the constants above
const series = data
  .filter((d) => d[DATE] != null && d[CLOSE] != null)
  .map((d) => ({ date: new Date(d[DATE]), close: d[CLOSE] }));
const closeAt = d3.bisector((d) => d.date).center;

// Event types in a fixed preferred order get their Imprint positions; unknown ones follow
const TYPE_ORDER = ["earnings", "dividend", "split", "news"];
const TYPE_SYMBOL = { earnings: "▲", dividend: "$", split: "✂", news: "★" };
const types = [...new Set(data.filter((e) => e[EVENT_TYPE] != null).map((e) => e[EVENT_TYPE]))].sort((a, b) => {
  const ia = TYPE_ORDER.indexOf(a);
  const ib = TYPE_ORDER.indexOf(b);
  return (ia < 0 ? 99 : ia) - (ib < 0 ? 99 : ib);
});
const eventColor = d3.scaleOrdinal().domain(types).range(t.palette.slice(1)); // position 1 is the price line's color
const flags = data
  .filter((e) => e[EVENT_DATE] != null && e[EVENT_TYPE] != null)
  .map((e, i) => {
    const date = new Date(e[EVENT_DATE]);
    return {
      date,
      close: series[closeAt(series, date)].close,
      type: e[EVENT_TYPE],
      label: e[EVENT_LABEL],
      side: i % 2 === 0 ? "up" : "down",
    };
  });

// --- SVG mount ----------------------------------------------------------------
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// --- Scales -------------------------------------------------------------------
const closes = series.map((d) => d.close);
const x = d3.scaleUtc().domain(d3.extent(series, (d) => d.date)).range([0, iw]);
const y = d3
  .scaleLinear()
  .domain([d3.min(closes) - 8, d3.max(closes) + 8])
  .nice()
  .range([ih, 0]);

// --- Gridlines (y only) -------------------------------------------------------
g.append("g")
  .attr("class", "grid")
  .call(d3.axisLeft(y).tickSize(-iw).tickFormat(""))
  .selectAll("line")
  .attr("stroke", t.grid);
g.select(".grid .domain").remove();

// --- Axes ---------------------------------------------------------------------
const xAxis = g
  .append("g")
  .attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(x).ticks(d3.utcMonth.every(1)).tickFormat(d3.utcFormat("%b")));
const yAxis = g.append("g").call(d3.axisLeft(y).tickFormat((v) => `$${v.toFixed(0)}`));
for (const ax of [xAxis, yAxis]) {
  ax.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
  ax.selectAll("line").attr("stroke", t.inkSoft);
  ax.select(".domain").attr("stroke", t.inkSoft);
}

// --- Axis labels --------------------------------------------------------------
g.append("text")
  .attr("x", iw / 2)
  .attr("y", ih + 56)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text(DATE);
g.append("text")
  .attr("transform", "rotate(-90)")
  .attr("x", -ih / 2)
  .attr("y", -72)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text(CLOSE);

// --- Price line ---------------------------------------------------------------
const line = d3
  .line()
  .x((d) => x(d.date))
  .y((d) => y(d.close))
  .curve(d3.curveMonotoneX);

g.append("path")
  .datum(series)
  .attr("fill", "none")
  .attr("stroke", t.palette[0])
  .attr("stroke-width", 3)
  .attr("d", line);

// --- Event flags: connector, marker at price, flag box above/below ------------
// Flags sit in two fixed lanes at the top/bottom of the plot area (alternating
// by event index) so they never obscure the price line; a dashed connector
// ties each flag to its exact date/price on the line.
const FLAG_W = 172;
const FLAG_H = 46;
const LANE_UP_TOP = 6;
const LANE_DOWN_TOP = ih - FLAG_H - 6;
const boxTop = (d) => (d.side === "up" ? LANE_UP_TOP : LANE_DOWN_TOP);

const flagGroups = g
  .append("g")
  .attr("class", "event-flags")
  .selectAll("g.flag")
  .data(flags)
  .join("g")
  .attr("class", "flag")
  .attr("transform", (d) => `translate(${x(d.date)},0)`);

// Native tooltip with the full event details
flagGroups.append("title").text((d) => `${d.label} (${d.type}) · ${d3.utcFormat("%Y-%m-%d")(d.date)}`);

// Vertical dashed connector from flag to price point
flagGroups
  .append("line")
  .attr("y1", (d) => (d.side === "up" ? LANE_UP_TOP + FLAG_H : LANE_DOWN_TOP))
  .attr("y2", (d) => y(d.close))
  .attr("stroke", (d) => eventColor(d.type))
  .attr("stroke-width", 1.5)
  .attr("stroke-dasharray", "4,4")
  .attr("opacity", 0.7);

// Marker dot at the price/date intersection
flagGroups
  .append("circle")
  .attr("cy", (d) => y(d.close))
  .attr("r", 5)
  .attr("fill", (d) => eventColor(d.type))
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 1.5);

// Flag box (rounded rect + icon + label + date)
flagGroups
  .append("rect")
  .attr("x", -FLAG_W / 2)
  .attr("y", boxTop)
  .attr("width", FLAG_W)
  .attr("height", FLAG_H)
  .attr("rx", 8)
  .attr("fill", t.elevatedBg)
  .attr("stroke", (d) => eventColor(d.type))
  .attr("stroke-width", 1.5);
flagGroups
  .append("text")
  .attr("x", -FLAG_W / 2 + 12)
  .attr("y", (d) => boxTop(d) + 19)
  .attr("fill", (d) => eventColor(d.type))
  .style("font-size", "16px")
  .style("font-weight", "700")
  .text((d) => TYPE_SYMBOL[d.type] ?? "●");
flagGroups
  .append("text")
  .attr("x", -FLAG_W / 2 + 30)
  .attr("y", (d) => boxTop(d) + 19)
  .attr("fill", t.ink)
  .style("font-size", "14px")
  .style("font-weight", "600")
  .text((d) => d.label);
flagGroups
  .append("text")
  .attr("x", -FLAG_W / 2 + 12)
  .attr("y", (d) => boxTop(d) + 36)
  .attr("fill", inkMuted)
  .style("font-size", "13px")
  .text((d) => d3.utcFormat("%b %-d")(d.date));

// --- Legend (event-type color key) --------------------------------------------
const legend = svg.append("g").attr("transform", `translate(${margin.left}, ${margin.top - 58})`);
let lx = 0;
types.forEach((type) => {
  const name = type.charAt(0).toUpperCase() + type.slice(1);
  const li = legend.append("g").attr("transform", `translate(${lx},0)`);
  li.append("rect").attr("width", 16).attr("height", 16).attr("rx", 3).attr("fill", eventColor(type));
  li.append("text")
    .attr("x", 24)
    .attr("y", 13)
    .attr("fill", t.inkSoft)
    .style("font-size", "14px")
    .text(name);
  lx += 24 + name.length * 8 + 36;
});

// --- Title --------------------------------------------------------------------
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 44)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text("Tech Stock 2025 · stock-event-flags · javascript · d3 · anyplot.ai");
