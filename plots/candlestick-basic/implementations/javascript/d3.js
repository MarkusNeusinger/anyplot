// anyplot.ai
// candlestick-basic: Basic Candlestick Chart
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 90, right: 60, bottom: 80, left: 100 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Fixed-seed LCG: the browser has no seeded RNG
function lcg(seed) {
  let state = seed;
  return () => {
    state = (state * 1664525 + 1013904223) % 4294967296;
    return state / 4294967296;
  };
}

// Columns: set these to your data's column names
const DATE = "Trading Date"; // role: date
const OPEN = "Open"; // role: open
const HIGH = "High"; // role: high
const LOW = "Low"; // role: low
const CLOSE = "Close"; // role: close
const PRICE_LABEL = "Share Price (USD)";

// Data: replace this block with your own records, one object per row
const rand = lcg(42);
let price = 182;
const data = Array.from({ length: 40 }, (_, i) => {
  const drift = (rand() - 0.48) * 6;
  const open = price;
  const close = Math.max(5, open + drift);
  const wickUp = rand() * 3.5;
  const wickDown = rand() * 3.5;
  price = close;
  return {
    // Trading days only: start on a Monday, skip each Saturday and Sunday
    [DATE]: new Date(Date.UTC(2025, 8, 8 + i + 2 * Math.floor(i / 5))).toISOString().slice(0, 10),
    [OPEN]: open,
    [HIGH]: Math.max(open, close) + wickUp,
    [LOW]: Math.max(1, Math.min(open, close) - wickDown),
    [CLOSE]: close,
  };
});

// Plot: reads only data and the constants above
const candles = data.filter((d) => d[DATE] != null && d[OPEN] != null && d[CLOSE] != null);
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// Scales
const x = d3
  .scaleBand()
  .domain(candles.map((d) => d[DATE]))
  .range([0, iw])
  .padding(0.35);

const yMin = d3.min(candles, (d) => d[LOW]);
const yMax = d3.max(candles, (d) => d[HIGH]);
const yPad = (yMax - yMin) * 0.08;
const y = d3
  .scaleLinear()
  .domain([yMin - yPad, yMax + yPad])
  .nice()
  .range([ih, 0]);

// Gridlines (y-axis only, subtle)
g.append("g")
  .selectAll("line")
  .data(y.ticks(6))
  .join("line")
  .attr("x1", 0)
  .attr("x2", iw)
  .attr("y1", (d) => y(d))
  .attr("y2", (d) => y(d))
  .attr("stroke", t.grid)
  .attr("stroke-width", 1);

// Axes (dates are ISO strings, formatted in UTC)
const tickEvery = Math.ceil(candles.length / 10);
const xTickDates = candles.filter((_, i) => i % tickEvery === 0).map((d) => d[DATE]);
const xAxis = g
  .append("g")
  .attr("transform", `translate(0,${ih})`)
  .call(
    d3
      .axisBottom(x)
      .tickValues(xTickDates)
      .tickFormat((d) => d3.utcFormat("%b %d")(new Date(d))),
  );
const yAxis = g.append("g").call(d3.axisLeft(y).ticks(6).tickFormat((d) => `$${d.toFixed(0)}`));
for (const ax of [xAxis, yAxis]) {
  ax.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
  ax.selectAll("line").attr("stroke", t.grid);
  ax.select(".domain").attr("stroke", t.inkSoft);
}
xAxis.selectAll("text").attr("transform", "rotate(-30)").style("text-anchor", "end");

// Candlesticks: bullish hollow green, bearish filled red (hue and fill style
// both carry the signal, so it survives colour-vision deficiency)
const bullColor = t.palette[0]; // Imprint position 1 (brand green): up periods
const bearColor = t.palette[4]; // Imprint red, the semantic loss anchor: down periods
const wickWidth = 2;
const bodyWidth = Math.max(3, x.bandwidth());

const candleG = g
  .selectAll(".candle")
  .data(candles)
  .join("g")
  .attr("class", "candle")
  .attr("transform", (d) => `translate(${x(d[DATE]) + x.bandwidth() / 2},0)`);

candleG
  .append("line")
  .attr("y1", (d) => y(d[HIGH]))
  .attr("y2", (d) => y(d[LOW]))
  .attr("stroke", (d) => (d[CLOSE] >= d[OPEN] ? bullColor : bearColor))
  .attr("stroke-width", wickWidth);

candleG
  .append("rect")
  .attr("x", -bodyWidth / 2)
  .attr("y", (d) => y(Math.max(d[OPEN], d[CLOSE])))
  .attr("width", bodyWidth)
  .attr("height", (d) => Math.max(1.5, Math.abs(y(d[OPEN]) - y(d[CLOSE]))))
  .attr("fill", (d) => (d[CLOSE] >= d[OPEN] ? t.pageBg : bearColor))
  .attr("stroke", (d) => (d[CLOSE] >= d[OPEN] ? bullColor : bearColor))
  .attr("stroke-width", (d) => (d[CLOSE] >= d[OPEN] ? 2 : 0));

// Legend (bullish / bearish)
const legend = svg.append("g").attr("transform", `translate(${margin.left},${margin.top - 46})`);
const legendItems = [
  { label: "Bullish (close ≥ open)", color: bullColor, hollow: true },
  { label: "Bearish (close < open)", color: bearColor, hollow: false },
];
let lx = 0;
for (const item of legendItems) {
  const item_g = legend.append("g").attr("transform", `translate(${lx},0)`);
  item_g
    .append("rect")
    .attr("width", 20)
    .attr("height", 20)
    .attr("fill", item.hollow ? t.pageBg : item.color)
    .attr("stroke", item.color)
    .attr("stroke-width", item.hollow ? 2 : 0);
  item_g
    .append("text")
    .attr("x", 28)
    .attr("y", 15)
    .attr("fill", t.inkSoft)
    .style("font-size", "14px")
    .text(item.label);
  lx += 28 + item.label.length * 8 + 40;
}

// Axis labels
g.append("text")
  .attr("x", iw / 2)
  .attr("y", ih + 64)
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
  .text(PRICE_LABEL);

// Title
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 44)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text("candlestick-basic · javascript · d3 · anyplot.ai");
