// anyplot.ai
// line-timeseries-rolling: Time Series with Rolling Average Overlay
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 90, right: 60, bottom: 70, left: 90 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Seeded generator (deterministic, no network)
function makeLcg(seed) {
  let s = seed;
  return () => {
    s = (s * 1664525 + 1013904223) % 4294967296;
    return s / 4294967296;
  };
}

// Columns: set these to your data's column names
const DAY = "Date"; // role: date
const SCORE = "Engagement Score"; // role: value
const ROLLING = "Rolling Average"; // role: rolling_avg

// Data: replace this block with your own records, one object per row
const WINDOW = 14;
const rand = makeLcg(42);
let level = 62;
const data = Array.from({ length: 120 }, (_, i) => {
  const seasonal = 8 * Math.sin((i / 120) * Math.PI * 2.4);
  const noise = (rand() - 0.5) * 14;
  level += (rand() - 0.5) * 1.2;
  return {
    [DAY]: new Date(Date.UTC(2025, 3, 1 + i)).toISOString().slice(0, 10),
    [SCORE]: Math.max(5, level + seasonal + noise),
    [ROLLING]: null,
  };
});
data.forEach((d, i) => {
  if (i >= WINDOW - 1) d[ROLLING] = d3.mean(data.slice(i - WINDOW + 1, i + 1), (r) => r[SCORE]);
});

// Plot: reads only data and the constants above
const rawSeries = data.filter((d) => d[DAY] != null && d[SCORE] != null);
const rollingSeries = data.filter((d) => d[DAY] != null && d[ROLLING] != null);
const windowSize = data.length - rollingSeries.length + 1;

// --- SVG mount ----------------------------------------------------------------
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// --- Scales ---------------------------------------------------------------
const x = d3
  .scaleUtc()
  .domain(d3.extent(rawSeries, (d) => new Date(d[DAY])))
  .range([0, iw]);
const [scoreMin, scoreMax] = d3.extent(rawSeries, (d) => d[SCORE]);
const scorePad = (scoreMax - scoreMin) * 0.08;
const y = d3
  .scaleLinear()
  .domain([scoreMin - scorePad, scoreMax + scorePad])
  .nice()
  .range([ih, 0]);

// --- Gridlines (both axes) ---------------------------------------------------
g.append("g")
  .attr("class", "grid grid-y")
  .call(d3.axisLeft(y).tickSize(-iw).tickFormat(""))
  .selectAll("line")
  .attr("stroke", t.grid);
g.select(".grid-y .domain").remove();

g.append("g")
  .attr("class", "grid grid-x")
  .attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(x).tickSize(-ih).tickFormat(""))
  .selectAll("line")
  .attr("stroke", t.grid);
g.select(".grid-x .domain").remove();

// --- Axes -------------------------------------------------------------------
const xAxis = g
  .append("g")
  .attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(x).ticks(8).tickFormat(d3.utcFormat("%b %d")));
const yAxis = g.append("g").call(d3.axisLeft(y).ticks(6));
for (const ax of [xAxis, yAxis]) {
  ax.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
  ax.selectAll("line").attr("stroke", t.grid);
  ax.select(".domain").attr("stroke", t.inkSoft);
}

// --- Raw data: thin, semi-transparent line -----------------------------------
const rawLine = d3
  .line()
  .x((d) => x(new Date(d[DAY])))
  .y((d) => y(d[SCORE]))
  .curve(d3.curveMonotoneX);

g.append("path")
  .datum(rawSeries)
  .attr("fill", "none")
  .attr("stroke", t.palette[0])
  .attr("stroke-width", 2)
  .attr("stroke-opacity", 0.6)
  .attr("d", rawLine);

// --- Rolling average: prominent, smooth, contrasting color -------------------
const rollingLine = d3
  .line()
  .x((d) => x(new Date(d[DAY])))
  .y((d) => y(d[ROLLING]))
  .curve(d3.curveMonotoneX);

// Subtle halo behind the rolling-average line to lift it further above the noisy raw data.
g.append("path")
  .datum(rollingSeries)
  .attr("fill", "none")
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 7)
  .attr("stroke-opacity", 0.6)
  .attr("d", rollingLine);

g.append("path")
  .datum(rollingSeries)
  .attr("fill", "none")
  .attr("stroke", t.palette[1])
  .attr("stroke-width", 4)
  .attr("d", rollingLine);

// --- Legend -------------------------------------------------------------------
const legendData = [
  { label: "Raw Data", color: t.palette[0], opacity: 0.6, width: 3 },
  { label: `Rolling Average (${windowSize}-Day)`, color: t.palette[1], opacity: 1, width: 5 },
];
const legendBoxWidth = 300;
const legendBoxHeight = 66;
const legend = g.append("g").attr("transform", `translate(${iw - legendBoxWidth - 14}, 14)`);
legend
  .append("rect")
  .attr("width", legendBoxWidth)
  .attr("height", legendBoxHeight)
  .attr("rx", 8)
  .attr("fill", t.elevatedBg)
  .attr("stroke", t.grid);
legendData.forEach((d, i) => {
  const row = legend.append("g").attr("transform", `translate(18, ${20 + i * 28})`);
  row
    .append("line")
    .attr("x1", 0)
    .attr("x2", 32)
    .attr("y1", 0)
    .attr("y2", 0)
    .attr("stroke", d.color)
    .attr("stroke-opacity", d.opacity)
    .attr("stroke-width", d.width);
  row
    .append("text")
    .attr("x", 42)
    .attr("y", 5)
    .attr("fill", t.inkSoft)
    .style("font-size", "15px")
    .text(d.label);
});

// --- Labels -------------------------------------------------------------------
g.append("text")
  .attr("x", iw / 2)
  .attr("y", ih + 55)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text(DAY);

g.append("text")
  .attr("transform", "rotate(-90)")
  .attr("x", -ih / 2)
  .attr("y", -65)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text(SCORE);

// --- Title --------------------------------------------------------------------
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 48)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text("line-timeseries-rolling · javascript · d3 · anyplot.ai");
