// anyplot.ai
// indicator-sma: Simple Moving Average (SMA) Indicator Chart
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 130, right: 70, bottom: 70, left: 100 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Columns: set these to your data's column names
const DATE = "Date"; // role: date
const CLOSE = "Close"; // role: close
const SMA_SHORT = "SMA 20"; // role: sma_short
const SMA_MEDIUM = "SMA 50"; // role: sma_medium
const SMA_LONG = "SMA 200"; // role: sma_long

// Data: replace this block with your own records, one object per row
// (dates as ISO strings, an SMA that is not yet defined as null)
const data = (() => {
  // fixed-seed LCG random walk, one year of weekday closes
  let state = 42;
  const rand = () => {
    state = (state * 1664525 + 1013904223) % 4294967296;
    return state / 4294967296;
  };
  const gaussian = () => {
    const u1 = Math.max(rand(), 1e-9);
    const u2 = rand();
    return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
  };
  const days = [];
  const cursor = new Date(Date.UTC(2024, 0, 2));
  while (days.length < 252) {
    const weekday = cursor.getUTCDay();
    if (weekday !== 0 && weekday !== 6) days.push(cursor.toISOString().slice(0, 10));
    cursor.setUTCDate(cursor.getUTCDate() + 1);
  }
  let price = 148;
  const closes = days.map(() => {
    price *= 1 + 0.0006 + 0.014 * gaussian();
    return price;
  });
  const sma = (i, period) => {
    if (i < period - 1) return null;
    let sum = 0;
    for (let j = i - period + 1; j <= i; j++) sum += closes[j];
    return sum / period;
  };
  return days.map((day, i) => ({
    [DATE]: day,
    [CLOSE]: closes[i],
    [SMA_SHORT]: sma(i, 20),
    [SMA_MEDIUM]: sma(i, 50),
    [SMA_LONG]: sma(i, 200),
  }));
})();

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[DATE] != null).map((d) => ({ ...d, day: new Date(d[DATE]) }));
const widths = [3.5, 2.5, 2.5, 2.5];
const series = [CLOSE, SMA_SHORT, SMA_MEDIUM, SMA_LONG].map((key, i) => ({
  key,
  color: t.palette[i],
  width: widths[i],
  points: rows.map((d) => ({ date: d.day, value: d[key] ?? null })),
}));

// Every crossover of the short and medium SMA, in date order
function findCrossovers(a, b) {
  const found = [];
  for (let i = 1; i < rows.length; i++) {
    if (rows[i - 1][a] == null || rows[i - 1][b] == null || rows[i][a] == null || rows[i][b] == null) continue;
    const prevDiff = rows[i - 1][a] - rows[i - 1][b];
    const currDiff = rows[i][a] - rows[i][b];
    if (prevDiff === 0) continue;
    if ((prevDiff < 0 && currDiff >= 0) || (prevDiff > 0 && currDiff <= 0)) {
      const frac = prevDiff / (prevDiff - currDiff);
      found.push({
        date: new Date(rows[i - 1].day.getTime() + frac * (rows[i].day.getTime() - rows[i - 1].day.getTime())),
        value: rows[i - 1][a] + frac * (rows[i][a] - rows[i - 1][a]),
        above: prevDiff < 0,
      });
    }
  }
  return found;
}
const crossovers = findCrossovers(SMA_SHORT, SMA_MEDIUM);

// Scales
const x = d3.scaleUtc().domain(d3.extent(rows, (d) => d.day)).range([0, iw]);
const allValues = series.flatMap((s) => s.points.map((p) => p.value)).filter((v) => v !== null);
const y = d3
  .scaleLinear()
  .domain([d3.min(allValues) * 0.97, d3.max(allValues) * 1.03])
  .nice()
  .range([ih, 0]);

// SVG mount
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// Gridlines (y-axis only, per spec)
g.append("g")
  .attr("class", "grid")
  .call(d3.axisLeft(y).ticks(6).tickSize(-iw).tickFormat(""))
  .call((sel) => sel.select(".domain").remove())
  .selectAll("line")
  .attr("stroke", t.grid);

// Axes
const xAxis = g
  .append("g")
  .attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(x).ticks(d3.utcMonth.every(1)).tickFormat(d3.utcFormat("%b %Y")));
const yAxis = g.append("g").call(d3.axisLeft(y).ticks(6).tickFormat(d3.format("$,.0f")));
for (const axis of [xAxis, yAxis]) {
  axis.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
  axis.selectAll("line").attr("stroke", t.inkSoft);
  axis.select(".domain").attr("stroke", t.inkSoft);
}
xAxis.selectAll("text").attr("transform", "rotate(-30)").style("text-anchor", "end");

g.append("text")
  .attr("x", -margin.left + 24)
  .attr("y", -30)
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text("Price (USD)");

// Lines
const line = d3
  .line()
  .defined((d) => d.value !== null)
  .x((d) => x(d.date))
  .y((d) => y(d.value))
  .curve(d3.curveMonotoneX);

for (const s of series) {
  g.append("path")
    .datum(s.points)
    .attr("fill", "none")
    .attr("stroke", s.color)
    .attr("stroke-width", s.width)
    .attr("stroke-linejoin", "round")
    .attr("stroke-linecap", "round")
    .attr("opacity", s.key === CLOSE ? 1 : 0.9)
    .attr("d", line);
}

// Invisible hover targets: an SVG title per defined point
const fmtDay = d3.utcFormat("%b %-d, %Y");
for (const s of series) {
  g.selectAll(null)
    .data(s.points.filter((p) => p.value !== null))
    .join("circle")
    .attr("cx", (p) => x(p.date))
    .attr("cy", (p) => y(p.value))
    .attr("r", 6)
    .attr("fill", "transparent")
    .append("title")
    .text((p) => `${s.key}: $${d3.format(",.2f")(p.value)} on ${fmtDay(p.date)}`);
}

// Crossover annotations: dashed rule, ringed marker and a label beside the rule's upper end
const LABEL_W = 290;
const LABEL_STEP = 24;
let prevRight = -Infinity;
let level = 0;
for (const c of crossovers) {
  const cx = x(c.date);
  const cy = y(c.value);
  const label = `${SMA_SHORT} crosses ${c.above ? "above" : "below"} ${SMA_MEDIUM}`;
  const flip = cx + 10 + LABEL_W > iw;
  const left = flip ? cx - 10 - LABEL_W : cx + 10;
  level = left < prevRight ? level + 1 : 0;
  prevRight = left + LABEL_W;

  g.append("line")
    .attr("x1", cx)
    .attr("x2", cx)
    .attr("y1", 0)
    .attr("y2", ih)
    .attr("stroke", t.inkSoft)
    .attr("stroke-width", 1)
    .attr("stroke-dasharray", "4,4")
    .attr("opacity", 0.5);

  g.append("circle")
    .attr("cx", cx)
    .attr("cy", cy)
    .attr("r", 8)
    .attr("fill", "none")
    .attr("stroke", t.ink)
    .attr("stroke-width", 2);

  g.append("text")
    .attr("x", flip ? cx - 10 : cx + 10)
    .attr("y", 16 + level * LABEL_STEP)
    .attr("text-anchor", flip ? "end" : "start")
    .attr("fill", t.ink)
    .style("font-size", "15px")
    .style("font-weight", "600")
    .text(label);
}

// Title
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 50)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "26px")
  .style("font-weight", "600")
  .text("indicator-sma · javascript · d3 · anyplot.ai");

// Legend (horizontal, below title)
const legend = svg.append("g").attr("transform", `translate(0, 90)`);
const legendWidth = series.reduce((acc, s) => acc + s.key.length * 11 + 60, 0);
let cursorX = width / 2 - legendWidth / 2;
for (const s of series) {
  const item = legend.append("g").attr("transform", `translate(${cursorX},0)`);
  item
    .append("line")
    .attr("x1", 0)
    .attr("x2", 28)
    .attr("y1", 0)
    .attr("y2", 0)
    .attr("stroke", s.color)
    .attr("stroke-width", s.width)
    .attr("stroke-linecap", "round");
  item
    .append("text")
    .attr("x", 38)
    .attr("y", 5)
    .attr("fill", t.inkSoft)
    .style("font-size", "15px")
    .text(s.key);
  cursorX += s.key.length * 11 + 60;
}
