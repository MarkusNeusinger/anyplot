// anyplot.ai
// eye-diagram-basic: Signal Integrity Eye Diagram
// Library: d3 7.9.0 | JavaScript 22.22.3
// Quality: pending | Created: 2026-06-18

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
// Simulated NRZ signal: 3 random bits per trace folded onto a 2 UI window,
// sigmoid (bandwidth-limited) transitions, Gaussian noise and edge jitter.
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
  const bandwidth = 0.15;
  const sigmoid = (x) => 1 / (1 + Math.exp(-x / bandwidth));
  for (let i = 0; i < nTraces; i++) {
    const b0 = rand() > 0.5 ? 1 : 0;
    const b1 = rand() > 0.5 ? 1 : 0;
    const b2 = rand() > 0.5 ? 1 : 0;
    const j0 = randn() * jitterSigma;
    const j1 = randn() * jitterSigma;
    for (let s = 0; s < samples; s++) {
      const tm = (s / (samples - 1)) * 2;
      const v = b0 + (b1 - b0) * sigmoid(tm - j0) + (b2 - b1) * sigmoid(tm - 1 - j1) + randn() * noiseSigma;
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

const binRgb = new Float64Array(BINS_X * BINS_Y * 3);
for (let bi = 0; bi < hist.length; bi++) {
  const { r, g, b } = d3.rgb(seq(hist[bi]));
  binRgb[bi * 3] = r;
  binRgb[bi * 3 + 1] = g;
  binRgb[bi * 3 + 2] = b;
}

// Hybrid canvas + SVG: the canvas carries the heatmap at device resolution,
// bilinearly interpolated between bin centers; the SVG carries axes and text.
const scale = 2;
const pw = iw * scale;
const ph = ih * scale;
d3.select("#container").style("position", "relative");
const canvasEl = d3
  .select("#container")
  .append("canvas")
  .attr("width", pw)
  .attr("height", ph)
  .style("width", `${iw}px`)
  .style("height", `${ih}px`)
  .style("position", "absolute")
  .style("left", `${margin.left}px`)
  .style("top", `${margin.top}px`);
const ctx = canvasEl.node().getContext("2d");
const imgData = ctx.createImageData(pw, ph);
const pixels = imgData.data;
for (let py = 0; py < ph; py++) {
  const fy = ((py + 0.5) * BINS_Y) / ph - 0.5;
  const by0 = Math.max(0, Math.floor(fy));
  const by1 = Math.min(BINS_Y - 1, by0 + 1);
  const wy1 = Math.max(0, Math.min(1, fy - by0));
  for (let px = 0; px < pw; px++) {
    const fx = ((px + 0.5) * BINS_X) / pw - 0.5;
    const bx0 = Math.max(0, Math.floor(fx));
    const bx1 = Math.min(BINS_X - 1, bx0 + 1);
    const wx1 = Math.max(0, Math.min(1, fx - bx0));
    const i00 = (by0 * BINS_X + bx0) * 3;
    const i10 = (by0 * BINS_X + bx1) * 3;
    const i01 = (by1 * BINS_X + bx0) * 3;
    const i11 = (by1 * BINS_X + bx1) * 3;
    const w00 = (1 - wx1) * (1 - wy1);
    const w10 = wx1 * (1 - wy1);
    const w01 = (1 - wx1) * wy1;
    const w11 = wx1 * wy1;
    const pi = (py * pw + px) * 4;
    for (let c = 0; c < 3; c++) {
      pixels[pi + c] = w00 * binRgb[i00 + c] + w10 * binRgb[i10 + c] + w01 * binRgb[i01 + c] + w11 * binRgb[i11 + c];
    }
    pixels[pi + 3] = 255;
  }
}
ctx.putImageData(imgData, 0, 0);

const svg = d3
  .select("#container")
  .append("svg")
  .attr("width", width)
  .attr("height", height)
  .style("position", "absolute")
  .style("left", "0")
  .style("top", "0");
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

const x = d3.scaleLinear().domain([tMin, tMax]).range([0, iw]);
const y = d3.scaleLinear().domain([vMin, vMax]).range([ih, 0]);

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
