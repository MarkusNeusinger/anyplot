// anyplot.ai
// pie-basic: Basic Pie Chart
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Columns: set these to your data's column names
const SERVICE = "Service"; // role: category
const SHARE = "Share (%)"; // role: value

// Data — Subscriber share of five fictional streaming services
const data = [
  { [SERVICE]: "Streamly", [SHARE]: 30 },
  { [SERVICE]: "Cinewave", [SHARE]: 22 },
  { [SERVICE]: "Primeo", [SHARE]: 18 },
  { [SERVICE]: "Nightreel", [SHARE]: 16 },
  { [SERVICE]: "Hulora", [SHARE]: 14 },
];

// Plot
const total = d3.sum(data, (d) => d[SHARE]);

// --- SVG mount ---------------------------------------------------------------
const svg = d3
  .select("#container")
  .append("svg")
  .attr("width", width)
  .attr("height", height);

// --- Layout — title on top, pie centered-left, legend on the right -----------
const titleY = 70;
const legendW = 280;
const pieAreaX0 = 40;
const pieAreaY0 = titleY + 60;
const pieAreaX1 = width - legendW;
const pieAreaY1 = height - 60;
const radius =
  (Math.min(pieAreaX1 - pieAreaX0, pieAreaY1 - pieAreaY0) / 2) * 0.92;
const cx = (pieAreaX0 + pieAreaX1) / 2;
const cy = (pieAreaY0 + pieAreaY1) / 2;

// --- Colors — Imprint palette positions 1..N in canonical order --------------
const color = d3
  .scaleOrdinal()
  .domain(data.map((d) => d[SERVICE]))
  .range(t.palette);

// --- Pie + arc generators ----------------------------------------------------
const pieGen = d3
  .pie()
  .value((d) => d[SHARE])
  .sort(null);
const arcs = pieGen(data);
const arc = d3.arc().innerRadius(0).outerRadius(radius);
const labelArc = d3
  .arc()
  .innerRadius(radius * 0.62)
  .outerRadius(radius * 0.62);

// Slightly explode the largest slice for emphasis (per spec)
const maxIdx = d3.maxIndex(data, (d) => d[SHARE]);
const explodeR = 36;

const g = svg.append("g").attr("transform", `translate(${cx},${cy})`);

// --- Slices ------------------------------------------------------------------
g.selectAll("path.slice")
  .data(arcs)
  .join("path")
  .attr("class", "slice")
  .attr("transform", (a) => {
    if (a.index !== maxIdx) return "translate(0,0)";
    const mid = (a.startAngle + a.endAngle) / 2 - Math.PI / 2;
    return `translate(${Math.cos(mid) * explodeR},${Math.sin(mid) * explodeR})`;
  })
  .attr("d", arc)
  .attr("fill", (a) => color(a.data[SERVICE]))
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 3);

// --- Percentage labels inside slices -----------------------------------------
const lum = (c) => {
  const { r, g, b } = d3.rgb(c);
  const lin = [r, g, b].map((v) => {
    v /= 255;
    return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4;
  });
  return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2];
};
const labelInk = (fill) =>
  (lum(fill) + 0.05) / (lum("#1A1A17") + 0.05) >
  (lum("#FAF8F1") + 0.05) / (lum(fill) + 0.05)
    ? "#1A1A17"
    : "#FAF8F1";
// Leader slice (Netflix 30%) gets a larger/heavier label so the hierarchy
// reinforces the explosion focal point.
g.selectAll("text.pct")
  .data(arcs)
  .join("text")
  .attr("class", "pct")
  .attr("transform", (a) => {
    const [lx, ly] = labelArc.centroid(a);
    if (a.index !== maxIdx) return `translate(${lx},${ly})`;
    const mid = (a.startAngle + a.endAngle) / 2 - Math.PI / 2;
    return `translate(${lx + Math.cos(mid) * explodeR},${ly + Math.sin(mid) * explodeR})`;
  })
  .attr("text-anchor", "middle")
  .attr("dominant-baseline", "central")
  // Label ink follows the slice fill: whichever of the two Imprint page colors
  // contrasts more, so it reads on light and dark slices in either theme.
  .attr("fill", (a) => labelInk(color(a.data[SERVICE])))
  .style("font-size", (a) => (a.index === maxIdx ? "44px" : "30px"))
  .style("font-weight", (a) => (a.index === maxIdx ? "700" : "600"))
  .text((a) => `${Math.round((a.data[SHARE] / total) * 100)}%`);

// --- Title -------------------------------------------------------------------
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", titleY)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "34px")
  .style("font-weight", "600")
  .text("pie-basic · javascript · d3 · anyplot.ai");

// --- Legend ------------------------------------------------------------------
const legendX = width - legendW + 20;
const rowH = 56;
const legendH = data.length * rowH;
const legendY0 = (height - legendH) / 2;
const legend = svg
  .append("g")
  .attr("transform", `translate(${legendX},${legendY0})`);
const item = legend
  .selectAll("g.item")
  .data(data)
  .join("g")
  .attr("class", "item")
  .attr("transform", (_d, i) => `translate(0,${i * rowH})`);
item
  .append("rect")
  .attr("width", 28)
  .attr("height", 28)
  .attr("rx", 6)
  .attr("fill", (d) => color(d[SERVICE]));
item
  .append("text")
  .attr("x", 46)
  .attr("y", 14)
  .attr("dominant-baseline", "central")
  .attr("fill", t.ink)
  .style("font-size", "24px")
  .text((d) => d[SERVICE]);
