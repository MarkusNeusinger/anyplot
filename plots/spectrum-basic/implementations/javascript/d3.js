// anyplot.ai
// spectrum-basic: Frequency Spectrum Plot
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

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
const LEVEL = "Sound level (dB re 1 µPa²/Hz)"; // role: amplitude
const SOURCE = "Source"; // names of the components, null for the floor

// Data: replace this block with your own records, one object per row
// Invented underwater sound: a fin whale chorus (a hump near 21 Hz) and ship
// noise (a wider hump near 48 Hz) over an ocean noise floor that falls from
// 82 dB at 10 Hz to 60 dB at 1 kHz, in 0.5 Hz bins from 10 Hz to 2 kHz.
// The Source column names the component a bin belongs to, null for the floor.
const rand = mulberry32(42);
const components = [
  { name: "Fin whales", freq: 21, db: 100, width: 2.5 },
  { name: "Ships", freq: 48, db: 85, width: 8 },
];
const data = d3.range(3981).map((i) => {
  const freq = 10 + 0.5 * i;
  const floorDb = 82 - 11 * Math.log10(freq / 10);
  let power = Math.pow(10, floorDb / 10);
  let source = null;
  for (const c of components) {
    const humpPower =
      Math.pow(10, c.db / 10) * Math.exp(-0.5 * Math.pow((freq - c.freq) / c.width, 2));
    if (humpPower > Math.pow(10, floorDb / 10)) source = c.name;
    power += humpPower;
  }
  const db = 10 * Math.log10(power) + (rand() - 0.5) * 3.5;
  return { [FREQUENCY]: freq, [LEVEL]: db, [SOURCE]: source };
});

// Plot: reads only data and the constants above
const spectrum = data.filter((d) => d[FREQUENCY] != null && d[LEVEL] != null);
let [fMin, fMax] = d3.extent(spectrum, (d) => d[FREQUENCY]);
if (fMin === fMax) [fMin, fMax] = [fMin / 1.5, fMax * 1.5]; // a table of one row
let yMin = Math.floor(d3.min(spectrum, (d) => d[LEVEL]) / 10) * 10;
let yMax = Math.ceil(d3.max(spectrum, (d) => d[LEVEL]) / 10) * 10;
if (yMin === yMax) yMax += 10;

// Dominant components: the highest bin of each named component
const peaks = d3
  .groups(
    spectrum.filter((d) => d[SOURCE] != null),
    (d) => d[SOURCE],
  )
  .map(([, rows]) => d3.greatest(rows, (r) => r[LEVEL]));

const fmtFreq = d3.format(",.1~f");
const fmtDb = d3.format(".1f");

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
  .data(d3.range(yMin, yMax + 1, 10))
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
  .y1((d) => y(d[LEVEL]))
  .curve(d3.curveMonotoneX);

const line = d3
  .line()
  .x((d) => x(d[FREQUENCY]))
  .y((d) => y(d[LEVEL]))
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
  .attr("stroke-width", 2);

// A single bin has no line to draw, so it is drawn as a dot
if (spectrum.length === 1) {
  g.append("circle")
    .attr("cx", x(spectrum[0][FREQUENCY]))
    .attr("cy", y(spectrum[0][LEVEL]))
    .attr("r", 6)
    .attr("fill", t.palette[0]);
}

// --- Peak markers (one size) -------------------------------------------------
const PEAK_R = 7;
g.selectAll(".peak")
  .data(peaks)
  .join("circle")
  .attr("class", "peak")
  .attr("cx", (d) => x(d[FREQUENCY]))
  .attr("cy", (d) => y(d[LEVEL]))
  .attr("r", PEAK_R)
  .attr("fill", t.palette[0])
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 2.5);

// --- Peak labels ---------------------------------------------------------------
// Labels sit above their markers and are corrected with getBBox, the browser's
// measured text layout, so they never clip the plot edges or collide.
const peakLabels = g
  .selectAll(".peak-label")
  .data(peaks)
  .join("text")
  .attr("class", "peak-label")
  .attr("x", (d) => x(d[FREQUENCY]))
  .attr("y", (d) => y(d[LEVEL]) - PEAK_R - 12)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .style("font-weight", "600")
  .text((d) => `${d[SOURCE]} · ${fmtFreq(d[FREQUENCY])} Hz`);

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
const xTickValues = [10, 20, 50, 100, 200, 500, 1000, 2000, 5000, 10000, 20000].filter(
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
  .call(d3.axisLeft(y).tickValues(d3.range(yMin, yMax + 1, 10)));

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
  .text(LEVEL);

// --- Title ---------------------------------------------------------------------
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 48)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text("Fin Whale Chorus in the Ocean · spectrum-basic · javascript · d3 · anyplot.ai");

// --- Hover: the bin nearest to the pointer -------------------------------------
const byFrequency = spectrum.slice().sort((a, b) => a[FREQUENCY] - b[FREQUENCY]);
const bisect = d3.bisector((d) => d[FREQUENCY]).center;
const hover = g.append("g").style("display", "none").style("pointer-events", "none");
const hoverDot = hover
  .append("circle")
  .attr("r", PEAK_R)
  .attr("fill", t.palette[0])
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 2.5);
const hoverBox = hover
  .append("rect")
  .attr("rx", 6)
  .attr("fill", t.elevatedBg)
  .attr("stroke", t.grid)
  .attr("stroke-width", 1.5);
const hoverText = hover
  .append("text")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .style("font-weight", "600");

g.append("rect")
  .attr("width", iw)
  .attr("height", ih)
  .attr("fill", "none")
  .style("pointer-events", "all")
  .on("mousemove", (event) => {
    const [px] = d3.pointer(event);
    const d = byFrequency[bisect(byFrequency, x.invert(px))];
    const cx = x(d[FREQUENCY]);
    const cy = y(d[LEVEL]);
    hoverText.text(`${fmtFreq(d[FREQUENCY])} Hz: ${fmtDb(d[LEVEL])} dB`);
    const w = hoverText.node().getBBox().width + 20;
    const bx = cx + w + 16 > iw ? cx - w - 12 : cx + 12;
    hoverDot.attr("cx", cx).attr("cy", cy);
    hoverBox.attr("x", bx).attr("y", cy - 30).attr("width", w).attr("height", 30);
    hoverText.attr("x", bx + 10).attr("y", cy - 9);
    hover.style("display", null);
  })
  .on("mouseleave", () => hover.style("display", "none"));
