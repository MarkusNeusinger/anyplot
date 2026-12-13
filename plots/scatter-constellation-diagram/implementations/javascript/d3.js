// anyplot.ai
// scatter-constellation-diagram: Digital Modulation Constellation Diagram
// Library: d3 7.9.0 | JavaScript 22.22.3
// Quality: pending | Created: 2026-06-18

//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Equal margins on all sides for square inner plot (equal aspect ratio)
const margin = { top: 80, right: 80, bottom: 100, left: 100 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Columns: set these to your data's column names
const I = "In-Phase (I)";  // role: i
const Q = "Quadrature (Q)";  // role: q
const IDEAL_I = "Ideal In-Phase";  // role: ideal_i
const IDEAL_Q = "Ideal Quadrature";  // role: ideal_q

// Data: replace this block with your own records, one object per received symbol
// (the ideal point it was sent to sits in the same row)
const data = (() => {
  const rows = [];
  // Park-Miller LCG for reproducible deterministic data (no seeded RNG in browser)
  let seed = 42;
  const rand = () => {
    seed = (seed * 16807) % 2147483647;
    return seed / 2147483647;
  };
  const randn = () => Math.sqrt(-2 * Math.log(rand())) * Math.cos(2 * Math.PI * rand());

  // 16-QAM ideal constellation points: 4x4 grid at +-1, +-3
  const levels = [-3, -1, 1, 3];
  const ideal = levels.flatMap((q) => levels.map((i) => ({ i, q })));

  // Received symbols: Gaussian noise (sigma = 0.115 per dimension, EVM about 5.2%)
  const NOISE_STD = 0.115;
  for (let k = 0; k < 800; k++) {
    const ref = ideal[Math.floor(rand() * ideal.length)];
    rows.push({
      [I]: ref.i + randn() * NOISE_STD,
      [Q]: ref.q + randn() * NOISE_STD,
      [IDEAL_I]: ref.i,
      [IDEAL_Q]: ref.q,
    });
  }
  return rows;
})();

// Plot: reads only data and the constants above
const symbols = data.filter((d) => d[I] != null && d[Q] != null);
const idealPoints = Array.from(
  new Map(data.filter((d) => d[IDEAL_I] != null && d[IDEAL_Q] != null)
    .map((d) => [`${d[IDEAL_I]}|${d[IDEAL_Q]}`, { i: d[IDEAL_I], q: d[IDEAL_Q] }])).values());

// Ideal grid levels, tick positions and decision boundaries midway between neighbouring levels
const levels = Array.from(new Set(idealPoints.flatMap((p) => [p.i, p.q]))).sort(d3.ascending);
const tickValues = Array.from(new Set([...levels, 0])).sort(d3.ascending);
const boundaries = levels.slice(1).map((v, k) => (v + levels[k]) / 2);

// EVM: RMS error vector relative to the RMS ideal vector, from the plotted symbols
const withIdeal = symbols.filter((d) => d[IDEAL_I] != null && d[IDEAL_Q] != null);
const signalPower = d3.mean(idealPoints, (p) => p.i * p.i + p.q * p.q);
const errorPower = d3.mean(withIdeal, (d) => (d[I] - d[IDEAL_I]) ** 2 + (d[Q] - d[IDEAL_Q]) ** 2);
const evmPct = (Math.sqrt(errorPower / signalPower) * 100).toFixed(1);

// SVG mount
const svg = d3.select("#container").append("svg")
  .attr("width", width)
  .attr("height", height);

const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// Clip path — keeps scatter symbols inside plot bounds
svg.append("defs").append("clipPath").attr("id", "clip")
  .append("rect").attr("width", iw).attr("height", ih);

// Scales — symmetric domain, equal aspect ratio (iw === ih for square canvas)
const EXTENT = 1.4 * d3.max(idealPoints, (p) => Math.max(Math.abs(p.i), Math.abs(p.q)));
const x = d3.scaleLinear().domain([-EXTENT, EXTENT]).range([0, iw]);
const y = d3.scaleLinear().domain([-EXTENT, EXTENT]).range([ih, 0]);

// Decision boundary lines (midpoints between adjacent QAM symbol groups)
const gBounds = g.append("g").attr("clip-path", "url(#clip)");

gBounds.selectAll(".bv").data(boundaries).join("line")
  .attr("x1", d => x(d)).attr("x2", d => x(d))
  .attr("y1", 0).attr("y2", ih)
  .attr("stroke", t.inkSoft)
  .attr("stroke-opacity", 0.28)
  .attr("stroke-width", 1.5)
  .attr("stroke-dasharray", "8,5");

gBounds.selectAll(".bh").data(boundaries).join("line")
  .attr("y1", d => y(d)).attr("y2", d => y(d))
  .attr("x1", 0).attr("x2", iw)
  .attr("stroke", t.inkSoft)
  .attr("stroke-opacity", 0.28)
  .attr("stroke-width", 1.5)
  .attr("stroke-dasharray", "8,5");

// Received symbols — small semi-transparent circles (Imprint palette position 1)
g.append("g").attr("clip-path", "url(#clip)")
  .selectAll("circle").data(symbols).join("circle")
  .attr("cx", d => x(d[I]))
  .attr("cy", d => y(d[Q]))
  .attr("r", 4)
  .attr("fill", t.palette[0])
  .attr("fill-opacity", 0.45);

// Ideal constellation points — red X crosses (matte red, Imprint position 5)
const CROSS = 14;
g.append("g").selectAll("path").data(idealPoints).join("path")
  .attr("transform", d => `translate(${x(d.i)},${y(d.q)})`)
  .attr("d", `M${-CROSS},${-CROSS}L${CROSS},${CROSS}M${CROSS},${-CROSS}L${-CROSS},${CROSS}`)
  .attr("fill", "none")
  .attr("stroke", t.palette[4])
  .attr("stroke-width", 3.5)
  .attr("stroke-linecap", "round");

// Axes
const xAxisG = g.append("g")
  .attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(x).tickValues(tickValues).tickSize(6).tickPadding(8));

const yAxisG = g.append("g")
  .call(d3.axisLeft(y).tickValues(tickValues).tickSize(6).tickPadding(8));

for (const ax of [xAxisG, yAxisG]) {
  ax.selectAll("text").attr("fill", t.inkSoft).style("font-size", "16px");
  ax.selectAll(".tick line").attr("stroke", t.inkSoft);
  ax.select(".domain").attr("stroke", t.inkSoft);
}

// Axis labels
svg.append("text")
  .attr("x", margin.left + iw / 2)
  .attr("y", height - 22)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "18px")
  .style("font-weight", "600")
  .text(I);

svg.append("text")
  .attr("transform", "rotate(-90)")
  .attr("x", -(margin.top + ih / 2))
  .attr("y", 26)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "18px")
  .style("font-weight", "600")
  .text(Q);

// EVM annotation (bottom-right of plot area)
g.append("text")
  .attr("x", iw - 12)
  .attr("y", ih - 16)
  .attr("text-anchor", "end")
  .attr("fill", t.inkSoft)
  .style("font-size", "17px")
  .style("font-weight", "700")
  .text(`EVM = ${evmPct}%`);

// Legend (upper right)
const legendItems = [
  { label: "Received symbols", color: t.palette[0], shape: "circle" },
  { label: "Ideal points (16-QAM)", color: t.palette[4], shape: "cross" },
];
const lx = iw - 270;
const ly0 = 22;
const gLeg = g.append("g");

legendItems.forEach((item, i) => {
  const ly = ly0 + i * 38;
  if (item.shape === "circle") {
    gLeg.append("circle")
      .attr("cx", lx + 12).attr("cy", ly + 10)
      .attr("r", 7)
      .attr("fill", item.color)
      .attr("fill-opacity", 0.6);
  } else {
        gLeg.append("line")
      .attr("x1", lx + 3).attr("y1", ly + 1)
      .attr("x2", lx + 21).attr("y2", ly + 19)
      .attr("stroke", item.color).attr("stroke-width", 3).attr("stroke-linecap", "round");
    gLeg.append("line")
      .attr("x1", lx + 21).attr("y1", ly + 1)
      .attr("x2", lx + 3).attr("y2", ly + 19)
      .attr("stroke", item.color).attr("stroke-width", 3).attr("stroke-linecap", "round");
  }
  gLeg.append("text")
    .attr("x", lx + 30).attr("y", ly + 15)
    .attr("fill", t.inkSoft)
    .style("font-size", "15px")
    .text(item.label);
});

// Title (60 chars — under 67 baseline, no font size scaling needed)
svg.append("text")
  .attr("x", width / 2)
  .attr("y", 46)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text("scatter-constellation-diagram · javascript · d3 · anyplot.ai");
