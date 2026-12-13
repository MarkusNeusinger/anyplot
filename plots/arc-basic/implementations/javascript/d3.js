// anyplot.ai
// arc-basic: Basic Arc Diagram
// Library: d3 7.9.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-08-24

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 100, right: 60, bottom: 90, left: 60 };
const iw = width - margin.left - margin.right;

// Columns: set these to your data's column names
const SOURCE = "source"; // role: source
const TARGET = "target"; // role: target
const WEIGHT = "weight"; // role: weights

// Data: character interactions across chapters of a novel, one row per connection
const data = [
  { [SOURCE]: "Elena", [TARGET]: "Marcus", [WEIGHT]: 8 },
  { [SOURCE]: "Elena", [TARGET]: "Priya", [WEIGHT]: 5 },
  { [SOURCE]: "Marcus", [TARGET]: "Tobias", [WEIGHT]: 6 },
  { [SOURCE]: "Priya", [TARGET]: "Tobias", [WEIGHT]: 3 },
  { [SOURCE]: "Priya", [TARGET]: "Wren", [WEIGHT]: 7 },
  { [SOURCE]: "Tobias", [TARGET]: "Osei", [WEIGHT]: 4 },
  { [SOURCE]: "Wren", [TARGET]: "Osei", [WEIGHT]: 2 },
  { [SOURCE]: "Wren", [TARGET]: "Ingrid", [WEIGHT]: 6 },
  { [SOURCE]: "Osei", [TARGET]: "Ravi", [WEIGHT]: 3 },
  { [SOURCE]: "Ingrid", [TARGET]: "Ravi", [WEIGHT]: 5 },
  { [SOURCE]: "Ingrid", [TARGET]: "Nadia", [WEIGHT]: 4 },
  { [SOURCE]: "Ravi", [TARGET]: "Colton", [WEIGHT]: 2 },
  { [SOURCE]: "Nadia", [TARGET]: "Colton", [WEIGHT]: 6 },
  { [SOURCE]: "Nadia", [TARGET]: "Beatrix", [WEIGHT]: 3 },
  { [SOURCE]: "Colton", [TARGET]: "Sana", [WEIGHT]: 5 },
  { [SOURCE]: "Beatrix", [TARGET]: "Sana", [WEIGHT]: 4 },
  { [SOURCE]: "Elena", [TARGET]: "Wren", [WEIGHT]: 3 },
  { [SOURCE]: "Marcus", [TARGET]: "Osei", [WEIGHT]: 2 },
  { [SOURCE]: "Elena", [TARGET]: "Sana", [WEIGHT]: 2 },
  { [SOURCE]: "Priya", [TARGET]: "Ingrid", [WEIGHT]: 3 },
];

// Plot: reads only data and the constants above
// Nodes: distinct endpoints in the order they first appear in the data
const characters = Array.from(new Set(data.flatMap((d) => [d[SOURCE], d[TARGET]])));

// --- SVG mount ----------------------------------------------------------------
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);

const axisY = height - margin.bottom;
const x = d3.scalePoint().domain(characters).range([0, iw]).padding(0.5);

const maxWeight = d3.max(data, (d) => d[WEIGHT]);
const strokeWidth = d3.scaleLinear().domain([1, maxWeight]).range([1.5, 7]);
const opacity = d3.scaleLinear().domain([1, maxWeight]).range([0.25, 0.65]);

// Arc height scales with node distance (long-range connections arc higher).
// scaleSqrt (not linear) so the single far-outlier span (Elena-Sana) doesn't
// dominate the domain and compress the other 19 arcs into a thin band -
// ordering is preserved (the long-range arc still reads as tallest) while the
// short/medium arcs fill much more of the available canvas height.
const maxSpan = d3.max(data, (d) => Math.abs(x(d[SOURCE]) - x(d[TARGET])));
const arcHeight = d3.scaleSqrt().domain([0, maxSpan]).range([40, axisY - margin.top - 40]);

const g = svg.append("g").attr("transform", `translate(${margin.left},0)`);

// --- Arcs -----------------------------------------------------------------
g.selectAll("path")
  .data(data)
  .join("path")
  .attr("d", (d) => {
    const x1 = x(d[SOURCE]);
    const x2 = x(d[TARGET]);
    const xm = (x1 + x2) / 2;
    const h = arcHeight(Math.abs(x1 - x2));
    return `M ${x1} ${axisY} Q ${xm} ${axisY - h * 2} ${x2} ${axisY}`;
  })
  .attr("fill", "none")
  .attr("stroke", t.palette[0])
  .attr("stroke-width", (d) => strokeWidth(d[WEIGHT]))
  .attr("stroke-opacity", (d) => opacity(d[WEIGHT]))
  .attr("stroke-linecap", "round");

// --- Baseline ---------------------------------------------------------------
g.append("line")
  .attr("x1", 0)
  .attr("x2", iw)
  .attr("y1", axisY)
  .attr("y2", axisY)
  .attr("stroke", t.inkSoft)
  .attr("stroke-width", 1.5);

// --- Nodes --------------------------------------------------------------------
g.selectAll("circle")
  .data(characters)
  .join("circle")
  .attr("cx", (d) => x(d))
  .attr("cy", axisY)
  .attr("r", 8)
  .attr("fill", t.pageBg)
  .attr("stroke", t.ink)
  .attr("stroke-width", 2);

// --- Node labels ----------------------------------------------------------
g.selectAll("text.node-label")
  .data(characters)
  .join("text")
  .attr("class", "node-label")
  .attr("x", (d) => x(d))
  .attr("y", axisY + 34)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "15px")
  .text((d) => d);

// --- Title ------------------------------------------------------------------
svg.append("text")
  .attr("x", width / 2)
  .attr("y", 56)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "19px") // scaled from 22px default: round(22 * 67/76), title is 76 chars
  .style("font-weight", "600")
  .text("Character Interactions in a Novel · arc-basic · javascript · d3 · anyplot.ai");
