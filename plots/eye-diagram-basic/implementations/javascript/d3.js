// anyplot.ai
// eye-diagram-basic: Signal Integrity Eye Diagram
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 80, right: 200, bottom: 90, left: 110 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Columns: set these to your data's column names
const TIME = "Time (UI)"; // role: time
const VOLTAGE = "Voltage (V)"; // role: voltage
const TRACE = "Trace"; // role: trace_id

// Data: replace this block with your own records, one object per row
// Simulated NRZ signal: 4 random bits per trace folded onto a 2 UI window,
// with a jittered edge at 0, 1 and 2 UI, sigmoid (bandwidth-limited) transitions
// of 0.4 UI rise time, and Gaussian noise.
const data = (() => {
  const rows = [];
  let seed = 42;
  const rand = () => {
    seed = (seed * 1664525 + 1013904223) >>> 0;
    return seed / 4294967296;
  };
  const randn = () => Math.sqrt(-2 * Math.log(Math.max(rand(), 1e-9))) * Math.cos(2 * Math.PI * rand());
  const nTraces = 400;
  const samples = 300; // 150 per UI over the 2 UI window
  const noiseSigma = 0.05;
  const jitterSigma = 0.03;
  const riseTime = 0.4; // 10-90 % edge time in UI
  const bandwidth = riseTime / (2 * Math.log(9)); // logistic 10-90 % width is 2 ln(9) * bandwidth
  const sigmoid = (x) => 1 / (1 + Math.exp(-x / bandwidth));
  for (let i = 0; i < nTraces; i++) {
    const b0 = rand() > 0.5 ? 1 : 0;
    const b1 = rand() > 0.5 ? 1 : 0;
    const b2 = rand() > 0.5 ? 1 : 0;
    const b3 = rand() > 0.5 ? 1 : 0;
    const j0 = randn() * jitterSigma;
    const j1 = randn() * jitterSigma;
    const j2 = randn() * jitterSigma;
    for (let s = 0; s < samples; s++) {
      const tm = (s / (samples - 1)) * 2;
      const v =
        b0 +
        (b1 - b0) * sigmoid(tm - j0) +
        (b2 - b1) * sigmoid(tm - 1 - j1) +
        (b3 - b2) * sigmoid(tm - 2 - j2) +
        randn() * noiseSigma;
      rows.push({ [TRACE]: i, [TIME]: tm, [VOLTAGE]: v });
    }
  }
  return rows;
})();

// Plot: reads only data and the constants above
const valid = data.filter((d) => d[TIME] != null && d[VOLTAGE] != null);
const [tMin, tMax] = d3.extent(valid, (d) => d[TIME]);
const [vLo, vHi] = d3.extent(valid, (d) => d[VOLTAGE]);
const vPad = (vHi - vLo) * 0.04;
const vMin = vLo - vPad;
const vMax = vHi + vPad;

// 2D histogram: how often traces pass through each time/voltage cell
const BINS_X = 100;
const BINS_Y = 120;
const hist = new Float64Array(BINS_X * BINS_Y);
for (const d of valid) {
  const bx = Math.min(BINS_X - 1, Math.floor(((d[TIME] - tMin) / (tMax - tMin)) * BINS_X));
  const by = Math.min(BINS_Y - 1, Math.floor(((vMax - d[VOLTAGE]) / (vMax - vMin)) * BINS_Y));
  hist[by * BINS_X + bx]++;
}
const maxCount = d3.max(hist);

// Imprint sequential ramp for filled cells (theme stops from the tokens)
const seq = d3
  .scaleLinear()
  .domain(t.seqFields.map(([p]) => p * maxCount))
  .range(t.seqFields.map(([, c]) => c))
  .clamp(true);

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

const x = d3.scaleLinear().domain([tMin, tMax]).range([0, iw]);
const y = d3.scaleLinear().domain([vMin, vMax]).range([ih, 0]);

// Density field: one rect per occupied bin, placed with the x and y scales
const cells = [];
for (let by = 0; by < BINS_Y; by++) {
  for (let bx = 0; bx < BINS_X; bx++) {
    const count = hist[by * BINS_X + bx];
    if (count > 0) cells.push({ bx, by, count });
  }
}
const cellW = iw / BINS_X;
const cellH = ih / BINS_Y;
g.append("rect").attr("width", iw).attr("height", ih).attr("fill", seq(0));
g.selectAll("rect.cell")
  .data(cells)
  .join("rect")
  .attr("class", "cell")
  .attr("x", (d) => x(tMin + (d.bx / BINS_X) * (tMax - tMin)))
  .attr("y", (d) => y(vMax - (d.by / BINS_Y) * (vMax - vMin)))
  .attr("width", cellW + 0.5)
  .attr("height", cellH + 0.5)
  .attr("fill", (d) => seq(d.count))
  .append("title")
  .text((d) => {
    const t0 = tMin + (d.bx / BINS_X) * (tMax - tMin);
    const v0 = vMax - (d.by / BINS_Y) * (vMax - vMin);
    return `${t0.toFixed(2)} UI, ${(v0 - (vMax - vMin) / BINS_Y).toFixed(2)} to ${v0.toFixed(2)} V: ${d.count} samples`;
  });

// Axes
const xAxis = g
  .append("g")
  .attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(x).ticks(5).tickFormat((d) => `${d} UI`));
const yAxis = g.append("g").call(
  d3
    .axisLeft(y)
    .ticks(6)
    .tickFormat((d) => `${d.toFixed(1)} V`)
);

// Color bar: the same ramp, from low to high trace density
const cbX = iw + 40;
const cbW = 26;
const defs = svg.append("defs");
const grad = defs
  .append("linearGradient")
  .attr("id", "density-ramp")
  .attr("x1", 0)
  .attr("x2", 0)
  .attr("y1", 1)
  .attr("y2", 0);
for (const [p, c] of t.seqFields) {
  grad.append("stop").attr("offset", `${p * 100}%`).attr("stop-color", c);
}
g.append("rect").attr("x", cbX).attr("y", 0).attr("width", cbW).attr("height", ih).attr("fill", "url(#density-ramp)");
const cbScale = d3.scaleLinear().domain([0, maxCount]).range([ih, 0]);
const cbAxis = g
  .append("g")
  .attr("transform", `translate(${cbX + cbW},0)`)
  .call(d3.axisRight(cbScale).ticks(5).tickFormat(d3.format("d")));
g.append("text")
  .attr("transform", "rotate(-90)")
  .attr("x", -ih / 2)
  .attr("y", cbX + cbW + 75)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text("Trace density (samples per bin)");

for (const ax of [xAxis, yAxis, cbAxis]) {
  ax.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
  ax.selectAll("line").attr("stroke", t.inkSoft).attr("stroke-opacity", 0.5);
  ax.select(".domain").attr("stroke", t.inkSoft).attr("stroke-opacity", 0.6);
}

// Axis titles
g.append("text")
  .attr("x", iw / 2)
  .attr("y", ih + 65)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text(TIME);
g.append("text")
  .attr("transform", "rotate(-90)")
  .attr("x", -ih / 2)
  .attr("y", -80)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text(VOLTAGE);

// Title
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 48)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text("eye-diagram-basic · javascript · d3 · anyplot.ai");
