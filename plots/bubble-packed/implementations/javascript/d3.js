// anyplot.ai
// bubble-packed: Basic Packed Bubble Chart
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Columns: set these to your data's column names
const PROJECT = "Project"; // role: label
const BUDGET = "Budget ($M)"; // role: value
const DEPARTMENT = "Department"; // role: group

// Data: R&D budget ($M) by project, grouped by department
const data = [
  { [PROJECT]: "Foundation Models", [BUDGET]: 118, [DEPARTMENT]: "AI & ML" },
  { [PROJECT]: "Computer Vision", [BUDGET]: 64, [DEPARTMENT]: "AI & ML" },
  { [PROJECT]: "Speech Recognition", [BUDGET]: 42, [DEPARTMENT]: "AI & ML" },
  { [PROJECT]: "Recommendation Engine", [BUDGET]: 58, [DEPARTMENT]: "AI & ML" },
  { [PROJECT]: "AutoML Platform", [BUDGET]: 27, [DEPARTMENT]: "AI & ML" },
  { [PROJECT]: "Model Monitoring", [BUDGET]: 15, [DEPARTMENT]: "AI & ML" },
  { [PROJECT]: "Container Orchestration", [BUDGET]: 96, [DEPARTMENT]: "Cloud Infra" },
  { [PROJECT]: "Serverless Runtime", [BUDGET]: 51, [DEPARTMENT]: "Cloud Infra" },
  { [PROJECT]: "Edge Network", [BUDGET]: 39, [DEPARTMENT]: "Cloud Infra" },
  { [PROJECT]: "Data Lake", [BUDGET]: 73, [DEPARTMENT]: "Cloud Infra" },
  { [PROJECT]: "Service Mesh", [BUDGET]: 22, [DEPARTMENT]: "Cloud Infra" },
  { [PROJECT]: "Cost Optimization", [BUDGET]: 12, [DEPARTMENT]: "Cloud Infra" },
  { [PROJECT]: "Custom AI Chips", [BUDGET]: 132, [DEPARTMENT]: "Hardware" },
  { [PROJECT]: "Sensor Arrays", [BUDGET]: 46, [DEPARTMENT]: "Hardware" },
  { [PROJECT]: "Battery Systems", [BUDGET]: 68, [DEPARTMENT]: "Hardware" },
  { [PROJECT]: "Thermal Design", [BUDGET]: 24, [DEPARTMENT]: "Hardware" },
  { [PROJECT]: "Robotics Platform", [BUDGET]: 55, [DEPARTMENT]: "Hardware" },
  { [PROJECT]: "Prototyping Lab", [BUDGET]: 9, [DEPARTMENT]: "Hardware" },
  { [PROJECT]: "IDE Plugins", [BUDGET]: 33, [DEPARTMENT]: "Dev Tools" },
  { [PROJECT]: "CI/CD Pipeline", [BUDGET]: 41, [DEPARTMENT]: "Dev Tools" },
  { [PROJECT]: "Testing Framework", [BUDGET]: 19, [DEPARTMENT]: "Dev Tools" },
  { [PROJECT]: "Documentation Portal", [BUDGET]: 8, [DEPARTMENT]: "Dev Tools" },
  { [PROJECT]: "SDK Libraries", [BUDGET]: 29, [DEPARTMENT]: "Dev Tools" },
  { [PROJECT]: "Debugger Suite", [BUDGET]: 14, [DEPARTMENT]: "Dev Tools" },
];

// Plot: reads only data and the constants above
// --- Layout — each group packed on its own, clusters set in rows with a gutter ---
const GROUPS = Array.from(new Set(data.map((d) => d[DEPARTMENT])));
const margin = { top: 100, right: 40, bottom: 30, left: 40 };
const GROUP_GAP = 36; // CSS px between the outlines of two different groups (72 px of 3200)
const LABEL_SPACE = 34; // room for the group label above each cluster
const INNER_PAD = 1; // half of the gap between circles of one group
const MAX_RADIUS = 112;
const color = d3.scaleOrdinal().domain(GROUPS).range(t.palette);

// Area-proportional: the radius is a pure square root of the value, starting at 0
const radius = d3
  .scaleSqrt()
  .domain([0, d3.max(data, (d) => d[BUDGET])])
  .range([0, MAX_RADIUS]);
const allNodes = data
  .filter((d) => d[BUDGET] != null)
  .map((d) => ({ label: d[PROJECT], value: d[BUDGET], group: d[DEPARTMENT], r: radius(d[BUDGET]) }));

// Pack every group tangentially, then set the clusters in rows (shrinking all
// radii by one factor only when a table has too many groups to fit).
const availW = width - margin.left - margin.right;
const availH = height - margin.top - margin.bottom - 20;
let placed = null;
for (let k = 1; k > 0.2 && !placed; k *= 0.95) {
  const clusters = GROUPS.map((g) => {
    const circles = allNodes
      .filter((d) => d.group === g)
      .map((d) => ({ ...d, r: d.r * k, x: 0, y: 0 }));
    const padded = circles.map((c) => ({ r: c.r + INNER_PAD, src: c }));
    d3.packSiblings(padded);
    padded.forEach((p) => {
      p.src.x = p.x;
      p.src.y = p.y;
    });
    const x0 = d3.min(circles, (c) => c.x - c.r);
    const x1 = d3.max(circles, (c) => c.x + c.r);
    const y0 = d3.min(circles, (c) => c.y - c.r);
    const y1 = d3.max(circles, (c) => c.y + c.r);
    return { group: g, circles, x0, y0, w: x1 - x0, h: y1 - y0 };
  });
  const rows = [[]];
  let rowW = 0;
  for (const c of clusters) {
    const need = (rows[rows.length - 1].length ? GROUP_GAP : 0) + c.w;
    if (rows[rows.length - 1].length && rowW + need > availW) {
      rows.push([c]);
      rowW = c.w;
    } else {
      rows[rows.length - 1].push(c);
      rowW += need;
    }
  }
  const rowH = rows.map((r) => d3.max(r, (c) => c.h) + LABEL_SPACE);
  const totalH = d3.sum(rowH) + GROUP_GAP * (rows.length - 1);
  if (clusters.every((c) => c.w <= availW) && totalH <= availH) {
    let y = margin.top + 20 + (availH - totalH) / 2;
    rows.forEach((r, ri) => {
      const w = d3.sum(r, (c) => c.w) + GROUP_GAP * (r.length - 1);
      let x = margin.left + (availW - w) / 2;
      for (const c of r) {
        const top = y + LABEL_SPACE + (rowH[ri] - LABEL_SPACE - c.h) / 2;
        c.labelX = x + c.w / 2;
        c.labelY = top - 14;
        for (const d of c.circles) {
          d.x += x - c.x0;
          d.y += top - c.y0;
        }
        x += c.w + GROUP_GAP;
      }
      y += rowH[ri] + GROUP_GAP;
    });
    placed = clusters;
  }
}
const nodes = placed.flatMap((c) => c.circles);

// --- SVG mount ----------------------------------------------------------------
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);

// --- Group labels — double as the color legend, no separate box needed -------
svg
  .selectAll("text.group")
  .data(placed)
  .join("text")
  .attr("class", "group")
  .attr("x", (c) => c.labelX)
  .attr("y", (c) => c.labelY)
  .attr("text-anchor", "middle")
  .attr("fill", (c) => color(c.group))
  .style("font-size", "17px")
  .style("font-weight", "600")
  .text((c) => c.group);

// --- Bubbles --------------------------------------------------------------
function relativeLuminance(hex) {
  const [r, g, b] = hex.match(/\w\w/g).map((c) => parseInt(c, 16) / 255);
  const linear = (c) => (c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4);
  return 0.2126 * linear(r) + 0.7152 * linear(g) + 0.0722 * linear(b);
}
const contrast = (a, b) => (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05);
const DARK_INK = "#1A1A17";
const LIGHT_INK = "#F5F4EE";
const labelInk = (hex) =>
  contrast(relativeLuminance(hex), relativeLuminance(DARK_INK)) >= contrast(relativeLuminance(hex), relativeLuminance(LIGHT_INK))
    ? DARK_INK
    : LIGHT_INK;

// Largest project per group — emphasized with a bolder stroke to reinforce
// the size hierarchy (the "hero" bubble of each cluster).
const heroValueByGroup = new Map(GROUPS.map((g) => [g, d3.max(nodes.filter((d) => d.group === g), (d) => d.value)]));
const isHero = (d) => d.value === heroValueByGroup.get(d.group);

const bubble = svg
  .selectAll("g.bubble")
  .data(nodes)
  .join("g")
  .attr("transform", (d) => `translate(${d.x},${d.y})`);

bubble
  .append("circle")
  .attr("r", (d) => d.r)
  .attr("fill", (d) => color(d.group))
  .attr("stroke", t.pageBg)
  .attr("stroke-width", (d) => (isHero(d) ? 3.5 : 2))
  .append("title")
  .text((d) => `${d.label} (${d.group}): $${d.value}M`);

// Labels only where the circle is large enough to hold them; word-wrapped,
// sized to the available chord so text never spills past its own bubble, and
// paired with a smaller value line ("$118M") so magnitudes are readable
// directly, not just relative rank.
bubble
  .filter((d) => d.r >= 47)
  .append("text")
  .attr("text-anchor", "middle")
  .attr("dominant-baseline", "central")
  .attr("fill", (d) => labelInk(color(d.group)))
  .each(function (d) {
    const words = d.label.split(" ");
    const nameLines =
      words.length > 1
        ? [words.slice(0, Math.ceil(words.length / 2)).join(" "), words.slice(Math.ceil(words.length / 2)).join(" ")]
        : [d.label];
    const valueLine = `$${d.value}M`;
    const totalLines = nameLines.length + 1;
    const longest = Math.max(...nameLines.map((l) => l.length), valueLine.length * 0.85);
    const fontSize = Math.max(14, Math.min(24, d.r * 0.2, (d.r * 1.7) / (longest * 0.58)));
    const valueFontSize = Math.max(12, fontSize * 0.85);
    const lineHeight = fontSize * 1.15;
    const sel = d3.select(this).style("font-size", `${fontSize}px`).style("font-weight", "500");
    sel
      .selectAll("tspan.name")
      .data(nameLines)
      .join("tspan")
      .attr("class", "name")
      .attr("x", 0)
      .attr("y", (_, i) => (i - (totalLines - 1) / 2) * lineHeight)
      .text((line) => line);
    sel
      .append("tspan")
      .attr("class", "value")
      .attr("x", 0)
      .attr("y", (nameLines.length - (totalLines - 1) / 2) * lineHeight)
      .style("font-size", `${valueFontSize}px`)
      .style("font-weight", "400")
      .style("opacity", 0.85)
      .text(valueLine);
  });

// --- Title ----------------------------------------------------------------
const TITLE = "R&D Budget by Project · bubble-packed · javascript · d3 · anyplot.ai";
const titleFontSize = Math.max(14, Math.round(22 * Math.min(1, 67 / TITLE.length)));
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 44)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", `${titleFontSize}px`)
  .style("font-weight", "600")
  .text(TITLE);
