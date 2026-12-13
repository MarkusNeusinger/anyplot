// anyplot.ai
// treemap-basic: Basic Treemap
// Library: d3 7.9.0 | JavaScript 22.23.1
// Quality: pending | Created: 2026-08-04

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Columns: set these to your data's column names
const DIVISION = "Division";  // role: category
const PROJECT = "Project";  // role: subcategory
const BUDGET = "Budget ($ thousands)";  // role: value

// Data: replace this block with your own records, one object per row
const data = [
  { [DIVISION]: "Software Engineering", [PROJECT]: "Platform Core", [BUDGET]: 420 },
  { [DIVISION]: "Software Engineering", [PROJECT]: "Mobile Apps", [BUDGET]: 310 },
  { [DIVISION]: "Software Engineering", [PROJECT]: "DevOps Tooling", [BUDGET]: 180 },
  { [DIVISION]: "Software Engineering", [PROJECT]: "API Gateway", [BUDGET]: 140 },
  { [DIVISION]: "Hardware Engineering", [PROJECT]: "Sensor R&D", [BUDGET]: 260 },
  { [DIVISION]: "Hardware Engineering", [PROJECT]: "PCB Design", [BUDGET]: 190 },
  { [DIVISION]: "Hardware Engineering", [PROJECT]: "Prototyping Lab", [BUDGET]: 150 },
  { [DIVISION]: "Data Science", [PROJECT]: "ML Platform", [BUDGET]: 240 },
  { [DIVISION]: "Data Science", [PROJECT]: "Forecasting Models", [BUDGET]: 170 },
  { [DIVISION]: "Data Science", [PROJECT]: "Data Pipeline", [BUDGET]: 130 },
  { [DIVISION]: "Product Design", [PROJECT]: "UX Research", [BUDGET]: 150 },
  { [DIVISION]: "Product Design", [PROJECT]: "Visual Design", [BUDGET]: 110 },
  { [DIVISION]: "Quality Assurance", [PROJECT]: "Automated Testing", [BUDGET]: 160 },
  { [DIVISION]: "Quality Assurance", [PROJECT]: "Manual QA", [BUDGET]: 90 },
];

// Plot: reads only data and the constants above
const tree = {
  name: "root",
  children: Array.from(
    d3.group(
      data.filter((d) => d[BUDGET] != null),
      (d) => d[DIVISION],
    ),
    ([name, rows]) => ({ name, children: rows.map((d) => ({ name: d[PROJECT], value: d[BUDGET] })) }),
  ),
};

const divisions = tree.children.map((d) => d.name);
const color = d3.scaleOrdinal().domain(divisions).range(t.palette);

// --- Layout -------------------------------------------------------------------
const margin = { top: 130, right: 40, bottom: 40, left: 40 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

const root = d3
  .hierarchy(tree)
  .sum((d) => d.value)
  .sort((a, b) => b.value - a.value);

d3
  .treemap()
  .tile(d3.treemapResquarify)
  .size([iw, ih])
  .paddingOuter(6)
  .paddingTop((d) => (d.depth === 1 ? 30 : 0))
  .paddingInner(3)
  .round(true)(root);

const divisionNodes = root.children;
const projectNodes = root.leaves();

function relativeLuminance(hex) {
  const { r, g, b } = d3.rgb(hex);
  const chan = (v) => {
    const c = v / 255;
    return c <= 0.03928 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4);
  };
  return 0.2126 * chan(r) + 0.7152 * chan(g) + 0.0722 * chan(b);
}
function labelColorFor(hex) {
  return relativeLuminance(hex) > 0.45 ? "#1A1A17" : "#FFFFFF";
}

// --- SVG mount ------------------------------------------------------------
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// --- Division panels (tinted background + header label) -----------------
const divisionGroup = g.selectAll("g.division").data(divisionNodes).join("g").attr("class", "division");

divisionGroup
  .append("rect")
  .attr("x", (d) => d.x0)
  .attr("y", (d) => d.y0)
  .attr("width", (d) => d.x1 - d.x0)
  .attr("height", (d) => d.y1 - d.y0)
  .attr("fill", (d) => color(d.data.name))
  .attr("fill-opacity", 0.12)
  .attr("stroke", (d) => color(d.data.name))
  .attr("stroke-width", 1.5);

divisionGroup
  .append("text")
  .attr("x", (d) => d.x0 + 10)
  .attr("y", (d) => d.y0 + 20)
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .style("font-weight", "600")
  .style("font-family", "system-ui, sans-serif")
  .text((d) => d.data.name);

// --- Project tiles (leaves), shaded by rank within their division -------
const projectGroup = g.selectAll("g.project").data(projectNodes).join("g").attr("class", "project");

projectGroup.each(function (d) {
  const siblings = d.parent.children;
  const rank = siblings.indexOf(d);
  const baseColor = color(d.parent.data.name);
  const shaded = d3.color(baseColor).darker(rank * 0.32);
  d.fill = shaded.formatHex();
  d.label = labelColorFor(d.fill);
});

projectGroup
  .append("rect")
  .attr("x", (d) => d.x0)
  .attr("y", (d) => d.y0)
  .attr("width", (d) => d.x1 - d.x0)
  .attr("height", (d) => d.y1 - d.y0)
  .attr("fill", (d) => d.fill)
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 2);

const labelableProjects = projectGroup.filter((d) => d.x1 - d.x0 > d.data.name.length * 8 + 16 && d.y1 - d.y0 > 38);

labelableProjects
  .append("text")
  .attr("x", (d) => d.x0 + 8)
  .attr("y", (d) => d.y0 + 22)
  .attr("fill", (d) => d.label)
  .style("font-size", "14px")
  .style("font-weight", "600")
  .style("font-family", "system-ui, sans-serif")
  .text((d) => d.data.name);

labelableProjects
  .filter((d) => d.y1 - d.y0 > 56)
  .append("text")
  .attr("x", (d) => d.x0 + 8)
  .attr("y", (d) => d.y0 + 42)
  .attr("fill", (d) => d.label)
  .attr("opacity", 0.85)
  .style("font-size", "14px")
  .style("font-family", "system-ui, sans-serif")
  .text((d) => `$${d.data.value}k`);

// --- Title --------------------------------------------------------------
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 50)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .style("font-family", "system-ui, sans-serif")
  .text("treemap-basic · javascript · d3 · anyplot.ai");

svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 82)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "15px")
  .style("font-family", "system-ui, sans-serif")
  .text("R&D Budget Allocation by Division and Project ($ thousands)");
