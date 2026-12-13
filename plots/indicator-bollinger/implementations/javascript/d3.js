// anyplot.ai
// indicator-bollinger: Bollinger Bands Indicator Chart
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 100, right: 240, bottom: 80, left: 100 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Constants
const WINDOW = 20; // standard Bollinger period
const K = 2; // standard deviation multiple
const SQUEEZE_SPAN = 11; // trading days highlighted around the narrowest band

// Columns: set these to your data's column names
const DATE = "Trading Date"; // role: date
const CLOSE = "Closing Price (USD)"; // role: close

// Data: replace this block with your own records, one object per row
let seed = 20260902;
function lcg() {
  seed = (seed * 1664525 + 1013904223) % 4294967296;
  return seed / 4294967296;
}
const closes = [186.4];
for (let i = 1; i < 120; i += 1) {
  const squeeze = i >= 55 && i < 70 ? 0.35 : 1; // narrower shocks mid-series
  const drift = 0.12 + 0.35 * Math.sin(i / 22);
  closes.push(Math.max(60, closes[i - 1] + drift + (lcg() - 0.5) * 5.5 * squeeze));
}
// Trading days only: weekends are skipped, so each row is one business day
const tradingDays = [];
for (let day = Date.UTC(2024, 2, 1); tradingDays.length < closes.length; day += 86400000) {
  const weekday = new Date(day).getUTCDay();
  if (weekday !== 0 && weekday !== 6) tradingDays.push(new Date(day).toISOString().slice(0, 10));
}
const data = closes.map((c, i) => ({ [DATE]: tradingDays[i], [CLOSE]: c }));

// Plot: reads only data and the constants above
const rows = data
  .filter((d) => d[DATE] != null && d[CLOSE] != null)
  .map((d) => ({ date: new Date(d[DATE]), close: d[CLOSE] }));
const dates = rows.map((d) => d.date);
for (let i = WINDOW - 1; i < rows.length; i += 1) {
  const windowSlice = rows.slice(i - WINDOW + 1, i + 1).map((d) => d.close);
  const mean = d3.mean(windowSlice);
  const std = d3.deviation(windowSlice);
  Object.assign(rows[i], { sma: mean, upper: mean + K * std, lower: mean - K * std });
}
const bandData = rows.filter((d) => d.sma !== undefined);

// --- SVG mount ---------------------------------------------------------------
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// --- Scales --------------------------------------------------------------------
const x = d3.scaleUtc().domain(d3.extent(dates)).range([0, iw]);
const y = d3
  .scaleLinear()
  .domain([d3.min(rows, (d) => d.lower ?? d.close), d3.max(rows, (d) => d.upper ?? d.close)])
  .nice()
  .range([ih, 0]);

// --- Volatility squeeze annotation (spec-sanctioned callout) -------------------
// Centered on the day with the narrowest band, so it follows the data.
const narrowest = d3.least(bandData, (d) => d.upper - d.lower);
if (narrowest) {
  const squeezeIdx = rows.indexOf(narrowest);
  const half = Math.floor(SQUEEZE_SPAN / 2);
  const squeezeX0 = x(dates[Math.max(WINDOW - 1, squeezeIdx - half)]);
  const squeezeX1 = x(dates[Math.min(rows.length - 1, squeezeIdx + half)]);
  g.append("rect")
    .attr("x", squeezeX0)
    .attr("y", 0)
    .attr("width", squeezeX1 - squeezeX0)
    .attr("height", ih)
    .attr("fill", t.ink)
    .attr("fill-opacity", 0.05);

  g.append("text")
    .attr("x", (squeezeX0 + squeezeX1) / 2)
    .attr("y", 18)
    .attr("text-anchor", "middle")
    .attr("fill", t.inkSoft)
    .style("font-size", "13px")
    .style("font-style", "italic")
    .text("Volatility squeeze");
}

// --- Gridlines -----------------------------------------------------------------
g.append("g")
  .attr("class", "grid")
  .call(d3.axisLeft(y).tickSize(-iw).tickFormat(""))
  .call((sel) => sel.select(".domain").remove())
  .selectAll("line")
  .attr("stroke", t.grid);

// --- Band fill (semi-transparent, same color for both edges) -------------------
const bandCurve = d3.curveMonotoneX;
const area = d3
  .area()
  .x((d) => x(d.date))
  .y0((d) => y(d.lower))
  .y1((d) => y(d.upper))
  .curve(bandCurve);

g.append("path").datum(bandData).attr("fill", t.palette[1]).attr("fill-opacity", 0.16).attr("d", area);

const upperLine = d3.line().x((d) => x(d.date)).y((d) => y(d.upper)).curve(bandCurve);
g.append("path")
  .datum(bandData)
  .attr("fill", "none")
  .attr("stroke", t.palette[1])
  .attr("stroke-width", 2.25)
  .attr("d", upperLine);

const lowerLine = d3.line().x((d) => x(d.date)).y((d) => y(d.lower)).curve(bandCurve);
g.append("path")
  .datum(bandData)
  .attr("fill", "none")
  .attr("stroke", t.palette[1])
  .attr("stroke-width", 2.25)
  .attr("d", lowerLine);

// --- Middle band (20-day SMA), dashed, ink-neutral reference line --------------
const smaLine = d3.line().x((d) => x(d.date)).y((d) => y(d.sma)).curve(bandCurve);
g.append("path")
  .datum(bandData)
  .attr("fill", "none")
  .attr("stroke", t.ink)
  .attr("stroke-width", 2)
  .attr("stroke-dasharray", "7,5")
  .attr("d", smaLine);

// --- Close price line (brand green, most prominent series) ---------------------
const closeLine = d3
  .line()
  .x((d) => x(d.date))
  .y((d) => y(d.close))
  .curve(d3.curveMonotoneX);

g.append("path").datum(rows).attr("fill", "none").attr("stroke", t.palette[0]).attr("stroke-width", 3).attr("d", closeLine);

// --- Axes ------------------------------------------------------------------
const xAxis = g
  .append("g")
  .attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(x).ticks(d3.utcWeek.every(2)).tickFormat(d3.utcFormat("%b %d")));
const yAxis = g.append("g").call(d3.axisLeft(y).ticks(6).tickFormat((d) => `$${d}`));

for (const ax of [xAxis, yAxis]) {
  ax.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
  ax.selectAll("line").attr("stroke", t.inkSoft);
  ax.select(".domain").attr("stroke", t.inkSoft);
}
xAxis.selectAll("text").attr("dy", "1.4em");

// --- Axis labels -------------------------------------------------------------
g.append("text")
  .attr("x", iw / 2)
  .attr("y", ih + 60)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "16px")
  .text(DATE);

g.append("text")
  .attr("transform", "rotate(-90)")
  .attr("x", -ih / 2)
  .attr("y", -72)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "16px")
  .text(CLOSE);

// --- Legend --------------------------------------------------------------------
const legendItems = [
  { label: "Close price", color: t.palette[0], dash: null },
  { label: `${WINDOW}-day SMA`, color: t.ink, dash: "7,5" },
  { label: `±${K}σ band`, color: t.palette[1], dash: null },
];

const legend = svg.append("g").attr("transform", `translate(${margin.left + iw + 30}, ${margin.top + 20})`);

const legendRows = legend
  .selectAll("g")
  .data(legendItems)
  .join("g")
  .attr("transform", (_, i) => `translate(0, ${i * 36})`);

legendRows
  .append("line")
  .attr("x1", 0)
  .attr("x2", 30)
  .attr("y1", 0)
  .attr("y2", 0)
  .attr("stroke", (d) => d.color)
  .attr("stroke-width", 3)
  .attr("stroke-dasharray", (d) => d.dash);

legendRows
  .append("text")
  .attr("x", 38)
  .attr("y", 5)
  .attr("fill", t.ink)
  .style("font-size", "15px")
  .text((d) => d.label);

// --- Title ---------------------------------------------------------------------
const title = "indicator-bollinger · javascript · d3 · anyplot.ai";
const titleFontSize = Math.round(22 * Math.min(1, 67 / title.length));
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 50)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", `${titleFontSize}px`)
  .style("font-weight", "600")
  .style("letter-spacing", "0.3px")
  .text(title);

// Brand-green accent rule under the title, echoing the primary close-price series
svg
  .append("line")
  .attr("x1", width / 2 - 42)
  .attr("x2", width / 2 + 42)
  .attr("y1", 66)
  .attr("y2", 66)
  .attr("stroke", t.palette[0])
  .attr("stroke-width", 3)
  .attr("stroke-linecap", "round");
