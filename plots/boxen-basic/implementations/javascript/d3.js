// anyplot.ai
// boxen-basic: Basic Boxen Plot (Letter-Value Plot)
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-16

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 120, right: 260, bottom: 90, left: 110 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Columns: set these to your data's column names
const SERVICE = "Service Endpoint"; // role: category
const RESPONSE = "Response Time (ms)"; // role: value

function makeLcg(seed) {
  let state = seed;
  return function () {
    state = (state * 1664525 + 1013904223) >>> 0;
    return state / 4294967296;
  };
}

// Data: replace this block with your own records, one object per row
const rand = makeLcg(42);
const randNormal = () => {
  const u1 = Math.max(rand(), 1e-9);
  const u2 = rand();
  return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
};
const sampleSize = 1500;
const profiles = [
  { name: "Auth API", meanLog: Math.log(120), sdLog: 0.32 },
  { name: "Search API", meanLog: Math.log(185), sdLog: 0.48 },
  { name: "Payment API", meanLog: Math.log(230), sdLog: 0.42 },
  { name: "Notify API", meanLog: Math.log(95), sdLog: 0.58 },
];
const data = profiles.flatMap((p) =>
  Array.from({ length: sampleSize }, () => ({
    [SERVICE]: p.name,
    [RESPONSE]: Math.exp(p.meanLog + p.sdLog * randNormal()),
  })),
);

// Plot: reads only data and the constants above
const groups = Array.from(
  d3.group(
    data.filter((d) => d[RESPONSE] != null),
    (d) => d[SERVICE],
  ),
  ([name, rows]) => ({ name, values: rows.map((d) => d[RESPONSE]).sort((p, q) => p - q) }),
);

// --- Letter-value statistics ---
function letterValueDepth(n) {
  return Math.min(6, Math.max(3, Math.floor(Math.log2(n)) - 3));
}
function letterValueStats(sortedValues) {
  const n = sortedValues.length;
  const k = letterValueDepth(n);
  const levels = [];
  for (let i = 1; i <= k; i++) {
    const pLow = Math.pow(0.5, i + 1);
    const pHigh = 1 - pLow;
    levels.push({
      depth: i,
      low: d3.quantileSorted(sortedValues, pLow),
      high: d3.quantileSorted(sortedValues, pHigh),
      coverage: pHigh - pLow,
    });
  }
  const median = d3.quantileSorted(sortedValues, 0.5);
  const deepest = levels[levels.length - 1];
  const outliers = sortedValues.filter((v) => v < deepest.low || v > deepest.high);
  return { median, levels, outliers, k };
}
const stats = groups.map((g) => letterValueStats(g.values));
const k = stats[0].k;

// --- Scales -------------------------------------------------------------------
const x = d3
  .scaleBand()
  .domain(groups.map((g) => g.name))
  .range([0, iw])
  .padding(0.38);

const y = d3
  .scaleLinear()
  .domain([0, d3.max(data, (d) => d[RESPONSE]) * 1.05])
  .nice()
  .range([ih, 0]);

const widthScale = d3.scaleLinear().domain([1, k]).range([x.bandwidth(), x.bandwidth() * 0.3]);
// Strength of a level's shade: 1 (full color) for the 50% box, falling evenly to 0.45 at the deepest level.
const strengthScale = d3.scaleLinear().domain([1, k]).range([1, 0.45]);
// Opaque shade: the color mixed toward the page color, so no box shines through another.
const shade = (color, depth) => d3.interpolateRgb(t.pageBg, color)(strengthScale(depth));

// --- SVG mount ----------------------------------------------------------------
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// --- Axes -----------------------------------------------------------------
const xAxisG = g.append("g").attr("transform", `translate(0,${ih})`).call(d3.axisBottom(x));
const yAxisG = g.append("g").call(d3.axisLeft(y).ticks(6).tickFormat((v) => `${v}`));
for (const axG of [xAxisG, yAxisG]) {
  axG.selectAll("text").attr("fill", t.inkSoft).style("font-size", "15px");
  axG.selectAll("line").attr("stroke", t.grid);
  axG.select(".domain").attr("stroke", t.inkSoft);
}
g.append("g")
  .attr("class", "grid")
  .call(d3.axisLeft(y).ticks(6).tickSize(-iw).tickFormat(""))
  .selectAll("line")
  .attr("stroke", t.grid)
  .attr("stroke-opacity", 0.5);
g.select(".grid .domain").remove();

g.append("text")
  .attr("x", -ih / 2)
  .attr("y", -80)
  .attr("transform", "rotate(-90)")
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "17px")
  .text(RESPONSE);

g.append("text")
  .attr("x", iw / 2)
  .attr("y", ih + 60)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "17px")
  .text(SERVICE);

// --- Boxen (letter-value) boxes ------------------------------------------------
groups.forEach((grp, idx) => {
  const color = t.palette[idx % t.palette.length];
  const cx = x(grp.name) + x.bandwidth() / 2;
  const s = stats[idx];
  const cell = g.append("g");

  // Draw from the deepest (widest y-span, narrowest box) up to the innermost
  // (narrowest y-span, widest box) so each subsequent box is not hidden.
  for (let i = s.levels.length - 1; i >= 0; i--) {
    const lvl = s.levels[i];
    const w = widthScale(lvl.depth);
    cell
      .append("rect")
      .attr("x", cx - w / 2)
      .attr("y", y(lvl.high))
      .attr("width", w)
      .attr("height", Math.max(1, y(lvl.low) - y(lvl.high)))
      .attr("fill", shade(color, lvl.depth))
      .attr("stroke", t.pageBg)
      .attr("stroke-width", 1.5)
      .append("title")
      .text(
        `${grp.name}: ${(lvl.coverage * 100).toFixed(1).replace(/\.0$/, "")}% of data, ` +
          `${d3.format(",.0f")(lvl.low)} to ${d3.format(",.0f")(lvl.high)} ms`,
      );
  }

  // Median line spans the widest (innermost) box.
  const innerWidth = widthScale(1);
  cell
    .append("line")
    .attr("x1", cx - innerWidth / 2)
    .attr("x2", cx + innerWidth / 2)
    .attr("y1", y(s.median))
    .attr("y2", y(s.median))
    .attr("stroke", t.ink)
    .attr("stroke-width", 3);

  // Outliers beyond the deepest letter value, jittered deterministically.
  const jitterWidth = widthScale(k) * 0.9;
  cell
    .selectAll("circle")
    .data(s.outliers)
    .join("circle")
    .attr("cx", (v) => cx + (((v * 97) % 1) - 0.5) * jitterWidth)
    .attr("cy", (v) => y(v))
    .attr("r", 4.6)
    .attr("fill", color)
    .attr("fill-opacity", 0.6)
    .attr("stroke", t.pageBg)
    .attr("stroke-width", 0.8)
    .append("title")
    .text((v) => `${grp.name} outlier: ${d3.format(",.0f")(v)} ms`);
});

// --- Legend: service colors + quantile depth encoding --------------------------
const legend = svg.append("g").attr("transform", `translate(${margin.left + iw + 50},${margin.top + 10})`);
legend
  .append("text")
  .attr("x", 0)
  .attr("y", 0)
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .style("font-weight", "600")
  .text(SERVICE);

const catRowHeight = 26;
groups.forEach((grp, i) => {
  const rowY = 24 + i * catRowHeight;
  legend
    .append("rect")
    .attr("x", 0)
    .attr("y", rowY)
    .attr("width", 16)
    .attr("height", 16)
    .attr("fill", t.palette[i % t.palette.length]);
  legend
    .append("text")
    .attr("x", 26)
    .attr("y", rowY + 13)
    .attr("fill", t.inkSoft)
    .style("font-size", "14px")
    .text(grp.name);
});

const depthLegendY = 24 + groups.length * catRowHeight + 24;
legend
  .append("text")
  .attr("x", 0)
  .attr("y", depthLegendY)
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .style("font-weight", "600")
  .text("Letter-value depth");

const legendRowHeight = 34;
for (let i = 1; i <= k; i++) {
  const rowY = depthLegendY + 26 + (i - 1) * legendRowHeight;
  const swatchW = 16 + (k - i) * 6;
  const coverage = stats[0].levels[i - 1].coverage;
  legend
    .append("rect")
    .attr("x", 0)
    .attr("y", rowY)
    .attr("width", swatchW)
    .attr("height", 16)
    .attr("fill", shade(t.ink, i));
  legend
    .append("text")
    .attr("x", 60)
    .attr("y", rowY + 13)
    .attr("fill", t.inkSoft)
    .style("font-size", "14px")
    .text(`${(coverage * 100).toFixed(1).replace(/\.0$/, "")}% of data`);
}
const outlierRowY = depthLegendY + 26 + k * legendRowHeight;
legend
  .append("circle")
  .attr("cx", 8)
  .attr("cy", outlierRowY + 8)
  .attr("r", 4.6)
  .attr("fill", t.inkSoft)
  .attr("fill-opacity", 0.7);
legend
  .append("text")
  .attr("x", 60)
  .attr("y", outlierRowY + 13)
  .attr("fill", t.inkSoft)
  .style("font-size", "14px")
  .text("Outliers");

// --- Title --------------------------------------------------------------------
// Sized against the real rendered text width (Chromium layout, not a character-
// count guess) so it reliably fills ~60% of the canvas width.
const title = "API Latency by Service · boxen-basic · javascript · d3 · anyplot.ai";
const baseTitleSize = 26;
const titleText = svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 56)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", `${baseTitleSize}px`)
  .style("font-weight", "600")
  .text(title);
const measuredWidth = titleText.node().getComputedTextLength();
const fittedTitleSize = Math.min(32, Math.max(18, Math.round((baseTitleSize * (width * 0.6)) / measuredWidth)));
titleText.style("font-size", `${fittedTitleSize}px`);
