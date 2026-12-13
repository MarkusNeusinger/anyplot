// anyplot.ai
// slope-basic: Basic Slope Chart (Slopegraph)
// Library: d3 7.9.0 | JavaScript 22.23.1
// Quality: pending | Updated: 2026-07-26

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

const margin = { top: 175, right: 260, bottom: 50, left: 260 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Columns: set these to your data's column names
const ENTITY = "Department"; // role: entity
const START = "2019 Survey"; // role: value_start
const END = "2024 Survey"; // role: value_end

// Data: replace this block with your own records, one object per row
const data = [
  { [ENTITY]: "Engineering", [START]: 72, [END]: 81 },
  { [ENTITY]: "Sales", [START]: 68, [END]: 61 },
  { [ENTITY]: "Marketing", [START]: 75, [END]: 79 },
  { [ENTITY]: "HR", [START]: 80, [END]: 74 },
  { [ENTITY]: "Finance", [START]: 65, [END]: 70 },
  { [ENTITY]: "Customer Support", [START]: 58, [END]: 52 },
  { [ENTITY]: "Operations", [START]: 70, [END]: 77 },
  { [ENTITY]: "Product", [START]: 77, [END]: 83 },
  { [ENTITY]: "Legal", [START]: 82, [END]: 80 },
  { [ENTITY]: "IT", [START]: 63, [END]: 69 },
];

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[START] != null && d[END] != null);
const allValues = rows.flatMap((d) => [d[START], d[END]]);
const y = d3
  .scaleLinear()
  .domain([d3.min(allValues) - 5, d3.max(allValues) + 5])
  .nice()
  .range([ih, 0]);

const increaseColor = t.palette[0]; // brand green, first series, doubles as "improved"
const decreaseColor = t.palette[4]; // matte red, Imprint semantic anchor for decline
const colorOf = (d) => (d[END] >= d[START] ? increaseColor : decreaseColor);

// Slope charts pack many labels along two narrow columns. Sort by position,
// enforce a minimum gap top to bottom, then re-settle from the bottom if the
// pass pushed the last label past the plot bounds.
function declutter(points, minGap) {
  const sorted = points.slice().sort((a, b) => a.y - b.y);
  for (let i = 1; i < sorted.length; i++) {
    if (sorted[i].y - sorted[i - 1].y < minGap) sorted[i].y = sorted[i - 1].y + minGap;
  }
  const overflow = sorted[sorted.length - 1].y - ih;
  if (overflow > 0) {
    for (let i = sorted.length - 1; i >= 0; i--) {
      sorted[i].y -= overflow;
      if (i > 0 && sorted[i].y - sorted[i - 1].y >= minGap) break;
    }
  }
  return sorted;
}

const minGap = 34;
const leftLabels = declutter(rows.map((d) => ({ d, trueY: y(d[START]), y: y(d[START]) })), minGap);
const rightLabels = declutter(rows.map((d) => ({ d, trueY: y(d[END]), y: y(d[END]) })), minGap);

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// Vertical axes: the two time points
for (const [x, label] of [[0, START], [iw, END]]) {
  g.append("line")
    .attr("x1", x).attr("x2", x).attr("y1", 0).attr("y2", ih)
    .attr("stroke", t.inkSoft).attr("stroke-width", 1.5);
  g.append("text")
    .attr("x", x).attr("y", -20).attr("text-anchor", "middle")
    .attr("fill", t.ink).style("font-size", "20px").style("font-weight", "600")
    .text(label);
}

// Slope lines + endpoint markers
g.selectAll(".slope-line")
  .data(rows)
  .join("line")
  .attr("class", "slope-line")
  .attr("x1", 0).attr("y1", (d) => y(d[START]))
  .attr("x2", iw).attr("y2", (d) => y(d[END]))
  .attr("stroke", colorOf)
  .attr("stroke-width", 3)
  .attr("opacity", 0.85);

g.selectAll(".start-point")
  .data(rows)
  .join("circle")
  .attr("class", "start-point")
  .attr("cx", 0).attr("cy", (d) => y(d[START]))
  .attr("r", 6).attr("fill", colorOf);

g.selectAll(".end-point")
  .data(rows)
  .join("circle")
  .attr("class", "end-point")
  .attr("cx", iw).attr("cy", (d) => y(d[END]))
  .attr("r", 6).attr("fill", colorOf);

// Leader ticks where a label was nudged off its true position
g.selectAll(".leader-left")
  .data(leftLabels.filter((p) => Math.abs(p.y - p.trueY) > 1))
  .join("line")
  .attr("class", "leader-left")
  .attr("x1", 0).attr("y1", (p) => p.trueY)
  .attr("x2", -16).attr("y2", (p) => p.y)
  .attr("stroke", t.grid).attr("stroke-width", 1);

g.selectAll(".leader-right")
  .data(rightLabels.filter((p) => Math.abs(p.y - p.trueY) > 1))
  .join("line")
  .attr("class", "leader-right")
  .attr("x1", iw).attr("y1", (p) => p.trueY)
  .attr("x2", iw + 16).attr("y2", (p) => p.y)
  .attr("stroke", t.grid).attr("stroke-width", 1);

// Endpoint labels
g.selectAll(".label-left")
  .data(leftLabels)
  .join("text")
  .attr("class", "label-left")
  .attr("x", -20).attr("y", (p) => p.y)
  .attr("dy", "0.35em").attr("text-anchor", "end")
  .attr("fill", t.inkSoft).style("font-size", "17px")
  .text((p) => `${p.d[ENTITY]} · ${p.d[START]}`);

g.selectAll(".label-right")
  .data(rightLabels)
  .join("text")
  .attr("class", "label-right")
  .attr("x", iw + 20).attr("y", (p) => p.y)
  .attr("dy", "0.35em").attr("text-anchor", "start")
  .attr("fill", t.inkSoft).style("font-size", "17px")
  .text((p) => `${p.d[END]} · ${p.d[ENTITY]}`);

// Legend: line direction
const legend = svg.append("g").attr("transform", `translate(${width / 2 - 110}, 118)`);
legend.append("line")
  .attr("x1", 0).attr("x2", 26).attr("y1", 0).attr("y2", 0)
  .attr("stroke", increaseColor).attr("stroke-width", 3);
legend.append("text")
  .attr("x", 34).attr("y", 5)
  .attr("fill", t.inkSoft).style("font-size", "14px")
  .text("Improved");
legend.append("line")
  .attr("x1", 140).attr("x2", 166).attr("y1", 0).attr("y2", 0)
  .attr("stroke", decreaseColor).attr("stroke-width", 3);
legend.append("text")
  .attr("x", 174).attr("y", 5)
  .attr("fill", t.inkSoft).style("font-size", "14px")
  .text("Declined");

// Title + subtitle
svg.append("text")
  .attr("x", width / 2).attr("y", 60).attr("text-anchor", "middle")
  .attr("fill", t.ink).style("font-size", "22px").style("font-weight", "600")
  .text("slope-basic · javascript · d3 · anyplot.ai");
svg.append("text")
  .attr("x", width / 2).attr("y", 88).attr("text-anchor", "middle")
  .attr("fill", t.inkSoft).style("font-size", "16px")
  .text("Employee Satisfaction Score (0-100 scale)");
