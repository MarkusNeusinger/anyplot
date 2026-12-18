// anyplot.ai
// heatmap-correlation: Correlation Matrix Heatmap
// Library: d3 7.9.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-08-18
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Columns: one record per athlete and test metric
const ATHLETE = "Athlete";  // role: extra
const METRIC = "Test metric";  // role: variables
const SCORE = "Score";  // role: extra

// Data: 200 synthetic athletes, eight test metrics each. Two latent factors
// (explosive power, aerobic fitness) drive realistic cross-correlations.
const data = (() => {
  const metrics = [
    "Sprint Speed", "Vertical Jump", "VO2 Max", "Body Fat %",
    "Resting HR", "Reaction Time", "Agility Score", "Strength Index",
  ];
  // A deterministic LCG stands in for a seeded RNG (the browser has none).
  let state = 42;
  const rand = () => {
    state = (Math.imul(state, 1664525) + 1013904223) >>> 0;
    return state / 4294967296;
  };
  const randNormal = () => {
    const u1 = Math.max(rand(), 1e-9);
    const u2 = rand();
    return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
  };
  // Loadings [power, fitness, noise] in the order of metrics
  const loadings = [
    [0.7, 0, 0.5], [0.65, 0, 0.55], [0, 0.7, 0.5], [-0.3, -0.5, 0.55],
    [0, -0.6, 0.55], [-0.2, 0, 0.9], [0.6, 0.2, 0.5], [0.55, 0, 0.55],
  ];
  const rows = [];
  for (let athlete = 1; athlete <= 200; athlete += 1) {
    const power = randNormal();
    const fitness = randNormal();
    metrics.forEach((name, i) => {
      rows.push({
        [ATHLETE]: athlete,
        [METRIC]: name,
        [SCORE]: loadings[i][0] * power + loadings[i][1] * fitness + loadings[i][2] * randNormal(),
      });
    });
  }
  return rows;
})();

// Plot: reads only data and the constants above
const labels = Array.from(new Set(data.map((d) => d[METRIC])));
const series = labels.map((name) => data.filter((d) => d[METRIC] === name).map((d) => d[SCORE]));
const n = labels.length;
const mean = (a) => a.reduce((s, v) => s + v, 0) / a.length;
const pearson = (a, b) => {
  const ma = mean(a);
  const mb = mean(b);
  let num = 0;
  let da = 0;
  let db = 0;
  for (let i = 0; i < a.length; i += 1) {
    num += (a[i] - ma) * (b[i] - mb);
    da += (a[i] - ma) ** 2;
    db += (b[i] - mb) ** 2;
  }
  return num / Math.sqrt(da * db);
};
const corr = series.map((a) => series.map((b) => pearson(a, b)));

// --- Layout -------------------------------------------------------------
const margin = { top: 150, right: 200, bottom: 250, left: 200 };
const side = Math.min(width - margin.left - margin.right, height - margin.top - margin.bottom);
const cell = side / n;

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);

// --- Color scale: Imprint diverging, fixed -1..1 domain per spec -----------
const colorScale = d3.scaleLinear()
  .domain([-1, 0, 1])
  .range(t.divFields.map(([, c]) => c))
  .clamp(true);
const relLuminance = (css) => {
  const { r, g, b } = d3.rgb(css);
  return (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255;
};
// Cell text flips with the fill's darkness, independent of the page theme
const textColorFor = (value) => (relLuminance(colorScale(value)) < 0.5 ? "#FAF8F1" : "#1A1A17");

// --- Matrix (lower triangle only — upper half is redundant) ----------------
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);
const cells = [];
for (let row = 0; row < n; row += 1) {
  for (let col = 0; col <= row; col += 1) {
    cells.push({ row, col, value: corr[row][col] });
  }
}

g.selectAll("rect").data(cells).join("rect")
  .attr("x", (d) => d.col * cell)
  .attr("y", (d) => d.row * cell)
  .attr("width", cell)
  .attr("height", cell)
  .attr("fill", (d) => colorScale(d.value))
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 2);

g.selectAll("text.cell-label").data(cells).join("text")
  .attr("class", "cell-label")
  .attr("x", (d) => d.col * cell + cell / 2)
  .attr("y", (d) => d.row * cell + cell / 2)
  .attr("text-anchor", "middle")
  .attr("dominant-baseline", "central")
  .style("font-size", "22px")
  .style("font-weight", 500)
  .attr("fill", (d) => textColorFor(d.value))
  .text((d) => d.value.toFixed(2));

// --- Row labels (left) -------------------------------------------------
g.selectAll("text.row-label").data(labels).join("text")
  .attr("class", "row-label")
  .attr("x", -14)
  .attr("y", (_, i) => i * cell + cell / 2)
  .attr("text-anchor", "end")
  .attr("dominant-baseline", "central")
  .style("font-size", "18px")
  .attr("fill", t.inkSoft)
  .text((d) => d);

// --- Column labels (bottom, rotated) ------------------------------------
g.selectAll("text.col-label").data(labels).join("text")
  .attr("class", "col-label")
  .attr("transform", (_, i) => `translate(${i * cell + cell / 2},${side + 16}) rotate(-40)`)
  .attr("text-anchor", "end")
  .style("font-size", "18px")
  .attr("fill", t.inkSoft)
  .text((d) => d);

// --- Colorbar legend (fixed -1..1 range) --------------------------------
const barX = side + 50;
const barWidth = 26;
const defs = svg.append("defs");
const gradient = defs.append("linearGradient")
  .attr("id", "div-gradient")
  .attr("x1", "0").attr("x2", "0").attr("y1", "1").attr("y2", "0");
d3.range(0, 1.0001, 0.1).forEach((frac) => {
  gradient.append("stop")
    .attr("offset", `${frac * 100}%`)
    .attr("stop-color", colorScale(-1 + frac * 2));
});

const bar = g.append("g").attr("transform", `translate(${barX},0)`);
bar.append("rect")
  .attr("width", barWidth)
  .attr("height", side)
  .attr("fill", "url(#div-gradient)")
  .attr("stroke", t.inkSoft);

const barScale = d3.scaleLinear().domain([-1, 1]).range([side, 0]);
const barTicks = bar.append("g").attr("transform", `translate(${barWidth},0)`)
  .call(d3.axisRight(barScale).tickValues([-1, -0.5, 0, 0.5, 1]).tickSize(6));
barTicks.selectAll("text").attr("fill", t.inkSoft).style("font-size", "16px");
barTicks.selectAll("line").attr("stroke", t.grid);
barTicks.select(".domain").attr("stroke", t.inkSoft);

bar.append("text")
  .attr("x", barWidth / 2)
  .attr("y", -18)
  .attr("text-anchor", "middle")
  .style("font-size", "16px")
  .attr("fill", t.inkSoft)
  .text("r");

// --- Title ----------------------------------------------------------------
svg.append("text")
  .attr("x", width / 2)
  .attr("y", 70)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", 600)
  .text("heatmap-correlation · javascript · d3 · anyplot.ai");
