// anyplot.ai
// drawdown-basic: Drawdown Chart
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 90, right: 60, bottom: 70, left: 90 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Columns: set these to your data's column names
const DATE = "Date"; // role: date
const PRICE = "Portfolio value (NAV)"; // role: price

// Data: replace this block with your own records, one object per row
let seed = 42;
function rand() {
  seed = (seed * 1103515245 + 12345) & 0x7fffffff;
  return seed / 0x7fffffff;
}
function gaussian() {
  const u1 = Math.max(rand(), 1e-9);
  const u2 = rand();
  return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
}
const N_DAYS = 756; // ~3 years of trading days
let nav = 100;
const data = Array.from({ length: N_DAYS }, (_, i) => {
  if (i > 0) nav *= 1 + 0.0003 + 0.011 * gaussian();
  const day = new Date(Date.UTC(2023, 0, 2 + 7 * Math.floor(i / 5) + (i % 5)));
  return { [DATE]: day.toISOString().slice(0, 10), [PRICE]: nav };
});

// Plot: reads only data and the constants above
const series = data
  .filter((d) => d[DATE] != null && d[PRICE] != null)
  .map((d) => ({ date: new Date(d[DATE]), value: d[PRICE] }));

// Drawdown as percentage decline from the running maximum.
let runningMax = series[0].value;
const drawdowns = series.map((d) => {
  runningMax = Math.max(runningMax, d.value);
  return ((d.value - runningMax) / runningMax) * 100;
});
const points = series.map((d, i) => ({ date: d.date, drawdown: drawdowns[i] }));

// Maximum drawdown: the trough with the deepest decline.
let troughIdx = 0;
for (let i = 1; i < drawdowns.length; i++) {
  if (drawdowns[i] < drawdowns[troughIdx]) troughIdx = i;
}
// Peak preceding the trough (last point where drawdown was ~0 before the trough).
let peakIdx = troughIdx;
for (let i = troughIdx; i >= 0; i--) {
  if (drawdowns[i] >= -1e-9) {
    peakIdx = i;
    break;
  }
  peakIdx = i;
}
// Recovery: first point after the trough where drawdown returns to zero.
let recoveryIdx = -1;
for (let i = troughIdx; i < drawdowns.length; i++) {
  if (drawdowns[i] >= -1e-9) {
    recoveryIdx = i;
    break;
  }
}

// Key statistics required by spec: max drawdown %, duration, and recovery time.
const maxDDDuration = troughIdx - peakIdx;
const recoveryTime = recoveryIdx >= 0 ? recoveryIdx - troughIdx : null;

// Recoveries worth marking: a drawdown deeper than this threshold returning to zero.
const MIN_MARKED_DEPTH = -5; // percent
let episodeDepth = 0;
const markedRecoveries = [];
drawdowns.forEach((dd, i) => {
  if (dd < -1e-9) {
    episodeDepth = Math.min(episodeDepth, dd);
  } else {
    if (i > 0 && drawdowns[i - 1] < -1e-9 && episodeDepth < MIN_MARKED_DEPTH) markedRecoveries.push(i);
    episodeDepth = 0;
  }
});

// --- Scales -------------------------------------------------------------------
const x = d3
  .scaleUtc()
  .domain(d3.extent(points, (d) => d.date))
  .range([0, iw]);
const y = d3
  .scaleLinear()
  .domain([d3.min(drawdowns) * 1.15, 0])
  .nice()
  .range([ih, 0]);

// --- SVG mount ----------------------------------------------------------------
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// --- Y gridlines (drawdown %) --------------------------------------------------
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

// --- Drawdown area fill (semi-transparent loss red, fading toward zero) -------
svg
  .append("defs")
  .append("linearGradient")
  .attr("id", "drawdown-fill-gradient")
  .attr("x1", "0%")
  .attr("y1", "0%")
  .attr("x2", "0%")
  .attr("y2", "100%")
  .call((gradient) => {
    gradient.append("stop").attr("offset", "0%").attr("stop-color", t.palette[4]).attr("stop-opacity", 0.06);
    gradient.append("stop").attr("offset", "100%").attr("stop-color", t.palette[4]).attr("stop-opacity", 0.38);
  });

const area = d3
  .area()
  .x((d) => x(d.date))
  .y0(y(0))
  .y1((d) => y(d.drawdown))
  .curve(d3.curveLinear);

g.append("path").datum(points).attr("d", area).attr("fill", "url(#drawdown-fill-gradient)");

// --- Drawdown line --------------------------------------------------------------
const line = d3
  .line()
  .x((d) => x(d.date))
  .y((d) => y(d.drawdown))
  .curve(d3.curveLinear);

g.append("path")
  .datum(points)
  .attr("d", line)
  .attr("fill", "none")
  .attr("stroke", t.palette[4])
  .attr("stroke-width", 2.5)
  .attr("stroke-linejoin", "round");

// --- Zero baseline --------------------------------------------------------------
g.append("line")
  .attr("x1", 0)
  .attr("x2", iw)
  .attr("y1", y(0))
  .attr("y2", y(0))
  .attr("stroke", t.ink)
  .attr("stroke-width", 1.5);

// --- Recovery markers: every return to zero after a drawdown deeper than 5 % ----
g.append("g")
  .selectAll("circle")
  .data(markedRecoveries.filter((i) => i !== recoveryIdx).map((i) => points[i]))
  .join("circle")
  .attr("cx", (d) => x(d.date))
  .attr("cy", y(0))
  .attr("r", 4)
  .attr("fill", t.pageBg)
  .attr("stroke", t.palette[0])
  .attr("stroke-width", 2);

// The recovery from the maximum drawdown gets the larger, labelled marker.
if (recoveryIdx >= 0) {
  g.append("circle")
    .attr("cx", x(points[recoveryIdx].date))
    .attr("cy", y(0))
    .attr("r", 6)
    .attr("fill", t.pageBg)
    .attr("stroke", t.palette[0])
    .attr("stroke-width", 2.5);

  g.append("text")
    .attr("x", x(points[recoveryIdx].date))
    .attr("y", y(0) - 16)
    .attr("text-anchor", "middle")
    .attr("fill", t.palette[0])
    .style("font-size", "14px")
    .style("font-weight", "600")
    .text("Recovery from max drawdown");
}

// --- Maximum drawdown marker + annotation ----------------------------------------
g.append("circle")
  .attr("cx", x(points[troughIdx].date))
  .attr("cy", y(drawdowns[troughIdx]))
  .attr("r", 7)
  .attr("fill", t.palette[4])
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 2);

const troughLabel = g.append("g").attr("transform", `translate(${x(points[troughIdx].date)},${y(drawdowns[troughIdx])})`);
troughLabel
  .append("text")
  .attr("x", 0)
  .attr("y", 32)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .style("font-weight", "700")
  .text(`Max drawdown: ${drawdowns[troughIdx].toFixed(1)}%`);

// --- Hover targets: invisible circles at every day, native SVG <title> tooltip ----
const dayFormat = d3.utcFormat("%b %-d, %Y");
g.append("g")
  .selectAll("circle")
  .data(points)
  .join("circle")
  .attr("cx", (d) => x(d.date))
  .attr("cy", (d) => y(d.drawdown))
  .attr("r", 6)
  .attr("fill", "transparent")
  .append("title")
  .text((d) => `${dayFormat(d.date)}: drawdown ${d.drawdown.toFixed(1)}%`);

// --- Axes ------------------------------------------------------------------------
const xAxis = g
  .append("g")
  .attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(x).ticks(8).tickFormat(d3.utcFormat("%b %Y")));
const yAxis = g.append("g").call(d3.axisLeft(y).ticks(6).tickFormat((d) => `${d}%`));

for (const ax of [xAxis, yAxis]) {
  ax.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
  ax.selectAll("line").attr("stroke", t.grid);
  ax.select(".domain").attr("stroke", t.inkSoft);
}
xAxis.selectAll(".tick line").remove();
yAxis.selectAll(".tick line").remove();

// --- Axis labels -------------------------------------------------------------------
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
  .attr("y", -64)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text("Drawdown from Peak (%)");

// --- Title ----------------------------------------------------------------------
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 46)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text("drawdown-basic · javascript · d3 · anyplot.ai");

// --- Key statistics callout (spec-required: max DD %, duration, recovery time) ---
const recoveryText = recoveryTime !== null ? `${recoveryTime} trading days` : "not yet recovered";
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 72)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "15px")
  .text(
    `Max drawdown: ${drawdowns[troughIdx].toFixed(1)}%  ·  Duration: ${maxDDDuration} trading days  ·  Recovery: ${recoveryText}`,
  );
