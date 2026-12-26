// anyplot.ai
// volcano-basic: Volcano Plot for Statistical Significance
// Library: d3 7.9.2 | JavaScript 22.24.0
// Quality: pending | Updated: 2026-12-26

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 130, right: 60, bottom: 90, left: 100 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Constants
const P_ALPHA = 0.05; // the significance cutoff on the p-values drawn
const P_THRESHOLD = 1.3; // -log10(P_ALPHA) rounded, as drawn
const FC_THRESHOLD = 1; // |log2 fold change| of 1, a 2-fold change
const N_GENES = 5000;
const N_UP = 90;
const N_DOWN = 150;
const TOP_PER_SIDE = 3; // named points per side
const TITLE = "Tomato Leaves After a Mildly Dry Week · volcano-basic · javascript · d3 · anyplot.ai";

// Columns: set these to your data's column names
const LOG_FC = "log2 fold change (mildly dry vs. watered)"; // role: log2_fold_change
const NEG_LOG_P = "-log10(p-value)"; // role: neg_log10_pvalue
const GENE = "Gene code"; // role: label

// Data: replace this block with your own records, one object per row
// (invented tomato leaf RNA-seq comparison; the browser has no seeded RNG)
const data = (() => {
  let seed = 20241;
  const rand = () => {
    seed = (seed * 1664525 + 1013904223) >>> 0;
    return (seed + 0.5) / 4294967296;
  };
  const randn = () => Math.sqrt(-2 * Math.log(rand())) * Math.cos(2 * Math.PI * rand());
  const used = new Set();
  const code = () => {
    let c;
    do c = `TomL_${10000 + Math.floor(rand() * 89999)}`;
    while (used.has(c));
    used.add(c);
    return c;
  };
  const rows = [];
  // unchanged genes: raw p-values spread evenly between 0 and 1
  for (let i = 0; i < N_GENES - N_UP - N_DOWN; i += 1) {
    rows.push({ [LOG_FC]: randn() * 0.42, [NEG_LOG_P]: -Math.log10(rand()), [GENE]: code() });
  }
  // responding genes: two loose arms that continue the cloud upward
  for (const [count, sign] of [[N_UP, 1], [N_DOWN, -1]]) {
    for (let i = 0; i < count; i += 1) {
      const fc = Math.min(1.05 - Math.log(rand()) * 0.85, 5);
      const negLogP = Math.min(1.5 + (fc - 1) * 2.7 + Math.abs(randn()) * 1.3, 14.2);
      rows.push({ [LOG_FC]: sign * fc, [NEG_LOG_P]: negLogP, [GENE]: code() });
    }
  }
  return rows;
})();

// Plot: reads only data and the constants above
const genes = data.filter((d) => d[LOG_FC] != null && d[NEG_LOG_P] != null);

function status(d) {
  if (d[NEG_LOG_P] < P_THRESHOLD || Math.abs(d[LOG_FC]) < FC_THRESHOLD) return "ns";
  return d[LOG_FC] > 0 ? "up" : "down";
}

const colorFor = { ns: t.inkSoft, up: t.palette[4], down: t.palette[2] };
// the gray mass is fainter than the significant points, so density reads through it
const opacityFor = { ns: 0.35, up: 0.9, down: 0.9 };

// the highest few colored points on each side get a name
const topHits = ["up", "down"].flatMap((side) =>
  genes
    .filter((d) => status(d) === side)
    .sort((a, b) => b[NEG_LOG_P] - a[NEG_LOG_P])
    .slice(0, TOP_PER_SIDE),
);

// --- SVG mount ---------------------------------------------------------------
const svg = d3
  .select("#container")
  .append("svg")
  .attr("width", width)
  .attr("height", height);
const g = svg
  .append("g")
  .attr("transform", `translate(${margin.left},${margin.top})`);

// --- Scales -------------------------------------------------------------------
const fcExtent = d3.max(genes, (d) => Math.abs(d[LOG_FC])) * 1.1;
const x = d3.scaleLinear().domain([-fcExtent, fcExtent]).nice().range([0, iw]);
const yMax = d3.max(genes, (d) => d[NEG_LOG_P]) * 1.05;
const y = d3.scaleLinear().domain([0, yMax]).nice().range([ih, 0]);

// --- Gridlines (both axes — scatter plot) --------------------------------------
g.append("g")
  .selectAll("line")
  .data(y.ticks(7))
  .join("line")
  .attr("x1", 0)
  .attr("x2", iw)
  .attr("y1", (d) => y(d))
  .attr("y2", (d) => y(d))
  .attr("stroke", t.grid);

g.append("g")
  .selectAll("line")
  .data(x.ticks(8))
  .join("line")
  .attr("y1", 0)
  .attr("y2", ih)
  .attr("x1", (d) => x(d))
  .attr("x2", (d) => x(d))
  .attr("stroke", t.grid);

// --- Points (hover shows code and both values) ----------------------------------
g.selectAll(".gene")
  .data(genes)
  .join("circle")
  .attr("class", "gene")
  .attr("cx", (d) => x(d[LOG_FC]))
  .attr("cy", (d) => y(d[NEG_LOG_P]))
  .attr("r", 3)
  .attr("fill", (d) => colorFor[status(d)])
  .attr("fill-opacity", (d) => opacityFor[status(d)])
  .append("title")
  .text((d) => `${d[GENE]}\n${LOG_FC}: ${d[LOG_FC].toFixed(2)}\n${NEG_LOG_P}: ${d[NEG_LOG_P].toFixed(2)}`);

// --- Threshold lines (on top of the points) ---------------------------------------
const thresholdLines = [
  { x1: 0, x2: iw, y1: y(P_THRESHOLD), y2: y(P_THRESHOLD) },
  ...[-FC_THRESHOLD, FC_THRESHOLD].map((fc) => ({ x1: x(fc), x2: x(fc), y1: 0, y2: ih })),
];
g.selectAll(".threshold")
  .data(thresholdLines)
  .join("line")
  .attr("class", "threshold")
  .attr("x1", (d) => d.x1)
  .attr("x2", (d) => d.x2)
  .attr("y1", (d) => d.y1)
  .attr("y2", (d) => d.y2)
  .attr("stroke", t.ink)
  .attr("stroke-opacity", 0.75)
  .attr("stroke-width", 1.5)
  .attr("stroke-dasharray", "6,5")
  .style("pointer-events", "none");

// --- Threshold labels: name each cutoff at the end of its line ---------------------
const thresholdLabels = [
  { text: `p = ${P_ALPHA}`, x: iw - 8, y: y(P_THRESHOLD) - 8, anchor: "end" },
  { text: `log2 FC = −${FC_THRESHOLD}`, x: x(-FC_THRESHOLD) - 8, y: 20, anchor: "end" },
  { text: `log2 FC = +${FC_THRESHOLD}`, x: x(FC_THRESHOLD) + 8, y: 20, anchor: "start" },
];
g.selectAll(".threshold-label")
  .data(thresholdLabels)
  .join("text")
  .attr("class", "threshold-label")
  .attr("x", (d) => d.x)
  .attr("y", (d) => d.y)
  .attr("text-anchor", (d) => d.anchor)
  .attr("fill", t.inkSoft)
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 3)
  .attr("stroke-linejoin", "round")
  .style("paint-order", "stroke")
  .style("font-size", "16px")
  .text((d) => d.text);

// --- Top-hit labels, beside their points ---------------------------------------
g.selectAll(".hit-label")
  .data(topHits)
  .join("text")
  .attr("class", "hit-label")
  .attr("x", (d) => x(d[LOG_FC]) + (d[LOG_FC] > 0 ? 10 : -10))
  .attr("y", (d) => y(d[NEG_LOG_P]) + 5)
  .attr("text-anchor", (d) => (d[LOG_FC] > 0 ? "start" : "end"))
  .attr("fill", t.ink)
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 3)
  .attr("stroke-linejoin", "round")
  .style("paint-order", "stroke")
  .style("font-size", "16px")
  .style("font-weight", "600")
  .text((d) => d[GENE]);

// --- Axes ----------------------------------------------------------------------
const xAxis = g
  .append("g")
  .attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(x).ticks(8));
const yAxis = g.append("g").call(d3.axisLeft(y).ticks(7));
for (const ax of [xAxis, yAxis]) {
  ax.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
  ax.selectAll("line").attr("stroke", t.grid);
  ax.select(".domain").attr("stroke", t.inkSoft);
}

// --- Axis labels -----------------------------------------------------------------
g.append("text")
  .attr("x", iw / 2)
  .attr("y", ih + 56)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "18px")
  .text(LOG_FC);

g.append("text")
  .attr("transform", "rotate(-90)")
  .attr("x", -ih / 2)
  .attr("y", -70)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "18px")
  .text(NEG_LOG_P);

// --- Legend: one row above the plot -----------------------------------------------
const legendItems = [
  { key: "up", label: "Up-regulated" },
  { key: "down", label: "Down-regulated" },
  { key: "ns", label: "Not significant" },
];
const legend = svg.append("g");
let cursor = 0;
for (const item of legendItems) {
  legend
    .append("circle")
    .attr("r", 7)
    .attr("cx", cursor + 7)
    .attr("cy", 0)
    .attr("fill", colorFor[item.key])
    .attr("fill-opacity", opacityFor[item.key]);
  const label = legend
    .append("text")
    .attr("x", cursor + 22)
    .attr("y", 5)
    .attr("fill", t.inkSoft)
    .style("font-size", "16px")
    .text(item.label);
  cursor += 22 + label.node().getComputedTextLength() + 40;
}
legend.attr("transform", `translate(${(width - (cursor - 40)) / 2},${margin.top - 28})`);

// --- Title --------------------------------------------------------------------
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 46)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "20px")
  .style("font-weight", "600")
  .text(TITLE);
