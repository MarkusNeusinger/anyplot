// anyplot.ai
// heatmap-rainflow: Rainflow Counting Matrix for Fatigue Analysis
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Columns: set these to your data's column names
const AMPLITUDE = "Stress Amplitude (MPa)"; // role: amplitude
const MEAN = "Mean Stress (MPa)"; // role: mean
const COUNT = "Cycle count"; // role: count

// Data: replace this block with your own records, one object per bin
// (bin-center amplitude and mean, and the number of counted cycles)
const data = (() => {
  const rows = [];
  // The browser has no seeded RNG, so a tiny linear-congruential generator
  // stands in for numpy's `seed(42)` — reproducible cycle counts.
  let lcgState = 42;
  const rand = () => {
    lcgState = (1664525 * lcgState + 1013904223) >>> 0;
    return lcgState / 4294967296;
  };
  const normal = () => Math.sqrt(-2 * Math.log(Math.max(rand(), 1e-12))) * Math.cos(2 * Math.PI * rand());

  // Simulates rainflow counting of a variable-amplitude stress history: many
  // small, widely scattered cycles and a tapering tail of rare large cycles
  // near zero mean stress — the classic "teardrop" of measured load spectra.
  const ampMax = 300; // MPa, half-range
  const meanMin = -200;
  const meanMax = 200; // MPa
  const ampBins = 20;
  const meanBins = 20;
  const ampStep = ampMax / ampBins;
  const meanStep = (meanMax - meanMin) / meanBins;
  const counts = Array.from({ length: ampBins }, () => new Array(meanBins).fill(0));
  for (let i = 0; i < 15000; i++) {
    const amplitude = Math.min(ampMax - 1e-6, Math.abs(normal()) * 55);
    const meanSigma = 20 + 70 * Math.exp(-amplitude / 90);
    const mean = normal() * meanSigma;
    // A cycle beyond the counted mean range is dropped, never clamped into an edge bin.
    if (mean < meanMin || mean >= meanMax) continue;
    const ai = Math.min(ampBins - 1, Math.floor(amplitude / ampStep));
    const mi = Math.floor((mean - meanMin) / meanStep);
    counts[ai][mi]++;
  }
  for (let ai = 0; ai < ampBins; ai++) {
    for (let mi = 0; mi < meanBins; mi++) {
      rows.push({
        [AMPLITUDE]: (ai + 0.5) * ampStep,
        [MEAN]: meanMin + (mi + 0.5) * meanStep,
        [COUNT]: counts[ai][mi],
      });
    }
  }
  return rows;
})();

// Plot: reads only data and the constants above
// Bin geometry comes from the bin centers: the step is their smallest gap.
const binCenters = (key) => [...new Set(data.map((d) => d[key]).filter((v) => v != null))].sort(d3.ascending);
const stepOf = (centers) => d3.min(d3.pairs(centers), ([a, b]) => b - a) || 1;
const meanStep = stepOf(binCenters(MEAN));
const ampStep = stepOf(binCenters(AMPLITUDE));
const [meanLo, meanHi] = d3.extent(data, (d) => d[MEAN]);
const [ampLo, ampHi] = d3.extent(data, (d) => d[AMPLITUDE]);
const maxCount = d3.max(data, (d) => d[COUNT]);
const counted = data.filter((d) => d[COUNT] > 0);

// --- Layout -------------------------------------------------------------------
const margin = { top: 110, right: 230, bottom: 140, left: 140 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// --- Scales -------------------------------------------------------------------
const x = d3.scaleLinear().domain([meanLo - meanStep / 2, meanHi + meanStep / 2]).range([0, iw]);
const y = d3.scaleLinear().domain([ampLo - ampStep / 2, ampHi + ampStep / 2]).range([ih, 0]);

// Cycle counts are single-polarity, so the Imprint sequential ramp for filled
// cells applies. A logarithmic count scale (as the spec allows) separates the
// many rare bins from the few frequent ones; an empty bin gets no color at all.
const countPos = d3.scaleLog().domain([1, Math.max(maxCount, 2)]).range([0, 1]).clamp(true);
const ramp = d3
  .scaleLinear()
  .domain(t.seqFields.map(([p]) => p))
  .range(t.seqFields.map(([, c]) => c))
  .clamp(true);

// --- Matrix cells -------------------------------------------------------------
// Empty bins are drawn in the page color, so a bin with few cycles is never
// mistaken for an empty one; the outer frame encloses the grid.
g.selectAll("rect.cell")
  .data(counted)
  .join("rect")
  .attr("class", "cell")
  .attr("x", (d) => x(d[MEAN] - meanStep / 2))
  .attr("y", (d) => y(d[AMPLITUDE] + ampStep / 2))
  .attr("width", x(meanStep) - x(0))
  .attr("height", y(0) - y(ampStep))
  .attr("fill", (d) => ramp(countPos(d[COUNT])));

g.append("rect")
  .attr("x", 0)
  .attr("y", 0)
  .attr("width", iw)
  .attr("height", ih)
  .attr("fill", "none")
  .attr("stroke", t.inkSoft)
  .attr("stroke-width", 1);

// --- Dominant-cluster callout -------------------------------------------------
// The highest-count bin is the focal point: the dominant cycle combination.
const peak = d3.greatest(data, (d) => d[COUNT]);
const peakX = x(peak[MEAN]);
const peakY = y(peak[AMPLITUDE]);
const calloutX = Math.min(peakX + 90, iw - 210);
const calloutY = Math.max(peakY - 70, 28);

g.append("circle")
  .attr("cx", peakX)
  .attr("cy", peakY)
  .attr("r", 5)
  .attr("fill", "none")
  .attr("stroke", t.ink)
  .attr("stroke-width", 1.5);

g.append("line")
  .attr("x1", peakX)
  .attr("y1", peakY)
  .attr("x2", calloutX - 6)
  .attr("y2", calloutY + 10)
  .attr("stroke", t.inkSoft)
  .attr("stroke-width", 1);

g.append("text")
  .attr("x", calloutX)
  .attr("y", calloutY)
  .attr("text-anchor", "start")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .style("font-weight", "600")
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 5)
  .attr("stroke-linejoin", "round")
  .attr("paint-order", "stroke")
  .text(`Dominant cluster · ${peak[COUNT]} cycles`);

// --- Axes ---------------------------------------------------------------------
const xAxis = g.append("g").attr("transform", `translate(0,${ih})`).call(d3.axisBottom(x).ticks(6));
const yAxis = g.append("g").call(d3.axisLeft(y).ticks(6));
for (const axisG of [xAxis, yAxis]) {
  axisG.selectAll("text").attr("fill", t.inkSoft).style("font-size", "16px");
  axisG.selectAll("line").attr("stroke", t.grid);
  axisG.select(".domain").attr("stroke", t.inkSoft);
}

g.append("text")
  .attr("x", iw / 2)
  .attr("y", ih + 60)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "18px")
  .text(MEAN);

g.append("text")
  .attr("transform", `translate(${-95},${ih / 2}) rotate(-90)`)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "18px")
  .text(AMPLITUDE);

// --- Colorbar legend (cycle count, logarithmic) -------------------------------
const legendW = 24;
const legendX = iw + 55;

const gradient = svg
  .append("defs")
  .append("linearGradient")
  .attr("id", "rainflow-count-gradient")
  .attr("x1", "0%")
  .attr("y1", "100%")
  .attr("x2", "0%")
  .attr("y2", "0%");
gradient
  .selectAll("stop")
  .data(t.seqFields)
  .join("stop")
  .attr("offset", ([p]) => `${p * 100}%`)
  .attr("stop-color", ([, c]) => c);

g.append("rect")
  .attr("x", legendX)
  .attr("y", 0)
  .attr("width", legendW)
  .attr("height", ih)
  .attr("fill", "url(#rainflow-count-gradient)")
  .attr("stroke", t.inkSoft)
  .attr("stroke-width", 1);

// Same log scale as the cell fill, so each tick sits at its displayed color.
const legendScale = d3.scaleLog().domain([1, Math.max(maxCount, 2)]).range([ih, 0]);
const legendTicks = [1, 2, 5, 10, 20, 50, 100, 200, 500, 1000].filter((v) => v <= maxCount);
const legendAxis = g
  .append("g")
  .attr("transform", `translate(${legendX + legendW},0)`)
  .call(d3.axisRight(legendScale).tickValues(legendTicks).tickFormat(d3.format(",.0f")));
legendAxis.selectAll("text").attr("fill", t.inkSoft).style("font-size", "16px");
legendAxis.selectAll("line").attr("stroke", t.grid);
legendAxis.select(".domain").attr("stroke", t.inkSoft);

g.append("text")
  .attr("transform", `translate(${legendX + legendW + 70},${ih / 2}) rotate(-90)`)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "18px")
  .text(`${COUNT} (log scale)`);

// --- Title --------------------------------------------------------------------
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 46)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "26px")
  .style("font-weight", "600")
  .text("heatmap-rainflow · javascript · d3 · anyplot.ai");
