// anyplot.ai
// renko-basic: Basic Renko Chart
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

//# anyplot-orientation: landscape
// Columns: set these to your data's column names
const DATE = "Date"; // role: date
const CLOSE = "Close price ($)"; // role: close

// Data: replace this block with your own records, one object per row
// (dates as ISO strings, an absent value as null)
function lcg(seed) {
  let state = seed >>> 0;
  return () => {
    state = (state * 1664525 + 1013904223) >>> 0;
    return state / 4294967296;
  };
}
const rand = lcg(42);
// Four phases (uptrend, consolidation, downtrend, recovery) give the bricks a
// clear trend story: runs of bullish bricks, a choppy plateau, then reversals.
const N_OBSERVATIONS = 220;
const phases = [
  { end: 60, drift: 0.18 },
  { end: 100, drift: 0.0 },
  { end: 165, drift: -0.16 },
  { end: N_OBSERVATIONS, drift: 0.22 },
];
const steps = d3.range(1, N_OBSERVATIONS).map((i) => phases.find((p) => i < p.end).drift + (rand() - 0.5) * 4.5);
let price = 148;
const data = d3.range(N_OBSERVATIONS).map((i) => {
  if (i > 0) price = Math.max(60, price + steps[i - 1]);
  return { [DATE]: new Date(Date.UTC(2024, 0, 1 + i)).toISOString().slice(0, 10), [CLOSE]: price };
});

// Plot: reads only data and the constants above
const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 130, right: 70, bottom: 90, left: 130 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// --- Renko brick construction ------------------------------------------------
// A new brick is emitted every time the close crosses a full brick size away
// from the last brick boundary, in either direction. The brick size is a half-dollar
// step that gives about fourteen price levels across the data's range.
const closes = data.filter((d) => d[CLOSE] != null).map((d) => d[CLOSE]);
const [closeMin, closeMax] = d3.extent(closes);
const brickSize = Math.max(0.5, Math.round(((closeMax - closeMin) / 14) * 2) / 2);
const bricks = [];
// top/bottom are the edges of the last brick: a brick continues the run when the
// close clears the far edge by one brick size, and a reversal needs the close to
// pass the near edge by one brick size, so it stands one brick below (or above) it.
let top = Math.round(closes[0] / brickSize) * brickSize;
let bottom = top;
for (let i = 1; i < closes.length; i++) {
  while (closes[i] >= top + brickSize) {
    bricks.push({ open: top, close: top + brickSize, up: true });
    bottom = top;
    top += brickSize;
  }
  while (closes[i] <= bottom - brickSize) {
    bricks.push({ open: bottom, close: bottom - brickSize, up: false });
    top = bottom;
    bottom -= brickSize;
  }
}

// --- SVG mount ---------------------------------------------------------------
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// Diagonal hatch pattern: a redundant non-color cue for bearish bricks so
// direction reads correctly for colorblind viewers, not solely via hue.
svg
  .append("defs")
  .append("pattern")
  .attr("id", "bearish-hatch")
  .attr("width", 7)
  .attr("height", 7)
  .attr("patternUnits", "userSpaceOnUse")
  .attr("patternTransform", "rotate(45)")
  .append("line")
  .attr("x1", 0)
  .attr("y1", 0)
  .attr("x2", 0)
  .attr("y2", 7)
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 2.5)
  .attr("stroke-opacity", 0.4);

// --- Scales -------------------------------------------------------------------
const x = d3
  .scaleBand()
  .domain(d3.range(bricks.length))
  .range([0, iw])
  .paddingInner(0.22)
  .paddingOuter(0.05);
const levels = bricks.flatMap((b) => [b.open, b.close]);
const y = d3
  .scaleLinear()
  .domain([d3.min(levels) - brickSize, d3.max(levels) + brickSize])
  .nice()
  .range([ih, 0]);

// --- Gridlines (y-axis only, subtle) -------------------------------------------
g.append("g")
  .call(d3.axisLeft(y).tickSize(-iw).tickFormat(""))
  .call((sel) => sel.select(".domain").remove())
  .selectAll("line")
  .attr("stroke", t.grid)
  .attr("stroke-width", 1);

// --- Bricks ---------------------------------------------------------------
// Bullish (up) -> Imprint brand green; Bearish (down) -> Imprint matte red —
// the semantic finance exception (profit/up -> green, loss/down -> red),
// labeled explicitly in the legend below.
g.selectAll("rect.brick")
  .data(bricks)
  .join("rect")
  .attr("class", "brick")
  .attr("x", (d, i) => x(i))
  .attr("width", x.bandwidth())
  .attr("y", (d) => y(Math.max(d.open, d.close)))
  .attr("height", (d) => Math.abs(y(d.close) - y(d.open)))
  .attr("fill", (d) => (d.up ? t.palette[0] : t.palette[4]))
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 1.5);

// Hatch overlay on bearish bricks only — the redundant non-color direction cue.
g.selectAll("rect.brick-hatch")
  .data(bricks.map((d, i) => ({ ...d, i })).filter((d) => !d.up))
  .join("rect")
  .attr("class", "brick-hatch")
  .attr("x", (d) => x(d.i))
  .attr("width", x.bandwidth())
  .attr("y", (d) => y(Math.max(d.open, d.close)))
  .attr("height", (d) => Math.abs(y(d.close) - y(d.open)))
  .attr("fill", "url(#bearish-hatch)")
  .attr("pointer-events", "none");

// --- Axes -----------------------------------------------------------------
const tickEvery = Math.max(1, Math.ceil(bricks.length / 12));
const xTickValues = d3.range(bricks.length).filter((i) => i % tickEvery === 0);
const xAxis = g
  .append("g")
  .attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(x).tickValues(xTickValues).tickFormat((i) => i + 1));
const yAxis = g.append("g").call(d3.axisLeft(y).tickFormat(d3.format("$,.0f")));
for (const ax of [xAxis, yAxis]) {
  ax.selectAll("text").attr("fill", t.inkSoft).style("font-size", "16px").style("font-weight", "400");
  ax.selectAll("line").attr("stroke", t.inkSoft);
  ax.select(".domain").attr("stroke", t.inkSoft);
}

// --- Axis labels (bolder weight than tick labels for typographic hierarchy) --
g.append("text")
  .attr("x", iw / 2)
  .attr("y", ih + 64)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "18px")
  .style("font-weight", "600")
  .text("Brick Index");
g.append("text")
  .attr("transform", "rotate(-90)")
  .attr("x", -ih / 2)
  .attr("y", -96)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "18px")
  .style("font-weight", "600")
  .text(CLOSE);

// --- Legend (semantic color mapping must be explicit) ------------------------
const legend = svg.append("g").attr("transform", `translate(${margin.left},${margin.top - 56})`);
const legendItems = [
  { label: "Bullish (Up)", color: t.palette[0] },
  { label: "Bearish (Down)", color: t.palette[4], hatched: true },
];
legendItems.forEach((item, i) => {
  const item_g = legend.append("g").attr("transform", `translate(${i * 190},0)`);
  item_g.append("rect").attr("width", 22).attr("height", 22).attr("fill", item.color);
  if (item.hatched) item_g.append("rect").attr("width", 22).attr("height", 22).attr("fill", "url(#bearish-hatch)");
  item_g
    .append("text")
    .attr("x", 32)
    .attr("y", 17)
    .attr("fill", t.inkSoft)
    .style("font-size", "16px")
    .text(item.label);
});

// --- Title --------------------------------------------------------------
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 60)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "26px")
  .style("font-weight", "600")
  .text("renko-basic · javascript · d3 · anyplot.ai");
