// anyplot.ai
// indicator-macd: MACD Technical Indicator Chart
// Library: d3 7.9.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-05

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 140, right: 60, bottom: 70, left: 90 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Constants: the standard MACD parameters, true for any data
const FAST = 12;
const SLOW = 26;
const SIGNAL_SPAN = 9;

// Columns: set these to your data's column names
const DATE = "Trading Date"; // role: date
const MACD = "MACD Value"; // role: macd
const SIGNAL = "Signal"; // role: signal
const HISTOGRAM = "Histogram"; // role: histogram

// Data: replace this block with your own records, one object per row
let seed = 42;
function lcg() {
  seed = (seed * 1664525 + 1013904223) % 4294967296;
  return seed / 4294967296;
}

function ema(values, period) {
  const k = 2 / (period + 1);
  const out = new Array(values.length);
  out[0] = values[0];
  for (let i = 1; i < values.length; i += 1) {
    out[i] = values[i] * k + out[i - 1] * (1 - k);
  }
  return out;
}

const closes = [];
let price = 182;
for (let i = 0; i < 120; i += 1) {
  price += Math.sin(i / 14) * 0.9 + (lcg() - 0.5) * 3.2;
  closes.push(price);
}

const emaSlow = ema(closes, SLOW);
const macdLine = ema(closes, FAST).map((v, i) => v - emaSlow[i]);
const signalLine = ema(macdLine, SIGNAL_SPAN);

const data = closes.map((_, i) => ({
  [DATE]: new Date(Date.UTC(2025, 3, 1) + i * 86400000).toISOString(),
  [MACD]: macdLine[i],
  [SIGNAL]: signalLine[i],
  [HISTOGRAM]: macdLine[i] - signalLine[i],
}));

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[DATE] != null).map((d) => ({ ...d, day: new Date(d[DATE]) }));

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// Scales (UTC, so the picture is the same in any browser time zone)
const x = d3
  .scaleUtc()
  .domain(d3.extent(rows, (d) => d.day))
  .range([0, iw]);

const yExtent = d3.extent(rows.flatMap((d) => [d[MACD], d[SIGNAL], d[HISTOGRAM]]));
const yPad = (yExtent[1] - yExtent[0]) * 0.12;
const y = d3
  .scaleLinear()
  .domain([yExtent[0] - yPad, yExtent[1] + yPad])
  .nice()
  .range([ih, 0]);

// Gridlines (y only)
g.append("g")
  .attr("class", "grid")
  .call(d3.axisLeft(y).tickSize(-iw).tickFormat(""))
  .call((sel) => sel.select(".domain").remove())
  .call((sel) => sel.selectAll("line").attr("stroke", t.grid));

// Histogram bars: green above zero, red below
const barWidth = Math.max(1.5, (iw / rows.length) * 0.6);
const posColor = t.palette[0]; // brand green — gain
const negColor = t.palette[4]; // matte red — loss (semantic exception: finance up/down)

g.selectAll("rect.hist")
  .data(rows.filter((d) => d[HISTOGRAM] != null))
  .join("rect")
  .attr("class", "hist")
  .attr("x", (d) => x(d.day) - barWidth / 2)
  .attr("y", (d) => y(Math.max(0, d[HISTOGRAM])))
  .attr("width", barWidth)
  .attr("height", (d) => Math.abs(y(d[HISTOGRAM]) - y(0)))
  .attr("fill", (d) => (d[HISTOGRAM] >= 0 ? posColor : negColor))
  .attr("opacity", 0.75);

// Zero reference line (dashed to read as a reference, not another series)
g.append("line")
  .attr("x1", 0)
  .attr("x2", iw)
  .attr("y1", y(0))
  .attr("y2", y(0))
  .attr("stroke", t.inkSoft)
  .attr("stroke-width", 1.5)
  .attr("stroke-dasharray", "6,4");

// MACD + signal lines
const macdColor = t.palette[2]; // blue
const signalColor = t.palette[3]; // ochre — distinct from blue, warm/cool contrast

const macdPath = d3
  .line()
  .defined((d) => d[MACD] != null)
  .x((d) => x(d.day))
  .y((d) => y(d[MACD]))
  .curve(d3.curveMonotoneX);

const signalPath = d3
  .line()
  .defined((d) => d[SIGNAL] != null)
  .x((d) => x(d.day))
  .y((d) => y(d[SIGNAL]))
  .curve(d3.curveMonotoneX);

g.append("path").datum(rows).attr("fill", "none").attr("stroke", macdColor).attr("stroke-width", 3).attr("d", macdPath);

g.append("path")
  .datum(rows)
  .attr("fill", "none")
  .attr("stroke", signalColor)
  .attr("stroke-width", 2.5)
  .attr("d", signalPath);

// Crossover callouts: detect sign flips of (macd - signal) past the EMA warm-up
// window and label the first bullish and first later bearish crossing
// with a leader-line + auto-sized backdrop (sized via getBBox(), not hard-coded).
function findCrossovers(list, minIndex) {
  const found = [];
  for (let i = Math.max(1, minIndex); i < list.length; i += 1) {
    const a = list[i - 1];
    const b = list[i];
    if (a[MACD] == null || a[SIGNAL] == null || b[MACD] == null || b[SIGNAL] == null) continue;
    const prevDiff = a[MACD] - a[SIGNAL];
    const currDiff = b[MACD] - b[SIGNAL];
    if (prevDiff <= 0 && currDiff > 0) found.push({ index: i, type: "bullish" });
    else if (prevDiff >= 0 && currDiff < 0) found.push({ index: i, type: "bearish" });
  }
  return found;
}

const crossings = findCrossovers(rows, SLOW + SIGNAL_SPAN);
const bullishCross = crossings.find((c) => c.type === "bullish");
const bearishCross = crossings.find((c) => c.type === "bearish" && (!bullishCross || c.index > bullishCross.index));
const callouts = [bullishCross, bearishCross].filter(Boolean);

const calloutGroup = g.append("g").attr("class", "callouts");
callouts.forEach((c) => {
  const d = rows[c.index];
  const isBullish = c.type === "bullish";
  const cx = x(d.day);
  const cy = y(d[MACD]);
  const dy = isBullish ? -34 : 34;
  const labelY = Math.max(14, Math.min(ih - 14, cy + dy));
  const calloutColor = isBullish ? posColor : negColor;

  calloutGroup
    .append("circle")
    .attr("cx", cx)
    .attr("cy", cy)
    .attr("r", 5.5)
    .attr("fill", calloutColor)
    .attr("stroke", t.pageBg)
    .attr("stroke-width", 2);

  calloutGroup
    .append("line")
    .attr("x1", cx)
    .attr("y1", cy + (labelY > cy ? 8 : -8))
    .attr("x2", cx)
    .attr("y2", labelY + (labelY > cy ? -8 : 8))
    .attr("stroke", calloutColor)
    .attr("stroke-width", 1.25)
    .attr("stroke-dasharray", "2,2");

  const label = calloutGroup
    .append("text")
    .attr("x", cx)
    .attr("y", labelY)
    .attr("text-anchor", "middle")
    .style("font-size", "13px")
    .style("font-weight", "600")
    .attr("fill", calloutColor)
    .text(isBullish ? "Bullish crossover" : "Bearish crossover");

  const bbox = label.node().getBBox();
  calloutGroup
    .insert("rect", () => label.node())
    .attr("x", bbox.x - 6)
    .attr("y", bbox.y - 3)
    .attr("width", bbox.width + 12)
    .attr("height", bbox.height + 6)
    .attr("rx", 3)
    .attr("fill", t.pageBg)
    .attr("opacity", 0.85);
});

// Axes
const xAxis = g
  .append("g")
  .attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(x).ticks(6).tickFormat(d3.utcFormat("%b %d")));
const yAxis = g.append("g").call(d3.axisLeft(y).ticks(6));

for (const ax of [xAxis, yAxis]) {
  ax.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
  ax.selectAll("line").attr("stroke", t.grid);
  ax.select(".domain").attr("stroke", t.inkSoft);
}

// Axis labels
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
  .attr("y", -66)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text(MACD);

// Legend
const legend = [
  { label: `MACD (${FAST},${SLOW})`, color: macdColor, type: "line" },
  { label: `${SIGNAL} (${SIGNAL_SPAN})`, color: signalColor, type: "line" },
  { label: `${HISTOGRAM} +`, color: posColor, type: "swatch" },
  { label: `${HISTOGRAM} −`, color: negColor, type: "swatch" },
];

const legendGroup = svg
  .append("g")
  .attr("transform", `translate(${margin.left + 10}, ${margin.top - 45})`);

let lx = 0;
legend.forEach((item) => {
  const entry = legendGroup.append("g").attr("transform", `translate(${lx},0)`);
  if (item.type === "line") {
    entry
      .append("line")
      .attr("x1", 0)
      .attr("x2", 26)
      .attr("y1", 0)
      .attr("y2", 0)
      .attr("stroke", item.color)
      .attr("stroke-width", 3);
  } else {
    entry.append("rect").attr("x", 0).attr("y", -7).attr("width", 20).attr("height", 14).attr("fill", item.color).attr("opacity", 0.75);
  }
  const textEl = entry
    .append("text")
    .attr("x", 34)
    .attr("y", 5)
    .attr("fill", t.inkSoft)
    .style("font-size", "14px")
    .text(item.label);
  lx += 34 + textEl.node().getBBox().width + 30;
});

// Title
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 44)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text("indicator-macd · javascript · d3 · anyplot.ai");
