// anyplot.ai
// span-basic: Basic Span Plot (Highlighted Region)
// Library: d3 7.9.0 | JavaScript 22.23.1
// Quality: pending | Created: 2026-07-25

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 110, right: 60, bottom: 90, left: 110 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

function lcg(seed) {
  let s = seed;
  return () => {
    s = (s * 1103515245 + 12345) & 0x7fffffff;
    return s / 0x7fffffff;
  };
}

// Constants
const VERTICAL = "vertical"; // direction value for spans along x
const HORIZONTAL = "horizontal"; // direction value for spans along y
const LABEL = "Label"; // text printed inside each span

// Columns: set these to your data's column names
const START = "Start"; // role: start
const END = "End"; // role: end
const DIRECTION = "Direction"; // role: direction

// Data: replace this block with your own span records, one object per row
const data = [
  { [START]: 2007.75, [END]: 2009.25, [DIRECTION]: "vertical", [LABEL]: "2007–09 recession" },
  { [START]: 2011.5, [END]: 2012, [DIRECTION]: "vertical", [LABEL]: "2011 slowdown" },
  { [START]: 60, [END]: 97, [DIRECTION]: "horizontal", [LABEL]: "Correction zone (index < 97)" },
];

// Plot: reads only data and the constants above
const spans = data.filter((d) => d[START] != null && d[END] != null);
const verticalSpans = spans.filter((d) => d[DIRECTION] === VERTICAL);
const horizontalSpans = spans.filter((d) => d[DIRECTION] === HORIZONTAL);

// Underlying series the spans are laid over: a quarterly index that drifts down
// inside the vertical spans and up outside them, from one year before the first span
// to the end of the last.
const rand = lcg(42);
const firstYear = Math.floor(d3.min(verticalSpans, (d) => d[START])) - 1;
const lastYear = Math.ceil(d3.max(verticalSpans, (d) => d[END]));
let level = 100;
const series = d3.range(firstYear, lastYear, 0.25).map((year) => {
  const inSpan = verticalSpans.some((s) => year >= s[START] && year < s[END]);
  level += (inSpan ? -3.2 : 1.8) + (rand() - 0.5) * 4;
  level = Math.max(level, 55);
  return { year, index: level };
});

// --- SVG mount ---------------------------------------------------------------
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// --- Scales --------------------------------------------------------------------
// Domain covers both the series and every vertical span's start/end so a span
// that extends past the last data point never extrapolates past the plotted x-axis.
const x = d3
  .scaleLinear()
  .domain(d3.extent([...series.map((d) => d.year), ...verticalSpans.flatMap((s) => [s[START], s[END]])]))
  .range([0, iw]);
const y = d3
  .scaleLinear()
  .domain([d3.min(series, (d) => d.index) * 0.95, d3.max(series, (d) => d.index) * 1.05])
  .nice()
  .range([ih, 0]);

// --- Gridlines (y-axis only) ---------------------------------------------------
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

// --- Horizontal span (drawn beneath everything) — value-threshold band ----------
const hSpanColor = t.amber; // amber — semantic anchor for warning/caution thresholds
g.selectAll(".hspan")
  .data(horizontalSpans)
  .join("rect")
  .attr("class", "hspan")
  .attr("x", 0)
  .attr("y", (d) => Math.max(y(d[END]), 0))
  .attr("width", iw)
  .attr("height", (d) => Math.max(Math.min(y(d[START]), ih) - Math.max(y(d[END]), 0), 0))
  .attr("fill", hSpanColor)
  .attr("opacity", 0.22);

g.selectAll(".hspan-label")
  .data(horizontalSpans)
  .join("text")
  .attr("class", "hspan-label")
  .attr("x", 12)
  .attr("y", (d) => Math.max(y(d[END]), 0) + 20)
  .attr("text-anchor", "start")
  .attr("fill", t.inkSoft)
  .style("font-size", "13px")
  .style("font-weight", "500")
  .text((d) => d[LABEL]);

// --- Vertical spans (drawn beneath the line) ------------------------------------
const spanColor = t.palette[4]; // matte red — semantic anchor for downturn periods
g.selectAll(".span")
  .data(verticalSpans)
  .join("rect")
  .attr("class", "span")
  .attr("x", (d) => x(d[START]))
  .attr("y", 0)
  .attr("width", (d) => x(d[END]) - x(d[START]))
  .attr("height", ih)
  .attr("fill", spanColor)
  .attr("opacity", 0.22);

g.selectAll(".span-label")
  .data(verticalSpans)
  .join("text")
  .attr("class", "span-label")
  .attr("x", (d) => x((d[START] + d[END]) / 2))
  .attr("y", 22)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "13px")
  .style("font-weight", "500")
  .text((d) => d[LABEL]);

// --- Line (drawn above the spans) -----------------------------------------------
const line = d3
  .line()
  .x((d) => x(d.year))
  .y((d) => y(d.index));

g.append("path")
  .datum(series)
  .attr("fill", "none")
  .attr("stroke", t.palette[0])
  .attr("stroke-width", 3)
  .attr("stroke-linejoin", "round")
  .attr("stroke-linecap", "round")
  .attr("d", line);

// --- Axes -------------------------------------------------------------------
const xAxis = g
  .append("g")
  .attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(x).ticks(d3.max(x.domain()) - d3.min(x.domain())).tickFormat(d3.format("d")).tickSizeOuter(0));
const yAxis = g.append("g").call(d3.axisLeft(y).ticks(6).tickSizeOuter(0));

for (const ax of [xAxis, yAxis]) {
  ax.selectAll("text").attr("fill", t.inkSoft).style("font-size", "15px");
  ax.selectAll("line").attr("stroke", t.inkSoft);
  ax.select(".domain").attr("stroke", t.inkSoft);
}
xAxis.selectAll("line").remove();
yAxis.selectAll("line").remove();

// --- Axis titles --------------------------------------------------------------
g.append("text")
  .attr("x", iw / 2)
  .attr("y", ih + 56)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "17px")
  .text("Year");

g.append("text")
  .attr("transform", "rotate(-90)")
  .attr("x", -ih / 2)
  .attr("y", -80)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "17px")
  .text("Market Index");

// --- Title ------------------------------------------------------------------
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 50)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "26px")
  .style("font-weight", "600")
  .text("span-basic · javascript · d3 · anyplot.ai");
