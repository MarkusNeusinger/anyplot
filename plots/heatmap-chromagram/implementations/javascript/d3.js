// anyplot.ai
// heatmap-chromagram: Music Chromagram (Pitch Class Distribution over Time)
// Library: d3 7.9.0 | JavaScript 22.22.3
// Quality: pending | Created: 2026-06-24
//# anyplot-orientation: square

// Imprint palette: theme tokens and the sequential field ramp
const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Columns: set these to your data's column names
const TIME = "Time (s)"; // role: time
const PITCH = "Pitch class"; // role: pitch_class
const ENERGY = "Energy"; // role: energy
const CHORD = "Chord"; // role: extra

// Data: replace this block with your own records, one object per row
// Synthetic chroma frames of an I–V–vi–IV progression, 2 s per chord, 10 frames per second
const N_FRAMES = 80;
const DURATION = 8;
const PITCH_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"];
const PROGRESSION = [
  { label: "C maj", notes: ["C", "E", "G"] },
  { label: "G maj", notes: ["G", "B", "D"] },
  { label: "A min", notes: ["A", "C", "E"] },
  { label: "F maj", notes: ["F", "A", "C"] },
];
// Fixed-seed LCG, because the browser provides no seeded RNG
let seed = 42;
const rand = () => {
  seed = (Math.imul(1664525, seed) + 1013904223) | 0;
  return (seed >>> 0) / 4294967296;
};
const data = d3.range(N_FRAMES).flatMap((i) => {
  const chord = PROGRESSION[Math.floor((i / N_FRAMES) * PROGRESSION.length)];
  return PITCH_NAMES.map((pc) => {
    const base = chord.notes.includes(pc) ? 0.9 : 0.06 + 0.08 * rand();
    return {
      [TIME]: +((i / N_FRAMES) * DURATION).toFixed(3),
      [PITCH]: pc,
      [ENERGY]: Math.min(1, Math.max(0, base + (rand() - 0.5) * 0.12)),
      [CHORD]: chord.label,
    };
  });
});

// Plot: reads only data and the constants above
const margin = { top: 115, right: 150, bottom: 70, left: 70 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// Scales: C at the bottom, B at the top
const times = Array.from(new Set(data.map((d) => d[TIME]))).sort((a, b) => a - b);
const pitches = Array.from(new Set(data.map((d) => d[PITCH]))).reverse();
const xScale = d3.scaleBand().domain(times).range([0, iw]).padding(0);
const yScale = d3.scaleBand().domain(pitches).range([0, ih]).padding(0);

const maxEnergy = d3.max(data, (d) => d[ENERGY]);
const minEnergy = d3.min(data, (d) => d[ENERGY]);
// Imprint sequential ramp for cells that fill the plot, positions kept
const cmap = d3
  .scaleLinear()
  .domain(t.seqFields.map(([p]) => minEnergy + p * (maxEnergy - minEnergy)))
  .range(t.seqFields.map(([, c]) => c))
  .clamp(true);

// Heatmap cells
g.selectAll("rect.cell")
  .data(data.filter((d) => d[ENERGY] != null))
  .join("rect")
  .attr("class", "cell")
  .attr("x", (d) => xScale(d[TIME]))
  .attr("y", (d) => yScale(d[PITCH]))
  .attr("width", xScale.bandwidth() + 0.5)
  .attr("height", yScale.bandwidth() + 0.5)
  .attr("fill", (d) => cmap(d[ENERGY]));

// X axis: about eight labelled ticks
const tickStep = Math.max(1, Math.ceil(times.length / 8));
const xAxis = g
  .append("g")
  .attr("transform", `translate(0,${ih})`)
  .call(
    d3
      .axisBottom(xScale)
      .tickValues(times.filter((_, i) => i % tickStep === 0))
      .tickFormat((d) => `${d3.format("~g")(d)}s`)
  );
xAxis.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
xAxis.selectAll("line").attr("stroke", t.inkSoft);
xAxis.select(".domain").remove();

// Y axis: all pitch classes
const yAxis = g.append("g").call(d3.axisLeft(yScale));
yAxis.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
yAxis.selectAll("line").attr("stroke", t.inkSoft);
yAxis.select(".domain").remove();

// Chord sections: runs of frames that share a chord label
const frameTimes = Array.from(new Map(data.map((d) => [d[TIME], d[CHORD]])));
frameTimes.sort((a, b) => a[0] - b[0]);
const sections = [];
for (const [time, chord] of frameTimes) {
  const last = sections[sections.length - 1];
  if (chord != null && last && last.label === chord) last.end = time;
  else if (chord != null) sections.push({ label: chord, start: time, end: time });
}

// Dashed boundaries where the chord changes
g.selectAll("line.chord-boundary")
  .data(sections.slice(1))
  .join("line")
  .attr("class", "chord-boundary")
  .attr("x1", (d) => xScale(d.start))
  .attr("x2", (d) => xScale(d.start))
  .attr("y1", -8)
  .attr("y2", ih)
  .attr("stroke", t.ink)
  .attr("stroke-width", 1.5)
  .attr("stroke-dasharray", "5,3")
  .attr("opacity", 0.6);

// Chord labels centered over their columns
g.selectAll("text.chord-label")
  .data(sections)
  .join("text")
  .attr("class", "chord-label")
  .attr("x", (d) => (xScale(d.start) + xScale(d.end) + xScale.bandwidth()) / 2)
  .attr("y", -14)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "15px")
  .style("font-weight", "500")
  .text((d) => d.label);

// Axis titles
g.append("text")
  .attr("x", iw / 2)
  .attr("y", ih + 55)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text(TIME);

svg
  .append("text")
  .attr("transform", `translate(22, ${margin.top + ih / 2}) rotate(-90)`)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text(PITCH);

// Colorbar: one linear gradient with the ramp's own stops
const CB_WIDTH = 22;
const CB_X = iw + 40;
const gradient = svg
  .append("defs")
  .append("linearGradient")
  .attr("id", "energy-gradient")
  .attr("x1", 0)
  .attr("x2", 0)
  .attr("y1", 1)
  .attr("y2", 0);
gradient
  .selectAll("stop")
  .data(t.seqFields)
  .join("stop")
  .attr("offset", ([p]) => `${p * 100}%`)
  .attr("stop-color", ([, c]) => c);

g.append("rect")
  .attr("x", CB_X)
  .attr("y", 0)
  .attr("width", CB_WIDTH)
  .attr("height", ih)
  .attr("fill", "url(#energy-gradient)");

const cbScale = d3.scaleLinear().domain([minEnergy, maxEnergy]).range([ih, 0]);
const cbAxis = g
  .append("g")
  .attr("transform", `translate(${CB_X + CB_WIDTH}, 0)`)
  .call(d3.axisRight(cbScale).ticks(5).tickFormat(d3.format(".1f")));
cbAxis.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
cbAxis.selectAll("line").attr("stroke", t.inkSoft);
cbAxis.select(".domain").attr("stroke", t.inkSoft);

g.append("text")
  .attr("x", CB_X + CB_WIDTH / 2)
  .attr("y", -14)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "15px")
  .text(ENERGY);

// Title
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 58)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text("heatmap-chromagram · javascript · d3 · anyplot.ai");
