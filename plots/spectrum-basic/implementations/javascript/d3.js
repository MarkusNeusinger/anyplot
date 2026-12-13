// anyplot.ai
// spectrum-basic: Frequency Spectrum Plot
// Library: d3 7.9.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-09

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 90, right: 60, bottom: 90, left: 110 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Seeded generator (the browser has none built in)
function mulberry32(seed) {
  let a = seed;
  return function () {
    a |= 0;
    a = (a + 0x6d2b79f5) | 0;
    let x = Math.imul(a ^ (a >>> 15), 1 | a);
    x = (x + Math.imul(x ^ (x >>> 7), 61 | x)) ^ x;
    return ((x ^ (x >>> 14)) >>> 0) / 4294967296;
  };
}

// Columns: set these to your data's column names
const FREQUENCY = "Frequency (Hz)"; // role: frequency
const AMPLITUDE = "Amplitude (dB)"; // role: amplitude

// Data: replace this block with your own records, one object per row
// Synthetic audio spectrum: a 440 Hz fundamental (A4) with decaying harmonics
// riding on a pink-noise-shaped floor, spanning the audible range 20 Hz-20 kHz.
const rand = mulberry32(42);
const harmonics = d3.range(1, 7).map((n) => ({
  freq: 440 * n,
  db: -5 - 7 * (n - 1),
  widthOct: 0.02,
}));
const data = d3.range(1024).map((i) => {
  const freq = 20 * Math.pow(20000 / 20, i / 1023);
  const octaveFrac = Math.log10(freq / 20) / Math.log10(20000 / 20);
  let linear = Math.pow(10, (-70 - 25 * octaveFrac) / 20);
  for (const h of harmonics) {
    const distOct = Math.log2(freq / h.freq);
    linear +=
      Math.pow(10, h.db / 20) *
      Math.exp(-0.5 * Math.pow(distOct / h.widthOct, 2));
  }
  linear *= 1 + (rand() - 0.5) * 0.35;
  return { [FREQUENCY]: freq, [AMPLITUDE]: 20 * Math.log10(linear) };
});

// Plot: reads only data and the constants above
const spectrum = data.filter((d) => d[FREQUENCY] != null && d[AMPLITUDE] != null);
const [fMin, fMax] = d3.extent(spectrum, (d) => d[FREQUENCY]);
const yMin = Math.floor(d3.min(spectrum, (d) => d[AMPLITUDE]) / 20) * 20;
const yMax = Math.ceil(d3.max(spectrum, (d) => d[AMPLITUDE]) / 20) * 20;

// Dominant components: the highest bin of each run of bins standing well above
// the noise floor (a share of the way from the median to the maximum).
const floorDb = d3.median(spectrum, (d) => d[AMPLITUDE]);
const peakThreshold = floorDb + 0.4 * (d3.max(spectrum, (d) => d[AMPLITUDE]) - floorDb);
const peaks = [];
let run = [];
for (const d of spectrum) {
  if (d[AMPLITUDE] > peakThreshold) run.push(d);
  else if (run.length) {
    peaks.push(d3.greatest(run, (r) => r[AMPLITUDE]));
    run = [];
  }
}
if (run.length) peaks.push(d3.greatest(run, (r) => r[AMPLITUDE]));

// Peak markers scale with prominence (linear amplitude, not dB) via a sqrt
// scale, so marker *area* tracks acoustic power.
// Relative to the strongest peak, so extreme dB values cannot overflow.
const peakTopDb = d3.max(peaks, (d) => d[AMPLITUDE]);
const peakAmpLinear = peaks.map((d) => Math.pow(10, (d[AMPLITUDE] - peakTopDb) / 20));
const rScale = d3
  .scaleSqrt()
  .domain(d3.extent(peakAmpLinear))
  .range([4.5, 10]);

// --- SVG mount ----------------------------------------------------------------
const svg = d3
  .select("#container")
  .append("svg")
  .attr("width", width)
  .attr("height", height);
const g = svg
  .append("g")
  .attr("transform", `translate(${margin.left},${margin.top})`);

// --- Scales ---------------------------------------------------------------
const x = d3.scaleLog().base(10).domain([fMin, fMax]).range([0, iw]);
const y = d3.scaleLinear().domain([yMin, yMax]).range([ih, 0]);

// --- Gridlines (y-axis only, subtle) ---------------------------------------
g.append("g")
  .selectAll("line")
  .data(d3.range(yMin, yMax + 1, 20))
  .join("line")
  .attr("x1", 0)
  .attr("x2", iw)
  .attr("y1", (d) => y(d))
  .attr("y2", (d) => y(d))
  .attr("stroke", t.grid)
  .attr("stroke-width", 1);

// --- Area + line -------------------------------------------------------------
const area = d3
  .area()
  .x((d) => x(d[FREQUENCY]))
  .y0(y(yMin))
  .y1((d) => y(d[AMPLITUDE]))
  .curve(d3.curveMonotoneX);

const line = d3
  .line()
  .x((d) => x(d[FREQUENCY]))
  .y((d) => y(d[AMPLITUDE]))
  .curve(d3.curveMonotoneX);

g.append("path")
  .datum(spectrum)
  .attr("d", area)
  .attr("fill", t.palette[0])
  .attr("fill-opacity", 0.28);

g.append("path")
  .datum(spectrum)
  .attr("d", line)
  .attr("fill", "none")
  .attr("stroke", t.palette[0])
  .attr("stroke-width", 3);

// --- Harmonic peak markers --------------------------------------------------
g.selectAll("circle")
  .data(peaks)
  .join("circle")
  .attr("cx", (d) => x(d[FREQUENCY]))
  .attr("cy", (d) => y(d[AMPLITUDE]))
  .attr("r", (d, i) => rScale(peakAmpLinear[i]))
  .attr("fill", t.palette[0])
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 2.5);

// --- Harmonic peak labels ----------------------------------------------------
// Labels sit above their markers and are corrected with getBBox, the browser's
// measured text layout, so they never clip the plot edges or collide.
const peakLabels = g
  .selectAll(".peak-label")
  .data(peaks)
  .join("text")
  .attr("class", "peak-label")
  .attr("x", (d) => x(d[FREQUENCY]))
  .attr("y", (d, i) => y(d[AMPLITUDE]) - rScale(peakAmpLinear[i]) - 10)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "13px")
  .style("font-weight", "600")
  .text((d) => `${Math.round(d[FREQUENCY])} Hz`);

const labelNodes = peakLabels.nodes();
labelNodes.forEach((node) => {
  const bbox = node.getBBox();
  if (bbox.x < 0) d3.select(node).attr("text-anchor", "start").attr("x", 0);
  else if (bbox.x + bbox.width > iw)
    d3.select(node).attr("text-anchor", "end").attr("x", iw);
});
for (let i = 1; i < labelNodes.length; i++) {
  const prev = labelNodes[i - 1].getBBox();
  const cur = labelNodes[i].getBBox();
  const overlapsX = cur.x < prev.x + prev.width && cur.x + cur.width > prev.x;
  const overlapsY = Math.abs(cur.y - prev.y) < prev.height + 4;
  if (overlapsX && overlapsY) {
    const sel = d3.select(labelNodes[i]);
    sel.attr("y", parseFloat(sel.attr("y")) - (prev.height + 4));
  }
}

// --- Axes --------------------------------------------------------------------
const xTickValues = [20, 50, 100, 200, 500, 1000, 2000, 5000, 10000, 20000].filter(
  (v) => v >= fMin && v <= fMax,
);
const xAxis = g
  .append("g")
  .attr("transform", `translate(0,${ih})`)
  .call(
    d3
      .axisBottom(x)
      .tickValues(xTickValues)
      .tickFormat((d) => (d >= 1000 ? `${d / 1000}k` : `${d}`)),
  );

const yAxis = g
  .append("g")
  .call(d3.axisLeft(y).tickValues(d3.range(yMin, yMax + 1, 20)));

for (const ax of [xAxis, yAxis]) {
  ax.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
  ax.selectAll("line").attr("stroke", t.inkSoft);
  ax.select(".domain").attr("stroke", t.inkSoft);
}

// --- Axis labels ---------------------------------------------------------------
g.append("text")
  .attr("x", iw / 2)
  .attr("y", ih + 64)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "17px")
  .text(FREQUENCY);

g.append("text")
  .attr("transform", `translate(${-78},${ih / 2}) rotate(-90)`)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "17px")
  .text(AMPLITUDE);

// --- Title ---------------------------------------------------------------------
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 48)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text("spectrum-basic · javascript · d3 · anyplot.ai");
