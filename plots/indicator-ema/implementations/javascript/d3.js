// anyplot.ai
// indicator-ema: Exponential Moving Average (EMA) Indicator Chart
// Library: d3 7.9.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-02

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 150, right: 70, bottom: 80, left: 100 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Columns: set these to your data's column names
const DATE = "Trading date"; // role: date
const CLOSE = "Closing price (USD)"; // role: close
const EMA_SHORT = "EMA 12 (short)"; // role: ema_short
const EMA_LONG = "EMA 26 (long)"; // role: ema_long

// Data: replace this block with your own records, one object per row
function lcg(seed) {
  let state = seed;
  return () => {
    state = (state * 1664525 + 1013904223) % 4294967296;
    return state / 4294967296;
  };
}
function ema(values, period) {
  const k = 2 / (period + 1);
  const out = [values[0]];
  for (let i = 1; i < values.length; i++) {
    out.push(values[i] * k + out[i - 1] * (1 - k));
  }
  return out;
}
const rand = lcg(42);
const dayList = [];
const cursor = new Date(Date.UTC(2024, 0, 2));
while (dayList.length < 120) {
  const weekday = cursor.getUTCDay();
  if (weekday !== 0 && weekday !== 6) dayList.push(cursor.toISOString().slice(0, 10));
  cursor.setUTCDate(cursor.getUTCDate() + 1);
}
const closes = [];
let price = 148;
for (let i = 0; i < dayList.length; i++) {
  price *= 1 + 0.0006 + (rand() - 0.5) * 0.028;
  closes.push(price);
}
const shortValues = ema(closes, 12);
const longValues = ema(closes, 26);
const data = dayList.map((day, i) => ({
  [DATE]: day,
  [CLOSE]: closes[i],
  [EMA_SHORT]: shortValues[i],
  [EMA_LONG]: longValues[i],
}));

// Plot: reads only data and the constants above
const rows = data
  .filter((d) => d[DATE] != null)
  .map((d) => ({ ...d, day: new Date(d[DATE]) }));

// Crossover points: sign change of (short EMA - long EMA)
const crossovers = [];
const hasEmas = (d) => d[EMA_SHORT] != null && d[EMA_LONG] != null;
for (let i = 1; i < rows.length; i++) {
  if (!hasEmas(rows[i - 1]) || !hasEmas(rows[i])) continue;
  const prevDiff = rows[i - 1][EMA_SHORT] - rows[i - 1][EMA_LONG];
  const currDiff = rows[i][EMA_SHORT] - rows[i][EMA_LONG];
  if (prevDiff !== 0 && Math.sign(prevDiff) !== Math.sign(currDiff)) {
    crossovers.push(rows[i]);
  }
}

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// Scales
const x = d3.scaleUtc().domain(d3.extent(rows, (d) => d.day)).range([0, iw]);
const yMin = d3.min(rows, (d) => Math.min(d[CLOSE], d[EMA_SHORT], d[EMA_LONG]));
const yMax = d3.max(rows, (d) => Math.max(d[CLOSE], d[EMA_SHORT], d[EMA_LONG]));
const y = d3.scaleLinear().domain([yMin, yMax]).nice().range([ih, 0]);

// Gridlines (y-axis only)
g.append("g")
  .call(d3.axisLeft(y).tickSize(-iw).tickFormat(""))
  .call((sel) => sel.select(".domain").remove())
  .selectAll("line")
  .attr("stroke", t.grid);

// Axes
const xAxis = g
  .append("g")
  .attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(x).ticks(d3.utcMonth.every(1)).tickFormat(d3.utcFormat("%b %Y")));
const yAxis = g.append("g").call(d3.axisLeft(y).tickFormat((d) => `$${d.toFixed(0)}`));

for (const axis of [xAxis, yAxis]) {
  axis.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
  axis.selectAll("line").attr("stroke", t.inkSoft);
  axis.select(".domain").attr("stroke", t.inkSoft);
}

// Lines: price (neutral reference) + two EMA overlays
const lineFor = (column) =>
  d3
    .line()
    .defined((d) => d[column] != null)
    .x((d) => x(d.day))
    .y((d) => y(d[column]))
    .curve(d3.curveMonotoneX);

g.append("path")
  .datum(rows)
  .attr("fill", "none")
  .attr("stroke", t.ink)
  .attr("stroke-opacity", 0.5)
  .attr("stroke-width", 3.5)
  .attr("d", lineFor(CLOSE));

g.append("path")
  .datum(rows)
  .attr("fill", "none")
  .attr("stroke", t.palette[1])
  .attr("stroke-width", 2.5)
  .attr("d", lineFor(EMA_LONG));

g.append("path")
  .datum(rows)
  .attr("fill", "none")
  .attr("stroke", t.palette[0])
  .attr("stroke-width", 2.5)
  .attr("d", lineFor(EMA_SHORT));

// Crossover markers (short EMA crossing long EMA). The first golden cross
// (bullish) and first death cross (bearish) get a triangle glyph and a
// leader-line callout naming the signal; the rest stay plain rings so the
// chart doesn't get cluttered.
const labeledCrossovers = [];
for (const c of crossovers) {
  const type = c[EMA_SHORT] > c[EMA_LONG] ? "Golden cross" : "Death cross";
  if (!labeledCrossovers.some((l) => l.type === type)) {
    labeledCrossovers.push({ ...c, type });
  }
  if (labeledCrossovers.length === 2) break;
}
const labeledDates = new Set(labeledCrossovers.map((d) => +d.day));

g.selectAll(".crossover")
  .data(crossovers.filter((d) => !labeledDates.has(+d.day)))
  .join("circle")
  .attr("class", "crossover")
  .attr("cx", (d) => x(d.day))
  .attr("cy", (d) => y(d[EMA_SHORT]))
  .attr("r", 7)
  .attr("fill", t.pageBg)
  .attr("stroke", t.amber)
  .attr("stroke-width", 2.5);

const triangle = d3.symbol().type(d3.symbolTriangle).size(190)();
const callouts = g.append("g").attr("class", "crossover-callouts");
for (const c of labeledCrossovers) {
  const cx = x(c.day);
  const cy = y(c[EMA_SHORT]);
  const isGolden = c.type === "Golden cross";
  const labelBelow = cy < ih * 0.4;
  const labelY = cy + (labelBelow ? 44 : -44);

  callouts
    .append("path")
    .attr("d", triangle)
    .attr("transform", `translate(${cx},${cy}) rotate(${isGolden ? 0 : 180})`)
    .attr("fill", t.amber);

  callouts
    .append("line")
    .attr("x1", cx)
    .attr("y1", cy + (labelBelow ? 13 : -13))
    .attr("x2", cx)
    .attr("y2", labelY + (labelBelow ? -9 : 9))
    .attr("stroke", t.amber)
    .attr("stroke-width", 1.5);

  // Halo behind the label so it stays legible where the close-price line
  // crosses underneath it.
  const calloutLabel = callouts
    .append("text")
    .attr("x", cx)
    .attr("y", labelY + (labelBelow ? 4 : -4))
    .attr("text-anchor", "middle")
    .attr("fill", t.ink)
    .style("font-size", "13px")
    .style("font-weight", "600")
    .text(c.type);
  const labelBox = calloutLabel.node().getBBox();
  callouts
    .append("rect")
    .attr("x", labelBox.x - 6)
    .attr("y", labelBox.y - 3)
    .attr("width", labelBox.width + 12)
    .attr("height", labelBox.height + 6)
    .attr("rx", 4)
    .attr("fill", t.pageBg)
    .attr("fill-opacity", 0.92)
    .lower();
}

// Axis labels
g.append("text")
  .attr("x", iw / 2)
  .attr("y", ih + 54)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text(DATE);

g.append("text")
  .attr("transform", "rotate(-90)")
  .attr("x", -ih / 2)
  .attr("y", -68)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text(CLOSE);

// Legend
const legendItems = [
  { label: "Close price", color: t.ink, opacity: 0.5 },
  { label: EMA_LONG, color: t.palette[1], opacity: 1 },
  { label: EMA_SHORT, color: t.palette[0], opacity: 1 },
];

const legend = svg.append("g").attr("transform", `translate(${margin.left},${margin.top - 60})`);
let legendX = 0;
const legendGap = 40;
for (const item of legendItems) {
  const row = legend.append("g").attr("transform", `translate(${legendX},0)`);
  row
    .append("line")
    .attr("x1", 0)
    .attr("x2", 28)
    .attr("y1", 0)
    .attr("y2", 0)
    .attr("stroke", item.color)
    .attr("stroke-opacity", item.opacity)
    .attr("stroke-width", 3.5);
  const label = row
    .append("text")
    .attr("x", 36)
    .attr("y", 5)
    .attr("fill", t.inkSoft)
    .style("font-size", "14px")
    .text(item.label);
  const labelWidth = label.node().getBBox().width;
  legendX += 36 + labelWidth + legendGap;
}

// Title (fontsize scales linearly off the 67-char baseline)
const title = "NovaTech Inc. (NVTC) · indicator-ema · javascript · d3 · anyplot.ai";
const baselineChars = 67;
const defaultTitleSize = 28;
const titleFloor = 15;
const ratio = title.length > baselineChars ? baselineChars / title.length : 1;
const titleSize = Math.max(titleFloor, Math.round(defaultTitleSize * ratio));

svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 56)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", `${titleSize}px`)
  .style("font-weight", "600")
  .text(title);
