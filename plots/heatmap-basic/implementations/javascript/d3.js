// anyplot.ai
// heatmap-basic: Basic Heatmap
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-05
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 170, right: 180, bottom: 60, left: 220 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Columns: set these to your data's column names
const COL_ASSET = "Asset (column)"; // role: x
const ROW_ASSET = "Asset (row)"; // role: y
const CORRELATION = "Pearson r"; // role: value

// Data: asset-class correlation matrix (symmetric, diagonal = 1), the canonical
// diverging-heatmap scenario from the spec's applications. Values are hand-tuned
// to reflect typical post-2020 regime correlations: equities cluster positive,
// long-duration bonds anti-correlate with risk assets, gold sits near-zero.
const assetOrder = [
  "US Equities",
  "EU Equities",
  "EM Equities",
  "REITs",
  "High Yield",
  "IG Credit",
  "Treasuries",
  "Gold",
  "Oil",
  "USD Cash",
];

const corr = [
  [1.00,  0.84,  0.72,  0.68,  0.71,  0.42, -0.34,  0.08,  0.38, -0.28],
  [0.84,  1.00,  0.78,  0.62,  0.66,  0.45, -0.30,  0.12,  0.35, -0.31],
  [0.72,  0.78,  1.00,  0.55,  0.61,  0.38, -0.38,  0.18,  0.44, -0.42],
  [0.68,  0.62,  0.55,  1.00,  0.58,  0.48, -0.12,  0.10,  0.28, -0.18],
  [0.71,  0.66,  0.61,  0.58,  1.00,  0.66, -0.22,  0.05,  0.32, -0.20],
  [0.42,  0.45,  0.38,  0.48,  0.66,  1.00,  0.52,  0.14,  0.08,  0.06],
  [-0.34, -0.30, -0.38, -0.12, -0.22,  0.52,  1.00,  0.22, -0.18,  0.38],
  [0.08,  0.12,  0.18,  0.10,  0.05,  0.14,  0.22,  1.00,  0.26,  0.15],
  [0.38,  0.35,  0.44,  0.28,  0.32,  0.08, -0.18,  0.26,  1.00, -0.22],
  [-0.28, -0.31, -0.42, -0.18, -0.20,  0.06,  0.38,  0.15, -0.22,  1.00],
];

const data = assetOrder.flatMap((row, i) =>
  assetOrder.map((col, j) => ({ [ROW_ASSET]: row, [COL_ASSET]: col, [CORRELATION]: corr[i][j] })),
);

// Plot
// SVG mount
const svg = d3.select("#container").append("svg")
  .attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// Scales
const colAssets = Array.from(new Set(data.map((d) => d[COL_ASSET])));
const rowAssets = Array.from(new Set(data.map((d) => d[ROW_ASSET])));
const x = d3.scaleBand().domain(colAssets).range([0, iw]).padding(0.04);
const y = d3.scaleBand().domain(rowAssets).range([0, ih]).padding(0.04);

// Imprint diverging colormap (fields stops) — the midpoint is the page color
const color = d3.scaleLinear().domain([-1, 0, 1]).range(t.divFields.map(([, c]) => c)).clamp(true);

// Cells: records with a value (a missing value draws no cell)
const cells = data.filter((d) => d[CORRELATION] != null);

// Per-cell text color picked by WCAG contrast ratio against the actual cell
// fill — keeps annotation contrast uniform across light/dark themes. The
// diverging midpoint flips with the theme, so a fixed |r| threshold would
// under-serve saturated cells in one theme or the other.
const relLum = (hex) => {
  const c = d3.color(hex).rgb();
  const f = (v) => {
    const u = v / 255;
    return u <= 0.03928 ? u / 12.92 : Math.pow((u + 0.055) / 1.055, 2.4);
  };
  return 0.2126 * f(c.r) + 0.7152 * f(c.g) + 0.0722 * f(c.b);
};
const contrast = (a, b) => {
  const la = relLum(a);
  const lb = relLum(b);
  return (Math.max(la, lb) + 0.05) / (Math.min(la, lb) + 0.05);
};
const textOn = (fill) =>
  contrast(fill, t.ink) >= contrast(fill, t.pageBg) ? t.ink : t.pageBg;

// Cell rectangles
g.selectAll("rect.cell").data(cells).join("rect")
  .attr("class", "cell")
  .attr("x", (d) => x(d[COL_ASSET]))
  .attr("y", (d) => y(d[ROW_ASSET]))
  .attr("width", x.bandwidth())
  .attr("height", y.bandwidth())
  .attr("fill", (d) => color(d[CORRELATION]));

// Value annotations
g.selectAll("text.value").data(cells).join("text")
  .attr("class", "value")
  .attr("x", (d) => x(d[COL_ASSET]) + x.bandwidth() / 2)
  .attr("y", (d) => y(d[ROW_ASSET]) + y.bandwidth() / 2)
  .attr("text-anchor", "middle")
  .attr("dominant-baseline", "central")
  .style("font-size", "22px")
  .style("font-weight", "500")
  .attr("fill", (d) => textOn(color(d[CORRELATION])))
  .text((d) => d[CORRELATION].toFixed(2));

// Column labels — rotated above the matrix
const xAxis = g.append("g")
  .attr("transform", "translate(0,0)")
  .call(d3.axisTop(x).tickSize(0).tickPadding(14));
xAxis.select(".domain").remove();
xAxis.selectAll("text")
  .attr("fill", t.inkSoft)
  .style("font-size", "24px")
  .style("font-weight", "500")
  .attr("transform", "rotate(-38)")
  .style("text-anchor", "start");

// Row labels — left of the matrix
const yAxis = g.append("g").call(d3.axisLeft(y).tickSize(0).tickPadding(14));
yAxis.select(".domain").remove();
yAxis.selectAll("text")
  .attr("fill", t.inkSoft)
  .style("font-size", "24px")
  .style("font-weight", "500");

// Title
svg.append("text")
  .attr("x", width / 2).attr("y", 60)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "38px")
  .style("font-weight", "600")
  .text("heatmap-basic · javascript · d3 · anyplot.ai");

// Colorbar — vertical gradient strip + axis
const cbWidth = 38;
const cbHeight = ih;
const cbX = iw + 70;

const defs = svg.append("defs");
const grad = defs.append("linearGradient")
  .attr("id", "cbgrad")
  .attr("x1", "0%").attr("y1", "0%")
  .attr("x2", "0%").attr("y2", "100%");
const nStops = 32;
for (let i = 0; i <= nStops; i++) {
  const u = i / nStops;
  grad.append("stop")
    .attr("offset", `${u * 100}%`)
    .attr("stop-color", color(1 - 2 * u));
}

g.append("rect")
  .attr("x", cbX).attr("y", 0)
  .attr("width", cbWidth).attr("height", cbHeight)
  .attr("fill", "url(#cbgrad)")
  .attr("stroke", t.inkSoft)
  .attr("stroke-width", 0.6);

const cbScale = d3.scaleLinear().domain([1, -1]).range([0, cbHeight]);
const cbAxis = g.append("g")
  .attr("transform", `translate(${cbX + cbWidth}, 0)`)
  .call(
    d3.axisRight(cbScale)
      .tickValues([-1, -0.5, 0, 0.5, 1])
      .tickFormat(d3.format("+.1f"))
      .tickSize(8),
  );
cbAxis.selectAll("text").attr("fill", t.inkSoft).style("font-size", "22px");
cbAxis.selectAll("line").attr("stroke", t.inkSoft);
cbAxis.select(".domain").attr("stroke", t.inkSoft);

// Colorbar caption
g.append("text")
  .attr("x", cbX + cbWidth / 2).attr("y", -22)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "22px")
  .style("font-weight", "500")
  .text(CORRELATION);
