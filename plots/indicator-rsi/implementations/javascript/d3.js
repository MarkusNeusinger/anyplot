// anyplot.ai
// indicator-rsi: RSI Technical Indicator Chart
// Library: d3 7.9.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-05

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 90, right: 60, bottom: 70, left: 80 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Constants
const LOOKBACK = 14; // standard RSI lookback period
const OVERBOUGHT = 70;
const OVERSOLD = 30;
const CENTERLINE = 50;

// Columns: set these to your data's column names
const DATE = "Trading Date"; // role: date
const RSI = "RSI"; // role: rsi

// Data: replace this block with your own records, one object per row
// (dates as ISO strings, absent values as null)
// Deterministic LCG (browser has no seeded Math.random)
function lcg(seed) {
  let state = seed;
  return () => {
    state = (state * 1664525 + 1013904223) % 4294967296;
    return state / 4294967296;
  };
}
function computeRsi(series, period) {
  const rsi = new Array(series.length).fill(null);
  let gainSum = 0;
  let lossSum = 0;
  for (let i = 1; i <= period; i++) {
    const change = series[i] - series[i - 1];
    if (change > 0) gainSum += change;
    else lossSum -= change;
  }
  let avgGain = gainSum / period;
  let avgLoss = lossSum / period;
  rsi[period] = avgLoss === 0 ? 100 : 100 - 100 / (1 + avgGain / avgLoss);
  for (let i = period + 1; i < series.length; i++) {
    const change = series[i] - series[i - 1];
    const gain = change > 0 ? change : 0;
    const loss = change < 0 ? -change : 0;
    avgGain = (avgGain * (period - 1) + gain) / period;
    avgLoss = (avgLoss * (period - 1) + loss) / period;
    rsi[i] = avgLoss === 0 ? 100 : 100 - 100 / (1 + avgGain / avgLoss);
  }
  return rsi;
}
const rand = lcg(42);
const prices = [180];
for (let i = 1; i < 121; i++) {
  prices.push(prices[i - 1] + Math.sin(i / 9) * 0.9 + (rand() - 0.5) * 3.2);
}
const startMs = Date.UTC(2025, 5, 2);
const data = computeRsi(prices, LOOKBACK).map((value, i) => ({
  [DATE]: new Date(startMs + i * 86400000).toISOString().slice(0, 10),
  [RSI]: value,
}));

// Plot: reads only data and the constants above
const days = data.filter((d) => d[DATE] != null && d[RSI] != null).map((d) => ({ date: new Date(d[DATE]), value: d[RSI] }));
const numDays = data.length;

// --- SVG mount ---------------------------------------------------------------
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// --- Scales -------------------------------------------------------------------
const x = d3
  .scaleUtc()
  .domain(d3.extent(days, (d) => d.date))
  .range([0, iw]);
const y = d3.scaleLinear().domain([0, 100]).range([ih, 0]);

// --- Zone shading (overbought 70-100, oversold 0-30) --------------------------
g.append("rect")
  .attr("x", 0)
  .attr("y", y(100))
  .attr("width", iw)
  .attr("height", y(OVERBOUGHT) - y(100))
  .attr("fill", t.palette[4])
  .attr("opacity", 0.1);

g.append("rect")
  .attr("x", 0)
  .attr("y", y(OVERSOLD))
  .attr("width", iw)
  .attr("height", y(0) - y(OVERSOLD))
  .attr("fill", t.palette[2])
  .attr("opacity", 0.1);

// --- Threshold + centerline lines ---------------------------------------------
// Labels sit at the left edge (day 14+) where the series has more headroom
// before its terminal value, avoiding the right-edge collision with the line.
const thresholds = [
  { level: OVERBOUGHT, label: `Overbought (${OVERBOUGHT})`, lineColor: t.palette[4], labelColor: t.palette[4] },
  { level: CENTERLINE, label: `Centerline (${CENTERLINE})`, lineColor: t.grid, labelColor: t.inkSoft },
  { level: OVERSOLD, label: `Oversold (${OVERSOLD})`, lineColor: t.palette[2], labelColor: t.palette[2] },
];

for (const th of thresholds) {
  g.append("line")
    .attr("x1", 0)
    .attr("x2", iw)
    .attr("y1", y(th.level))
    .attr("y2", y(th.level))
    .attr("stroke", th.lineColor)
    .attr("stroke-width", th.level === CENTERLINE ? 1.5 : 2)
    .attr("stroke-dasharray", th.level === CENTERLINE ? "2,4" : "6,4")
    .attr("opacity", th.level === CENTERLINE ? 0.6 : 0.85);

  g.append("text")
    .attr("x", 4)
    .attr("y", y(th.level) - 8)
    .attr("text-anchor", "start")
    .attr("fill", th.labelColor)
    .style("font-size", "13px")
    .style("font-weight", "600")
    .text(th.label);
}

// --- Axes -----------------------------------------------------------------
const xAxis = g
  .append("g")
  .attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(x).ticks(7).tickFormat(d3.utcFormat("%b %d")));
const yAxis = g.append("g").call(d3.axisLeft(y).tickValues([0, OVERSOLD, CENTERLINE, OVERBOUGHT, 100]));

for (const ax of [xAxis, yAxis]) {
  ax.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
  ax.selectAll("line").attr("stroke", t.grid);
  ax.select(".domain").attr("stroke", t.inkSoft);
}
xAxis.selectAll(".tick line").remove();
yAxis.selectAll(".tick line").remove();

// --- RSI line ---------------------------------------------------------------
const line = d3
  .line()
  .x((d) => x(d.date))
  .y((d) => y(d.value))
  .curve(d3.curveMonotoneX);

g.append("path").datum(days).attr("fill", "none").attr("stroke", t.palette[0]).attr("stroke-width", 3).attr("d", line);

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
  .attr("y", -56)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text(RSI);

// --- Title + subtitle -----------------------------------------------------
const title = "indicator-rsi · javascript · d3 · anyplot.ai";
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 44)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text(title);

svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 68)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "14px")
  .text(`${LOOKBACK}-period RSI on a synthetic ${numDays}-day daily close series`);
