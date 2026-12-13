// anyplot.ai
// ma-differential-expression: MA Plot for Differential Expression
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;
const THEME = window.ANYPLOT_THEME;
const { width, height } = window.ANYPLOT_SIZE;

// Theme-adaptive muted color for non-significant genes
const INK_MUTED = THEME === "light" ? "#6B6A63" : "#A8A79F";

const margin = { top: 80, right: 210, bottom: 80, left: 90 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Columns: set these to your data's column names
const MEAN_EXPR = "Mean Average Expression (A)";  // role: mean_expression
const LFC = "Log₂ Fold Change (M)";  // role: log_fold_change
const SIGNIFICANT = "Significant";  // role: significant

// Data: RNA-seq treatment vs control, 12,000 genes in the style of DESeq2 results
const data = (() => {
  let seed = 42;
  const rand = () => {
    seed = (seed * 1664525 + 1013904223) >>> 0;
    return seed / 4294967295;
  };
  const randn = () => {
    const u1 = Math.max(rand(), 1e-10);
    const u2 = rand();
    return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
  };
  return Array.from({ length: 12000 }, () => {
    const meanExpr = rand() * 13.5 + 1.5; // log2 CPM: 1.5–15
    const spread = 3.2 / (1 + meanExpr * 0.2); // low expression → high variance
    const lfc = randn() * spread;
    const zStat = (Math.abs(lfc) / spread) * Math.sqrt(meanExpr * 0.45);
    return { [MEAN_EXPR]: meanExpr, [LFC]: lfc, [SIGNIFICANT]: zStat > 2.5 };
  });
})();

// Plot: reads only data and the constants above
const N = data.length;
const genes = data.filter((d) => d[MEAN_EXPR] != null && d[LFC] != null);

// --- LOESS: tricube-weighted local linear fit (span 0.3) on a grid ---
const [xMin, xMax] = d3.extent(genes, (d) => d[MEAN_EXPR]);
const span = 0.3;
const k = Math.max(3, Math.ceil(span * genes.length));
const smoothCurve = d3.range(60).map((i) => {
  const x0 = xMin + ((xMax - xMin) * i) / 59;
  const dist = genes.map((d) => Math.abs(d[MEAN_EXPR] - x0)).sort(d3.ascending);
  const h = dist[Math.min(k, dist.length) - 1] || 1e-9;
  let sw = 0, sx = 0, sy = 0, sxx = 0, sxy = 0;
  for (const d of genes) {
    const u = Math.abs(d[MEAN_EXPR] - x0) / h;
    if (u >= 1) continue;
    const w = (1 - u ** 3) ** 3;
    const dx = d[MEAN_EXPR] - x0;
    sw += w; sx += w * dx; sy += w * d[LFC]; sxx += w * dx * dx; sxy += w * dx * d[LFC];
  }
  const det = sw * sxx - sx * sx;
  return { x: x0, y: Math.abs(det) > 1e-12 ? (sxx * sy - sx * sxy) / det : sy / sw };
});

// --- SVG mount ---
const svg = d3.select("#container").append("svg")
  .attr("width", width).attr("height", height);

// Clip path to contain scatter points within the plot area
svg.append("defs").append("clipPath").attr("id", "ma-clip")
  .append("rect").attr("width", iw).attr("height", ih);

const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// --- Scales ---
const yLimit = Math.ceil(d3.quantile(genes.map((d) => Math.abs(d[LFC])).sort(d3.ascending), 0.9995));
const x = d3.scaleLinear().domain([0, Math.ceil(xMax)]).range([0, iw]);
const y = d3.scaleLinear().domain([-yLimit, yLimit]).range([ih, 0]);

// --- Grid lines (both axes for scatter plots per style guide) ---
g.append("g").selectAll(".grid-y")
  .data(y.ticks(8))
  .join("line")
  .attr("x1", 0).attr("x2", iw)
  .attr("y1", (d) => y(d)).attr("y2", (d) => y(d))
  .attr("stroke", t.grid).attr("stroke-width", 1);

g.append("g").selectAll(".grid-x")
  .data(x.ticks(8))
  .join("line")
  .attr("x1", (d) => x(d)).attr("x2", (d) => x(d))
  .attr("y1", 0).attr("y2", ih)
  .attr("stroke", t.grid).attr("stroke-width", 1);

// --- Reference lines ---
// M = 0: no change line
g.append("line")
  .attr("x1", 0).attr("x2", iw)
  .attr("y1", y(0)).attr("y2", y(0))
  .attr("stroke", t.ink).attr("stroke-width", 1.5).attr("opacity", 0.45);

// M = ±1: 2-fold change thresholds (dashed)
for (const m of [1, -1]) {
  g.append("line")
    .attr("x1", 0).attr("x2", iw)
    .attr("y1", y(m)).attr("y2", y(m))
    .attr("stroke", t.inkSoft).attr("stroke-width", 1)
    .attr("stroke-dasharray", "7 4").attr("opacity", 0.55);
}

// --- Scatter: draw in layers (non-sig background, then sig foreground) ---
const gClip = g.append("g").attr("clip-path", "url(#ma-clip)");

const nonsig = genes.filter((d) => !d[SIGNIFICANT]);
const upGenes = genes.filter((d) => d[SIGNIFICANT] && d[LFC] > 0);
const downGenes = genes.filter((d) => d[SIGNIFICANT] && d[LFC] <= 0);

// Non-significant genes (muted, semi-transparent background layer)
gClip.selectAll(".ns").data(nonsig).join("circle")
  .attr("cx", (d) => x(d[MEAN_EXPR])).attr("cy", (d) => y(d[LFC]))
  .attr("r", 2).attr("fill", INK_MUTED).attr("opacity", 0.2);

// Down-regulated DEGs (matte red — semantic: loss/negative/down)
gClip.selectAll(".down").data(downGenes).join("circle")
  .attr("cx", (d) => x(d[MEAN_EXPR])).attr("cy", (d) => y(d[LFC]))
  .attr("r", 3).attr("fill", t.palette[4]).attr("opacity", 0.7);

// Up-regulated DEGs (brand green — semantic: gain/positive/up)
gClip.selectAll(".up").data(upGenes).join("circle")
  .attr("cx", (d) => x(d[MEAN_EXPR])).attr("cy", (d) => y(d[LFC]))
  .attr("r", 3).attr("fill", t.palette[0]).attr("opacity", 0.7);

// --- LOESS trend curve ---
const smooth = d3.line()
  .x((d) => x(d.x)).y((d) => y(d.y));

gClip.append("path")
  .datum(smoothCurve)
  .attr("fill", "none")
  .attr("stroke", t.palette[2])
  .attr("stroke-width", 2.5)
  .attr("d", smooth);

// --- Axes ---
const xAx = g.append("g")
  .attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(x).ticks(8));
const yAx = g.append("g")
  .call(d3.axisLeft(y).ticks(8));

for (const ax of [xAx, yAx]) {
  ax.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
  ax.selectAll("line").attr("stroke", t.grid);
  ax.select(".domain").attr("stroke", t.inkSoft);
}

// --- Axis labels ---
svg.append("text")
  .attr("x", margin.left + iw / 2).attr("y", height - 16)
  .attr("text-anchor", "middle").attr("fill", t.ink).style("font-size", "16px")
  .text(MEAN_EXPR);

svg.append("text")
  .attr("transform", "rotate(-90)")
  .attr("x", -(margin.top + ih / 2)).attr("y", 22)
  .attr("text-anchor", "middle").attr("fill", t.ink).style("font-size", "16px")
  .text(LFC);

// --- Legend ---
const legX = margin.left + iw + 24;
const legY = margin.top + 50;
const legG = svg.append("g").attr("transform", `translate(${legX},${legY})`);

const nSig = upGenes.length + downGenes.length;
const legItems = [
  { label: `Not significant (${nonsig.length})`, type: "dot", color: INK_MUTED, opacity: 0.45 },
  { label: `Up-regulated (${upGenes.length})`, type: "dot", color: t.palette[0], opacity: 0.9 },
  { label: `Down-regulated (${downGenes.length})`, type: "dot", color: t.palette[4], opacity: 0.9 },
  { label: "LOESS trend", type: "line", color: t.palette[2], opacity: 1 },
  { label: "M = 0 (no change)", type: "solid", color: t.ink, opacity: 0.6 },
  { label: "M = ±1 (2-fold)", type: "dashed", color: t.inkSoft, opacity: 0.7 },
];

legItems.forEach((item, i) => {
  const row = legG.append("g").attr("transform", `translate(0,${i * 28})`);
  if (item.type === "dot") {
    row.append("circle")
      .attr("cx", 8).attr("cy", 9).attr("r", 5)
      .attr("fill", item.color).attr("opacity", item.opacity);
  } else {
    row.append("line")
      .attr("x1", 0).attr("x2", 16).attr("y1", 9).attr("y2", 9)
      .attr("stroke", item.color)
      .attr("stroke-width", item.type === "line" ? 2.5 : 1.5)
      .attr("stroke-dasharray", item.type === "dashed" ? "6 4" : null)
      .attr("opacity", item.opacity);
  }
  row.append("text")
    .attr("x", 22).attr("y", 14)
    .attr("fill", t.inkSoft).style("font-size", "14px")
    .text(item.label);
});

// --- Gene count annotation ---
svg.append("text")
  .attr("x", margin.left + 8).attr("y", margin.top + 22)
  .attr("fill", INK_MUTED).style("font-size", "14px")
  .text(`n = ${N.toLocaleString()} genes | ${nSig} DEGs (p_adj < 0.05)`);

// --- Title ---
const title = "ma-differential-expression · javascript · d3 · anyplot.ai";
svg.append("text")
  .attr("x", width / 2).attr("y", 48)
  .attr("text-anchor", "middle").attr("fill", t.ink)
  .style("font-size", "22px").style("font-weight", "600")
  .text(title);
