// anyplot.ai
// sunburst-basic: Basic Sunburst Chart
// Library: d3 7.9.0 | JavaScript 22.23.1
// Quality: pending | Created: 2026-07-26

//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Columns: set these to your data's column names
const LEVEL_1 = "Business unit"; // role: level_1
const LEVEL_2 = "Service"; // role: level_2
const LEVEL_3 = "Workload"; // role: level_3
const VALUE = "Spend (thousand USD/month)"; // role: value

// Data: cloud infrastructure spend by business unit -> service -> workload,
// one row per leaf; replace this block with your own records
const data = [
  { [LEVEL_1]: "Engineering", [LEVEL_2]: "Compute", [LEVEL_3]: "Production", [VALUE]: 42 },
  { [LEVEL_1]: "Engineering", [LEVEL_2]: "Compute", [LEVEL_3]: "Staging", [VALUE]: 18 },
  { [LEVEL_1]: "Engineering", [LEVEL_2]: "Compute", [LEVEL_3]: "ML Training", [VALUE]: 26 },
  { [LEVEL_1]: "Engineering", [LEVEL_2]: "Storage", [LEVEL_3]: "Object Storage", [VALUE]: 21 },
  { [LEVEL_1]: "Engineering", [LEVEL_2]: "Storage", [LEVEL_3]: "Block Storage", [VALUE]: 14 },
  { [LEVEL_1]: "Engineering", [LEVEL_2]: "Networking", [LEVEL_3]: null, [VALUE]: 19 },
  { [LEVEL_1]: "Data & Analytics", [LEVEL_2]: "Data Warehouse", [LEVEL_3]: null, [VALUE]: 24 },
  { [LEVEL_1]: "Data & Analytics", [LEVEL_2]: "Streaming Pipeline", [LEVEL_3]: null, [VALUE]: 16 },
  { [LEVEL_1]: "Data & Analytics", [LEVEL_2]: "BI Tools", [LEVEL_3]: "Dashboards", [VALUE]: 9 },
  { [LEVEL_1]: "Data & Analytics", [LEVEL_2]: "BI Tools", [LEVEL_3]: "Ad-hoc Queries", [VALUE]: 7 },
  { [LEVEL_1]: "Operations", [LEVEL_2]: "Monitoring", [LEVEL_3]: null, [VALUE]: 15 },
  { [LEVEL_1]: "Operations", [LEVEL_2]: "Security", [LEVEL_3]: null, [VALUE]: 12 },
  { [LEVEL_1]: "Operations", [LEVEL_2]: "Backup & DR", [LEVEL_3]: null, [VALUE]: 11 },
];

// Plot: reads only data and the constants above
// --- Layout -------------------------------------------------------------
// Rows -> nested tree; a row whose deeper level is null ends at its own ring.
const levels = [LEVEL_1, LEVEL_2, LEVEL_3];
const nest = (rows, depth) =>
  Array.from(
    d3.group(
      rows.filter((d) => d[levels[depth]] != null),
      (d) => d[levels[depth]],
    ),
    ([name, group]) => {
      const children = depth + 1 < levels.length ? nest(group, depth + 1) : [];
      return children.length
        ? { name, children }
        : { name, value: d3.sum(group, (d) => d[VALUE]) };
    },
  );
const tree = { name: "root", children: nest(data.filter((d) => d[VALUE] != null), 0) };
const margin = { top: 130, right: 20, bottom: 20, left: 20 };
const size = Math.min(width - margin.left - margin.right, height - margin.top - margin.bottom);
const radius = size / 2;

const root = d3
  .hierarchy(tree)
  .sum((d) => d.value)
  .sort((a, b) => b.value - a.value);
d3.partition().size([2 * Math.PI, radius])(root);

// --- Color: one hue per top-level branch, lightened per depth -----------
const branchNames = root.children.map((d) => d.data.name);
const branchColor = d3.scaleOrdinal().domain(branchNames).range(t.palette);

function wedgeHsl(d) {
  let branchNode = d;
  while (branchNode.depth > 1) branchNode = branchNode.parent;
  const base = d3.hsl(branchColor(branchNode.data.name));
  base.l = Math.min(0.82, base.l + (d.depth - 1) * 0.14);
  return base;
}
const colorFor = (d) => wedgeHsl(d).toString();
// Label ink is picked by WCAG relative luminance (not HSL lightness, which
// misjudges green: it's weighted 0.7152 in the WCAG formula vs. 0.0722 for
// blue, so a green wedge is far brighter than a blue wedge at the same HSL
// l). Comparing actual contrast ratios against both ink options keeps every
// label >=4.5:1 regardless of hue, in both themes.
const LABEL_DARK = "#1A1A17";
const LABEL_LIGHT = "#F0EFE8";
function relLuminance(color) {
  const c = d3.rgb(color);
  const lin = (v) => {
    v /= 255;
    return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4);
  };
  return 0.2126 * lin(c.r) + 0.7152 * lin(c.g) + 0.0722 * lin(c.b);
}
function contrastRatio(l1, l2) {
  const [hi, lo] = l1 > l2 ? [l1, l2] : [l2, l1];
  return (hi + 0.05) / (lo + 0.05);
}
function labelColorFor(d) {
  const wedgeLum = relLuminance(colorFor(d));
  const darkContrast = contrastRatio(wedgeLum, relLuminance(LABEL_DARK));
  const lightContrast = contrastRatio(wedgeLum, relLuminance(LABEL_LIGHT));
  return darkContrast >= lightContrast ? LABEL_DARK : LABEL_LIGHT;
}

// --- SVG mount ------------------------------------------------------------
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${width / 2},${margin.top + radius})`);

const arc = d3
  .arc()
  .startAngle((d) => d.x0)
  .endAngle((d) => d.x1)
  .padAngle((d) => Math.min((d.x1 - d.x0) / 2, 0.004))
  .padRadius(radius / 2)
  .innerRadius((d) => d.y0)
  .outerRadius((d) => d.y1 - 1);

// --- Segments (skip the invisible root) ------------------------------------
g.selectAll("path")
  .data(root.descendants().filter((d) => d.depth > 0))
  .join("path")
  .attr("d", arc)
  .attr("fill", colorFor)
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 1.5);

// --- Labels: only where the angular span leaves room to read ---------------
function labelTransform(d) {
  const midAngle = ((d.x0 + d.x1) / 2) * (180 / Math.PI);
  const labelRadius = (d.y0 + d.y1) / 2;
  const rotate = midAngle - 90;
  const flip = midAngle < 180 ? 0 : 180;
  return `rotate(${rotate}) translate(${labelRadius},0) rotate(${flip})`;
}

g.selectAll("text")
  .data(root.descendants().filter((d) => d.depth > 0 && d.x1 - d.x0 > 0.11))
  .join("text")
  .attr("transform", labelTransform)
  .attr("dy", "0.32em")
  .attr("text-anchor", "middle")
  .attr("fill", labelColorFor)
  .style("font-size", (d) => (d.depth === 1 ? "16px" : "13px"))
  .style("font-weight", (d) => (d.depth === 1 ? "600" : "400"))
  .style("pointer-events", "none")
  .text((d) => d.data.name);

// --- Title ------------------------------------------------------------------
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 52)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text("sunburst-basic · javascript · d3 · anyplot.ai");
